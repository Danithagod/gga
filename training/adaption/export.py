"""Convert canonical GGA trajectories (`gga_core/dataset.py`) to Adaption Labs & local SFT/DPO datasets.

Hardened against sim-to-real & training-integrity failure modes:
- **Motion-aware vision (`image_mode="motion_strip"` default):** stitches the
  last 2 frames `[I_{t-1} | I_t]` side-by-side into one JPEG so single-image
  pipelines (Adaption AutoScientist) preserve velocity/direction information
  (optional `image_mode="multi_image"` for native multi-image local VLM trainers).
- **Runtime-aligned prompts:** includes `obs.held`, `obs.program` / `inflight_prefix`,
  `obs.last_action` (refusals/drops), `elapsed_s`, and `remaining_s` so training
  prompts match live Kaggle inference 1:1.
- **Resolution-invariant coordinates (`normalize_action_coords=True` default):**
  normalizes pixel `(x, y)` inside `action_sequence` to `[0, 1000]` grid coords
  so models generalize seamlessly across `1600x1000`, `1600x900`, and `640x640`.
- **Zero privileged-state leakage:** `assert_no_privileged_leak_in_prompt()` blocks
  `window.__TRAIN_STATE__`, `player_xy`, `goal_xy`, `STUDIO_CONTEXT`, or `game_id`
  from ever appearing in student prompts, AND enforces `record.validate_for_training()`.
- **Disjoint `game_id` train/val export:** `export_sft_train_val_jsonl()` splits
  strictly by whole `game_id` (never by frame).
"""

from __future__ import annotations

import base64
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from gga_core.dataset import (
    DataLeakageError,
    TrajectoryRecord,
    TrajectoryStep,
    split_records_by_game_id,
)
from gga_core.protocol_helpers import (
    make_motion_strip_jpeg,
    normalize_action_sequence_coords,
)

_FORBIDDEN_STUDENT_PROMPT_TOKENS: tuple[str, ...] = (
    "__TRAIN_STATE__",
    "window.__train_state__",
    "STUDIO_CONTEXT",
    "player_xy",
    "goal_xy",
    "delta_score",
)


class PromptLeakageError(DataLeakageError):
    """Raised when privileged training-only state leaks into a student prompt."""


@dataclass(frozen=True)
class AdaptionExportSummary:
    """Summary returned after building an Adaption-compatible JSONL upload file."""

    output_path: str
    arch_target: str
    training_method: str
    rows_written: int
    episodes_scanned: int
    skipped_missing_rejected: int
    meets_minimum_row_guideline: bool
    recommended_minimum_rows: int
    column_mapping: dict[str, str]
    image_mode: str = "motion_strip"
    coord_space: str = "norm_1000"


def assert_no_privileged_leak_in_prompt(prompt: str, *, game_id: str | None = None) -> None:
    """Ensure student prompts contain zero privileged RL-hook state or hidden `game_id`."""
    low = prompt.lower()
    for token in _FORBIDDEN_STUDENT_PROMPT_TOKENS:
        if token.lower() in low:
            raise PromptLeakageError(
                f"Privileged training token '{token}' leaked into student prompt!"
            )
    if game_id and len(game_id) >= 4 and game_id.lower() in low:
        raise PromptLeakageError(
            f"Hidden game_id '{game_id}' leaked into student prompt (withheld on Kaggle Private LB)!"
        )


