"""Remote Colab Unsloth 16-bit BF16 LoRA SFT runner executed via `colab exec -f`.

Features:
- Automatically stops running vLLM & clears PyTorch CUDA cache before allocating GPU memory.
- Supports 1:1 `system` + `user` + `assistant` multimodal JSONL (plus legacy `{image, prompt, completion}`).
- Deterministic shuffling across games/tasks + live disjoint `eval_loss` tracking.
- Optional **assistant-only loss masking** (`GGA_RESPONSES_ONLY=1`, default ON!) via Unsloth's
  `train_on_responses_only` so 100% of gradient signal trains on the teacher's action JSON instead
  of memorizing the ~1,000-token prompt.
- Saves LoRA adapter + zips `/content/<run_name>/adapter.zip` + merges 16-bit BF16 weights
  (`/content/<run_name>/merged_16bit`) for zero-overhead SM80/SM89/SM120 vLLM serving.
"""

from __future__ import annotations

import base64
import gc
import io
import json
import os
import random
import shutil
import subprocess
import time


def _ensure_unsloth() -> None:
    try:
        import unsloth  # noqa: F401
        import trl  # noqa: F401
    except Exception:
        subprocess.check_call(["uv", "pip", "install", "--system", "-q", "unsloth", "unsloth_zoo", "trl", "datasets"])


