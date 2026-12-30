"""Architecture 3 Agent: Latent Recurrent World-State & Option-Critic (official GGA v1.3).

Runs the frozen vision encoder + 16-slot recurrent state bank (~15 ms) every tick.
Dispatches zero-token reflex options directly as official GGA v1.3 actions and
ONLY wakes the frozen LLM with prepended soft-prompts P_t in R^{4 x d_llm} when
`invoke_llm_replan` fires.
"""

from __future__ import annotations

from typing import Any, Protocol

import numpy as np

from architectures.arch3_latent_world_option_critic.config import Arch3Config
from architectures.arch3_latent_world_option_critic.heads import (
    AuxiliaryHeadOutputs,
    Option,
    OptionCriticHeads,
)
from architectures.arch3_latent_world_option_critic.state_bank import LatentStateBank
from gga_core.base import BaseGGAAgent
from gga_core.official import TICK_INTERVAL_MS, Action, Observation, ToolSpec
from gga_core.protocol_helpers import (
    Phase,
    decode_image_bytes_to_rgb,
    make_click_norm,
    make_press_key,
    make_sequence_action,
    make_sequence_step,
    viewport_of,
)


class FrozenVisionFeatureAdapter(Protocol):
    """Frozen ViT / Florence-2 encoder returning patch embeddings (M, vision_dim)."""

    def encode_tokens(self, frame_rgb: np.ndarray) -> np.ndarray: ...


class LocalPatchTokenEncoder:
    """Fast deterministic CPU multi-patch encoder mimicking ViT patch tokens."""

    def __init__(self, vision_dim: int = 128, grid_h: int = 2, grid_w: int = 4) -> None:
        self.vision_dim = vision_dim
        self.grid_h = grid_h
        self.grid_w = grid_w
        rng = np.random.default_rng(2027)
        self._proj = rng.normal(0.0, 1.0 / np.sqrt(3), size=(3, vision_dim)).astype(
            np.float32
        )

    def encode_tokens(self, frame_rgb: np.ndarray) -> np.ndarray:
        h, w, _ = frame_rgb.shape
        ys = np.linspace(0, h, self.grid_h + 1, dtype=int)
        xs = np.linspace(0, w, self.grid_w + 1, dtype=int)
        rgb_tokens = np.empty((self.grid_h * self.grid_w, 3), dtype=np.float32)
        idx = 0
        for gy in range(self.grid_h):
            y0, y1 = ys[gy], max(ys[gy] + 1, ys[gy + 1])
            for gx in range(self.grid_w):
                x0, x1 = xs[gx], max(xs[gx] + 1, xs[gx + 1])
                rgb_tokens[idx] = frame_rgb[y0:y1, x0:x1].mean(axis=(0, 1)) / 255.0
                idx += 1
        return rgb_tokens @ self._proj


class FrozenLLMReplanBackend(Protocol):
    """Frozen VLM woken ONLY on `invoke_llm_replan`, receiving soft-prompts P_t."""

    def replan_with_soft_prompts(
        self,
        obs: Observation,
        frame_rgb: np.ndarray,
        soft_prompts: np.ndarray,
        head_outputs: AuxiliaryHeadOutputs,
        tools: list[ToolSpec],
    ) -> Action: ...


class LocalMockFrozenLLMBackend:
    """Offline stand-in for Molmo2-4B / Qwen3.5-4B / Qwen3.5-9B `inputs_embeds` wake-up."""

    def replan_with_soft_prompts(
        self,
        obs: Observation,
        frame_rgb: np.ndarray,
        soft_prompts: np.ndarray,
        head_outputs: AuxiliaryHeadOutputs,
        tools: list[ToolSpec],
    ) -> Action:
        del tools
        assert soft_prompts.ndim == 2 and soft_prompts.shape[0] == 4
        blue_ratio = float(((frame_rgb[:, :, 2] > 150) & (frame_rgb[:, :, 0] < 100)).mean())
        if blue_ratio > 0.10:
            return make_click_norm(
                0.5,
                0.5,
                obs,
                meta={
                    "option": Option.INVOKE_LLM_REPLAN.value,
                    "soft_prompt_shape": list(soft_prompts.shape),
                    "phase": head_outputs.predicted_phase.value,
                },
            )
        steps = [
            make_sequence_step(keys=["ArrowRight"], duration_ms=TICK_INTERVAL_MS),
            make_sequence_step(keys=["ArrowRight", "Space"], duration_ms=TICK_INTERVAL_MS),
        ]
        return make_sequence_action(
            steps,
            append_release=True,
            meta={
                "option": Option.INVOKE_LLM_REPLAN.value,
                "soft_prompt_shape": list(soft_prompts.shape),
                "urgency": round(head_outputs.urgency, 3),
            },
        )


