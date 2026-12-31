"""Configuration for Architecture 2: Split Reflex Actor + Async Planner (PACE + RTC)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml


@dataclass
class Arch2Config:
    """Hyperparameters and 96 GB RTX Pro 6000 VRAM budget for Architecture 2."""

    # System 1 — Single-Pass Reflex Actor (5 Hz, 30-80 ms, ~8-12 GB VRAM)
    system1_model_id: str = "Qwen/Qwen3.5-4B"
    system1_alt_model_id: str = "allenai/Molmo2-4B"
    system1_vram_gb: float = 12.0

    # System 2 — Async Strategic Coach (0.2-0.5 Hz, ~22-60 GB VRAM)
    system2_model_id: str = "Qwen/Qwen4-35B-A3B"
    system2_alt_model_id: str = "Qwen/Qwen3.6-35B-A3B"
    system2_dense_alt_model_id: str = "google/gemma-4-26B-A4B-it"
    system2_vram_gb: float = 48.0
    max_total_vram_gb: float = 96.0  # Kaggle NVIDIA RTX Pro 6000

    # Async System 2 cadence
    system2_hz: float = 0.33  # 0.2 - 0.5 Hz (every ~2-5 s)
    enable_async_thread: bool = True

    # Real-Time Action Chunking (RTC) overlap parameters
    inference_delay_ticks: int = 1  # d in {1, 2}
    execution_stride_ticks: int = 2  # s >= d
    chunk_horizon_steps: int = 5  # H timed steps (e.g., 5 * 200 ms = 1000 ms)

    # SFT + DAgger training loss weight: L_S1 = L_CE + lambda_xy * ||p_hat - p*||_1
    lambda_xy: float = 2.0

    # Optional live OpenAI-compatible HTTP VLM endpoints (llama.cpp / vLLM / Ollama / remote)
    system1_endpoint: str | None = None
    system2_endpoint: str | None = None
    system1_api_key_env: str | None = None
    system2_api_key_env: str | None = None
    system1_timeout_s: float = 2.5
    system2_timeout_s: float = 12.0
    # Decoupled Grounding (arXiv:2612.33907): S1 defaults to single_image (+ visual overlays);
    # S2 Coach receives a 4-frame white-gutter contact sheet.
    vlm_image_mode: str = "single_image"  # "single_image" | "multi_image" | "motion_strip"
    vlm_max_image_dim: int = 640
    enable_visual_overlays: bool = True
    s1_output_format: str = "json"  # "json" | "dsl" (terse 1-line DSL cuts decode tokens 3-5x)
    s1_reasoning_effort: str = "off"  # "off" | "low" | "medium" | "high"
    s2_reasoning_effort: str = "off"  # "off" | "low" | "medium" | "high"
    strict_json_mode: bool = False  # False avoids vLLM #78399 llguidance+MTP bitmask bugs
    enable_thinking: bool = False
    self_coach_system2: bool = True
    enable_tier0_plant: bool = True  # Tier-0 <5 ms CPU perception + AST-sandboxed 20 Hz controller / ViCoR / APC

    def __post_init__(self) -> None:
        if self.inference_delay_ticks not in (1, 2):
            raise ValueError(
                f"inference_delay_ticks (d) must be 1 or 2, got {self.inference_delay_ticks}"
            )
        if self.execution_stride_ticks < self.inference_delay_ticks:
            raise ValueError(
                f"execution_stride_ticks (s={self.execution_stride_ticks}) must be >= "
                f"inference_delay_ticks (d={self.inference_delay_ticks})."
            )
        if self.chunk_horizon_steps < self.execution_stride_ticks + 1:
            raise ValueError(
                "chunk_horizon_steps (H) must exceed execution_stride_ticks (s) for RTC overlap."
            )
        if not (0.1 <= self.system2_hz <= 2.0):
            raise ValueError(f"system2_hz out of range: {self.system2_hz}")
        if self.system1_vram_gb + self.system2_vram_gb > self.max_total_vram_gb:
            raise ValueError(
                f"VRAM allocation ({self.system1_vram_gb + self.system2_vram_gb:.1f} GB) "
                f"exceeds hardware cap ({self.max_total_vram_gb:.1f} GB)."
            )

    @property
    def system2_period_seconds(self) -> float:
        return 1.0 / self.system2_hz

    @classmethod
    def from_yaml(cls, path: str | Path) -> Arch2Config:
        raw = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
        return cls(**raw)
