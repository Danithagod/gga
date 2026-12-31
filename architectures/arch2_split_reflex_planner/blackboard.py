"""Thread-safe Shared Blackboard B_t bridging System 2 (slow) and System 1 (fast).

B_t = (goal, subgoal_hierarchy, target_spec, key_map, reflect_notes)
"""

from __future__ import annotations

import re
import threading
import time
from dataclasses import dataclass

_MENU_GOAL_RE = re.compile(
    r"\b(?:start\s+(?:the\s+)?game|title\s+screen|exit_menu|dismiss\s+(?:start\s+)?menu|"
    r"click\s+(?:start|play|deploy|descend)|press\s+(?:space|enter)\s+to\s+(?:start|begin|initiate)|"
    r"initialize\s+game|begin\s+gameplay|enter\s+active\s+play)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class BlackboardSnapshot:
    """Immutable snapshot of Shared Blackboard B_t read lock-free by System 1."""

    goal: str = "Play the active game objective and maximize score"
    subgoal_hierarchy: tuple[str, ...] = ("play_objective", "collect_and_score", "avoid_hazards")
    target_spec: str = "primary playable target, collectible, enemy, or Start button only if a title overlay blocks play"
    key_map: tuple[tuple[str, str], ...] = (
        ("move_right", "ArrowRight"),
        ("move_left", "ArrowLeft"),
        ("move_up", "ArrowUp"),
        ("move_down", "ArrowDown"),
        ("action", "Space"),
    )
    reflect_notes: str = ""
    version: int = 0
    updated_at_monotonic: float = 0.0

    def key_map_dict(self) -> dict[str, str]:
        return dict(self.key_map)

    def is_menu_goal(self) -> bool:
        """True when the current Blackboard goal/subgoal still talks about starting/exiting a menu."""
        if _MENU_GOAL_RE.search(self.goal or ""):
            return True
        if self.subgoal_hierarchy and _MENU_GOAL_RE.search(self.subgoal_hierarchy[0]):
            return True
        if self.reflect_notes and _MENU_GOAL_RE.search(self.reflect_notes):
            return True
        return False


class SharedBlackboard:
    """Atomic single-writer / lock-safe reader container for B_t."""

    def __init__(self, initial: BlackboardSnapshot | None = None) -> None:
        self._lock = threading.Lock()
        self._snapshot = initial or BlackboardSnapshot(
            updated_at_monotonic=time.monotonic()
        )

    def read(self) -> BlackboardSnapshot:
        with self._lock:
            return self._snapshot

    def update(
        self,
        *,
        goal: str | None = None,
        subgoal_hierarchy: tuple[str, ...] | list[str] | None = None,
        target_spec: str | None = None,
        key_map: dict[str, str] | tuple[tuple[str, str], ...] | None = None,
        reflect_notes: str | None = None,
    ) -> BlackboardSnapshot:
        with self._lock:
            cur = self._snapshot
            if isinstance(key_map, dict):
                normalized_keys = tuple(sorted(key_map.items()))
            elif key_map is not None:
                normalized_keys = tuple(key_map)
            else:
                normalized_keys = cur.key_map

            updated = BlackboardSnapshot(
                goal=goal if goal is not None else cur.goal,
                subgoal_hierarchy=(
                    tuple(subgoal_hierarchy)
                    if subgoal_hierarchy is not None
                    else cur.subgoal_hierarchy
                ),
                target_spec=target_spec if target_spec is not None else cur.target_spec,
                key_map=normalized_keys,
                reflect_notes=(
                    reflect_notes if reflect_notes is not None else cur.reflect_notes
                ),
                version=cur.version + 1,
                updated_at_monotonic=time.monotonic(),
            )
            self._snapshot = updated
            return updated

    def reset(self) -> None:
        with self._lock:
            self._snapshot = BlackboardSnapshot(updated_at_monotonic=time.monotonic())