def _free_gpu() -> None:
    subprocess.call(["pkill", "-f", "vllm serve"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.call(["pkill", "-f", "cloudflared tunnel"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        import torch

        for name in ("model", "trainer", "tokenizer"):
            globals().pop(name, None)
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except Exception:
        pass
    time.sleep(1.5)


def main() -> None:
    _free_gpu()
    _ensure_unsloth()

    # Import unsloth BEFORE trl/transformers for full patching
    from unsloth import FastVisionModel
    from unsloth.trainer import UnslothVisionDataCollator
    import torch
    from PIL import Image
    from trl import SFTConfig, SFTTrainer

    train_jsonl = os.environ["GGA_TRAIN_JSONL"]
    val_jsonl = os.environ.get("GGA_VAL_JSONL", "").strip()
    base_model = os.environ.get("GGA_BASE_MODEL", "mPLUG/GUI-Owl-1.5-4B-Instruct").strip()
    run_name = os.environ.get("GGA_RUN_NAME", f"gga_sft_{int(time.time())}").strip()
    output_dir = f"/content/{run_name}"

    lora_rank = int(os.environ.get("GGA_LORA_RANK", "16"))
    lora_dropout = float(os.environ.get("GGA_LORA_DROPOUT", "0.05"))
    num_epochs = int(os.environ.get("GGA_EPOCHS", "2"))
    lr = float(os.environ.get("GGA_LR", "3e-5"))
    finetune_vision = os.environ.get("GGA_FINETUNE_VISION", "0") in ("1", "true", "True")
    responses_only = os.environ.get("GGA_RESPONSES_ONLY", "1") in ("1", "true", "True")
    seed = int(os.environ.get("GGA_SEED", "42"))

    vram_mb = int(
        subprocess.check_output(
            ["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"], text=True
        )
        .strip()
        .splitlines()[0]
    )
    vram_gb = round(vram_mb / 1024.0, 1)

    def _decode_img(url: str):
        b64 = url.split(",", 1)[1] if "," in url else url
        return Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGB")

    def decode_row(raw_line: str):
        obj = json.loads(raw_line)
        if "messages" in obj:
            msgs = []
            for m in obj["messages"]:
                content = m["content"]
                if isinstance(content, list):
                    parts = []
                    for c in content:
                        if c.get("type") == "image_url":
                            parts.append({"type": "image", "image": _decode_img(c["image_url"]["url"])})
                        elif c.get("type") == "text":
                            parts.append({"type": "text", "text": c["text"]})
                    msgs.append({"role": m["role"], "content": parts})
                else:
                    msgs.append({"role": m["role"], "content": [{"type": "text", "text": str(content)}]})
            return {"messages": msgs}
        user_parts = [{"type": "text", "text": str(obj["prompt"])}]
        img_field = obj.get("image")
        if isinstance(img_field, list):
            for u in img_field:
                if isinstance(u, str) and u:
                    user_parts.append({"type": "image", "image": _decode_img(u)})
        elif isinstance(img_field, str) and img_field:
            user_parts.append({"type": "image", "image": _decode_img(img_field)})
        return {
            "messages": [
                {"role": "user", "content": user_parts},
                {"role": "assistant", "content": [{"type": "text", "text": str(obj["completion"])}]},
            ]
        }

    t0 = time.time()
    rows = [decode_row(line) for line in open(train_jsonl, encoding="utf-8") if line.strip()]
    random.Random(seed).shuffle(rows)
    val_rows = (
        [decode_row(line) for line in open(val_jsonl, encoding="utf-8") if line.strip()]
        if (val_jsonl and os.path.isfile(val_jsonl))
        else None
    )
    print(
        f"[colab_train] run={run_name} | base={base_model} | train={len(rows)} | val={len(val_rows or [])} "
        f"| lr={lr} | epochs={num_epochs} | vision={finetune_vision} | responses_only={responses_only}",
        flush=True,
    )

    model, tokenizer = FastVisionModel.from_pretrained(
        base_model,
        load_in_4bit=False,
        use_gradient_checkpointing="unsloth",
    )
    model = FastVisionModel.get_peft_model(
        model,
        finetune_vision_layers=finetune_vision,
        finetune_language_layers=True,
        finetune_attention_modules=True,
        finetune_mlp_modules=True,
        r=lora_rank,
        lora_alpha=lora_rank,
        lora_dropout=lora_dropout,
        bias="none",
        random_state=seed,
    )
    FastVisionModel.for_training(model)

    # Wrap UnslothVisionDataCollator with a version-proof assistant-only label masker so 100% of
    # gradient signal trains on the teacher's action JSON (zero loss wasted on prompt/image tokens).
    base_collator = UnslothVisionDataCollator(model, tokenizer)
    responses_only_active = False

    class _AssistantOnlyVisionCollator:
        def __init__(self, inner, tok, response_marker: str = "<|im_start|>assistant\n") -> None:
            self.inner = inner
            # Support both plain tokenizer and VLM Processor (which holds `.tokenizer`)
            t = getattr(tok, "tokenizer", tok)
            self.marker_ids = list(t.encode(response_marker, add_special_tokens=False))
            self.masked_rows = 0
            self.total_rows = 0

        def __call__(self, examples):
            batch = self.inner(examples)
            labels = batch.get("labels")
            input_ids = batch.get("input_ids")
            if labels is not None and input_ids is not None and self.marker_ids:
                m = self.marker_ids
                mlen = len(m)
                for row_i in range(labels.size(0)):
                    self.total_rows += 1
                    seq = input_ids[row_i].tolist()
                    pos = -1
                    for j in range(len(seq) - mlen, -1, -1):
                        if seq[j : j + mlen] == m:
                            pos = j + mlen
                            break
                    if pos > 0:
                        labels[row_i, :pos] = -100
                        self.masked_rows += 1
            return batch

    if responses_only:
        wrapped = _AssistantOnlyVisionCollator(base_collator, tokenizer)
        if wrapped.marker_ids:
            data_collator = wrapped
            responses_only_active = True
        else:
            data_collator = base_collator
    else:
        data_collator = base_collator
    print(
        f"[colab_train] UnslothVisionDataCollator responses_only_active={responses_only_active} "
        f"(marker_ids={getattr(data_collator, 'marker_ids', [])})",
        flush=True,
    )

    bsz = 4 if vram_gb >= 38 else 2
    grad_acc = 4
    est_total_steps = max(1, (len(rows) // max(1, bsz * grad_acc)) * num_epochs)
    save_every = int(os.environ.get("GGA_SAVE_STEPS", "100"))
    sft_kwargs = dict(
        per_device_train_batch_size=bsz,
        gradient_accumulation_steps=grad_acc,
        warmup_steps=max(6, est_total_steps // 20),
        num_train_epochs=num_epochs,
        learning_rate=lr,
        weight_decay=0.01,
        lr_scheduler_type="cosine",
        bf16=torch.cuda.is_bf16_supported(),
        fp16=not torch.cuda.is_bf16_supported(),
        logging_steps=10,
        output_dir=output_dir,
        save_strategy="steps" if save_every > 0 else "epoch",
        save_steps=save_every if save_every > 0 else 500,
        save_total_limit=2,
        remove_unused_columns=False,
        dataset_text_field="",
        dataset_kwargs={"skip_prepare_dataset": True},
        max_length=4096,
    )
    if val_rows:
        sft_kwargs["eval_strategy"] = "steps"
        sft_kwargs["eval_steps"] = max(25, est_total_steps // 5)
        sft_kwargs["per_device_eval_batch_size"] = bsz

    trainer = SFTTrainer(
        model=model,
        tokenizer=tokenizer,
        data_collator=data_collator,
        train_dataset=rows,
        eval_dataset=val_rows,
        args=SFTConfig(**sft_kwargs),
    )

    # Auto-resume from latest step checkpoint if a Spot VM was preempted mid-run
    resume_ckpt = None
    if os.path.isdir(output_dir):
        ckpts = [
            os.path.join(output_dir, d)
            for d in os.listdir(output_dir)
            if d.startswith("checkpoint-") and os.path.isdir(os.path.join(output_dir, d))
        ]
        if ckpts:
            ckpts.sort(key=lambda p: int(os.path.basename(p).split("-")[-1]) if os.path.basename(p).split("-")[-1].isdigit() else 0)
            resume_ckpt = ckpts[-1]
            print(f"[colab_train] Resuming from Spot checkpoint: {resume_ckpt}", flush=True)

    train_res = trainer.train(resume_from_checkpoint=resume_ckpt)

    adapter_dir = f"{output_dir}/adapter"
    merged_dir = f"{output_dir}/merged_16bit"
    model.save_pretrained(adapter_dir)
    tokenizer.save_pretrained(adapter_dir)
    adapter_zip = shutil.make_archive(f"{output_dir}/adapter", "zip", adapter_dir)
    model.save_pretrained_merged(merged_dir, tokenizer, save_method="merged_16bit")

    # Free VRAM immediately after merge so vLLM can boot cleanly next!
    log_hist = list(getattr(trainer.state, "log_history", []) or [])
    eval_losses = [float(x["eval_loss"]) for x in log_hist if "eval_loss" in x]
    train_losses = [float(x["loss"]) for x in log_hist if "loss" in x]
    del trainer, model
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()

    metrics = {
        "run_name": run_name,
        "base_model": base_model,
        "train_rows": len(rows),
        "val_rows": len(val_rows or []),
        "lr": lr,
        "epochs": num_epochs,
        "lora_rank": lora_rank,
        "finetune_vision": finetune_vision,
        "responses_only_active": responses_only_active,
        "global_step": int(getattr(train_res, "global_step", 0)),
        "final_train_loss": round(train_losses[-1], 4) if train_losses else None,
        "eval_losses": [round(v, 4) for v in eval_losses],
        "best_eval_loss": round(min(eval_losses), 4) if eval_losses else None,
        "adapter_dir": adapter_dir,
        "adapter_zip": adapter_zip,
        "merged_dir": merged_dir,
        "wall_s": round(time.time() - t0, 1),
    }
    metrics_path = f"{output_dir}/train_metrics.json"
    with open(metrics_path, "w", encoding="utf-8") as fh:
        json.dump(metrics, fh, indent=2)
    print("GGA_JSON:" + json.dumps(metrics), flush=True)


if __name__ == "__main__":
    main()
