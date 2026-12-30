"""Configuration & $1,000 credit planning for Adaption Labs (`docs.adaptionlabs.ai`).

Verified against Adaption documentation (Responses API + AutoScientist):
- Multimodal Responses API models include `qwen4-35b-a3b`, `deepseek-v4.1-flash-1017`,
  `gemma-4-26b-a4b-it`, `gemma-4-31b-it`, `qwen3.5-397b`, and `glm-5.3-flash`.
- AutoScientist supports `training_method="instruction"` (SFT) and
  `training_method="alignment"` (DPO, optionally prefixed by SFT via
  `alignment_dpo_fraction < 1.0`), `warm_start` from prior checkpoints, and
  streaming `.tgz` download of standard Hugging Face LoRA weights
  (`adapter_config.json`, `adapter_model.safetensors`) for offline Kaggle deployment.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml


@dataclass(frozen=True)
class AdaptionModelPricing:
    """Published Responses API credit pricing per 1M tokens (`docs.adaptionlabs.ai`)."""

    model_id: str
    supports_image: bool
    context_tokens: int
    input_per_m: float
    cached_input_per_m: float
    output_per_m: float
    recommended_gga_role: str


ADAPTION_RESPONSES_MODELS: dict[str, AdaptionModelPricing] = {
    "qwen4-35b-a3b": AdaptionModelPricing(
        model_id="qwen4-35b-a3b",
        supports_image=True,
        context_tokens=1_048_576,
        input_per_m=0.06,
        cached_input_per_m=0.003,
        output_per_m=0.36,
        recommended_gga_role="Primary cheap Pause-the-Clock oracle distiller & HTML5 factory ($0.003/M cached)",
    ),
    "deepseek-v4.1-flash-1017": AdaptionModelPricing(
        model_id="deepseek-v4.1-flash-1017",
        supports_image=True,
        context_tokens=1_048_576,
        input_per_m=0.30,
        cached_input_per_m=0.006,
        output_per_m=1.20,
        recommended_gga_role="DeepSeek Vision+Thinking oracle teacher & visual repair via Adaption credits",
    ),
    "gemma-4-26b-a4b-it": AdaptionModelPricing(
        model_id="gemma-4-26b-a4b-it",
        supports_image=True,
        context_tokens=256_000,
        input_per_m=0.077,
        cached_input_per_m=0.043,
        output_per_m=0.26,
        recommended_gga_role="Live remote Arch 2 System 2 during local RTX 2070 (8 GB) prototyping",
    ),
    "gemma-4-31b-it": AdaptionModelPricing(
        model_id="gemma-4-31b-it",
        supports_image=True,
        context_tokens=256_000,
        input_per_m=0.09,
        cached_input_per_m=0.05,
        output_per_m=0.34,
        recommended_gga_role="Dense high-IQ System 2 prototype & visual QA judge",
    ),
    "qwen3.5-397b": AdaptionModelPricing(
        model_id="qwen3.5-397b",
        supports_image=True,
        context_tokens=131_072,
        input_per_m=0.55,
        cached_input_per_m=0.23,
        output_per_m=3.50,
        recommended_gga_role="Frontier 397B VLM teacher for hard DAgger failure windows & puzzle/RTS games",
    ),
    "glm-5.3-flash": AdaptionModelPricing(
        model_id="glm-5.3-flash",
        supports_image=True,
        context_tokens=1_048_576,
        input_per_m=0.15,
        cached_input_per_m=0.03,
        output_per_m=0.50,
        recommended_gga_role="Fast 1M-context visual HTML5 game factory & __TRAIN_STATE__ patching",
    ),
}


@dataclass(frozen=True)
class AdaptionCreditBudgetConfig:
    """Recommended $500 Adaption credit cap (DeepSeek ~$190 handles bulk factory/oracle)."""

    total_credits_usd: float = 500.0
    html5_factory_and_repair_usd: float = 0.0  # Covered by DeepSeek (~$190)
    oracle_distillation_usd: float = 0.0  # Covered by DeepSeek (~$190)
    frontier_dagger_relabeling_usd: float = 50.0  # Selective qwen3.5-397b hard windows
    autoscientist_s1_sft_dpo_usd: float = 250.0  # Qwen3.5-4B SFT + DAgger->DPO
    autoscientist_s2_coach_lora_usd: float = 150.0  # 27B-31B System 2 Coach LoRA
    local_s2_prototyping_reserve_usd: float = 50.0  # Remote gemma-4-26b-a4b-it on RTX 2070

    def __post_init__(self) -> None:
        allocated = (
            self.html5_factory_and_repair_usd
            + self.oracle_distillation_usd
            + self.frontier_dagger_relabeling_usd
            + self.autoscientist_s1_sft_dpo_usd
            + self.autoscientist_s2_coach_lora_usd
            + self.local_s2_prototyping_reserve_usd
        )
        if allocated > self.total_credits_usd + 1e-6:
            raise ValueError(
                f"Allocated credits (${allocated:.2f}) exceed budget (${self.total_credits_usd:.2f})."
            )

    def estimate_responses_cost_usd(
        self,
        model_id: str,
        *,
        uncached_input_tokens: int,
        cached_input_tokens: int,
        output_tokens: int,
    ) -> float:
        if model_id not in ADAPTION_RESPONSES_MODELS:
            known = ", ".join(sorted(ADAPTION_RESPONSES_MODELS))
            raise KeyError(f"Unknown Adaption model '{model_id}'. Known: {known}")
        p = ADAPTION_RESPONSES_MODELS[model_id]
        return (
            (uncached_input_tokens / 1_000_000.0) * p.input_per_m
            + (cached_input_tokens / 1_000_000.0) * p.cached_input_per_m
            + (output_tokens / 1_000_000.0) * p.output_per_m
        )


@dataclass
class AdaptionTrainingConfig:
    """Configuration for an Adaption AutoScientist SFT or SFT->DPO training job."""

    arch_target: str = "arch2_s1"  # "arch2_s1" | "arch2_s2" | "arch1"
    base_model: str = "Qwen/Qwen3.5-4B"
    training_method: str = "instruction"  # "instruction" (SFT) | "alignment" (DPO / SFT->DPO)
    alignment_dpo_fraction: float | None = None  # e.g., 0.5 -> 50% SFT prefix + 50% DPO
    processing_mode: str = "raw"  # "raw" (preserve exact JSON actions) | "adaptive"
    warm_start: str | None = None  # Optional prior AutoScientist run/checkpoint ID
    target_win_rate: float | None = None
    max_iterations: int | None = None
    embed_images_base64: bool = True
    output_dir: str = "checkpoints/adaption"

    # Adaption minimum dataset guidelines from docs.adaptionlabs.ai
    min_recommended_sft_rows: int = 1000
    min_recommended_dpo_pairs: int = 12000

    def __post_init__(self) -> None:
        if self.arch_target not in ("arch2_s1", "arch2_s2", "arch1"):
            raise ValueError(
                f"Unsupported arch_target '{self.arch_target}'. "
                "Use 'arch2_s1', 'arch2_s2', or 'arch1'. "
                "(Arch 3 custom 16-slot PyTorch module requires local L4 training.)"
            )
        if self.training_method not in ("instruction", "alignment"):
            raise ValueError(
                f"training_method must be 'instruction' or 'alignment', got {self.training_method!r}"
            )
        if self.processing_mode not in ("raw", "adaptive"):
            raise ValueError(
                f"processing_mode must be 'raw' or 'adaptive', got {self.processing_mode!r}"
            )
        if self.alignment_dpo_fraction is not None and not (0.0 < self.alignment_dpo_fraction <= 1.0):
            raise ValueError(
                f"alignment_dpo_fraction must lie in (0.0, 1.0], got {self.alignment_dpo_fraction}"
            )

    @classmethod
    def from_yaml(cls, path: str | Path) -> AdaptionTrainingConfig:
        raw = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
        return cls(**raw)
