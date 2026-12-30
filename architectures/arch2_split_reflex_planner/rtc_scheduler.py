"""Real-Time Action Chunking (RTC) overlap scheduler aligned with official GGA v1.3.

Uses official `obs.program` and `obs.program_left_s`:
- Between ticks t and t+s-1, emits official `Action("skip")` so the running
  `obs.program` executes unobstructed while System 1 computes a_{t+d:t+d+H}
  conditioned on the in-flight prefix a_{t:t+d}.
- At tick t+s (or when `program_left_s <= 0` / after a reload/relaunch), splices
  a new validated official `Action("sequence", {"steps": [...]})`.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from gga_core.official import Action
from gga_core.protocol_helpers import make_sequence_action


@dataclass(frozen=True)
class RTCDecision:
    """Scheduling state at the current 200 ms GGA grid point."""

    should_emit_new_chunk: bool
    inflight_prefix: tuple[dict[str, Any], ...]
    turns_since_emit: int


class RTCScheduler:
    """Tracks in-flight official `sequence` chunks and schedules smooth RTC tail replacement."""

    def __init__(
        self,
        *,
        inference_delay_ticks: int = 1,
        execution_stride_ticks: int = 2,
        chunk_horizon_steps: int = 5,
    ) -> None:
        if execution_stride_ticks < inference_delay_ticks:
            raise ValueError("execution_stride_ticks must be >= inference_delay_ticks")
        self.d = inference_delay_ticks
        self.s = execution_stride_ticks
        self.H = chunk_horizon_steps

        self._active_steps: tuple[dict[str, Any], ...] = ()
        self._last_emit_turn: int | None = None
        self.chunks_emitted: int = 0
        self.skips_emitted: int = 0

    def reset(self) -> None:
        self._active_steps = ()
        self._last_emit_turn = None
        self.chunks_emitted = 0
        self.skips_emitted = 0

    def inspect(
        self,
        turn: int,
        *,
        program_left_s: float,
        official_program: list[dict[str, Any]] | None = None,
        force_emit: bool = False,
    ) -> RTCDecision:
        """Decide whether to splice a new chunk now or let `skip` carry execution."""
        if force_emit or self._last_emit_turn is None or program_left_s <= 0.0:
            return RTCDecision(
                should_emit_new_chunk=True,
                inflight_prefix=(),
                turns_since_emit=0,
            )

        elapsed = turn - self._last_emit_turn
        if official_program:
            inflight_prefix = tuple(official_program[: self.d])
        else:
            start = min(elapsed, len(self._active_steps))
            end = min(start + self.d, len(self._active_steps))
            inflight_prefix = self._active_steps[start:end]

        return RTCDecision(
            should_emit_new_chunk=elapsed >= self.s,
            inflight_prefix=inflight_prefix,
            turns_since_emit=elapsed,
        )

    def commit_chunk(
        self,
        turn: int,
        steps: Sequence[dict[str, Any]],
        *,
        append_release: bool = False,
    ) -> Action:
        """Package a predicted horizon-H chunk as an official `Action('sequence', ...)`.

        Defaults `append_release=False` so continuous holds (hold-to-fire, smooth
        steering) do not involuntarily drop inputs when a chunk arrives 1 tick late;
        explicit release steps or Kaggle's 10 s watchdog handle safe release.
        """
        clipped = tuple(dict(step) for step in steps[: self.H])
        if not clipped:
            self.skips_emitted += 1
            return Action("skip", {}, {"rtc_event": "empty_chunk_skip", "turn": turn})
        self._active_steps = clipped
        self._last_emit_turn = turn
        self.chunks_emitted += 1
        return make_sequence_action(
            clipped,
            append_release=append_release,
            meta={
                "rtc_event": "chunk_splice",
                "turn": turn,
                "horizon_steps": len(clipped),
                "delay_ticks": self.d,
                "stride_ticks": self.s,
            },
        )

    def emit_skip(self, turn: int) -> Action:
        self.skips_emitted += 1
        return Action(
            "skip",
            {},
            {
                "rtc_event": "inflight_overlap_skip",
                "turn": turn,
                "stride_ticks": self.s,
            },
        )
