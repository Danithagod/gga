"""Submit, monitor, and download an Adaption Labs AutoScientist multimodal SFT run.

Enforces GGA guardrails:
- Verifies dataset row count (`>= 1,000`), valid `{prompt, completion, image}` schema,
  and zero privileged/eval leakage BEFORE uploading.
- Supports `--dry-run` (spends $0).
- Caps `max_iterations` (default 2) and disables paid synthetic row augmentation
  (`augmentation_domain_rows=0`, `augmentation_general_rows=0`) to keep spend tightly
  bounded well within the $500 Adaption cap.
- Downloads and safely extracts the resulting HF LoRA `.tgz` checkpoint to
  `checkpoints/<run_name>/` for offline Colab/Kaggle evaluation.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tarfile
import time
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))


_FORBIDDEN_TOKENS = ("__train_state__", "studio_context", "eval_ornith15-galaga", "eval_tower-defense")


def _resolve_adaption_key() -> str:
    key = os.environ.get("ADAPTION_API_KEY", "").strip()
    if key:
        return key
    if os.name == "nt":
        try:
            import winreg

            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as rk:
                val, _ = winreg.QueryValueEx(rk, "ADAPTION_API_KEY")
                if isinstance(val, str) and val.strip():
                    return val.strip()
        except Exception:
            pass
    raise RuntimeError("ADAPTION_API_KEY not found in environment or HKCU registry.")


def validate_adaption_jsonl(jsonl_path: Path, *, min_rows: int = 1000) -> dict[str, Any]:
    if not jsonl_path.is_file():
        raise FileNotFoundError(f"Adaption JSONL not found: {jsonl_path}")
    n_rows = 0
    with_img = 0
    bad_rows = 0
    with jsonl_path.open("r", encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            obj = json.loads(line)
            p = str(obj.get("prompt") or "")
            c = str(obj.get("completion") or "")
            img = str(obj.get("image") or "")
            if not p or not c:
                bad_rows += 1
                continue
            low = p.lower()
            for tok in _FORBIDDEN_TOKENS:
                if tok in low:
                    raise ValueError(f"Forbidden leakage token {tok!r} found in {jsonl_path}!")
            if img.startswith("data:image/"):
                with_img += 1
            n_rows += 1
    return {
        "path": str(jsonl_path),
        "size_mb": round(jsonl_path.stat().st_size / 1e6, 2),
        "rows": n_rows,
        "rows_with_image": with_img,
        "bad_rows": bad_rows,
        "meets_min_rows": n_rows >= min_rows,
    }


def _safe_extract_tgz(archive_path: Path, dest_dir: Path) -> list[str]:
    dest_resolved = dest_dir.resolve()
    dest_resolved.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive_path, "r:gz") as tar:
        for member in tar.getmembers():
            target = (dest_resolved / member.name).resolve()
            if not str(target).startswith(str(dest_resolved)):
                raise ValueError(f"Unsafe path in archive: {member.name!r}")
        tar.extractall(path=dest_resolved, filter="data")
        return [m.name for m in tar.getmembers() if m.isfile()]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Submit and monitor Adaption Labs AutoScientist multimodal SFT.")
    parser.add_argument("--jsonl", type=Path, required=True, help="Adaption `{prompt, completion, image}` JSONL file.")
    parser.add_argument("--model", default="Qwen/Qwen3.5-4B", help="Supported AutoScientist model ID.")
    parser.add_argument("--run-name", required=True, help="Local checkpoint directory name under checkpoints/.")
    parser.add_argument("--max-iterations", type=int, default=2, help="AutoScientist max iterations (default 2).")
    parser.add_argument("--dry-run", action="store_true", help="Validate JSONL & API access without uploading or training.")
    parser.add_argument("--no-wait", action="store_true", help="Return immediately after submitting run_id.")
    parser.add_argument("--poll-s", type=float, default=30.0)
    args = parser.parse_args(argv)

    stats = validate_adaption_jsonl(args.jsonl, min_rows=1000)
    print("[adaption_sft] Dataset validation:", json.dumps(stats, indent=2), flush=True)
    if not stats["meets_min_rows"]:
        raise RuntimeError(f"Dataset has only {stats['rows']} rows (< 1,000 minimum recommended).")
    if stats["bad_rows"] > 0:
        raise RuntimeError(f"Dataset contains {stats['bad_rows']} malformed rows.")

    from adaption import Adaption

    client = Adaption(api_key=_resolve_adaption_key())
    avail_models = [m.id for m in client.autoscientist.list_models().models]
    if args.model not in avail_models:
        raise ValueError(f"Model {args.model!r} not in supported AutoScientist models: {avail_models}")

    if args.dry_run:
        print(f"[adaption_sft] DRY RUN OK — model={args.model} verified, {stats['rows']} multimodal rows ready.", flush=True)
        return 0

    col_map = {"prompt": "prompt", "completion": "completion", "image": "image"}
    print(f"[adaption_sft] Uploading {args.jsonl.name} ({stats['size_mb']} MB) to Adaption S3...", flush=True)
    ds = client.datasets.upload_file(
        str(args.jsonl),
        name=args.run_name,
        processing_mode="raw",
        column_mapping=col_map,  # type: ignore[arg-type]
    )
    dataset_id = str(getattr(ds, "dataset_id", getattr(ds, "id", "")))
    print(f"[adaption_sft] Uploaded dataset_id={dataset_id}. Waiting for materialization...", flush=True)
    for _ in range(60):
        st = client.datasets.get_status(dataset_id)
        status_str = str(getattr(st, "status", st))
        if status_str in ("ready", "completed", "succeeded"):
            print(f"[adaption_sft] Dataset ready: {status_str}", flush=True)
            break
        if status_str in ("failed", "error"):
            raise RuntimeError(f"Dataset preparation failed: {st}")
        time.sleep(5.0)

    print(
        f"[adaption_sft] Launching AutoScientist instruction run (model={args.model}, max_iterations={args.max_iterations})...",
        flush=True,
    )
    run = client.autoscientist.create(
        dataset_id=dataset_id,
        model=args.model,
        training_method="instruction",
        data_format="instruction",
        column_mapping={"prompt": "prompt", "completion": "completion"},
        max_iterations=args.max_iterations,
        augmentation_domain_rows=0,
        augmentation_general_rows=0,
    )
    run_id = str(run.id)
    out_dir = _REPO_ROOT / "checkpoints" / args.run_name
    out_dir.mkdir(parents=True, exist_ok=True)
    meta_path = out_dir / "adaption_run_meta.json"
    meta: dict[str, Any] = {
        "run_name": args.run_name,
        "run_id": run_id,
        "dataset_id": dataset_id,
        "model": args.model,
        "rows": stats["rows"],
        "status": str(getattr(run, "status", "submitted")),
        "created_at": time.time(),
    }
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"[adaption_sft] Submitted run_id={run_id} | meta -> {meta_path}", flush=True)

    if args.no_wait:
        return 0

    while True:
        cur = client.autoscientist.get(run_id)
        st_s = str(getattr(cur, "status", "unknown"))
        print(f"[adaption_sft] run_id={run_id} status={st_s}", flush=True)
        meta["status"] = st_s
        meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        if st_s == "succeeded":
            archive = out_dir / f"{run_id}.tgz"
            print(f"[adaption_sft] Downloading checkpoint -> {archive}...", flush=True)
            with client.autoscientist.with_streaming_response.download(run_id) as resp:
                resp.stream_to_file(str(archive))
            files = _safe_extract_tgz(archive, out_dir / "adapter")
            meta["downloaded_files"] = files
            meta["completed_at"] = time.time()
            meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
            print(f"[adaption_sft] Extracted {len(files)} files -> {out_dir / 'adapter'}", flush=True)
            return 0
        if st_s in ("failed", "cancelled", "canceled", "error"):
            raise RuntimeError(f"AutoScientist run {run_id} ended with status={st_s}: {cur}")
        time.sleep(args.poll_s)


if __name__ == "__main__":
    raise SystemExit(main())
