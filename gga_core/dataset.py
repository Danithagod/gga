"""Unified distillation & DAgger trajectory dataset contract (aligned with GGA v1.3).

All three architectures train from this single schema produced by `data_engine/`.
Training writes strictly forbid `eval_games/` and the 4 published Kaggle sample
games (`asteroid_capitalist`, `blarglike`, `cavebots`, `off_line`).
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from gga_core.official import SAMPLE_GAME_IDS, Action
from gga_core.protocol_helpers import Genre, Phase, make_sequence_action


class DataLeakageError(RuntimeError):
    """Raised when a held-out eval game or Kaggle sample game enters a training split."""


def assert_not_eval_game(
    game_path: str | Path | None = None,
    game_id: str | None = None,
    eval_root: str | Path = "eval_games",
    forbid_sample_games: bool = True,
) -> None:
    """Reject `eval_games/`, `generalist-gaming-agent/assets/`, or public sample game IDs."""
    if game_path is not None:
        p = Path(game_path)
        parts_lower = [part.lower() for part in p.parts]
        eval_name = Path(eval_root).name.lower()
        if eval_name in parts_lower:
            raise DataLeakageError(
                f"Refusing to include held-out eval path in training data: {p}"
            )
        if "generalist-gaming-agent" in parts_lower and "assets" in parts_lower:
            raise DataLeakageError(
                f"Refusing to include Kaggle competition sample assets in training data: {p}"
            )
    if forbid_sample_games and game_id is not None:
        if game_id.strip().lower() in SAMPLE_GAME_IDS:
            raise DataLeakageError(
                f"Refusing to train on Kaggle public sample game '{game_id}'. "
                "Optimizing for sample games contributes 0.000 to Private LB."
            )


@dataclass(frozen=True)
class SubgoalNode:
    """Hierarchical subgoal node distilled from the oracle teacher."""

    label: str
    status: str = "active"  # "pending" | "active" | "done" | "blocked"
    children: tuple[SubgoalNode, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "label": self.label,
            "status": self.status,
            "children": [c.to_dict() for c in self.children],
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> SubgoalNode:
        return cls(
            label=str(raw["label"]),
            status=str(raw.get("status", "active")),
            children=tuple(cls.from_dict(c) for c in raw.get("children", ())),
        )


@dataclass
class TrajectoryStep:
    """One distilled `(frames, brief) -> structured plan + official sequence steps` tuple.

    `action_sequence` stores official GGA v1.3 `sequence` step dicts:
    `{"keys": [...], "buttons": [...], "x": int, "y": int, "duration_ms": int}`.
    """

    frame: int
    elapsed_s: float
    frame_paths: list[str]
    phase: Phase
    goal: str
    subgoal_hierarchy: list[SubgoalNode]
    accomplished: list[str]
    target_xy: tuple[float, float] | None  # normalized [0, 1] for resolution-invariant S1 L1 loss
    action_sequence: list[dict[str, Any]]
    viewport: tuple[int, int] = (1600, 1000)
    score: float = 0.0
    delta_score: float = 0.0
    urgency: float = 0.5
    option_label: str = "explore"
    source: str = "oracle"  # "oracle" | "dagger"
    held: dict[str, Any] = field(default_factory=dict)
    inflight_prefix: list[dict[str, Any]] = field(default_factory=list)
    last_action: dict[str, Any] = field(default_factory=dict)
    remaining_s: float | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_official_action(self) -> Action:
        if not self.action_sequence:
            return Action("skip", {})
        return make_sequence_action(self.action_sequence)

    def to_dict(self) -> dict[str, Any]:
        return {
            "frame": self.frame,
            "elapsed_s": self.elapsed_s,
            "frame_paths": list(self.frame_paths),
            "phase": self.phase.value,
            "goal": self.goal,
            "subgoal_hierarchy": [n.to_dict() for n in self.subgoal_hierarchy],
            "accomplished": list(self.accomplished),
            "target_xy": list(self.target_xy) if self.target_xy is not None else None,
            "action_sequence": list(self.action_sequence),
            "viewport": list(self.viewport),
            "score": self.score,
            "delta_score": self.delta_score,
            "urgency": self.urgency,
            "option_label": self.option_label,
            "source": self.source,
            "held": dict(self.held),
            "inflight_prefix": list(self.inflight_prefix),
            "last_action": dict(self.last_action),
            "remaining_s": self.remaining_s,
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> TrajectoryStep:
        xy = raw.get("target_xy")
        vp = raw.get("viewport", [1600, 1000])
        return cls(
            frame=int(raw["frame"]),
            elapsed_s=float(raw.get("elapsed_s", 0.0)),
            frame_paths=list(raw.get("frame_paths", [])),
            phase=Phase(raw["phase"]),
            goal=str(raw["goal"]),
            subgoal_hierarchy=[
                SubgoalNode.from_dict(n) for n in raw.get("subgoal_hierarchy", [])
            ],
            accomplished=list(raw.get("accomplished", [])),
            target_xy=(float(xy[0]), float(xy[1])) if xy is not None else None,
            action_sequence=[dict(s) for s in raw.get("action_sequence", [])],
            viewport=(int(vp[0]), int(vp[1])),
            score=float(raw.get("score", 0.0)),
            delta_score=float(raw.get("delta_score", 0.0)),
            urgency=float(raw.get("urgency", 0.5)),
            option_label=str(raw.get("option_label", "explore")),
            source=str(raw.get("source", "oracle")),
            held=dict(raw.get("held") or {}),
            inflight_prefix=[dict(s) for s in (raw.get("inflight_prefix") or [])],
            last_action=dict(raw.get("last_action") or {}),
            remaining_s=(
                float(raw["remaining_s"]) if raw.get("remaining_s") is not None else None
            ),
            metadata=dict(raw.get("metadata", {})),
        )


@dataclass
class TrajectoryRecord:
    """Episode-level container written by the oracle distiller or DAgger relabeler."""

    episode_id: str
    game_id: str
    game_path: str
    genre: Genre
    brief_description: str
    brief_controls: str
    clock_mode: str  # "pause_the_clock" | "realtime_20fps"
    viewport: tuple[int, int] = (1600, 1000)
    steps: list[TrajectoryStep] = field(default_factory=list)

    def validate_for_training(self, eval_root: str | Path = "eval_games") -> None:
        assert_not_eval_game(
            game_path=self.game_path,
            game_id=self.game_id,
            eval_root=eval_root,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "episode_id": self.episode_id,
            "game_id": self.game_id,
            "game_path": self.game_path,
            "genre": self.genre.value,
            "brief_description": self.brief_description,
            "brief_controls": self.brief_controls,
            "clock_mode": self.clock_mode,
            "viewport": list(self.viewport),
            "steps": [s.to_dict() for s in self.steps],
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> TrajectoryRecord:
        vp = raw.get("viewport", [1600, 1000])
        return cls(
            episode_id=str(raw["episode_id"]),
            game_id=str(raw["game_id"]),
            game_path=str(raw["game_path"]),
            genre=Genre(raw["genre"]),
            brief_description=str(raw["brief_description"]),
            brief_controls=str(raw["brief_controls"]),
            clock_mode=str(raw.get("clock_mode", "pause_the_clock")),
            viewport=(int(vp[0]), int(vp[1])),
            steps=[TrajectoryStep.from_dict(s) for s in raw.get("steps", [])],
        )


def save_trajectory_jsonl(
    records: Iterable[TrajectoryRecord],
    output_path: str | Path,
    *,
    enforce_training_guard: bool = True,
    eval_root: str | Path = "eval_games",
) -> int:
    """Write trajectory records to JSONL, enforcing anti-leakage checks by default."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with out.open("w", encoding="utf-8") as fh:
        for record in records:
            if enforce_training_guard:
                record.validate_for_training(eval_root=eval_root)
            fh.write(json.dumps(record.to_dict(), ensure_ascii=False) + "\n")
            count += 1
    return count


