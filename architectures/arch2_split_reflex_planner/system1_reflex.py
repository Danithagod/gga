"""System 1 — Single-Pass Reflex Actor (5 Hz, 30-80 ms, zero CoT) for official GGA v1.3.

Conditioned on (I_{t-1}, I_t, B_t, a_{t:t+d}), predicts:
1. Resolution-invariant spatial grounding (x_norm, y_norm) in [0, 1]^2.
2. Horizon-H official GGA v1.3 complete-state `sequence` steps scaled to the
   current game's viewport (`obs.info["width"] x obs.info["height"]`).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

import numpy as np

from architectures.arch2_split_reflex_planner.blackboard import BlackboardSnapshot
from gga_core.official import TICK_INTERVAL_MS, Observation, ToolSpec
from gga_core.protocol_helpers import (
    decode_image_bytes_to_rgb,
    make_sequence_step,
    norm_to_pixel,
    viewport_of,
)


@dataclass(frozen=True)
class ReflexPrediction:
    """Single-pass output emitted by System 1 (`Qwen3.5-4B` MTP or `Molmo2-4B`)."""

    target_xy: tuple[float, float] | None
    steps: tuple[dict[str, Any], ...]
    confidence: float = 1.0
    thought: str = ""


class System1BackendProtocol(Protocol):
    """Pluggable single-pass VLM reflex model adapter."""

    def predict_chunk(
        self,
        prev_frame_rgb: np.ndarray | None,
        curr_frame_rgb: np.ndarray,
        blackboard: BlackboardSnapshot,
        inflight_prefix: tuple[dict[str, Any], ...],
        horizon_steps: int,
        viewport: tuple[int, int],
        tools: list[ToolSpec],
    ) -> ReflexPrediction: ...


class LocalMockSystem1Backend:
    """Fast deterministic CPU reflex actor emitting valid official GGA v1.3 steps."""

    def predict_chunk(
        self,
        prev_frame_rgb: np.ndarray | None,
        curr_frame_rgb: np.ndarray,
        blackboard: BlackboardSnapshot,
        inflight_prefix: tuple[dict[str, Any], ...],
        horizon_steps: int,
        viewport: tuple[int, int],
        tools: list[ToolSpec],
    ) -> ReflexPrediction:
        del prev_frame_rgb, inflight_prefix, tools
        frame = curr_frame_rgb
        h, w, _ = frame.shape
        vw, vh = viewport
        keys = blackboard.key_map_dict()

        # Detect blue menu banner -> ground click at center pixel of the current viewport.
        blue_mask = (frame[:, :, 2] > 150) & (frame[:, :, 0] < 100)
        if blue_mask.mean() > 0.10:
            px, py = norm_to_pixel(0.5, 0.5, vw, vh)
            click_step = make_sequence_step(
                buttons=["left"],
                x=px,
                y=py,
                duration_ms=100,
            )
            return ReflexPrediction(
                target_xy=(0.5, 0.5),
                steps=(click_step,),
                confidence=0.95,
            )

        # Locate gold goal pixels and green player pixels.
        goal_mask = (frame[:, :, 0] > 200) & (frame[:, :, 1] > 160) & (frame[:, :, 2] < 100)
        player_mask = (frame[:, :, 1] > 180) & (frame[:, :, 0] < 110)

        if goal_mask.any():
            gy, gx = np.argwhere(goal_mask).mean(axis=0)
            target_xy = (
                float(np.clip(gx / max(w - 1, 1), 0.0, 1.0)),
                float(np.clip(gy / max(h - 1, 1), 0.0, 1.0)),
            )
        else:
            target_xy = (0.5, 0.5)

        if player_mask.any():
            py_f, px_f = np.argwhere(player_mask).mean(axis=0)
            player_xy = (float(px_f / max(w - 1, 1)), float(py_f / max(h - 1, 1)))
        else:
            player_xy = (0.5, 0.5)

        dx = target_xy[0] - player_xy[0]
        dy = target_xy[1] - player_xy[1]
        steps: list[dict[str, Any]] = []
        for idx in range(max(1, horizon_steps)):
            choose_x = abs(dx) >= abs(dy) if idx % 2 == 0 else abs(dx) > 0.08
            if choose_x and abs(dx) > 0.03:
                key = keys.get("move_right" if dx > 0 else "move_left", "ArrowRight")
            elif abs(dy) > 0.03:
                key = keys.get("move_down" if dy > 0 else "move_up", "ArrowDown")
            else:
                key = keys.get("action", "Space")
            steps.append(make_sequence_step(keys=[key], duration_ms=TICK_INTERVAL_MS))
        return ReflexPrediction(target_xy=target_xy, steps=tuple(steps), confidence=0.9)


class System1ReflexActor:
    """Wraps the single-pass reflex backend and extracts `(I_{t-1}, I_t)` from `obs`."""

    def __init__(
        self,
        backend: System1BackendProtocol | None = None,
        horizon_steps: int = 5,
    ) -> None:
        self.backend: System1BackendProtocol = backend or LocalMockSystem1Backend()
        self.horizon_steps = horizon_steps
        self._prev_frame: np.ndarray | None = None
        self.last_prediction: ReflexPrediction | None = None
        self.forward_passes: int = 0
        self.stagnant_turns: int = 0

    def reset(self) -> None:
        self._prev_frame = None
        self.last_prediction = None
        self.stagnant_turns = 0

    def infer(
        self,
        obs: Observation,
        blackboard: BlackboardSnapshot,
        inflight_prefix: tuple[dict[str, Any], ...],
        tools: list[ToolSpec],
    ) -> ReflexPrediction:
        curr_rgb = decode_image_bytes_to_rgb(obs.image)
        prev_rgb = self._prev_frame
        if prev_rgb is None and len(obs.frames) >= 2:
            prev_rgb = decode_image_bytes_to_rgb(obs.frames[-2][1])

        if prev_rgb is not None and prev_rgb.shape == curr_rgb.shape:
            pixel_diff = float(np.abs(curr_rgb[::8, ::8].astype(np.float32) - prev_rgb[::8, ::8].astype(np.float32)).mean())
            if pixel_diff < 1.2:
                self.stagnant_turns += 1
            else:
                self.stagnant_turns = 0
        else:
            self.stagnant_turns = 0

        kwargs: dict[str, Any] = {
            "prev_frame_rgb": prev_rgb,
            "curr_frame_rgb": curr_rgb,
            "blackboard": blackboard,
            "inflight_prefix": inflight_prefix,
            "horizon_steps": self.horizon_steps,
            "viewport": viewport_of(obs, tools),
            "tools": tools,
        }
        if getattr(self.backend, "accepts_obs_context", False):
            kwargs["obs_info"] = dict(obs.info or {})
            kwargs["held"] = dict(obs.held or {})
            kwargs["last_action"] = dict(obs.last_action or {})
            kwargs["elapsed_s"] = float(obs.elapsed_s)
            kwargs["stagnant_turns"] = self.stagnant_turns
        pred = self.backend.predict_chunk(**kwargs)
        self._prev_frame = curr_rgb
        self.last_prediction = pred
        self.forward_passes += 1
        return pred
