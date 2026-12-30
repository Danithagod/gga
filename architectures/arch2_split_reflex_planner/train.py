"""System 1 SFT + DAgger / DPO training entrypoint for Architecture 2.

Supports two training backends:
- `--backend local`: Local L4 PyTorch/PEFT training with exact continuous loss
  L_S1(theta) = L_CE(action_tokens) + lambda_xy * ||p_hat_xy - p*_xy||_1.
- `--backend adaption`: Adaption Labs AutoScientist managed SFT (`instruction`)
  or DAgger-to-DPO (`alignment` + `warm_start`) for System 1 (`Qwen/Qwen3.5-4B`)
  or System 2 Coach (`google/gemma-4-31B-it-VLM` / `Qwen/Qwen3.6-27B`), exporting
  standard `.tgz` LoRA weights (`adapter_model.safetensors`) for offline Kaggle.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from architectures.arch2_split_reflex_planner.config import Arch2Config
from gga_core.dataset import TrajectoryRecord, load_trajectory_jsonl
from training.adaption.config import AdaptionTrainingConfig
from training.adaption.runner import submit_autoscientist_run


@dataclass(frozen=True)
class System1LossBreakdown:
    """Decomposed SFT + spatial grounding L1 loss."""

    total_loss: float
    ce_loss: float
    xy_l1_loss: float
    lambda_xy: float


def compute_system1_loss_numpy(
    action_logits: np.ndarray,
    action_targets: np.ndarray,
    pred_xy: np.ndarray,
    target_xy: np.ndarray,
    *,
    xy_mask: np.ndarray | None = None,
    lambda_xy: float = 2.0,
) -> System1LossBreakdown:
    """Reference NumPy implementation of L_S1 = L_CE(action_tokens) + lambda_xy * L1(xy)."""
    logits = np.asarray(action_logits, dtype=np.float64)
    targets = np.asarray(action_targets, dtype=np.int64)
    shifted = logits - logits.max(axis=-1, keepdims=True)
    log_probs = shifted - np.log(np.exp(shifted).sum(axis=-1, keepdims=True))
    n = targets.shape[0]
    ce = float(-log_probs[np.arange(n), targets].mean()) if n > 0 else 0.0

    p_hat = np.asarray(pred_xy, dtype=np.float64)
    p_star = np.asarray(target_xy, dtype=np.float64)
    l1_per_item = np.abs(p_hat - p_star).mean(axis=-1)
    if xy_mask is not None:
        mask = np.asarray(xy_mask, dtype=np.float64)
        denom = float(mask.sum())
        xy_l1 = float((l1_per_item * mask).sum() / denom) if denom > 0 else 0.0
    else:
        xy_l1 = float(l1_per_item.mean()) if l1_per_item.size > 0 else 0.0

    total = ce + lambda_xy * xy_l1
    return System1LossBreakdown(
        total_loss=total,
        ce_loss=ce,
        xy_l1_loss=xy_l1,
        lambda_xy=lambda_xy,
    )


def summarize_arch2_dataset(records: list[TrajectoryRecord]) -> dict[str, int]:
    steps = 0
    xy_supervised = 0
    dagger_steps = 0
    dpo_pairs_ready = 0
    for rec in records:
        rec.validate_for_training()
        for s in rec.steps:
            steps += 1
            if s.target_xy is not None:
                xy_supervised += 1
            if s.source == "dagger":
                dagger_steps += 1
            if s.metadata.get("student_rejected_action") is not None:
                dpo_pairs_ready += 1
    return {
        "episodes": len(records),
        "total_steps": steps,
        "xy_supervised_steps": xy_supervised,
        "dagger_recovery_steps": dagger_steps,
        "dpo_preference_pairs_ready": dpo_pairs_ready,
    }


def main(argv: list[str] | None = None) -> dict[str, Any]:
    parser = argparse.ArgumentParser(description="Prepare / run Arch 2 training.")
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("architectures/arch2_split_reflex_planner/configs/default.yaml"),
    )
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument(
        "--backend",
        choices=("local", "adaption"),
        default="local",
        help="Training backend: local L4 PyTorch or Adaption Labs AutoScientist.",
    )
    parser.add_argument(
        "--adaption-config",
        type=Path,
        default=Path("training/adaption/configs/arch2_s1_sft.yaml"),
        help="Adaption preset YAML (e.g. arch2_s1_sft.yaml, arch2_s1_dpo.yaml, arch2_s2_coach_sft.yaml).",
    )
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    config = Arch2Config.from_yaml(args.config)
    if args.backend == "adaption":
        adaption_cfg = AdaptionTrainingConfig.from_yaml(args.adaption_config)
        res = submit_autoscientist_run(args.dataset, adaption_cfg, dry_run=args.dry_run)
        return {
            "architecture": "arch2_split_reflex_planner",
            "backend": "adaption",
            "dry_run": res.dry_run,
            "dataset_id": res.dataset_id,
            "run_id": res.run_id,
            "status": res.status,
            "resolved_model": res.resolved_model,
            "training_method": res.training_method,
            "export_summary": res.export_summary.__dict__,
        }

    records = load_trajectory_jsonl(args.dataset, enforce_training_guard=True)
    stats = summarize_arch2_dataset(records)
    summary = {
        "architecture": "arch2_split_reflex_planner",
        "backend": "local",
        "system1_model": config.system1_model_id,
        "system2_model": config.system2_model_id,
        "vram_budget_gb": config.system1_vram_gb + config.system2_vram_gb,
        "dry_run": args.dry_run,
        "dataset": stats,
    }
    if not args.dry_run:
        raise NotImplementedError(
            "Local GPU LoRA fine-tuning of Qwen/Qwen3.5-4B (System 1) requires GPU packages "
            "(`pip install -e .[ml]`). Use `--backend adaption` for Adaption AutoScientist or `--dry-run`."
        )
    return summary


if __name__ == "__main__":
    print(main())
