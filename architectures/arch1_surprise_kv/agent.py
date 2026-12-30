"""Architecture 1 Agent: Surprise-Gated Streaming KV-Cache (`SurpriseKVAgent`).

Native official Kaggle GGA v1.3 persistent multi-game agent:
- Fast Mode (s_t <= tau): 0 think tokens -> decode timed official `sequence` (50-120 ms).
- Recalibration Mode (s_t > tau, new game, reload/relaunch, or refused action):
  emit official `skip` so `obs.program` continues uninterrupted while a capped
  (<= 96 tok) think pass rewrites Band B in-place.
"""

from __future__ import annotations

from typing import Any, Protocol

import numpy as np

from architectures.arch1_surprise_kv.config import Arch1Config
from architectures.arch1_surprise_kv.kv_cache import BeliefBlock, ThreeBandKVCache
from architectures.arch1_surprise_kv.surprise import (
    EMADynamicsPredictor,
    LinearDynamicsPredictor,
    PooledPatchVisionEncoder,
    SurpriseGate,
    VisionEncoderProtocol,
)
from gga_core.base import BaseGGAAgent
from gga_core.official import TICK_INTERVAL_MS, Action, Observation, ToolSpec
from gga_core.protocol_helpers import (
    decode_image_bytes_to_rgb,
    make_click_norm,
    make_sequence_action,
    make_sequence_step,
    viewport_of,
)


class Arch1VLMBackend(Protocol):
    """Adapter interface for `google/gemma-4-E4B-it` or `openbmb/MiniCPM-o-4_5`."""

    def decode_fast_sequence(
        self,
        obs: Observation,
        frame_rgb: np.ndarray,
        kv_cache: ThreeBandKVCache,
        tools: list[ToolSpec],
        sequence_steps: int,
    ) -> Action: ...

    def recalibrate_belief(
        self,
        obs: Observation,
        frame_rgb: np.ndarray,
        kv_cache: ThreeBandKVCache,
        think_token_cap: int,
    ) -> BeliefBlock: ...


