"""System 1 — Single-Pass Reflex Actor (5 Hz, 30-80 ms, zero CoT) for official GGA v1.3.

Conditioned on (I_{t-1}, I_t, B_t, a_{t:t+d}), predicts:
1. Resolution-invariant spatial grounding (x_norm, y_norm) in [0, 1]^2.
2. Horizon-H official GGA v1.3 complete-state `sequence` steps scaled to the
   current game's viewport (`obs.info["width"] x obs.info["height"]`).
"""

from __future__ import annotations

from dataclasses import dataclass
import math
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
from gga_core.visual_prompts import (
    compute_changed_pixel_fraction,
    compute_playfield_dhash,
    find_salient_click_snap,
    hamming_distance_64,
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
            release_step = make_sequence_step(
                x=px,
                y=py,
                duration_ms=100,
            )
            return ReflexPrediction(
                target_xy=(0.5, 0.5),
                steps=(click_step, release_step),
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
        self.frozen_turns: int = 0
        self.motion_armed: bool = False
        self.loop_detected: bool = False
        self._dhash_window: list[int] = []
        self._last_click_norm1000: tuple[int, int] | None = None
        self._tried_stagnant_clicks: list[tuple[int, int]] = []
        self._last_changed_frac: float = 1.0

    @property
    def is_frozen(self) -> bool:
        """Armed near-zero frozen-screen detector (`#769714`: <0.02% pixels for >=12 turns)."""
        return self.motion_armed and self.frozen_turns >= 12

    def reset(self) -> None:
        self._prev_frame = None
        self.last_prediction = None
        self.stagnant_turns = 0
        self.frozen_turns = 0
        self.motion_armed = False
        self.loop_detected = False
        self._dhash_window.clear()
        self._last_click_norm1000 = None
        self._tried_stagnant_clicks.clear()
        self._last_changed_frac = 1.0

    def observe_external_frame(self, frame_rgb: np.ndarray) -> None:
        """Keep previous frame aligned when Tier-0 controller handles a tick without calling S1."""
        self._prev_frame = frame_rgb

    def infer(
        self,
        obs: Observation,
        blackboard: BlackboardSnapshot,
        inflight_prefix: tuple[dict[str, Any], ...],
        tools: list[ToolSpec],
        *,
        failure_rules: list[str] | None = None,
        vicor_guide: str = "",
    ) -> ReflexPrediction:
        curr_rgb = decode_image_bytes_to_rgb(obs.image)
        prev_rgb = self._prev_frame
        if prev_rgb is None and len(obs.frames) >= 2:
            prev_rgb = decode_image_bytes_to_rgb(obs.frames[-2][1])

        if prev_rgb is not None and prev_rgb.shape == curr_rgb.shape:
            changed_frac = compute_changed_pixel_fraction(prev_rgb, curr_rgb, pixel_threshold=12.0, stride=8)
            self._last_changed_frac = changed_frac
            if changed_frac >= 0.0015:
                self.motion_armed = True
                self.stagnant_turns = 0
                self.frozen_turns = 0
                self._last_click_norm1000 = None
                self._tried_stagnant_clicks.clear()
            else:
                self.stagnant_turns += 1
                if self.motion_armed and changed_frac < 0.0002:
                    self.frozen_turns += 1
                else:
                    self.frozen_turns = 0
        else:
            self._last_changed_frac = 1.0
            self.stagnant_turns = 0
            self.frozen_turns = 0

        # <0.5 ms 64-bit playfield dHash cyclic-loop detector (ignores top/bottom HUD strips).
        # Require a true revisit of a NON-adjacent earlier frame after leaving it (prevents false
        # triggers on low-entropy scrolling skies/backgrounds!).
        h64 = compute_playfield_dhash(curr_rgb)
        recent = self._dhash_window[-12:]
        non_adj = recent[:-2] if len(recent) >= 6 else []
        left_prev = bool(recent and hamming_distance_64(h64, recent[-1]) > 2)
        near_matches = sum(1 for old_h in non_adj if hamming_distance_64(h64, old_h) <= 2)
        self.loop_detected = self.stagnant_turns == 0 and left_prev and near_matches >= 3
        self._dhash_window.append(h64)
        if len(self._dhash_window) > 16:
            self._dhash_window = self._dhash_window[-16:]

        vp = viewport_of(obs, tools)
        kwargs: dict[str, Any] = {
            "prev_frame_rgb": prev_rgb,
            "curr_frame_rgb": curr_rgb,
            "blackboard": blackboard,
            "inflight_prefix": inflight_prefix,
            "horizon_steps": self.horizon_steps,
            "viewport": vp,
            "tools": tools,
        }
        if getattr(self.backend, "accepts_obs_context", False):
            kwargs["obs_info"] = dict(obs.info or {})
            kwargs["held"] = dict(obs.held or {})
            kwargs["last_action"] = dict(obs.last_action or {})
            kwargs["elapsed_s"] = float(obs.elapsed_s)
            kwargs["stagnant_turns"] = self.stagnant_turns
            kwargs["last_click_norm1000"] = self._last_click_norm1000 if self.stagnant_turns >= 1 else None
            kwargs["loop_detected"] = self.loop_detected
            kwargs["is_frozen"] = self.is_frozen
            kwargs["failure_rules"] = list(failure_rules or [])
            if vicor_guide:
                kwargs["vicor_guide"] = vicor_guide
        pred = self.backend.predict_chunk(**kwargs)

        # Pure-RGB visual servoing: if pixels stagnated and the VLM repeats a stationary click on
        # the exact same missed spot, snap to the nearest salient UI button center (or tight spiral)
        # so deterministic T=0 inference never deadlocks on a button edge!
        vw, vh = max(1, vp[0]), max(1, vp[1])
        click_xy: tuple[int, int] | None = None
        click_coords_px: set[tuple[int, int]] = set()
        for st in pred.steps:
            if isinstance(st, dict) and (st.get("buttons") or []) and st.get("x") is not None and st.get("y") is not None:
                try:
                    px_i, py_i = int(round(float(st["x"]))), int(round(float(st["y"])))
                    click_coords_px.add((px_i, py_i))
                    if click_xy is None:
                        cx = max(0, min(1000, int(round(px_i * 1000.0 / max(vw - 1, 1)))))
                        cy = max(0, min(1000, int(round(py_i * 1000.0 / max(vh - 1, 1)))))
                        click_xy = (cx, cy)
                except (TypeError, ValueError):
                    pass

        if (
            click_xy is not None
            and len(click_coords_px) == 1
            and self.stagnant_turns >= 1
            and any(math.hypot(click_xy[0] - ox, click_xy[1] - oy) <= 18.0 for ox, oy in self._tried_stagnant_clicks)
        ):
            snapped = find_salient_click_snap(
                curr_rgb,
                click_xy[0],
                click_xy[1],
                radius_1000=85,
                tried_1000=self._tried_stagnant_clicks,
            )
            if snapped is None:
                for dx, dy in ((-32, -32), (0, -38), (32, -24), (-38, 0), (0, 34)):
                    cand = (max(10, min(990, click_xy[0] + dx)), max(10, min(990, click_xy[1] + dy)))
                    if all(math.hypot(cand[0] - ox, cand[1] - oy) >= 16.0 for ox, oy in self._tried_stagnant_clicks):
                        snapped = cand
                        break
            if snapped is not None:
                nx_px, ny_px = norm_to_pixel((snapped[0] / 1000.0, snapped[1] / 1000.0), (vw, vh))
                new_steps: list[dict[str, Any]] = []
                for st in pred.steps:
                    if isinstance(st, dict) and st.get("x") is not None and st.get("y") is not None:
                        st_copy = dict(st)
                        st_copy["x"] = nx_px
                        st_copy["y"] = ny_px
                        new_steps.append(st_copy)
                    else:
                        new_steps.append(st)
                pred = ReflexPrediction(
                    target_xy=(snapped[0] / 1000.0, snapped[1] / 1000.0),
                    steps=tuple(new_steps),
                    confidence=pred.confidence,
                    thought=pred.thought,
                )
                click_xy = snapped

        if click_xy is not None:
            self._last_click_norm1000 = click_xy
            self._tried_stagnant_clicks.append(click_xy)
            if len(self._tried_stagnant_clicks) > 6:
                self._tried_stagnant_clicks = self._tried_stagnant_clicks[-6:]

        self._prev_frame = curr_rgb
        self.last_prediction = pred
        self.forward_passes += 1
        return pred
