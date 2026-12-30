"""Multi-task distillation loss & training runner for Architecture 3.

Training objective over trainable recurrent state bank parameters psi (<25M):
    L(psi) = L_CE(y_hat_phase, y*_phase)
           + lambda_p * L_prog(y_hat_prog, y*_prog)
           + lambda_omega * L_CE(pi_Omega, omega*)
           + lambda_a * L_act

Backend note:
- The custom 16-slot `<25M` PyTorch `LatentWorldStateModule` + `inputs_embeds`
  surgery requires `--backend local` (runs cleanly on your 24 GB L4).
- Adaption Labs can still supply oracle/DAgger trajectories or fine-tune the
  frozen wake-up VLM separately via `training/adaption/`.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from architectures.arch3_latent_world_option_critic.config import Arch3Config
from gga_core.dataset import TrajectoryRecord, load_trajectory_jsonl


@dataclass(frozen=True)
class Arch3LossBreakdown:
    total_loss: float
    phase_ce: float
    progress_loss: float
    option_ce: float
    action_ce: float


def _cross_entropy(logits: np.ndarray, targets: np.ndarray) -> float:
    x = np.asarray(logits, dtype=np.float64)
    y = np.asarray(targets, dtype=np.int64)
    if y.size == 0:
        return 0.0
    shifted = x - x.max(axis=-1, keepdims=True)
    log_probs = shifted - np.log(np.exp(shifted).sum(axis=-1, keepdims=True))
    return float(-log_probs[np.arange(y.shape[0]), y].mean())


def compute_arch3_multitask_loss_numpy(
    phase_logits: np.ndarray,
    phase_targets: np.ndarray,
    score_delta_logits: np.ndarray,
    score_delta_targets: np.ndarray,
    urgency_preds: np.ndarray,
    urgency_targets: np.ndarray,
    option_logits: np.ndarray,
    option_targets: np.ndarray,
    action_logits: np.ndarray,
    action_targets: np.ndarray,
    *,
    lambda_p: float = 1.0,
    lambda_omega: float = 1.0,
    lambda_a: float = 1.0,
) -> Arch3LossBreakdown:
    l_phase = _cross_entropy(phase_logits, phase_targets)
    l_delta = _cross_entropy(score_delta_logits, score_delta_targets)
    u_pred = np.asarray(urgency_preds, dtype=np.float64)
    u_true = np.asarray(urgency_targets, dtype=np.float64)
    l_urgency = float(np.mean((u_pred - u_true) ** 2)) if u_pred.size > 0 else 0.0
    l_prog = l_delta + l_urgency
    l_opt = _cross_entropy(option_logits, option_targets)
    l_act = _cross_entropy(action_logits, action_targets)
    total = l_phase + lambda_p * l_prog + lambda_omega * l_opt + lambda_a * l_act
    return Arch3LossBreakdown(
        total_loss=total,
        phase_ce=l_phase,
        progress_loss=l_prog,
        option_ce=l_opt,
        action_ce=l_act,
    )


def summarize_arch3_dataset(records: list[TrajectoryRecord]) -> dict[str, Any]:
    phase_counts: dict[str, int] = {}
    option_counts: dict[str, int] = {}
    total_steps = 0
    for rec in records:
        rec.validate_for_training()
        for s in rec.steps:
            total_steps += 1
            phase_counts[s.phase.value] = phase_counts.get(s.phase.value, 0) + 1
            option_counts[s.option_label] = option_counts.get(s.option_label, 0) + 1
    return {
        "episodes": len(records),
        "total_steps": total_steps,
        "phase_counts": phase_counts,
        "option_counts": option_counts,
    }


def main(argv: list[str] | None = None) -> dict[str, Any]:
    parser = argparse.ArgumentParser(description="Prepare / run Arch 3 training.")
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("architectures/arch3_latent_world_option_critic/configs/default.yaml"),
    )
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument(
        "--backend",
        choices=("local", "adaption"),
        default="local",
        help="Arch 3 custom 16-slot state bank requires `--backend local`.",
    )
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    if args.backend == "adaption":
        raise ValueError(
            "Arch 3's custom <25M 16-slot LatentWorldStateModule + `inputs_embeds` surgery "
            "cannot be trained via Adaption AutoScientist's standard LoRA loop. Use `--backend local` "
            "on your 24 GB L4 (and use Adaption Responses API / AutoScientist only for oracle data "
            "or the wake-up VLM)."
        )

    config = Arch3Config.from_yaml(args.config)
    records = load_trajectory_jsonl(args.dataset, enforce_training_guard=True)
    summary = {
        "architecture": "arch3_latent_world_option_critic",
        "backend": "local",
        "backbone_model": config.backbone_model_id,
        "estimated_trainable_params": config.estimated_trainable_params(),
        "dry_run": args.dry_run,
        "dataset": summarize_arch3_dataset(records),
    }
    if not args.dry_run:
        raise NotImplementedError(
            "Joint PyTorch training of the 16-slot LatentWorldStateModule requires "
            "GPU packages (`pip install -e .[ml]`). Run with `--dry-run` to verify."
        )
    return summary


if __name__ == "__main__":
    print(main())
