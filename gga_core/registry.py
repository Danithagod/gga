"""Architecture registry for instantiating persistent official GGA v1.3 agents."""

from __future__ import annotations

import importlib
from dataclasses import dataclass
from typing import Any

from gga_core.base import BaseGGAAgent


@dataclass(frozen=True)
class ArchitectureSpec:
    """Metadata and lazy loader entry for one of the three GGA architectures."""

    key: str
    display_name: str
    folder: str
    agent_module: str
    agent_class: str
    config_module: str
    config_class: str
    recommended_build_order: int
    target_latency_ms: str
    primary_models: tuple[str, ...]
    summary: str


ARCHITECTURE_SPECS: dict[str, ArchitectureSpec] = {
    "arch1": ArchitectureSpec(
        key="arch1",
        display_name="Arch 1: Surprise-Gated Streaming KV-Cache",
        folder="architectures/arch1_surprise_kv",
        agent_module="architectures.arch1_surprise_kv.agent",
        agent_class="SurpriseKVAgent",
        config_module="architectures.arch1_surprise_kv.config",
        config_class="Arch1Config",
        recommended_build_order=2,
        target_latency_ms="50-120 ms (fast) / ~500 ms (replan)",
        primary_models=("google/gemma-4-E4B-it", "openbmb/MiniCPM-o-4_5"),
        summary=(
            "Embedding-space cosine surprise gates an O(1) 3-band KV cache "
            "(pinned brief, in-place structured belief slot, rolling visual window)."
        ),
    ),
    "arch2": ArchitectureSpec(
        key="arch2",
        display_name="Arch 2: Split Reflex Actor + Async Action-Chunking Planner (PACE + RTC)",
        folder="architectures/arch2_split_reflex_planner",
        agent_module="architectures.arch2_split_reflex_planner.agent",
        agent_class="SplitReflexPlannerAgent",
        config_module="architectures.arch2_split_reflex_planner.config",
        config_class="Arch2Config",
        recommended_build_order=1,
        target_latency_ms="30-80 ms constant (non-blocking)",
        primary_models=(
            "Qwen/Qwen3.5-4B (S1)",
            "allenai/Molmo2-4B (S1 alt)",
            "Qwen/Qwen3.6-35B-A3B (S2)",
            "google/gemma-4-26B-A4B-it (S2)",
        ),
        summary=(
            "Decouples a 5 Hz single-pass reflex actor with RTC chunk overlap from an "
            "async 0.2-0.5 Hz strategic coach communicating via a Shared Blackboard."
        ),
    ),
    "arch3": ArchitectureSpec(
        key="arch3",
        display_name="Arch 3: Latent Recurrent World-State & Option-Critic Module",
        folder="architectures/arch3_latent_world_option_critic",
        agent_module="architectures.arch3_latent_world_option_critic.agent",
        agent_class="LatentOptionCriticAgent",
        config_module="architectures.arch3_latent_world_option_critic.config",
        config_class="Arch3Config",
        recommended_build_order=3,
        target_latency_ms="15-60 ms (zero-token reflex)",
        primary_models=(
            "allenai/Molmo2-4B",
            "Qwen/Qwen3.5-4B",
            "microsoft/Florence-2-large + Qwen/Qwen3.5-9B",
        ),
        summary=(
            "Trainable (<25M) 16-slot recurrent latent state bank with 4 specialized "
            "auxiliary bands and an Option-Critic router waking a frozen VLM via soft-prompts."
        ),
    ),
}


def list_architectures() -> list[ArchitectureSpec]:
    return [ARCHITECTURE_SPECS[k] for k in sorted(ARCHITECTURE_SPECS)]


def get_architecture_spec(key: str) -> ArchitectureSpec:
    normalized = key.strip().lower()
    if normalized not in ARCHITECTURE_SPECS:
        valid = ", ".join(sorted(ARCHITECTURE_SPECS))
        raise KeyError(f"Unknown architecture '{key}'. Valid keys: {valid}")
    return ARCHITECTURE_SPECS[normalized]


def build_agent(key: str, config: Any | None = None) -> BaseGGAAgent:
    """Construct a persistent multi-game agent implementing official `step(obs, tools)`."""
    spec = get_architecture_spec(key)
    agent_mod = importlib.import_module(spec.agent_module)
    agent_cls = getattr(agent_mod, spec.agent_class)
    if config is None:
        cfg_mod = importlib.import_module(spec.config_module)
        cfg_cls = getattr(cfg_mod, spec.config_class)
        config = cfg_cls()
    return agent_cls(config=config)