class LatentOptionCriticAgent(BaseGGAAgent):
    """Architecture 3 persistent multi-game policy: 16-slot Latent State + Option-Critic."""

    architecture_id = "arch3_latent_world_option_critic"

    def __init__(
        self,
        config: Arch3Config | None = None,
        vision_encoder: FrozenVisionFeatureAdapter | None = None,
        llm_backend: FrozenLLMReplanBackend | None = None,
    ) -> None:
        super().__init__()
        self.config = config or Arch3Config()
        self.vision_encoder: FrozenVisionFeatureAdapter = (
            vision_encoder or LocalPatchTokenEncoder(vision_dim=self.config.vision_dim)
        )
        self.state_bank = LatentStateBank(config=self.config)
        self.heads = OptionCriticHeads(config=self.config)
        self.llm_backend: FrozenLLMReplanBackend = (
            llm_backend or LocalMockFrozenLLMBackend()
        )
        self._last_action: Action | None = None
        self._last_replan_turn: int = -10_000
        self._force_replan_next: bool = False
        self.llm_wakeups: int = 0
        self.reflex_dispatches: int = 0
        self.option_counts: dict[str, int] = {opt.value: 0 for opt in Option}
        self.last_head_outputs: AuxiliaryHeadOutputs | None = None

    def on_new_game(self, obs: Observation, tools: list[ToolSpec]) -> None:
        del obs, tools
        self.state_bank.reset()
        self._last_action = None
        self._last_replan_turn = -10_000
        self._force_replan_next = False
        self.last_head_outputs = None

    def on_game_restarted(self, obs: Observation, tools: list[ToolSpec]) -> None:
        del obs, tools
        self.state_bank.reset()
        self._force_replan_next = True

    def _execute_reflex_option(
        self,
        option: Option,
        obs: Observation,
        frame_rgb: np.ndarray,
    ) -> Action:
        if option == Option.CLICK_UI:
            return make_click_norm(0.5, 0.5, obs, meta={"option": option.value})
        if option == Option.EVADE:
            return make_press_key("ArrowUp", hold_ms=150, meta={"option": option.value})
        if option == Option.TRACK_COLLECT:
            goal_mask = (
                (frame_rgb[:, :, 0] > 200)
                & (frame_rgb[:, :, 1] > 160)
                & (frame_rgb[:, :, 2] < 100)
            )
            player_mask = (frame_rgb[:, :, 1] > 180) & (frame_rgb[:, :, 0] < 110)
            if goal_mask.any() and player_mask.any():
                gy, gx = np.argwhere(goal_mask).mean(axis=0)
                py, px = np.argwhere(player_mask).mean(axis=0)
                dx, dy = float(gx - px), float(gy - py)
                if abs(dx) >= abs(dy):
                    key = "ArrowRight" if dx >= 0 else "ArrowLeft"
                else:
                    key = "ArrowDown" if dy >= 0 else "ArrowUp"
                return make_press_key(key, hold_ms=180, meta={"option": option.value})
            return make_press_key("ArrowRight", hold_ms=180, meta={"option": option.value})
        keys = ("ArrowRight", "ArrowDown", "ArrowLeft", "ArrowUp")
        return make_press_key(
            keys[self._game_turn % len(keys)],
            hold_ms=150,
            meta={"option": Option.EXPLORE.value},
        )

    def decide(self, obs: Observation, tools: list[ToolSpec]) -> Action:
        frame_rgb = decode_image_bytes_to_rgb(obs.image)
        vp = viewport_of(obs, tools)
        tokens = self.vision_encoder.encode_tokens(frame_rgb)
        h_t = self.state_bank.update(tokens, prev_action=self._last_action, viewport=vp)
        outputs = self.heads.forward(h_t)
        self.last_head_outputs = outputs

        chosen = outputs.selected_option
        refused_prev = bool(obs.last_action and obs.last_action.get("ok") is False)
        cooldown_ok = (self._game_turn - self._last_replan_turn) >= self.config.replan_cooldown_ticks
        if self._force_replan_next or refused_prev or (
            (
                outputs.predicted_phase in (Phase.STUCK, Phase.GAME_OVER)
                or outputs.urgency >= self.config.replan_urgency_override
            )
            and cooldown_ok
        ):
            chosen = Option.INVOKE_LLM_REPLAN
        self._force_replan_next = False

        self.option_counts[chosen.value] += 1
        if chosen == Option.INVOKE_LLM_REPLAN:
            self.llm_wakeups += 1
            self._last_replan_turn = self._game_turn
            action = self.llm_backend.replan_with_soft_prompts(
                obs=obs,
                frame_rgb=frame_rgb,
                soft_prompts=outputs.soft_prompts,
                head_outputs=outputs,
                tools=tools,
            )
        else:
            self.reflex_dispatches += 1
            action = self._execute_reflex_option(chosen, obs, frame_rgb)

        self._last_action = action
        return action

    def trainable_parameter_count(self) -> int:
        return self.state_bank.parameter_count() + self.heads.parameter_count()

    def diagnostics(self) -> dict[str, Any]:
        return {
            **super().diagnostics(),
            "backbone_model": self.config.backbone_model_id,
            "trainable_params": self.trainable_parameter_count(),
            "max_trainable_params": self.config.max_trainable_params,
            "reflex_dispatches": self.reflex_dispatches,
            "llm_wakeups": self.llm_wakeups,
            "option_counts": dict(self.option_counts),
            "soft_prompt_shape": (
                list(self.last_head_outputs.soft_prompts.shape)
                if self.last_head_outputs is not None
                else None
            ),
        }