class LocalMockArch1Backend:
    """Lightweight deterministic backend producing valid official GGA v1.3 actions."""

    def decode_fast_sequence(
        self,
        obs: Observation,
        frame_rgb: np.ndarray,
        kv_cache: ThreeBandKVCache,
        tools: list[ToolSpec],
        sequence_steps: int,
    ) -> Action:
        del tools
        mean_blue = float(frame_rgb[:, :, 2].mean())
        mean_green = float(frame_rgb[:, :, 1].mean())
        if mean_blue > mean_green * 1.25:
            return make_click_norm(0.5, 0.5, obs, meta={"mode": "fast_menu_click"})

        cycle = ("ArrowRight", "ArrowDown", "ArrowLeft", "ArrowUp")
        frame_num = obs.frame or 0
        primary_key = cycle[(frame_num // 12) % len(cycle)]
        steps = [
            make_sequence_step(keys=[primary_key], duration_ms=TICK_INTERVAL_MS)
            for _ in range(max(1, sequence_steps))
        ]
        return make_sequence_action(
            steps,
            append_release=True,
            meta={
                "mode": "fast",
                "think_tokens": 0,
                "kv_tokens": kv_cache.total_tokens,
            },
        )

    def recalibrate_belief(
        self,
        obs: Observation,
        frame_rgb: np.ndarray,
        kv_cache: ThreeBandKVCache,
        think_token_cap: int,
    ) -> BeliefBlock:
        prev = kv_cache.belief
        luma = float(np.mean(frame_rgb))
        frame_id = obs.frame or 0
        goal = (
            "Dismiss start screen and inspect controls"
            if frame_id == 0
            else f"Maintain active score progress (frame={frame_id}, luma={luma:.1f})"
        )
        accomplished = list(prev.accomplished)
        if frame_id > 0:
            marker = f"recal@{frame_id}"
            if marker not in accomplished:
                accomplished.append(marker)
        refusal_note = ""
        if obs.last_action and obs.last_action.get("ok") is False:
            refusal_note = f"avoid_refusal:{obs.last_action.get('error', '')[:40]}"
        rules = [f"think_cap<={think_token_cap}"]
        if refusal_note:
            rules.append(refusal_note)
        return BeliefBlock(
            goal=goal,
            hierarchy=["observe_scene", "collect_objectives", "avoid_hazards"],
            accomplished=accomplished[-4:],
            rules=rules,
        )


class SurpriseKVAgent(BaseGGAAgent):
    """Architecture 1 persistent multi-game policy: Surprise Gate + O(1) 3-Band KV."""

    architecture_id = "arch1_surprise_kv"

    def __init__(
        self,
        config: Arch1Config | None = None,
        vision_encoder: VisionEncoderProtocol | None = None,
        backend: Arch1VLMBackend | None = None,
    ) -> None:
        super().__init__()
        self.config = config or Arch1Config()
        self.vision_encoder: VisionEncoderProtocol = vision_encoder or PooledPatchVisionEncoder(
            embedding_dim=self.config.embedding_dim
        )
        predictor: LinearDynamicsPredictor | EMADynamicsPredictor
        if self.config.predictor_type == "ema":
            predictor = EMADynamicsPredictor(alpha=self.config.ema_alpha)
        else:
            predictor = LinearDynamicsPredictor(embedding_dim=self.config.embedding_dim)
        self.gate = SurpriseGate(
            predictor=predictor,
            threshold=self.config.surprise_threshold,
            min_cooldown_ticks=self.config.min_recalibration_cooldown_ticks,
        )
        self.kv_cache = ThreeBandKVCache(
            band_a_max_tokens=self.config.band_a_max_tokens,
            band_b_max_tokens=self.config.band_b_max_tokens,
            band_c_window_frames=self.config.band_c_window_frames,
            visual_tokens_per_frame=self.config.visual_tokens_per_frame,
        )
        self.backend: Arch1VLMBackend = backend or LocalMockArch1Backend()
        self._last_action: Action | None = None
        self._force_recal_next: bool = False
        self.fast_mode_calls: int = 0
        self.recalibration_calls: int = 0

    def on_new_game(self, obs: Observation, tools: list[ToolSpec]) -> None:
        del tools
        self.gate.reset()
        self.kv_cache.reset_episode(obs.info)
        self._last_action = None
        self._force_recal_next = False

    def on_game_restarted(self, obs: Observation, tools: list[ToolSpec]) -> None:
        del obs, tools
        self._force_recal_next = True

    def decide(self, obs: Observation, tools: list[ToolSpec]) -> Action:
        frame_rgb = decode_image_bytes_to_rgb(obs.image)
        vp = viewport_of(obs, tools)
        z_t = self.vision_encoder.encode(frame_rgb)
        frame_num = obs.frame if obs.frame is not None else self._game_turn
        self.kv_cache.push_visual_frame(
            frame=frame_num,
            token_count=self.config.visual_tokens_per_frame,
        )

        refused_prev = bool(obs.last_action and obs.last_action.get("ok") is False)
        force = self._force_recal_next or refused_prev
        self._force_recal_next = False

        decision = self.gate.step(
            turn=self._game_turn,
            z_t=z_t,
            prev_action=self._last_action,
            viewport=vp,
            force_recalibrate=force,
        )

        if decision.should_recalibrate:
            self.recalibration_calls += 1
            updated_belief = self.backend.recalibrate_belief(
                obs=obs,
                frame_rgb=frame_rgb,
                kv_cache=self.kv_cache,
                think_token_cap=self.config.recalibration_think_cap_tokens,
            )
            self.kv_cache.overwrite_belief(updated_belief)
            action = Action(
                "skip",
                {},
                {
                    "mode": "recalibration",
                    "surprise": round(decision.surprise, 4),
                    "reason": decision.reason,
                    "band_b_rewrites": self.kv_cache.band_b_rewrites,
                },
            )
        else:
            self.fast_mode_calls += 1
            action = self.backend.decode_fast_sequence(
                obs=obs,
                frame_rgb=frame_rgb,
                kv_cache=self.kv_cache,
                tools=tools,
                sequence_steps=self.config.fast_mode_sequence_steps,
            )

        self._last_action = action
        return action

    def diagnostics(self) -> dict[str, Any]:
        return {
            **super().diagnostics(),
            "model_id": self.config.model_id,
            "fast_mode_calls": self.fast_mode_calls,
            "recalibration_calls": self.recalibration_calls,
            "mean_surprise": (
                round(float(np.mean(self.gate.history)), 4) if self.gate.history else 0.0
            ),
            "kv_cache": self.kv_cache.stats(),
        }