def _encode_image_ref(
    frame_paths: list[str],
    *,
    embed_base64: bool,
    image_mode: str = "motion_strip",
    max_strip_frames: int = 2,
    tile_width: int = 512,
) -> str | list[str] | None:
    if not frame_paths:
        return None

    if image_mode == "multi_image":
        out: list[str] = []
        for raw_p in frame_paths[-max(1, max_strip_frames) :]:
            p = Path(raw_p)
            if embed_base64 and p.is_file():
                b64 = base64.b64encode(p.read_bytes()).decode("ascii")
                suffix = p.suffix.lower().lstrip(".") or "jpeg"
                mime = "jpeg" if suffix in ("jpg", "jpeg") else suffix
                out.append(f"data:image/{mime};base64,{b64}")
            else:
                out.append(raw_p)
        return out

    if image_mode == "motion_strip" and embed_base64:
        existing_bytes = [
            Path(fp).read_bytes()
            for fp in frame_paths[-max(1, max_strip_frames) :]
            if Path(fp).is_file()
        ]
        if len(existing_bytes) >= 2:
            stitched = make_motion_strip_jpeg(
                existing_bytes,
                max_frames=max_strip_frames,
                tile_width=tile_width,
            )
            return "data:image/jpeg;base64," + base64.b64encode(stitched).decode("ascii")
        if len(existing_bytes) == 1:
            return "data:image/jpeg;base64," + base64.b64encode(existing_bytes[0]).decode("ascii")

    # Single-image fallback or dry-run paths not on disk
    latest = frame_paths[-1]
    if not embed_base64:
        return latest
    p = Path(latest)
    if p.is_file():
        b64 = base64.b64encode(p.read_bytes()).decode("ascii")
        suffix = p.suffix.lower().lstrip(".") or "jpeg"
        mime = "jpeg" if suffix in ("jpg", "jpeg") else suffix
        return f"data:image/{mime};base64,{b64}"
    return latest


def _runtime_state_lines(step: TrajectoryStep, *, normalize_action_coords: bool) -> str:
    held = step.held or {"keys": [], "buttons": [], "pointer": None}
    prefix = (
        normalize_action_sequence_coords(step.inflight_prefix, step.viewport)
        if normalize_action_coords and step.inflight_prefix
        else step.inflight_prefix
    )
    last_act = step.last_action or {}
    last_summary: dict[str, Any] = {}
    for k in ("tool", "ok", "error", "replaced", "dropped"):
        if k in last_act and last_act[k] is not None:
            last_summary[k] = last_act[k]
    rem_str = f"{step.remaining_s:.1f}s" if step.remaining_s is not None else "unknown"
    return (
        f"Timing: frame={step.frame}, elapsed={step.elapsed_s:.2f}s, remaining={rem_str}\n"
        f"Held: {json.dumps(held, ensure_ascii=False)}\n"
        f"Inflight Program: {json.dumps(prefix, ensure_ascii=False)}\n"
        f"Last Action: {json.dumps(last_summary, ensure_ascii=False)}\n"
    )


def _format_prompt(
    record: TrajectoryRecord,
    step: TrajectoryStep,
    arch_target: str,
    *,
    image_mode: str = "motion_strip",
    normalize_action_coords: bool = True,
) -> str:
    vw, vh = step.viewport
    coord_note = (
        "Coordinates use normalized [0..1000] integers (projected to viewport at runtime)."
        if normalize_action_coords
        else f"Coordinates use integer pixels in [0..{vw - 1}] x [0..{vh - 1}]."
    )
    frame_note = (
        "Image: side-by-side motion strip [frame t-1 | frame t] (left=previous, right=current)."
        if image_mode == "motion_strip"
        else "Image: current observation frame(s)."
    )
    state_block = _runtime_state_lines(step, normalize_action_coords=normalize_action_coords)

    if arch_target == "arch2_s2":
        prompt = (
            f"Role: GGA Architecture 2 System 2 Strategic Coach (v1.3).\n"
            f"Viewport: {vw}x{vh}. {frame_note}\n"
            f"Description: {record.brief_description}\n"
            f"Controls: {record.brief_controls}\n"
            f"{state_block}"
            "Output strict JSON updating the Shared Blackboard: "
            "{phase, goal, subgoal_hierarchy, accomplished, target_xy}."
        )
    elif arch_target == "arch1":
        prompt = (
            f"Role: GGA Architecture 1 Surprise-Gated Streaming Agent (v1.3).\n"
            f"Viewport: {vw}x{vh}. {frame_note} {coord_note}\n"
            f"Description: {record.brief_description}\n"
            f"Controls: {record.brief_controls}\n"
            f"Current Belief Goal: {step.goal}\n"
            f"{state_block}"
            "Output strict JSON with structured Band B belief and official GGA v1.3 `sequence` steps."
        )
    else:
        subgoals = [n.label for n in step.subgoal_hierarchy]
        prompt = (
            f"Role: GGA Architecture 2 System 1 Reflex Actor (v1.3, 0 think tokens).\n"
            f"Viewport: {vw}x{vh}. {frame_note} {coord_note}\n"
            f"Controls: {record.brief_controls}\n"
            f"Blackboard Goal: {step.goal}\n"
            f"Subgoals: {', '.join(subgoals) or 'explore'}\n"
            f"{state_block}"
            'Output strict JSON: {"target_xy": [x_norm, y_norm] | null, '
            '"action_sequence": [<official GGA v1.3 sequence steps>]}.'
        )
    assert_no_privileged_leak_in_prompt(prompt, game_id=record.game_id)
    return prompt


