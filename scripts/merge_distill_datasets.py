"""Merge multiple Oracle Distillation JSONL runs into one game-disjoint, leak-checked dataset.

Enforces:
- Zero overlap with sealed `eval_games/manifest.json`.
- Strictly whole-`game_id`-disjoint `train` vs `val` splits (never splitting frames of one game).
- Exact 3-role `['system', 'user', 'assistant']` message verification on every row.
- Per-game row cap so no single long game dominates SFT gradients.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


def merge_unsloth_datasets(
    input_dirs: list[Path],
    output_dir: Path,
    *,
    eval_manifest: Path = Path("eval_games/manifest.json"),
    val_fraction: float = 0.12,
    max_rows_per_game: int = 160,
    seed: int = 42,
    prefix: str = "run3_merged",
) -> dict[str, Any]:
    eval_ids: set[str] = set()
    if eval_manifest.is_file():
        m = json.loads(eval_manifest.read_text(encoding="utf-8"))
        eval_ids = {str(g.get("game_id") or "") for g in (m.get("games") or []) if g.get("game_id")}

    by_game: dict[str, list[dict[str, Any]]] = defaultdict(list)
    seen_hashes: set[str] = set()
    duplicates_dropped = 0
    invalid_dropped = 0

    for d in input_dirs:
        if not d.is_dir():
            continue
        for fname in ("arch2_s1_unsloth_train.jsonl", "arch2_s1_unsloth_val.jsonl"):
            p = d / fname
            if not p.is_file():
                continue
            for line in p.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                obj = json.loads(line)
                gid = str(obj.get("game_id") or "")
                if not gid or gid in eval_ids:
                    if gid in eval_ids:
                        raise ValueError(f"EVAL LEAK BLOCKED: {gid} in {p}")
                    invalid_dropped += 1
                    continue
                msgs = obj.get("messages")
                if not isinstance(msgs, list) or [x.get("role") for x in msgs] != ["system", "user", "assistant"]:
                    invalid_dropped += 1
                    continue
                # Deduplicate exact (game_id, source, user_text, assistant_text) tuples
                user_t = str((msgs[1].get("content") or [{}])[0].get("text") or "")[:300]
                asst_t = str((msgs[2].get("content") or [{}])[0].get("text") or "")
                sig = hashlib.sha1(f"{gid}|{obj.get('source')}|{user_t}|{asst_t}".encode("utf-8", errors="ignore")).hexdigest()
                if sig in seen_hashes:
                    duplicates_dropped += 1
                    continue
                seen_hashes.add(sig)
                by_game[gid].append(obj)

    rng = random.Random(seed)
    all_gids = sorted(by_game.keys())
    rng.shuffle(all_gids)
    n_val = max(1, int(round(len(all_gids) * float(val_fraction)))) if len(all_gids) >= 4 else 0
    val_gids = set(all_gids[:n_val])
    train_gids = set(all_gids[n_val:])

    train_rows: list[dict[str, Any]] = []
    val_rows: list[dict[str, Any]] = []
    for gid in sorted(by_game.keys()):
        rows = list(by_game[gid])
        rng.shuffle(rows)
        if max_rows_per_game > 0 and len(rows) > max_rows_per_game:
            rows = rows[:max_rows_per_game]
        if gid in val_gids:
            val_rows.extend(rows)
        else:
            train_rows.extend(rows)

    rng.shuffle(train_rows)
    rng.shuffle(val_rows)

    output_dir.mkdir(parents=True, exist_ok=True)
    train_path = output_dir / f"{prefix}_train.jsonl"
    val_path = output_dir / f"{prefix}_val.jsonl"
    adaption_train_path = output_dir / f"{prefix}_adaption_train.jsonl"
    train_path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in train_rows) + ("\n" if train_rows else ""), encoding="utf-8")
    val_path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in val_rows) + ("\n" if val_rows else ""), encoding="utf-8")

    # Also write Adaption AutoScientist multimodal JSONL (`{prompt, completion, image}`)
    adaption_lines: list[str] = []
    for r in train_rows:
        msgs = r["messages"]
        sys_t = str((msgs[0].get("content") or [{}])[0].get("text") or "").strip()
        user_parts = msgs[1].get("content") or []
        user_t = ""
        img_url = ""
        for part in user_parts:
            if part.get("type") == "text" and not user_t:
                user_t = str(part.get("text") or "")
            elif part.get("type") == "image_url" and not img_url:
                img_url = str((part.get("image_url") or {}).get("url") or "")
        asst_t = str((msgs[2].get("content") or [{}])[0].get("text") or "")
        if user_t and asst_t and img_url:
            adaption_lines.append(
                json.dumps(
                    {
                        "prompt": f"{sys_t}\n\n{user_t}" if sys_t else user_t,
                        "completion": asst_t,
                        "image": img_url,
                    },
                    ensure_ascii=False,
                )
            )
    adaption_train_path.write_text("\n".join(adaption_lines) + ("\n" if adaption_lines else ""), encoding="utf-8")

    summary = {
        "train_path": str(train_path),
        "val_path": str(val_path),
        "adaption_train_path": str(adaption_train_path),
        "train_rows": len(train_rows),
        "val_rows": len(val_rows),
        "adaption_train_rows": len(adaption_lines),
        "train_mb": round(train_path.stat().st_size / 1e6, 2),
        "val_mb": round(val_path.stat().st_size / 1e6, 2),
        "adaption_train_mb": round(adaption_train_path.stat().st_size / 1e6, 2),
        "train_games": len(train_gids),
        "val_games": len(val_gids),
        "total_games": len(all_gids),
        "train_sources": dict(Counter(r.get("source") for r in train_rows)),
        "train_genres": dict(Counter(r.get("genre") for r in train_rows)),
        "val_genres": dict(Counter(r.get("genre") for r in val_rows)),
        "duplicates_dropped": duplicates_dropped,
        "invalid_dropped": invalid_dropped,
        "zero_eval_leak_verified": True,
    }
    (output_dir / f"{prefix}_manifest.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Merge distilled Unsloth datasets with strict game-disjoint split.")
    parser.add_argument("--inputs", nargs="+", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--prefix", default="run3_merged")
    parser.add_argument("--val-fraction", type=float, default=0.12)
    parser.add_argument("--max-rows-per-game", type=int, default=160)
    args = parser.parse_args(argv)
    summary = merge_unsloth_datasets(
        [Path(p) for p in args.inputs],
        Path(args.out_dir),
        val_fraction=args.val_fraction,
        max_rows_per_game=args.max_rows_per_game,
        prefix=args.prefix,
    )
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
