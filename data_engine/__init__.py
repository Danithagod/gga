"""DeepSeek $200 data engine (150-game HTML5 factory, oracle distillation, DAgger)."""

from data_engine.config import DeepSeekBudgetConfig
from data_engine.dagger import FailureTrigger, FailureWindow, FailureWindowDetector
from data_engine.game_factory import (
    GameFactoryPlanItem,
    HTMLValidationResult,
    build_genre_factory_plan,
    validate_generated_game_html,
)
from data_engine.oracle_distill import parse_oracle_response_to_step
from data_engine.prompts import (
    ORACLE_SYSTEM_PROMPT,
    build_game_factory_prompt,
    oracle_prefix_sha256,
)

__all__ = [
    "DeepSeekBudgetConfig",
    "FailureTrigger",
    "FailureWindow",
    "FailureWindowDetector",
    "GameFactoryPlanItem",
    "HTMLValidationResult",
    "build_genre_factory_plan",
    "validate_generated_game_html",
    "parse_oracle_response_to_step",
    "ORACLE_SYSTEM_PROMPT",
    "build_game_factory_prompt",
    "oracle_prefix_sha256",
]
