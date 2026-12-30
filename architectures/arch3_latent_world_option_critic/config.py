"""Configuration for Architecture 3: Latent Recurrent World-State & Option-Critic."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml


@dataclass
class Arch3Config:
    """Hyperparameters and `< 25M` trainable budget for Architecture 3."""

    # Frozen backbone presets (Apache-2.0 / MIT)
    backbone_model_id: str = "allenai/Molmo2-4B"
    alt_backbone_model_id: str = "Qwen/Qwen3.5-4B"
    decoupled_vision_model_id: str = "microsoft/Florence-2-large"
    decoupled_llm_model_id: str = "Qwen/Qwen3.5-9B"

    # 16-slot latent state bank partitioned into 4 specialized 4-slot bands
    num_slots: int = 16
    slots_per_band: int = 4
    slot_dim: int = 128  # Default CPU/smoke dim; scale to 512 on GPU (<25M params)
    vision_dim: int = 128
    action_embed_dim: int = 32
    llm_embed_dim: int = 256  # Matches frozen LLM hidden size (e.g., 2048/3584 on GPU)
    num_layers: int = 2
    max_trainable_params: int = 25_000_000

    # Option-Critic wake-up control
    replan_urgency_override: float = 0.92
    replan_cooldown_ticks: int = 4

    # Multi-task loss weights: L = L_phase + lambda_p*L_prog + lambda_omega*L_opt + lambda_a*L_act
    lambda_p: float = 1.0
    lambda_omega: float = 1.0
    lambda_a: float = 1.0

    def __post_init__(self) -> None:
        if self.num_slots != 16 or self.slots_per_band != 4:
            raise ValueError(
                "Architecture 3 specifies K=16 slots partitioned into four 4-slot bands."
            )
        if self.num_layers < 1:
            raise ValueError(f"num_layers must be >= 1, got {self.num_layers}")
        est = self.estimated_trainable_params()
        if est >= self.max_trainable_params:
            raise ValueError(
                f"Estimated trainable state-bank params ({est:,}) exceeds "
                f"max_trainable_params ({self.max_trainable_params:,})."
            )

    def estimated_trainable_params(self) -> int:
        """Analytic upper-bound parameter count for 2-layer Gated Cross-Attn/GRU + 4 heads."""
        d = self.slot_dim
        v = self.vision_dim
        a = self.action_embed_dim
        # Input projections (vision + action -> slot_dim) + 16 learned initial slots
        in_proj = (v * d + d) + (a * d + d) + (self.num_slots * d)
        # Per layer: Q, K, V, O attention projections + GRU (3 gates over [d, d])
        per_layer = (4 * d * d + 4 * d) + (3 * (d + d) * d + 3 * d)
        # 4 auxiliary heads + soft-prompt projection (d -> llm_embed_dim)
        heads = (d * 5 + 5) + (d * 4 + 4) + (d * 5 + 5) + (d * self.llm_embed_dim + self.llm_embed_dim)
        return in_proj + self.num_layers * per_layer + heads

    @classmethod
    def from_yaml(cls, path: str | Path) -> Arch3Config:
        raw = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
        return cls(**raw)
