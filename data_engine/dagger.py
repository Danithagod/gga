"""DAgger failure-window detector for live 20 FPS student rollouts ($60 reserve).

Monitors `window.__TRAIN_STATE__` during live 20 FPS rollouts on `train_games/`
and flags ONLY failure windows (deaths, score stagnation, menu traps) for
targeted `deepseek-flash` recovery relabeling.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from env.train_state import TrainState
from gga_core.protocol_helpers import Phase


class FailureTrigger(str, Enum):
    """Failure categories eligible for DAgger oracle recovery relabeling."""

    DEATH = "death"
    SCORE_STAGNATION = "score_stagnation"
    MENU_TRAP = "menu_trap"


@dataclass(frozen=True)
class FailureWindow:
    """Slice of decision points flagged for `deepseek-flash` recovery relabeling."""

    trigger: FailureTrigger
    start_tick: int
    end_tick: int
    reason: str


class FailureWindowDetector:
    """Streaming detector over `TrainState` snapshots from a live 20 FPS rollout."""

    def __init__(
        self,
        *,
        stagnation_ticks: int = 40,
        menu_trap_ticks: int = 15,
        pre_window_ticks: int = 8,
    ) -> None:
        self.stagnation_ticks = stagnation_ticks
        self.menu_trap_ticks = menu_trap_ticks
        self.pre_window_ticks = pre_window_ticks
        self._ticks_since_progress = 0
        self._consecutive_menu_ticks = 0
        self._was_game_over = False

    def reset(self) -> None:
        self._ticks_since_progress = 0
        self._consecutive_menu_ticks = 0
        self._was_game_over = False

    def observe(self, tick: int, state: TrainState) -> FailureWindow | None:
        """Inspect one tick's `TrainState` and return a `FailureWindow` if a failure fired."""
        if state.game_over or state.phase == Phase.GAME_OVER:
            if not self._was_game_over:
                self._was_game_over = True
                return FailureWindow(
                    trigger=FailureTrigger.DEATH,
                    start_tick=max(0, tick - self.pre_window_ticks),
                    end_tick=tick,
                    reason=f"Agent hit game_over at tick {tick}.",
                )
            return None
        self._was_game_over = False

        if state.phase == Phase.MENU:
            self._consecutive_menu_ticks += 1
            if self._consecutive_menu_ticks == self.menu_trap_ticks:
                return FailureWindow(
                    trigger=FailureTrigger.MENU_TRAP,
                    start_tick=max(0, tick - self.menu_trap_ticks + 1),
                    end_tick=tick,
                    reason=f"Stuck in menu phase for {self.menu_trap_ticks} ticks.",
                )
            return None
        self._consecutive_menu_ticks = 0

        if state.delta_score > 0.0:
            self._ticks_since_progress = 0
            return None

        self._ticks_since_progress += 1
        if self._ticks_since_progress >= self.stagnation_ticks:
            self._ticks_since_progress = 0
            return FailureWindow(
                trigger=FailureTrigger.SCORE_STAGNATION,
                start_tick=max(0, tick - self.pre_window_ticks),
                end_tick=tick,
                reason=f"Zero score gain over {self.stagnation_ticks} active ticks.",
            )
        return None
