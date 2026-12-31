"""System 2 — Asynchronous Strategic Coach (0.2-0.5 Hz background worker) for GGA v1.3.

Runs decoupled from the 5 Hz System 1 loop so multi-second reasoning passes on
`Qwen/Qwen3.6-35B-A3B` or `google/gemma-4-26B-A4B-it` NEVER stall gameplay.
"""

from __future__ import annotations

import threading
from typing import Any, Protocol

import numpy as np

from architectures.arch2_split_reflex_planner.blackboard import (
    BlackboardSnapshot,
    SharedBlackboard,
)
from gga_core.official import Observation
from gga_core.protocol_helpers import decode_image_bytes_to_rgb


class System2BackendProtocol(Protocol):
    """Pluggable high-IQ VLM strategic coach (`Qwen3.6-35B-A3B` / `gemma-4-26B-A4B-it`)."""

    def plan_update(
        self,
        info: dict[str, Any],
        frame_rgb: np.ndarray,
        frame_num: int,
        last_action: dict[str, Any],
        current_blackboard: BlackboardSnapshot,
    ) -> dict[str, Any]: ...


class LocalMockSystem2Backend:
    """Fast local strategic coach mock updating SharedBlackboard from official `obs`."""

    def plan_update(
        self,
        info: dict[str, Any],
        frame_rgb: np.ndarray,
        frame_num: int,
        last_action: dict[str, Any],
        current_blackboard: BlackboardSnapshot,
    ) -> dict[str, Any]:
        del current_blackboard
        game_label = str(info.get("game_id") or info.get("title") or "hidden_game")
        blue_ratio = float(((frame_rgb[:, :, 2] > 150) & (frame_rgb[:, :, 0] < 100)).mean())
        note_suffix = ""
        if last_action.get("ok") is False:
            note_suffix = f" (refusal: {last_action.get('error', '')})"
        if blue_ratio > 0.10:
            return {
                "goal": "Dismiss start menu",
                "subgoal_hierarchy": ("click_start_button", "enter_active_play"),
                "target_spec": "centered blue start banner",
                "reflect_notes": f"Menu detected at frame {frame_num} for {game_label}{note_suffix}.",
            }
        return {
            "goal": "Collect gold objectives while evading red hazards",
            "subgoal_hierarchy": ("track_gold_orb", "avoid_red_patrol", "maximize_score"),
            "target_spec": "gold objective orb",
            "reflect_notes": f"Active play at frame {frame_num} ({game_label}); maintain 5 Hz RTC{note_suffix}.",
        }


