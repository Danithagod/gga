"""Configuration for Architecture 1: Surprise-Gated Streaming KV-Cache."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

# Models whose hybrid recurrent Gated DeltaNet layers break manual attention KV-band surgery.
_UNSUPPORTED_KV_SURGERY_SUBSTRINGS: tuple[str, ...] = ("qwen3.5", "qwen3_5", "deltanet")


@dataclass
class Arch1Config:
    """Hyperparameters for Surprise-Gated 3-Band Streaming KV-Cache."""

    # Model selection (Apache-2.0)
    model_id: str = "google/gemma-4-E4B-it"
    alt_model_id: str = "openbmb/MiniCPM-o-4_5"
    quantization: str = "4bit"  # "4bit" (~5 GB) | "bf16" (~10 GB)
    enforce_standard_attention_kv: bool = True

    # Embedding & cosine surprise gating
    embedding_dim: int = 128
    predictor_type: str = "linear"  # "linear" | "ema"
    ema_alpha: float = 0.35
    surprise_threshold: float = 0.18  # tau in [0, 2]
    min_recalibration_cooldown_ticks: int = 2

    # 3-Band Bounded KV-Cache budgets (O(1) memory)
    band_a_max_tokens: int = 256  # Pinned sinks + game brief (never evicted)
    band_b_max_tokens: int = 128  # Structured state slot (overwritten in-place)
    band_c_window_frames: int = 3  # Rolling visual window W in {2, 3, 4}
    visual_tokens_per_frame: int = 140  # Gemma-4 configurable 70-140 tokens/frame

    # Dual-mode decoding limits
    fast_mode_think_tokens: int = 0
    fast_mode_sequence_steps: int = 3
    recalibration_think_cap_tokens: int = 96

    def __post_init__(self) -> None:
        if not (2 <= self.band_c_window_frames <= 4):
            raise ValueError(
                f"band_c_window_frames (W) must be in {{2, 3, 4}}, got {self.band_c_window_frames}"
            )
        if not (0.0 <= self.surprise_threshold <= 2.0):
            raise ValueError(
                f"surprise_threshold must be in [0.0, 2.0], got {self.surprise_threshold}"
            )
        if self.recalibration_think_cap_tokens > 96:
            raise ValueError(
                "recalibration_think_cap_tokens should stay <= 96 to preserve 5 Hz responsiveness."
            )
        if self.enforce_standard_attention_kv:
            lower = self.model_id.lower()
            for bad in _UNSUPPORTED_KV_SURGERY_SUBSTRINGS:
                if bad in lower:
                    raise ValueError(
                        f"Model '{self.model_id}' is incompatible with manual 3-band KV-cache "
                        "eviction (recurrent Gated DeltaNet layers). Use google/gemma-4-E4B-it "
                        "or openbmb/MiniCPM-o-4_5 instead."
                    )

    @property
    def total_kv_token_cap(self) -> int:
        return (
            self.band_a_max_tokens
            + self.band_b_max_tokens
            + self.band_c_window_frames * self.visual_tokens_per_frame
        )

    @classmethod
    def from_yaml(cls, path: str | Path) -> Arch1Config:
        raw = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
        return cls(**raw)
