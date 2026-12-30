"""Official GGA v1.3 input-program executor backed by `gga.protocol.validate` & `gga.inputs`.

Compiles any of the 11 official GGA tools (`click`, `move`, `drag`, `scroll`,
`press_key`, `hold_keys`, `key_down`, `key_up`, `wait`, `sequence`, `skip`)
using the official `gga.inputs.Inputs.steps()` compiler and advances them on the
exact 20 FPS / 4-frame (200 ms) lockstep grid with:
- Exact physical key aliasing (`_key`: `"!"` == `"1"`, `"ShiftLeft"` == `"Shift"`, `"Slash"` == `"/"`)
- Exact held-state validation at the grid point (`MAX_KEYS` counting held keys; `scroll` refused with `Control`/`Meta`)
- Exact inter-frame `gap` tracking passed into `gga.inputs.schedule()` (one-frame rule)
- Explicit `wheel` tracking per frame so Playwright dispatches `mouse.wheel` cleanly
- Exact 10 s watchdog release (`WATCHDOG_S`)
"""

from __future__ import annotations

from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any

from gga.inputs import Inputs as OfficialInputs
from gga.inputs import _key as official_physical_key
from gga.inputs import _keys_of as official_keys_of
from gga.inputs import schedule as official_schedule

from gga_core.official import (
    CADENCE_FRAMES,
    FPS,
    WATCHDOG_S,
    Action,
    validate,
)


@dataclass(frozen=True)
class TickExecutionReport:
    """Execution outcome across one 4-frame (200 ms) GGA grid interval."""

    grid_point: int
    frame: int
    ok: bool
    error: str | None
    replaced_previous: bool
    active_states: tuple[dict[str, Any], ...]
    program_left_s: float


