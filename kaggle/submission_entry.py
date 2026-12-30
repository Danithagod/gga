"""Kaggle offline submission helper & GGAInferenceServer runner bridge.

Provides:
- `KaggleSubmissionAgent`: wraps `kaggle.agent.Agent` with startup-cap profiling
  against Kaggle's 15-minute first-call readiness window.
- `run_kaggle_inference_server()`: exact `GGAInferenceServer().run()` entrypoint
  matching `generalist-gaming-agent/kaggle_evaluation/gga/gga_inference_server.py`.
"""

from __future__ import annotations

import os
import time
from typing import Any

from gga_core.official import STARTUP_CAP_S, Action, Observation, ToolSpec
from kaggle.agent import Agent


class KaggleSubmissionAgent:
    """Profiled wrapper around the official drop-in `kaggle.agent.Agent`."""

    def __init__(
        self,
        *,
        arch_key: str = "arch2",
        enforce_offline_env: bool = True,
    ) -> None:
        start = time.perf_counter()
        if enforce_offline_env:
            os.environ.setdefault("HF_HUB_OFFLINE", "1")
            os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

        self.arch_key = arch_key
        self.agent = Agent(arch_key=arch_key)
        self.startup_seconds = time.perf_counter() - start
        self.within_startup_cap = self.startup_seconds <= STARTUP_CAP_S

    def step(self, obs: Observation, tools: list[ToolSpec]) -> Action:
        return self.agent.step(obs, tools)

    def close(self) -> None:
        self.agent.close()

    def report(self) -> dict[str, Any]:
        return {
            "startup_seconds": round(self.startup_seconds, 4),
            "within_startup_cap": self.within_startup_cap,
            "offline_env": {
                "HF_HUB_OFFLINE": os.environ.get("HF_HUB_OFFLINE"),
                "TRANSFORMERS_OFFLINE": os.environ.get("TRANSFORMERS_OFFLINE"),
            },
            **self.agent.summary(),
        }


def run_kaggle_inference_server() -> None:
    """Launch Kaggle's official `GGAInferenceServer` (for Kaggle submission notebooks)."""
    from kaggle_evaluation.gga.gga_inference_server import GGAInferenceServer

    server = GGAInferenceServer()
    server.run()
