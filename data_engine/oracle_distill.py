"""Pause-the-Clock offline oracle distillation parser + training quality filter (GGA v1.3)."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from gga_core.dataset import SubgoalNode, TrajectoryRecord, TrajectoryStep
from gga_core.official import validate
from gga_core.protocol_helpers import Phase


def parse_oracle_response_to_step(
    raw_json: str | Mapping[str, Any],
    *,
    frame: int,
    elapsed_s: float = 0.0,
    frame_paths: list[str],
    viewport: tuple[int, int] = (1600, 1000),
    score: float = 0.0,
    delta_score: float = 0.0,
    source: str = "oracle",
    held: dict[str, Any] | None = None,
    inflight_prefix: list[dict[str, Any]] | None = None,
    last_action: dict[str, Any] | None = None,
    remaining_s: float | None = None,
    validate_sequence: bool = True,
) -> TrajectoryStep:
    """Parse a strict JSON response from teacher VLM into a canonical `TrajectoryStep`."""
    payload: Mapping[str, Any]
    if isinstance(raw_json, str):
        cleaned = raw_json.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`")
            if cleaned.startswith("json"):
                cleaned = cleaned[4:].strip()
        payload = json.loads(cleaned)
    else:
        payload = raw_json

    xy_raw = payload.get("target_xy")
    target_xy = (
        (
            max(0.0, min(1.0, float(xy_raw[0]))),
            max(0.0, min(1.0, float(xy_raw[1]))),
        )
        if isinstance(xy_raw, (list, tuple)) and len(xy_raw) == 2
        else None
    )
    subgoals = [
        SubgoalNode.from_dict(node)
        for node in payload.get("subgoal_hierarchy", [])
        if isinstance(node, Mapping)
    ]
    action_seq = [
        dict(step)
        for step in payload.get("action_sequence", [])
        if isinstance(step, Mapping)
    ]
    if validate_sequence and action_seq:
        checked = validate("sequence", {"steps": action_seq}, viewport[0], viewport[1])
        action_seq = checked["steps"]

    return TrajectoryStep(
        frame=frame,
        elapsed_s=elapsed_s,
        frame_paths=list(frame_paths),
        phase=Phase(str(payload.get("phase", "active"))),
        goal=str(payload.get("goal", "")),
        subgoal_hierarchy=subgoals,
        accomplished=[str(item) for item in payload.get("accomplished", [])],
        target_xy=target_xy,
        action_sequence=action_seq,
        viewport=viewport,
        score=float(score),
        delta_score=float(delta_score),
        urgency=float(payload.get("urgency", 0.5)),
        option_label=str(payload.get("option_label", "explore")),
        source=source,
        held=dict(held or {}),
        inflight_prefix=[dict(s) for s in (inflight_prefix or [])],
        last_action=dict(last_action or {}),
        remaining_s=remaining_s,
    )


@dataclass(frozen=True)
class TrajectoryFilterReport:
    """Audit summary emitted by `filter_trajectories_for_training()`."""

    episodes_in: int
    episodes_kept: int
    episodes_dropped: int
    steps_in: int
    steps_kept: int
    drop_reasons: dict[str, int]


def _step_action_signature(step: TrajectoryStep) -> str:
    return json.dumps(step.action_sequence, sort_keys=True, ensure_ascii=False)


def is_idle_action_sequence(action_sequence: Sequence[Mapping[str, Any]]) -> bool:
    """True if every step in `action_sequence` has zero keys, zero buttons, and zero scroll."""
    if not action_sequence:
        return True
    for st in action_sequence:
        if not isinstance(st, Mapping):
            continue
        if st.get("keys") or st.get("buttons") or st.get("scroll"):
            return False
    return True


def filter_trajectories_for_training(
    records: Sequence[TrajectoryRecord],
    *,
    require_positive_score: bool = True,
    max_menu_fraction: float = 0.40,
    max_refusal_fraction: float = 0.20,
    steady_state_keep_stride: int = 3,
    max_steps_per_game: int = 400,
    prune_idle_steps: bool = True,
    eval_root: str = "eval_games",
) -> tuple[list[TrajectoryRecord], TrajectoryFilterReport]:
    """Filter bad oracle runs & subsample redundant steady-state steps before SFT/DPO.

    Protects student models from:
    1. Cloning zero-score / menu-trapped / broken oracle episodes.
    2. Overfitting to repetitive steady-state holds (keeps ALL high-leverage
       transitions: phase switches, positive `delta_score`, DAgger recoveries,
       refusal/reload recoveries, and action changes; subsamples identical
       steady-state repeats at `steady_state_keep_stride`).
    3. Single long-game dominance via `max_steps_per_game`.
    """
    kept_records: list[TrajectoryRecord] = []
    drop_reasons: dict[str, int] = {}
    steps_in = 0
    steps_kept = 0
    per_game_steps: dict[str, int] = {}

    def _drop(reason: str) -> None:
        drop_reasons[reason] = drop_reasons.get(reason, 0) + 1

    for rec in records:
        rec.validate_for_training(eval_root=eval_root)
        steps_in += len(rec.steps)
        if not rec.steps:
            _drop("empty_episode")
            continue

        # 1. Episode-level quality gates (DAgger recovery episodes bypass positive-score gate)
        has_dagger = any(s.source == "dagger" for s in rec.steps)
        max_score = max(s.score for s in rec.steps)
        if require_positive_score and not has_dagger and max_score <= 0.0:
            _drop("zero_score_episode")
            continue

        menu_frac = sum(1 for s in rec.steps if s.phase == Phase.MENU) / len(rec.steps)
        if not has_dagger and len(rec.steps) >= 5 and menu_frac > max_menu_fraction:
            _drop("menu_trap_episode")
            continue

        refusal_frac = (
            sum(1 for s in rec.steps if s.last_action.get("ok") is False) / len(rec.steps)
        )
        if not has_dagger and refusal_frac > max_refusal_fraction:
            _drop("high_refusal_episode")
            continue

        # 2. Step-level surprise/transition-preserving subsampling + per-game cap
        remaining_cap = max(0, max_steps_per_game - per_game_steps.get(rec.game_id, 0))
        if remaining_cap <= 0:
            _drop("per_game_step_cap")
            continue

        filtered_steps: list[TrajectoryStep] = []
        prev_phase: Phase | None = None
        prev_sig: str | None = None
        steady_run = 0

        for idx, step in enumerate(rec.steps):
            if len(filtered_steps) >= remaining_cap:
                break
            # Prune passive/empty noop sequences (`Lumine 2` 95% idle pruning) unless positive reward
            if prune_idle_steps and is_idle_action_sequence(step.action_sequence) and step.delta_score <= 0.0 and step.source != "dagger":
                continue
            sig = _step_action_signature(step)
            is_high_leverage = (
                idx == 0
                or step.source == "dagger"
                or step.delta_score > 0.0
                or step.phase != prev_phase
                or sig != prev_sig
                or step.urgency >= 0.75
                or step.last_action.get("ok") is False
                or bool(step.last_action.get("dropped"))
                or step.phase in (Phase.GAME_OVER, Phase.STUCK)
            )
            if is_high_leverage:
                steady_run = 0
                filtered_steps.append(step)
            else:
                steady_run += 1
                if steady_state_keep_stride <= 1 or (steady_run % steady_state_keep_stride) == 0:
                    filtered_steps.append(step)
            prev_phase = step.phase
            prev_sig = sig

        if not filtered_steps:
            _drop("no_steps_after_filter")
            continue

        per_game_steps[rec.game_id] = per_game_steps.get(rec.game_id, 0) + len(filtered_steps)
        steps_kept += len(filtered_steps)
        kept_records.append(
            TrajectoryRecord(
                episode_id=rec.episode_id,
                game_id=rec.game_id,
                game_path=rec.game_path,
                genre=rec.genre,
                brief_description=rec.brief_description,
                brief_controls=rec.brief_controls,
                clock_mode=rec.clock_mode,
                viewport=rec.viewport,
                steps=filtered_steps,
            )
        )

    report = TrajectoryFilterReport(
        episodes_in=len(records),
        episodes_kept=len(kept_records),
        episodes_dropped=len(records) - len(kept_records),
        steps_in=steps_in,
        steps_kept=steps_kept,
        drop_reasons=drop_reasons,
    )
    return kept_records, report
