"""Merge an uploaded LoRA `adapter.zip` + HF base model into `merged_16bit` on remote GPU VM."""

from __future__ import annotations

import json
import os
import shutil
import time
import zipfile
from pathlib import Path


def main() -> int:
    t0 = time.perf_counter()
    adapter_zip = Path(os.environ["GGA_ADAPTER_ZIP"])
    base_model = os.environ["GGA_BASE_MODEL"]
    run_name = os.environ["GGA_RUN_NAME"]
    out_root = Path(f"/content/{run_name}")
    adapter_dir = out_root / "adapter"
    merged_dir = out_root / "merged_16bit"

    if (merged_dir / "config.json").is_file() and any(merged_dir.glob("*.safetensors")):
        print(f"[merge_remote] Reusing existing {merged_dir}", flush=True)
    else:
        if adapter_dir.exists():
            shutil.rmtree(adapter_dir)
        adapter_dir.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(adapter_zip, "r") as zf:
            zf.extractall(adapter_dir)
        print(f"[merge_remote] Extracted {adapter_zip} -> {adapter_dir}", flush=True)

        import torch
        from peft import PeftModel
        from transformers import AutoModelForImageTextToText, AutoProcessor

        print(f"[merge_remote] Loading base {base_model} in bfloat16...", flush=True)
        model = AutoModelForImageTextToText.from_pretrained(
            base_model,
            torch_dtype=torch.bfloat16,
            device_map="auto",
        )
        processor = AutoProcessor.from_pretrained(str(adapter_dir))
        print(f"[merge_remote] Applying & merging LoRA from {adapter_dir}...", flush=True)
        peft_model = PeftModel.from_pretrained(model, str(adapter_dir))
        merged = peft_model.merge_and_unload()
        merged_dir.mkdir(parents=True, exist_ok=True)
        merged.save_pretrained(str(merged_dir), safe_serialization=True)
        processor.save_pretrained(str(merged_dir))
        del merged, peft_model, model
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    payload = {
        "run_name": run_name,
        "base_model": base_model,
        "merged_dir": str(merged_dir),
        "wall_s": round(time.perf_counter() - t0, 1),
    }
    print("GGA_JSON:" + json.dumps(payload), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
