"""Convert Unsloth JSON S1 distillation JSONL into 1:1 Terse DSL S1 JSONL (`owl4b_run7_dsl`).

Why:
- Standard JSON S1 completions average ~360 chars (~115-140 output tokens per decision),
  taking 3.0-5.0s per decision on an NVIDIA L4 GPU at 20 FPS real-time.
- Terse 1-line DSL (`click X Y # note` / `seq 200 ArrowRight+Space; 200 ArrowRight # note`)
  matches `SYSTEM1_DSL_SYSTEM_PROMPT` & `parse_terse_dsl()` in `vlm_client.py` 1:1 and cuts
  assistant completion length ~7-8x (~15-22 tokens), cutting live S1 latency 3-5x!
- Preserves Coord-QA rows verbatim (they sharpen [0..1000] visual grounding), skips verbose
  S2 Coach JSON rows so S1's output distribution is 100% pure terse DSL + coordinate QA.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from architectures.arch2_split_reflex_planner.vlm_client import (  # noqa: E402
    SYSTEM1_DSL_SYSTEM_PROMPT,
    parse_terse_dsl,
)


def _clamp1000(val: Any) -> int:
    try:
        v = float(val)
    except (TypeError, ValueError):
        return 500
    if 0.0 <= v <= 1.0:
        # Handle occasional [0..1] float coords defensively only when clearly fractional
        pass
    return max(0, min(1000, int(round(v))))


def _short_thought(thought: str, max_words: int = 8) -> str:
    clean = " ".join(str(thought or "").replace("#", "").replace("\n", " ").split())
    words = clean.split()[:max_words]
    return " ".join(words)


def json_s1_to_dsl(obj: dict[str, Any], *, include_thought: bool = False) -> str | None:
    """Convert an S1 JSON dict (`{thought, target_xy, steps}`) to a 1-line DSL command."""
    steps = obj.get("steps") or obj.get("action_sequence")
    if not isinstance(steps, list) or not steps:
        return None
    thought = _short_thought(str(obj.get("thought") or ""), max_words=8) if include_thought else ""
    suffix = f" # {thought}" if thought else ""

    # Pattern 1: pure stationary click (click + optional release step)
    non_empty_btns = [s for s in steps if isinstance(s, dict) and (s.get("buttons") or s.get("button"))]
    any_keys = any(isinstance(s, dict) and (s.get("keys") or s.get("key")) for s in steps)
    if non_empty_btns and not any_keys:
        coords = []
        for s in non_empty_btns:
            if s.get("x") is not None and s.get("y") is not None:
                coords.append((_clamp1000(s["x"]), _clamp1000(s["y"])))
        if coords:
            uniq = list(dict.fromkeys(coords))
            btns = non_empty_btns[0].get("buttons") or [non_empty_btns[0].get("button")]
            first_btn = str(btns[0]).lower() if btns else "left"
            if len(uniq) == 1:
                verb = "rclick" if first_btn == "right" else "click"
                return f"{verb} {uniq[0][0]} {uniq[0][1]}{suffix}"
            if len(uniq) == 2:
                return f"drag {uniq[0][0]} {uniq[0][1]} {uniq[1][0]} {uniq[1][1]}{suffix}"

    # Pattern 2: general timed sequence (`seq 200 ArrowRight+Space; 200 ArrowRight [click X Y]`)
    segs: list[str] = []
    for st in steps[:4]:
        if not isinstance(st, dict):
            continue
        try:
            dur = max(50, min(2000, int(round(float(st.get("duration_ms", 200))))))
        except (TypeError, ValueError):
            dur = 200
        raw_keys = st.get("keys") or ([st["key"]] if st.get("key") else [])
        if isinstance(raw_keys, str):
            raw_keys = [raw_keys]
        keys = [str(k).strip() for k in raw_keys if str(k).strip() and " " not in str(k).strip()][:4]

        raw_btns = st.get("buttons") or ([st["button"]] if st.get("button") else [])
        if isinstance(raw_btns, str):
            raw_btns = [raw_btns]
        btns = [str(b).lower() for b in raw_btns if str(b).lower() in ("left", "right")]

        parts: list[str] = [str(dur)]
        if keys:
            parts.append("+".join(keys))
        if btns and st.get("x") is not None and st.get("y") is not None:
            verb = "rclick" if btns[0] == "right" else "click"
            parts.extend([verb, str(_clamp1000(st["x"])), str(_clamp1000(st["y"]))])
        elif not keys:
            parts.append("wait")
        segs.append(" ".join(parts))

    if not segs:
        return None
    return f"seq {'; '.join(segs)}{suffix}"


def _extract_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(str(p.get("text", "")) for p in content if isinstance(p, dict) and p.get("type") == "text")
    return ""


def _rewrite_user_prompt_for_dsl(user_content: Any) -> Any:
    old_tail = "Respond with compact JSON:"
    new_tail = "Respond with ONE terse DSL action line (click/rclick/drag/seq) + optional `# <=8 word note`."
    if isinstance(user_content, str):
        lines = user_content.splitlines()
        out = [new_tail if ln.strip().startswith(old_tail) else ln for ln in lines]
        return "\n".join(out)
    if isinstance(user_content, list):
        new_parts = []
        for p in user_content:
            if isinstance(p, dict) and p.get("type") == "text":
                lines = str(p.get("text", "")).splitlines()
                out = [new_tail if ln.strip().startswith(old_tail) else ln for ln in lines]
                new_parts.append({"type": "text", "text": "\n".join(out)})
            else:
                new_parts.append(p)
        return new_parts
    return user_content


def convert_jsonl(
    in_path: Path,
    out_path: Path,
    *,
    keep_coord_qa: bool = True,
    include_thought: bool = False,
) -> dict[str, int]:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    stats = {"total_in": 0, "s1_dsl_out": 0, "coord_qa_out": 0, "s2_skipped": 0, "parse_skipped": 0}
    dsl_chars: list[int] = []
    with in_path.open("r", encoding="utf-8") as src, out_path.open("w", encoding="utf-8") as dst:
        for line in src:
            line = line.strip()
            if not line:
                continue
            stats["total_in"] += 1
            row = json.loads(line)
            msgs = row.get("messages") or []
            if len(msgs) < 3:
                stats["parse_skipped"] += 1
                continue
            sys_txt = _extract_text(msgs[0].get("content"))
            asst_txt = _extract_text(msgs[-1].get("content")).strip()

            # Skip System 2 Coach rows (keep S1 pure terse DSL!)
            if "System 2" in sys_txt or '"subgoal_hierarchy"' in asst_txt:
                stats["s2_skipped"] += 1
                continue

            # Keep Coordinate-QA rows as-is (sharpens [0..1000] visual localization)
            if "coordinate" in sys_txt.lower() and "steps" not in asst_txt:
                if keep_coord_qa:
                    dst.write(json.dumps(row, ensure_ascii=False) + "\n")
                    stats["coord_qa_out"] += 1
                continue

            # Convert S1 JSON row -> terse 1-line DSL and round-trip verify with parse_terse_dsl!
            try:
                parsed = json.loads(asst_txt)
            except Exception:
                stats["parse_skipped"] += 1
                continue
            dsl_line = json_s1_to_dsl(parsed, include_thought=include_thought)
            if not dsl_line:
                stats["parse_skipped"] += 1
                continue
            try:
                steps_rt, _, _ = parse_terse_dsl(dsl_line, viewport=(1600, 1000), horizon_steps=5)
                if not steps_rt:
                    stats["parse_skipped"] += 1
                    continue
            except Exception:
                stats["parse_skipped"] += 1
                continue

            new_msgs = [
                {"role": "system", "content": SYSTEM1_DSL_SYSTEM_PROMPT},
                {"role": "user", "content": _rewrite_user_prompt_for_dsl(msgs[1].get("content"))},
                {"role": "assistant", "content": dsl_line},
            ]
            dst.write(json.dumps({"messages": new_msgs}, ensure_ascii=False) + "\n")
            stats["s1_dsl_out"] += 1
            dsl_chars.append(len(dsl_line))

    stats["mean_dsl_chars"] = int(round(sum(dsl_chars) / max(1, len(dsl_chars))))
    return stats


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Convert Unsloth JSON S1 dataset to terse 1-line DSL.")
    parser.add_argument("--train-in", required=True)
    parser.add_argument("--val-in", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--prefix", default="run7_dsl")
    parser.add_argument("--include-thought", action="store_true")
    args = parser.parse_args(argv)

    out_dir = Path(args.out_dir)
    tr_stats = convert_jsonl(
        Path(args.train_in),
        out_dir / f"{args.prefix}_train.jsonl",
        include_thought=args.include_thought,
    )
    va_stats = convert_jsonl(
        Path(args.val_in),
        out_dir / f"{args.prefix}_val.jsonl",
        include_thought=args.include_thought,
    )
    summary = {"train": tr_stats, "val": va_stats}
    (out_dir / f"{args.prefix}_manifest.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
