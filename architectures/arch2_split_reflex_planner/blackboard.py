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
    control_mode: str = "actor"  # "actor" | "controller" | "vicor" | "turns"
    controller_code: str = ""
    controller_params: tuple[tuple[str, float], ...] = ()
    visual_guide: str = ""
    version: int = 0
    updated_at_monotonic: float = 0.0

    def key_map_dict(self) -> dict[str, str]:
        return dict(self.key_map)

    def controller_params_dict(self) -> dict[str, float]:
        return dict(self.controller_params)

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
        control_mode: str | None = None,
        controller_code: str | None = None,
        controller_params: dict[str, float] | tuple[tuple[str, float], ...] | None = None,
        visual_guide: str | None = None,
    ) -> BlackboardSnapshot:
        with self._lock:
            cur = self._snapshot
            if isinstance(key_map, dict):
                normalized_keys = tuple(sorted(key_map.items()))
            elif key_map is not None:
                normalized_keys = tuple(key_map)
            else:
                normalized_keys = cur.key_map

            if isinstance(controller_params, dict):
                normalized_params = tuple(sorted((str(k), float(v)) for k, v in controller_params.items()))
            elif controller_params is not None:
                normalized_params = tuple((str(k), float(v)) for k, v in controller_params)
            else:
                normalized_params = cur.controller_params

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
                control_mode=control_mode if control_mode is not None else cur.control_mode,
                controller_code=controller_code if controller_code is not None else cur.controller_code,
                controller_params=normalized_params,
                visual_guide=visual_guide if visual_guide is not None else cur.visual_guide,
                version=cur.version + 1,
                updated_at_monotonic=time.monotonic(),
            )
            self._snapshot = updated
            return updated

    def reset(self) -> None:
        with self._lock:
            self._snapshot = BlackboardSnapshot(updated_at_monotonic=time.monotonic())


@dataclass
class _ScratchpadRule:
    key: str
    rule_text: str
    strikes: int
    updated_at: float


class FailureScratchpad:
    """Bounded 8-rule failure memory with 150 s TTL (`Track 11`: strike 1 soft, strike 2+ hard)."""

    def __init__(self, *, max_rules: int = 8, ttl_s: float = 150.0) -> None:
        self.max_rules = max(1, int(max_rules))
        self.ttl_s = max(10.0, float(ttl_s))
        self._lock = threading.Lock()
        self._rules: dict[str, _ScratchpadRule] = {}

    def _prune_locked(self, now: float) -> None:
        expired = [k for k, r in self._rules.items() if (now - r.updated_at) > self.ttl_s]
        for k in expired:
            self._rules.pop(k, None)

    def record_failure(self, key: str, rule_text: str, *, now: float | None = None) -> int:
        ts = time.monotonic() if now is None else float(now)
        norm_key = str(key or "").strip().lower()[:64]
        clean_text = " ".join(str(rule_text or "").split())[:140]
        if not norm_key or not clean_text:
            return 0
        with self._lock:
            self._prune_locked(ts)
            if norm_key in self._rules:
                cur = self._rules[norm_key]
                cur.strikes += 1
                cur.rule_text = clean_text
                cur.updated_at = ts
                return cur.strikes
            if len(self._rules) >= self.max_rules:
                oldest_key = min(self._rules, key=lambda k: self._rules[k].updated_at)
                self._rules.pop(oldest_key, None)
            self._rules[norm_key] = _ScratchpadRule(
                key=norm_key, rule_text=clean_text, strikes=1, updated_at=ts
            )
            return 1

    def active_rules(self, *, now: float | None = None) -> list[str]:
        ts = time.monotonic() if now is None else float(now)
        with self._lock:
            self._prune_locked(ts)
            ordered = sorted(self._rules.values(), key=lambda r: (-r.strikes, -r.updated_at))
            out: list[str] = []
            for r in ordered:
                level = "HARD AVOID" if r.strikes >= 2 else "SOFT WARN"
                out.append(f"[{level} x{r.strikes}] {r.rule_text}")
            return out

    def reset(self) -> None:
        with self._lock:
            self._rules.clear()
