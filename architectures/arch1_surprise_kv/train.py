"""Training entrypoint for Architecture 1 (Surprise-Gated Streaming KV-Cache).

Supports two training backends:
- `--backend local`: Local L4 PyTorch/PEFT training (fits f_phi + LoRA on gemma-4-E4B-it).
- `--backend adaption`: Adaption Labs AutoScientist SFT / DPO (`training/adaption/`),
  exporting downloadable Hugging Face LoRA weights (`.tgz`) for offline Kaggle use.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from architectures.arch1_surprise_kv.config import Arch1Config
from gga_core.dataset import TrajectoryRecord, load_trajectory_jsonl
from training.adaption.config import AdaptionTrainingConfig
from training.adaption.runner import submit_autoscientist_run


@dataclass(frozen=True)
class Arch1TrainingPlan:
    model_id: str
    num_episodes: int
    num_steps: int
    fast_mode_steps: int
    recalibration_steps: int
    total_kv_token_cap: int


def build_arch1_training_plan(
    records: list[TrajectoryRecord],
    config: Arch1Config,
) -> Arch1TrainingPlan:
    total_steps = 0
    recal_steps = 0
    for rec in records:
        rec.validate_for_training()
        prev_goal = None
        for step in rec.steps:
            total_steps += 1
            if step.goal != prev_goal or step.source == "dagger":
                recal_steps += 1
            prev_goal = step.goal
    return Arch1TrainingPlan(
        model_id=config.model_id,
        num_episodes=len(records),
        num_steps=total_steps,
        fast_mode_steps=total_steps - recal_steps,
        recalibration_steps=recal_steps,
        total_kv_token_cap=config.total_kv_token_cap,
    )


def main(argv: list[str] | None = None) -> dict[str, Any]:
    parser = argparse.ArgumentParser(description="Prepare / run Arch 1 training.")
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("architectures/arch1_surprise_kv/configs/default.yaml"),
    )
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument(
        "--backend",
        choices=("local", "adaption"),
        default="local",
        help="Training backend: local L4 PyTorch or Adaption Labs AutoScientist.",
    )
    parser.add_argument(
        "--adaption-method",
        choices=("instruction", "alignment"),
        default="instruction",
    )
    parser.add_argument("--adaption-output-dir", type=Path, default=Path("checkpoints/adaption/arch1"))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    config = Arch1Config.from_yaml(args.config)
    if args.backend == "adaption":
        adaption_cfg = AdaptionTrainingConfig(
            arch_target="arch1",
            base_model=config.model_id,
            training_method=args.adaption_method,
            output_dir=str(args.adaption_output_dir),
        )
        res = submit_autoscientist_run(args.dataset, adaption_cfg, dry_run=args.dry_run)
        return {
            "architecture": "arch1_surprise_kv",
            "backend": "adaption",
            "dry_run": res.dry_run,
            "status": res.status,
            "resolved_model": res.resolved_model,
            "export_summary": res.export_summary.__dict__,
        }

    records = load_trajectory_jsonl(args.dataset, enforce_training_guard=True)
    plan = build_arch1_training_plan(records, config)
    summary = {
        "architecture": "arch1_surprise_kv",
        "backend": "local",
        "dry_run": args.dry_run,
        "plan": plan.__dict__,
    }
    if not args.dry_run:
        raise NotImplementedError(
            "Full local GPU LoRA training requires torch/peft/transformers (`pip install -e .[ml]`). "
            "Use `--backend adaption` for managed AutoScientist training or `--dry-run` to validate."
        )
    return summary


if __name__ == "__main__":
    print(main())
