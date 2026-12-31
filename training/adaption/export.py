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
    decode_image_bytes_to_rgb,
    encode_rgb_to_image_bytes,
    make_motion_strip_jpeg,
    make_sequence_step,
    normalize_action_sequence_coords,
)
from gga_core.visual_prompts import (
    render_coordinate_ruler_overlay,
    render_motion_trails_overlay,
)
from architectures.arch2_split_reflex_planner.tier0_perception import CtlTracker
from architectures.arch2_split_reflex_planner.vlm_client import (
    SYSTEM2_VLM_SYSTEM_PROMPT,
    build_system1_system_prompt,
    build_system1_user_text,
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
    image_mode: str = "single_image",
    max_strip_frames: int = 2,
    tile_width: int = 512,
    enable_visual_overlays: bool = True,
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

    # Decoupled Grounding (`single_image`): latest frame ONLY + optional motion trails & coordinate ruler
    # Resize to max_dim=640 BEFORE drawing overlays to match live `vlm_client.py` 1:1 (and keep JSONL compact!)
    latest = frame_paths[-1]
    if not embed_base64:
        return latest
    p = Path(latest)
    if p.is_file():
        raw_bytes = p.read_bytes()
        if enable_visual_overlays:
            try:
                from PIL import Image
                import numpy as np

                def _shrink_640(arr: np.ndarray, max_dim: int = 640) -> np.ndarray:
                    h, w = arr.shape[:2]
                    longest = max(h, w)
                    if longest <= max_dim:
                        return arr
                    sc = max_dim / float(longest)
                    im = Image.fromarray(arr.astype(np.uint8, copy=False), mode="RGB").resize(
                        (max(16, int(round(w * sc))), max(16, int(round(h * sc)))),
                        Image.Resampling.BILINEAR,
                    )
                    return np.asarray(im, dtype=np.uint8)

                curr_rgb = _shrink_640(decode_image_bytes_to_rgb(raw_bytes), 640)
                annotated = curr_rgb
                if len(frame_paths) >= 2 and Path(frame_paths[-2]).is_file():
                    try:
                        prev_rgb = _shrink_640(decode_image_bytes_to_rgb(Path(frame_paths[-2]).read_bytes()), 640)
                        if prev_rgb.shape == curr_rgb.shape:
                            annotated = render_motion_trails_overlay([prev_rgb, curr_rgb])
                    except Exception:
                        pass
                annotated = render_coordinate_ruler_overlay(annotated, grid_alpha=0.30, show_labels=True)
                jpg = encode_rgb_to_image_bytes(annotated, quality=85)
                return "data:image/jpeg;base64," + base64.b64encode(jpg).decode("ascii")
            except Exception:
                # Minimal mock JPEG fixtures in unit tests fall back cleanly to raw bytes
                pass
        b64 = base64.b64encode(raw_bytes).decode("ascii")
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


def _norm_target_xy(
    target_xy: tuple[float, float] | list[float] | None,
    *,
    normalize_action_coords: bool,
) -> list[int] | list[float] | None:
    if target_xy is None or len(target_xy) < 2:
        return None
    tx, ty = float(target_xy[0]), float(target_xy[1])
    if normalize_action_coords:
        if tx <= 1.0 and ty <= 1.0:
            return [max(0, min(1000, int(round(tx * 1000.0)))), max(0, min(1000, int(round(ty * 1000.0))))]
        return [max(0, min(1000, int(round(tx)))), max(0, min(1000, int(round(ty))))]
    return [round(tx, 4), round(ty, 4)]


def _steps_to_dsl(steps: list[dict[str, Any]], *, thought: str = "") -> str:
    """Serialize normalized `[0..1000]` sequence steps into terse 1-line S1 DSL."""
    if not steps:
        return "skip"
    if len(steps) == 1 and (steps[0].get("buttons") or []) and not (steps[0].get("keys") or []):
        b = str(steps[0]["buttons"][0]).lower()
        cmd = "rclick" if b == "right" else "click"
        x = int(round(float(steps[0].get("x", 500))))
        y = int(round(float(steps[0].get("y", 500))))
        note = f" # {thought[:60]}" if thought else ""
        return f"{cmd} {x} {y}{note}"
    segs: list[str] = []
    for st in steps[:4]:
        dur = int(round(float(st.get("duration_ms", 200))))
        keys = [str(k) for k in (st.get("keys") or []) if k]
        btns = [str(b).lower() for b in (st.get("buttons") or []) if b]
        parts = [str(dur)]
        if keys:
            parts.append("+".join(keys))
        if btns:
            c = "rclick" if btns[0] == "right" else "click"
            parts.append(f"{c} {int(round(float(st.get('x', 500))))} {int(round(float(st.get('y', 500))))}")
        if len(parts) == 1:
            parts.append("wait")
        segs.append(" ".join(parts))
    note = f" # {thought[:60]}" if thought else ""
    return f"seq {'; '.join(segs)}{note}"


def _format_prompt(
    record: TrajectoryRecord,
    step: TrajectoryStep,
    arch_target: str,
    *,
    image_mode: str = "single_image",
    normalize_action_coords: bool = True,
    output_format: str = "json",
) -> str:
    vw, vh = step.viewport
    coord_note = (
        "Coordinates use normalized [0..1000] integers aligned 1:1 with the printed border ruler."
        if normalize_action_coords
        else f"Coordinates use integer pixels in [0..{vw - 1}] x [0..{vh - 1}]."
    )
    frame_note = (
        "Image: side-by-side motion strip [frame t-1 | frame t] (left=previous, right=current)."
        if image_mode == "motion_strip"
        else (
            "Image: single CURRENT frame with 100..900 border ruler & single-frame motion trails."
            if image_mode == "single_image"
            else "Image: current observation frame(s)."
        )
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
            "Output strict JSON with structured Band B belief and official GGA v1.3 `steps`."
        )
    else:
        # 1:1 shared System 1 prompt matching live `vlm_client.py`!
        subgoals = [n.label for n in step.subgoal_hierarchy]
        prompt = build_system1_user_text(
            viewport=step.viewport,
            elapsed_s=step.elapsed_s,
            remaining_s=step.remaining_s,
            description=record.brief_description,
            controls=record.brief_controls,
            image_mode=image_mode,
            has_prev_frame=len(step.frame_paths) >= 2,
            enable_visual_overlays=True,
            blackboard_goal=step.goal or "Play the active game objective and maximize score",
            blackboard_subgoals=subgoals or ["play_objective"],
            held=step.held or None,
            last_action=step.last_action or None,
            inflight_prefix=step.inflight_prefix or None,
            horizon_steps=max(2, len(step.action_sequence) or 4),
            output_format=output_format,
        )
    assert_no_privileged_leak_in_prompt(prompt, game_id=record.game_id)
    return prompt


def _format_completion(
    step: TrajectoryStep,
    arch_target: str,
    *,
    normalize_action_coords: bool = True,
    output_format: str = "json",
) -> str:
    seq = (
        normalize_action_sequence_coords(step.action_sequence, step.viewport)
        if normalize_action_coords
        else list(step.action_sequence)
    )
    txy = _norm_target_xy(step.target_xy, normalize_action_coords=normalize_action_coords)
    thought = str(step.metadata.get("thought") or step.goal or "").strip()[:120]
    if arch_target == "arch2_s2":
        payload: dict[str, Any] = {
            "phase": step.phase.value,
            "goal": step.goal,
            "subgoal_hierarchy": [n.to_dict() for n in step.subgoal_hierarchy],
            "accomplished": step.accomplished,
            "target_xy": txy,
        }
        return json.dumps(payload, ensure_ascii=False)
    if arch_target == "arch1":
        payload = {
            "belief": {
                "goal": step.goal,
                "hierarchy": [n.label for n in step.subgoal_hierarchy],
                "accomplished": step.accomplished,
            },
            "steps": seq,
        }
        return json.dumps(payload, ensure_ascii=False)
    if output_format == "dsl":
        return _steps_to_dsl(seq, thought=thought)
    payload = {
        "thought": thought,
        "target_xy": txy,
        "steps": seq,
    }
    return json.dumps(payload, ensure_ascii=False)


def _format_rejected_to_match_schema(
    rejected_raw: Any,
    step: TrajectoryStep,
    arch_target: str,
    *,
    normalize_action_coords: bool = True,
    output_format: str = "json",
) -> str:
    """Serialize a DPO `rejected` action using the EXACT same schema as `chosen`.

    Prevents DPO from learning a trivial format shortcut (e.g. dict vs list!).
    """
    if isinstance(rejected_raw, str):
        try:
            parsed = json.loads(rejected_raw)
        except Exception:
            if output_format == "dsl":
                return rejected_raw.strip()
            return json.dumps({"thought": "previous attempt", "target_xy": None, "steps": []}, ensure_ascii=False)
        rejected_raw = parsed

    rej_steps: list[dict[str, Any]] = []
    rej_xy: list[int] | list[float] | None = None
    rej_thought = "previous failed attempt"

    if isinstance(rejected_raw, list):
        rej_steps = [s for s in rejected_raw if isinstance(s, dict)]
    elif isinstance(rejected_raw, dict):
        rej_thought = str(rejected_raw.get("thought") or rej_thought)[:120]
        if rejected_raw.get("target_xy") is not None:
            rej_xy = _norm_target_xy(rejected_raw["target_xy"], normalize_action_coords=normalize_action_coords)
        if isinstance(rejected_raw.get("steps"), list):
            rej_steps = [s for s in rejected_raw["steps"] if isinstance(s, dict)]
        elif isinstance(rejected_raw.get("action_sequence"), list):
            rej_steps = [s for s in rejected_raw["action_sequence"] if isinstance(s, dict)]
        elif rejected_raw.get("tool") == "sequence" and isinstance((rejected_raw.get("params") or {}).get("steps"), list):
            rej_steps = [s for s in rejected_raw["params"]["steps"] if isinstance(s, dict)]
        elif rejected_raw.get("tool") == "press_key":
            k = (rejected_raw.get("params") or {}).get("key")
            if k:
                rej_steps = [make_sequence_step(keys=[str(k)], duration_ms=200)]
        elif rejected_raw.get("tool") == "click":
            pr = rejected_raw.get("params") or {}
            if pr.get("x") is not None and pr.get("y") is not None:
                rej_steps = [
                    make_sequence_step(
                        buttons=[str(pr.get("button", "left"))],
                        x=int(round(float(pr["x"]))),
                        y=int(round(float(pr["y"]))),
                        duration_ms=100,
                    )
                ]
        elif "keys" in rejected_raw or "buttons" in rejected_raw:
            rej_steps = [rejected_raw]

    seq = (
        normalize_action_sequence_coords(rej_steps, step.viewport)
        if normalize_action_coords and rej_steps
        else list(rej_steps)
    )
    if arch_target == "arch1":
        return json.dumps(
            {
                "belief": {
                    "goal": step.goal,
                    "hierarchy": [n.label for n in step.subgoal_hierarchy],
                    "accomplished": step.accomplished,
                },
                "steps": seq,
            },
            ensure_ascii=False,
        )
    if output_format == "dsl":
        return _steps_to_dsl(seq, thought=rej_thought)
    return json.dumps(
        {
            "thought": rej_thought,
            "target_xy": rej_xy,
            "steps": seq,
        },
        ensure_ascii=False,
    )


def export_sft_jsonl(
    records: list[TrajectoryRecord],
    output_path: str | Path,
    *,
    arch_target: str = "arch2_s1",
    embed_images_base64: bool = True,
    image_mode: str = "single_image",
    normalize_action_coords: bool = True,
    output_format: str = "json",
    enable_visual_overlays: bool = True,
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
                        enable_visual_overlays=enable_visual_overlays,
                    ),
                    "prompt": _format_prompt(
                        rec,
                        step,
                        arch_target,
                        image_mode=image_mode,
                        normalize_action_coords=normalize_action_coords,
                        output_format=output_format,
                    ),
                    "completion": _format_completion(
                        step,
                        arch_target,
                        normalize_action_coords=normalize_action_coords,
                        output_format=output_format,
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


def _build_coord_qa_replay_row(
    rec: TrajectoryRecord,
    step: TrajectoryStep,
    img_ref: str,
    *,
    output_format: str = "json",
) -> dict[str, Any] | None:
    """Create a Visual-Anchor-preserving coordinate-QA row from a real frame via `CtlTracker`."""
    if not step.frame_paths or not Path(step.frame_paths[-1]).is_file():
        return None
    try:
        rgb = decode_image_bytes_to_rgb(Path(step.frame_paths[-1]).read_bytes())
        tracker = CtlTracker()
        tracker.update(rgb, viewport=step.viewport)
        blobs = tracker.blobs(min_area=3, max_blobs=6)
        if not blobs:
            return None
        b = blobs[0]
        cx = max(20, min(980, int(round(b["x"]))))
        cy = max(20, min(980, int(round(b["y"]))))
    except Exception:
        return None

    sys_prompt = build_system1_system_prompt(output_format)
    user_text = build_system1_user_text(
        viewport=step.viewport,
        elapsed_s=step.elapsed_s,
        remaining_s=step.remaining_s,
        description=rec.brief_description,
        controls=rec.brief_controls,
        image_mode="single_image",
        has_prev_frame=False,
        enable_visual_overlays=True,
        blackboard_goal="Visual grounding check: locate and click the primary highlighted playfield entity",
        blackboard_subgoals=["ground_entity_coords"],
        horizon_steps=2,
        output_format=output_format,
    )
    click_steps = [
        {"buttons": ["left"], "x": cx, "y": cy, "duration_ms": 100},
        {"x": cx, "y": cy, "duration_ms": 100},
    ]
    thought = f"Ground primary visual entity at [{cx},{cy}]"
    completion = (
        _steps_to_dsl(click_steps, thought=thought)
        if output_format == "dsl"
        else json.dumps({"thought": thought, "target_xy": [cx, cy], "steps": click_steps}, ensure_ascii=False)
    )
    return {
        "messages": [
            {"role": "system", "content": [{"type": "text", "text": sys_prompt}]},
            {"role": "user", "content": [{"type": "text", "text": user_text}, {"type": "image_url", "image_url": {"url": img_ref}}]},
            {"role": "assistant", "content": [{"type": "text", "text": completion}]},
        ],
        "game_id": rec.game_id,
        "genre": rec.genre.value,
        "source": "coord_qa_replay",
    }


def export_unsloth_messages_jsonl(
    records: list[TrajectoryRecord],
    output_path: str | Path,
    *,
    arch_target: str = "arch2_s1",
    image_mode: str = "single_image",
    normalize_action_coords: bool = True,
    output_format: str = "json",
    enable_visual_overlays: bool = True,
    include_system_prompt: bool = True,
    include_coord_qa_replay: bool = False,
    coord_qa_stride: int = 7,
    s2_coach_examples: list[dict[str, Any]] | None = None,
    eval_root: str | Path = "eval_games",
    min_recommended_rows: int = 1000,
) -> AdaptionExportSummary:
    """Export canonical trajectories directly into Unsloth/OpenAI multimodal `messages` JSONL.

    Matches live `vlm_client.py` 1:1 (including `system` role prompt, `640px` visual overlays,
    optional ~15% coordinate-QA Visual-Anchor replay, and optional System 2 Coach multi-task rows).
    """
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    rows = 0
    s1_sys_prompt = (
        SYSTEM2_VLM_SYSTEM_PROMPT
        if arch_target == "arch2_s2"
        else build_system1_system_prompt(output_format)
    )
    step_counter = 0
    with out.open("w", encoding="utf-8") as fh:
        for rec in records:
            rec.validate_for_training(eval_root=eval_root)
            for step in rec.steps:
                img_ref = _encode_image_ref(
                    step.frame_paths,
                    embed_base64=True,
                    image_mode=image_mode,
                    enable_visual_overlays=enable_visual_overlays,
                )
                prompt = _format_prompt(
                    rec,
                    step,
                    arch_target,
                    image_mode=image_mode,
                    normalize_action_coords=normalize_action_coords,
                    output_format=output_format,
                )
                completion = _format_completion(
                    step,
                    arch_target,
                    normalize_action_coords=normalize_action_coords,
                    output_format=output_format,
                )
                user_parts: list[dict[str, Any]] = [{"type": "text", "text": prompt}]
                if isinstance(img_ref, list):
                    for u in img_ref:
                        user_parts.append({"type": "image_url", "image_url": {"url": u}})
                elif isinstance(img_ref, str) and img_ref:
                    user_parts.append({"type": "image_url", "image_url": {"url": img_ref}})
                msgs: list[dict[str, Any]] = []
                if include_system_prompt:
                    msgs.append({"role": "system", "content": [{"type": "text", "text": s1_sys_prompt}]})
                msgs.append({"role": "user", "content": user_parts})
                msgs.append({"role": "assistant", "content": [{"type": "text", "text": completion}]})
                row = {
                    "messages": msgs,
                    "game_id": rec.game_id,
                    "genre": rec.genre.value,
                    "source": step.source,
                }
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
                rows += 1
                step_counter += 1

                if (
                    include_coord_qa_replay
                    and arch_target == "arch2_s1"
                    and isinstance(img_ref, str)
                    and img_ref.startswith("data:image/")
                    and coord_qa_stride > 0
                    and (step_counter % coord_qa_stride) == 0
                ):
                    qa_row = _build_coord_qa_replay_row(rec, step, img_ref, output_format=output_format)
                    if qa_row is not None:
                        fh.write(json.dumps(qa_row, ensure_ascii=False) + "\n")
                        rows += 1

        # Optional multi-task System 2 Coach contact-sheet rows so self-coaching stays sharp
        for ex in (s2_coach_examples or []):
            s2_img = ex.get("image_url")
            s2_usr = ex.get("user_text")
            s2_cmp = ex.get("completion")
            if not (isinstance(s2_img, str) and isinstance(s2_usr, str) and isinstance(s2_cmp, str)):
                continue
            s2_sys = str(ex.get("system_prompt") or SYSTEM2_VLM_SYSTEM_PROMPT)
            s2_row = {
                "messages": [
                    {"role": "system", "content": [{"type": "text", "text": s2_sys}]},
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": s2_usr},
                            {"type": "image_url", "image_url": {"url": s2_img}},
                        ],
                    },
                    {"role": "assistant", "content": [{"type": "text", "text": s2_cmp}]},
                ],
                "game_id": str(ex.get("game_id") or "s2_coach"),
                "genre": str(ex.get("genre") or "coach"),
                "source": "s2_coach",
            }
            fh.write(json.dumps(s2_row, ensure_ascii=False) + "\n")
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
        column_mapping={"messages": "messages"},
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
    image_mode: str = "single_image",
    normalize_action_coords: bool = True,
    output_format: str = "json",
    enable_visual_overlays: bool = True,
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
        output_format=output_format,
        enable_visual_overlays=enable_visual_overlays,
        eval_root=eval_root,
    )
    val_sum = export_sft_jsonl(
        val_recs,
        out_root / f"{arch_target}_val.jsonl",
        arch_target=arch_target,
        embed_images_base64=embed_images_base64,
        image_mode=image_mode,
        normalize_action_coords=normalize_action_coords,
        output_format=output_format,
        enable_visual_overlays=enable_visual_overlays,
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
    image_mode: str = "single_image",
    normalize_action_coords: bool = True,
    output_format: str = "json",
    enable_visual_overlays: bool = True,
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
                rejected_str = _format_rejected_to_match_schema(
                    rejected_raw,
                    step,
                    arch_target,
                    normalize_action_coords=normalize_action_coords,
                    output_format=output_format,
                )

                row: dict[str, Any] = {
                    "image": _encode_image_ref(
                        step.frame_paths,
                        embed_base64=embed_images_base64,
                        image_mode=image_mode,
                        enable_visual_overlays=enable_visual_overlays,
                    ),
                    "prompt": _format_prompt(
                        rec,
                        step,
                        arch_target,
                        image_mode=image_mode,
                        normalize_action_coords=normalize_action_coords,
                        output_format=output_format,
                    ),
                    "chosen": _format_completion(
                        step,
                        arch_target,
                        normalize_action_coords=normalize_action_coords,
                        output_format=output_format,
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