def load_trajectory_jsonl(
    input_path: str | Path,
    *,
    enforce_training_guard: bool = False,
    eval_root: str | Path = "eval_games",
) -> list[TrajectoryRecord]:
    """Load trajectory records from JSONL."""
    src = Path(input_path)
    records: list[TrajectoryRecord] = []
    with src.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            record = TrajectoryRecord.from_dict(json.loads(line))
            if enforce_training_guard:
                record.validate_for_training(eval_root=eval_root)
            records.append(record)
    return records


def split_records_by_game_id(
    records: Sequence[TrajectoryRecord],
    *,
    val_fraction: float = 0.15,
    seed: int = 42,
) -> tuple[list[TrajectoryRecord], list[TrajectoryRecord]]:
    """Split trajectory records into strictly game-disjoint `(train, val)` lists.

    Never splits frames from the same `game_id` across train and val, preventing
    visual/layout leakage in validation loss measurements.
    """
    import hashlib

    unique_ids = sorted({r.game_id for r in records})
    if len(unique_ids) < 2 or val_fraction <= 0.0:
        return list(records), []

    ranked = sorted(
        unique_ids,
        key=lambda gid: hashlib.sha256(f"{seed}:{gid}".encode("utf-8")).hexdigest(),
    )
    n_val = max(1, min(len(unique_ids) - 1, int(round(len(unique_ids) * val_fraction))))
    val_ids = set(ranked[:n_val])
    train_recs = [r for r in records if r.game_id not in val_ids]
    val_recs = [r for r in records if r.game_id in val_ids]
    return train_recs, val_recs
