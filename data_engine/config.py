"""Configuration & cost accounting for the $200 off-peak DeepSeek data engine."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DeepSeekBudgetConfig:
    """Budget slices and off-peak rates for `deepseek-flash` (`DeepSeek-V4.1-Flash-1214`).

    NOTE: You can also run the entire Data Engine (HTML5 factory, Pause-the-Clock
    oracle distillation, and frontier 397B DAgger relabeling) using Adaption Labs
    credits via `training/adaption/config.py` (`qwen4-35b-a3b`,
    `deepseek-v4.1-flash-1017`, `qwen3.5-397b`).
    """

    provider: str = "deepseek"  # "deepseek" | "adaption"
    model_id: str = "deepseek-flash"
    checkpoint_id: str = "DeepSeek-V4.1-Flash-1214"
    context_window_tokens: int = 1_000_000

    # Off-peak USD per 1M tokens
    price_input_per_m: float = 0.15
    price_cache_hit_per_m: float = 0.003
    price_output_per_m: float = 0.60

    # Budget slices (USD — ~$190 active DeepSeek budget)
    budget_factory_usd: float = 25.0
    budget_oracle_distill_usd: float = 110.0
    budget_dagger_usd: float = 55.0

    # Production targets
    target_num_games: int = 150
    target_oracle_tuples_min: int = 50_000
    target_oracle_tuples_max: int = 80_000

    @property
    def total_budget_usd(self) -> float:
        return (
            self.budget_factory_usd
            + self.budget_oracle_distill_usd
            + self.budget_dagger_usd
        )

    def estimate_call_cost_usd(
        self,
        uncached_input_tokens: int,
        cached_input_tokens: int,
        output_tokens: int,
    ) -> float:
        return (
            (uncached_input_tokens / 1_000_000.0) * self.price_input_per_m
            + (cached_input_tokens / 1_000_000.0) * self.price_cache_hit_per_m
            + (output_tokens / 1_000_000.0) * self.price_output_per_m
        )