class OfficialSequenceExecutor:
    """Pure-Python simulator of `gga/inputs.py` program execution at 20 FPS / 4-frame cadence."""

    def __init__(self, viewport: tuple[int, int] = (1600, 1000)) -> None:
        self.viewport = viewport
        self._compiler = OfficialInputs(SimpleNamespace(viewport=viewport))
        self.reset()

    def reset(self) -> None:
        self.frame: int = 0
        self.grid_point: int = 0
        self.keys: set[str] = set()
        self.buttons: set[str] = set()
        self.pointer: list[int] | None = None
        self._program: list[tuple[int, dict[str, Any]]] | None = None
        self._next_idx: int = 0
        self._end_frame: int = 0
        self._release_frame: int = 0
        self._tool: str | None = None
        # (frame, changed_phys_keys, changed_buttons, buttons_held_during_move | None)
        self._gap: tuple[int, set[str], set[str], set[str] | None] = (-1, set(), set(), None)
        self.total_cancellations: int = 0
        self.total_skips: int = 0
        self.total_refusals: int = 0

    def held(self, *, wheel: list[int] | None = None) -> dict[str, Any]:
        out: dict[str, Any] = {
            "keys": sorted(self.keys),
            "buttons": sorted(self.buttons),
            "pointer": None if self.pointer is None else list(self.pointer),
        }
        if wheel is not None:
            out["wheel"] = list(wheel)
        return out

    def program_left_s(self) -> float:
        if self._program is None:
            return 0.0
        return round(max(0.0, (self._end_frame - self.frame) / FPS), 3)

    def program_snapshot(self) -> list[dict[str, Any]]:
        if self._program is None:
            return []
        out: list[dict[str, Any]] = []
        start_i = max(self._next_idx - 1, 0)
        for i in range(start_i, len(self._program)):
            st_frame, step = self._program[i]
            en_frame = (
                self._program[i + 1][0]
                if i + 1 < len(self._program)
                else self._release_frame
            )
            out.append(
                {
                    "keys": official_keys_of(step),
                    "buttons": list(step.get("buttons", [])),
                    "x": step.get("x"),
                    "y": step.get("y"),
                    "start_frame": st_frame,
                    "end_frame": en_frame,
                }
            )
        return out

    def _baseline(self) -> tuple[set[str], set[str]]:
        keys, buttons = set(self.keys), set(self.buttons)
        if self._program is not None:
            last = self._program[-1][1]
            last_phys = set(map(official_physical_key, official_keys_of(last)))
            keys = {k for k in keys if official_physical_key(k) in last_phys}
            buttons &= set(last.get("buttons", []))
        return keys, buttons

    def _apply_step(self, step: dict[str, Any]) -> list[int] | None:
        if self._gap[0] != self.frame:
            self._gap = (self.frame, set(), set(), None)
        _, gap_keys, gap_buttons, gap_moved = self._gap

        desired_keys = official_keys_of(step)
        desired_phys = set(map(official_physical_key, desired_keys))
        desired_buttons = set(step.get("buttons", []))

        # Release removed buttons before moving pointer (matches gga/inputs.py:apply)
        for btn in sorted(self.buttons - desired_buttons):
            self.buttons.discard(btn)
            gap_buttons.add(btn)

        # Pointer movement
        if "x" in step and "y" in step:
            target = [int(step["x"]), int(step["y"])]
            if target != self.pointer:
                self.pointer = target
                gap_moved = set(self.buttons)

        # Release removed physical keys, preserve existing names for kept physical keys
        cur_by_phys = {official_physical_key(k): k for k in self.keys}
        for phys, name in list(cur_by_phys.items()):
            if phys not in desired_phys:
                self.keys.discard(name)
                gap_keys.add(phys)
        for name in desired_keys:
            phys = official_physical_key(name)
            if phys not in cur_by_phys:
                self.keys.add(name)
                gap_keys.add(phys)

        # Press new mouse buttons
        for btn in sorted(desired_buttons - self.buttons):
            self.buttons.add(btn)
            gap_buttons.add(btn)

        self._gap = (self.frame, gap_keys, gap_buttons, gap_moved)
        wheel = step.get("wheel")
        return [int(wheel[0]), int(wheel[1])] if isinstance(wheel, (list, tuple)) and len(wheel) == 2 else None

    def _apply_due(self) -> list[int] | None:
        wheel_out: list[int] | None = None
        while (
            self._program is not None
            and self._next_idx < len(self._program)
            and self._program[self._next_idx][0] <= self.frame
        ):
            step = self._program[self._next_idx][1]
            w = self._apply_step(step)
            if w is not None:
                wheel_out = w
            self._next_idx += 1
        if (
            self._program is not None
            and self._next_idx == len(self._program)
            and self.frame >= self._release_frame
        ):
            self._program = None
            if self.keys or self.buttons:
                self._apply_step({"keys": [], "buttons": []})
        return wheel_out

    def submit_and_advance(
        self,
        action: Action,
        *,
        advance_frames: int = CADENCE_FRAMES,
    ) -> TickExecutionReport:
        """Validate & apply an official `Action`, then advance `advance_frames` (default 4 = 200 ms)."""
        w, h = self.viewport
        error: str | None = None
        checked_params: dict[str, Any] = {}
        compiled_steps: list[dict[str, Any]] | None = None

        try:
            checked_params = validate(action.tool, action.params, w, h)
            if action.tool != "skip":
                compiled_steps = self._compiler.steps(
                    action.tool,
                    checked_params,
                    baseline=self._baseline(),
                    physical=(set(self.keys), set(self.buttons)),
                )
                # Full held-state validation matching gga/inputs.py:start_at_point()
                self._compiler._validate(compiled_steps, action.tool)
        except Exception as exc:  # noqa: BLE001
            error = str(exc)
            compiled_steps = None
            self.total_refusals += 1

        replaced = False
        if error is None and action.tool != "skip" and compiled_steps is not None:
            if self._program is not None and self.frame < self._end_frame:
                replaced = True
                self.total_cancellations += 1
            gf, gk, gb, gm = self._gap
            starts, end_frame, _shift = official_schedule(
                compiled_steps,
                self.frame,
                self.keys,
                self.buttons,
                tuple(self.pointer) if self.pointer is not None else None,
                (gk, gb, gm) if gf == self.frame else None,
            )
            self._program = list(zip(starts, compiled_steps))
            self._next_idx = 0
            self._end_frame = end_frame
            self._release_frame = end_frame + round(WATCHDOG_S * FPS)
            self._tool = action.tool
        elif error is None and action.tool == "skip":
            self.total_skips += 1

        # Advance virtual frames, sampling held state + wheel impulse each frame.
        states: list[dict[str, Any]] = []
        for _ in range(max(1, int(advance_frames))):
            wheel = self._apply_due()
            states.append(self.held(wheel=wheel))
            self.frame += 1

        self.grid_point += 1
        return TickExecutionReport(
            grid_point=self.grid_point,
            frame=self.frame,
            ok=error is None,
            error=error,
            replaced_previous=replaced,
            active_states=tuple(states),
            program_left_s=self.program_left_s(),
        )