def _format_completion(
    step: TrajectoryStep,
    arch_target: str,
    *,
    normalize_action_coords: bool = True,
) -> str:
    seq = (
        normalize_action_sequence_coords(step.action_sequence, step.viewport)
        if normalize_action_coords
        else list(step.action_sequence)
    )
    if arch_target == "arch2_s2":
        payload: dict[str, Any] = {
            "phase": step.phase.value,
            "goal": step.goal,
            "subgoal_hierarchy": [n.to_dict() for n in step.subgoal_hierarchy],
            "accomplished": step.accomplished,
            "target_xy": list(step.target_xy) if step.target_xy is not None else None,
        }
    elif arch_target == "arch1":
        payload = {
            "belief": {
                "goal": step.goal,
                "hierarchy": [n.label for n in step.subgoal_hierarchy],
                "accomplished": step.accomplished,
            },
            "action_sequence": seq,
        }
    else:
        payload = {
            "target_xy": list(step.target_xy) if step.target_xy is not None else None,
            "action_sequence": seq,
        }
    return json.dumps(payload, ensure_ascii=False)


def export_sft_jsonl(
    records: list[TrajectoryRecord],
    output_path: str | Path,
    *,
    arch_target: str = "arch2_s1",
    embed_images_base64: bool = True,
    image_mode: str = "motion_strip",
    normalize_action_coords: bool = True,
    eval_root: str | Path = "eval_games",
    min_recommended_rows: int = 1000,
) -> AdaptionExportSummary:
    """Export canonical trajectories into Adaption SFT (`instruction`) multimodal JSONL."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    rows = 0
    with out.open("w", encoding="utf-8") as fh:
        for rec in records:
            rec.validate_for_training(eval_root=eval_root)
            for step in rec.steps:
                row: dict[str, Any] = {
                    "image": _encode_image_ref(
                        step.frame_paths,
                        embed_base64=embed_images_base64,
                        image_mode=image_mode,
                    ),
                    "prompt": _format_prompt(
                        rec,
                        step,
                        arch_target,
                        image_mode=image_mode,
                        normalize_action_coords=normalize_action_coords,
                    ),
                    "completion": _format_completion(
                        step,
                        arch_target,
                        normalize_action_coords=normalize_action_coords,
                    ),
                    "game_id": rec.game_id,
                    "genre": rec.genre.value,
                    "source": step.source,
                }
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
                rows += 1

    return AdaptionExportSummary(
        output_path=str(out),
        arch_target=arch_target,
        training_method="instruction",
        rows_written=rows,
        episodes_scanned=len(records),
        skipped_missing_rejected=0,
        meets_minimum_row_guideline=rows >= min_recommended_rows,
        recommended_minimum_rows=min_recommended_rows,
        column_mapping={"prompt": "prompt", "completion": "completion", "image": "image"},
        image_mode=image_mode,
        coord_space="norm_1000" if normalize_action_coords else "pixel",
    )


def export_sft_train_val_jsonl(
    records: list[TrajectoryRecord],
    output_dir: str | Path,
    *,
    val_fraction: float = 0.15,
    seed: int = 42,
    arch_target: str = "arch2_s1",
    embed_images_base64: bool = True,
    image_mode: str = "motion_strip",
    normalize_action_coords: bool = True,
    eval_root: str | Path = "eval_games",
) -> tuple[AdaptionExportSummary, AdaptionExportSummary]:
    """Export strictly `game_id`-disjoint `train.jsonl` and `val.jsonl` SFT splits."""
    train_recs, val_recs = split_records_by_game_id(
        records, val_fraction=val_fraction, seed=seed
    )
    out_root = Path(output_dir)
    train_sum = export_sft_jsonl(
        train_recs,
        out_root / f"{arch_target}_train.jsonl",
        arch_target=arch_target,
        embed_images_base64=embed_images_base64,
        image_mode=image_mode,
        normalize_action_coords=normalize_action_coords,
        eval_root=eval_root,
    )
    val_sum = export_sft_jsonl(
        val_recs,
        out_root / f"{arch_target}_val.jsonl",
        arch_target=arch_target,
        embed_images_base64=embed_images_base64,
        image_mode=image_mode,
        normalize_action_coords=normalize_action_coords,
        eval_root=eval_root,
        min_recommended_rows=100,
    )
    return train_sum, val_sum


def export_dpo_jsonl(
    records: list[TrajectoryRecord],
    output_path: str | Path,
    *,
    arch_target: str = "arch2_s1",
    embed_images_base64: bool = True,
    image_mode: str = "motion_strip",
    normalize_action_coords: bool = True,
    eval_root: str | Path = "eval_games",
    min_recommended_pairs: int = 12000,
) -> AdaptionExportSummary:
    """Export DAgger recovery steps into Adaption DPO (`alignment`) preference pairs."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    rows = 0
    skipped = 0
    with out.open("w", encoding="utf-8") as fh:
        for rec in records:
            rec.validate_for_training(eval_root=eval_root)
            for step in rec.steps:
                rejected_raw = step.metadata.get("student_rejected_action")
                if rejected_raw is None:
                    skipped += 1
                    continue
                if isinstance(rejected_raw, list) and normalize_action_coords:
                    rejected_norm = normalize_action_sequence_coords(rejected_raw, step.viewport)
                    rejected_str = json.dumps(rejected_norm, ensure_ascii=False)
                elif isinstance(rejected_raw, str):
                    rejected_str = rejected_raw
                else:
                    rejected_str = json.dumps(rejected_raw, ensure_ascii=False)

                row: dict[str, Any] = {
                    "image": _encode_image_ref(
                        step.frame_paths,
                        embed_base64=embed_images_base64,
                        image_mode=image_mode,
                    ),
                    "prompt": _format_prompt(
                        rec,
                        step,
                        arch_target,
                        image_mode=image_mode,
                        normalize_action_coords=normalize_action_coords,
                    ),
                    "chosen": _format_completion(
                        step,
                        arch_target,
                        normalize_action_coords=normalize_action_coords,
                    ),
                    "rejected": rejected_str,
                    "game_id": rec.game_id,
                    "genre": rec.genre.value,
                    "failure_trigger": step.metadata.get("failure_trigger", "unknown"),
                }
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
                rows += 1

    return AdaptionExportSummary(
        output_path=str(out),
        arch_target=arch_target,
        training_method="alignment",
        rows_written=rows,
        episodes_scanned=len(records),
        skipped_missing_rejected=skipped,
        meets_minimum_row_guideline=rows >= min_recommended_pairs,
        recommended_minimum_rows=min_recommended_pairs,
        column_mapping={
            "prompt": "prompt",
            "chosen": "chosen",
            "rejected": "rejected",
            "image": "image",
        },
        image_mode=image_mode,
        coord_space="norm_1000" if normalize_action_coords else "pixel",
    )