class AsyncSystem2Planner:
    """Persistent non-blocking background worker updating `SharedBlackboard` at 0.2-0.5 Hz."""

    def __init__(
        self,
        blackboard: SharedBlackboard,
        backend: System2BackendProtocol | None = None,
        period_seconds: float = 3.0,
        enable_thread: bool = True,
    ) -> None:
        self.blackboard = blackboard
        self.backend: System2BackendProtocol = backend or LocalMockSystem2Backend()
        self.period_seconds = period_seconds
        self.enable_thread = enable_thread

        self._obs_lock = threading.Lock()
        self._latest_image: bytes | None = None
        self._latest_info: dict[str, Any] = {}
        self._latest_last_action: dict[str, Any] = {}
        self._latest_seq: int = 0
        self._last_planned_seq: int = 0
        self._latest_frame_num: int = 0
        self._latest_elapsed_s: float = 0.0
        self._keyframe_ring: list[tuple[np.ndarray, float]] = []
        self._game_epoch: int = 0
        self.stale_updates_dropped: int = 0

        self._stop_event = threading.Event()
        self._wake_event = threading.Event()
        self._thread: threading.Thread | None = None
        self.updates_completed: int = 0

    def start(self) -> None:
        if not self.enable_thread or (self._thread is not None and self._thread.is_alive()):
            return
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._run_loop,
            name="gga-arch2-system2-planner",
            daemon=True,
        )
        self._thread.start()

    def submit_observation(self, obs: Observation, *, urgent: bool = False) -> None:
        """Publish latest official observation non-blockingly for System 2."""
        rgb_for_ring: np.ndarray | None = None
        elapsed = float(obs.elapsed_s)
        with self._obs_lock:
            self._latest_image = obs.image
            self._latest_info = dict(obs.info or {})
            self._latest_last_action = dict(obs.last_action or {})
            self._latest_frame_num = obs.frame if obs.frame is not None else self._latest_seq
            self._latest_elapsed_s = elapsed
            self._latest_seq += 1
            should_sample = (
                urgent
                or not self._keyframe_ring
                or (elapsed - self._keyframe_ring[-1][1]) >= 1.5
            )
        if should_sample and obs.image:
            try:
                rgb_for_ring = decode_image_bytes_to_rgb(obs.image)
            except Exception:
                rgb_for_ring = None
            if rgb_for_ring is not None:
                with self._obs_lock:
                    self._keyframe_ring.append((rgb_for_ring, elapsed))
                    if len(self._keyframe_ring) > 4:
                        self._keyframe_ring = self._keyframe_ring[-4:]
        if urgent or self.updates_completed == 0:
            self._wake_event.set()

    def bump_scene_epoch(self) -> int:
        """Increment epoch on restarts/scene cuts so stale async Coach updates drop cleanly."""
        with self._obs_lock:
            self._game_epoch += 1
            self._keyframe_ring.clear()
            return self._game_epoch

    def step_once_sync(self) -> bool:
        """Execute one strategic planning step synchronously with game-epoch race guard."""
        with self._obs_lock:
            if self._latest_image is None or self._latest_seq == self._last_planned_seq:
                return False
            img = self._latest_image
            info = dict(self._latest_info)
            last_action = dict(self._latest_last_action)
            frame_num = self._latest_frame_num
            now_elapsed = self._latest_elapsed_s
            ring_copy = list(self._keyframe_ring)
            seq = self._latest_seq
            epoch = self._game_epoch
        frame_rgb = decode_image_bytes_to_rgb(img)
        if not ring_copy or (now_elapsed - ring_copy[-1][1]) >= 0.05:
            ring_copy = (ring_copy + [(frame_rgb, now_elapsed)])[-4:]
        contact_frames: list[tuple[np.ndarray, str]] = []
        n_kf = len(ring_copy)
        for idx, (kf_rgb, kf_t) in enumerate(ring_copy, start=1):
            if idx == n_kf:
                lbl = f"[{idx}] NOW (t={kf_t:.1f}s)"
            else:
                dt = max(0.0, now_elapsed - kf_t)
                lbl = f"[{idx}] t=-{dt:.1f}s"
            contact_frames.append((kf_rgb, lbl))
        current = self.blackboard.read()
        if getattr(self.backend, "accepts_contact_sheet", False):
            patch = self.backend.plan_update(
                info=info,
                frame_rgb=frame_rgb,
                frame_num=frame_num,
                last_action=last_action,
                current_blackboard=current,
                contact_frames=contact_frames,
            )
        else:
            patch = self.backend.plan_update(
                info=info,
                frame_rgb=frame_rgb,
                frame_num=frame_num,
                last_action=last_action,
                current_blackboard=current,
            )
        # Drop stale plan if a new game, restart, or scene cut happened while System 2 thought!
        with self._obs_lock:
            if epoch != self._game_epoch:
                self.stale_updates_dropped += 1
                return False
            self.blackboard.update(**patch)
            self._last_planned_seq = seq
            self.updates_completed += 1
        return True

    def _run_loop(self) -> None:
        while not self._stop_event.is_set():
            self.step_once_sync()
            self._wake_event.wait(timeout=self.period_seconds)
            self._wake_event.clear()

    def reset_game(self) -> None:
        with self._obs_lock:
            self._game_epoch += 1
            self._latest_image = None
            self._latest_info = {}
            self._latest_last_action = {}
            self._latest_frame_num = 0
            self._latest_elapsed_s = 0.0
            self._keyframe_ring.clear()
            self._last_planned_seq = self._latest_seq

    def stop(self, timeout: float = 1.0) -> None:
        self._stop_event.set()
        self._wake_event.set()
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=timeout)
        self._thread = None
