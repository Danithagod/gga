"""Persistent multi-game base agent class implementing official `gga.protocol.Agent`."""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from typing import Any

import numpy as np

from gga_core.official import (
    DECISION_LIMIT_S,
    Action,
    Observation,
    ToolSpec,
    fallback_action,
)
from gga_core.protocol_helpers import validate_official_action

RESTART_DROP_CODES: frozenset[str] = frozenset({"reload", "relaunch"})


class BaseGGAAgent(ABC):
    """Base policy class shared by Arch 1, Arch 2, and Arch 3.

    Matches the exact official Kaggle submission lifecycle:
    - Constructed ONCE (`__init__`) before game 1 starts.
    - Plays all 32 games sequentially via `step(obs, tools) -> Action`.
    - Detects new games (`obs.elapsed_s < last_elapsed` or equal with empty `last_action`)
      and mid-episode reloads/relaunches (`last_action["dropped"]`).
    """

    architecture_id: str = "base"

    def __init__(self) -> None:
        self._last_elapsed_s: float = float("inf")
        self._last_game_signature: tuple[Any, ...] | None = None
        self._game_index: int = 0
        self._game_turn: int = 0
        self._game_restarts: int = 0
        self._total_steps: int = 0

    @staticmethod
    def _game_signature(obs: Observation) -> tuple[Any, ...]:
        info = obs.info or {}
        return (
            info.get("description", ""),
            info.get("controls", ""),
            info.get("width"),
            info.get("height"),
        )

    @staticmethod
    def detect_new_game(
        obs: Observation,
        last_elapsed_s: float,
        last_signature: tuple[Any, ...] | None = None,
    ) -> bool:
        """Official boundary rule + secondary game-brief/viewport signature check."""
        if obs.elapsed_s < last_elapsed_s or (
            obs.elapsed_s == last_elapsed_s and not obs.last_action
        ):
            return True
        if last_signature is not None and BaseGGAAgent._game_signature(obs) != last_signature:
            return True
        return False

    @staticmethod
    def detect_mid_episode_restart(obs: Observation) -> bool:
        dropped = (obs.last_action or {}).get("dropped") or []
        return any(d.get("code") in RESTART_DROP_CODES for d in dropped)

    def step(self, obs: Observation, tools: list[ToolSpec]) -> Action:
        sig = self._game_signature(obs)
        if self.detect_new_game(obs, self._last_elapsed_s, self._last_game_signature):
            self._game_index += 1
            self._game_turn = 0
            self._game_restarts = 0
            self.on_new_game(obs, tools)
        elif self.detect_mid_episode_restart(obs):
            self._game_restarts += 1
            self.on_game_restarted(obs, tools)

        self._last_elapsed_s = obs.elapsed_s
        self._last_game_signature = sig
        self._game_turn += 1
        self._total_steps += 1
        return self.decide(obs, tools)

    def on_new_game(self, obs: Observation, tools: list[ToolSpec]) -> None:
        """Reset per-game episodic state when Kaggle hands over the next game."""
        del obs, tools

    def on_game_restarted(self, obs: Observation, tools: list[ToolSpec]) -> None:
        """React to a mid-episode page `reload` or browser crash `relaunch`."""
        del obs, tools

    @abstractmethod
    def decide(self, obs: Observation, tools: list[ToolSpec]) -> Action:
        """Return one valid official `gga.protocol.Action`."""

    def close(self) -> None:
        """Cleanly shut down background threads, workers, or local model clients."""

    def diagnostics(self) -> dict[str, Any]:
        return {
            "architecture_id": self.architecture_id,
            "games_seen": self._game_index,
            "game_turn": self._game_turn,
            "game_restarts": self._game_restarts,
            "total_steps": self._total_steps,
        }


class SafeOfficialAgent:
    """Enforces official GGA validation + fault-to-`skip` resilience + latency profiling."""

    def __init__(self, agent: BaseGGAAgent, *, strict_validate: bool = True) -> None:
        self.agent = agent
        self.strict_validate = strict_validate
        self.latencies_ms: list[float] = []
        self.fallback_skips: int = 0
        self.validation_failures: int = 0
        self.timeout_warnings: int = 0

    def step(self, obs: Observation, tools: list[ToolSpec]) -> Action:
        t0 = time.perf_counter()
        try:
            action = self.agent.step(obs, tools)
            if not isinstance(action, Action):
                raise TypeError(
                    f"Agent returned {type(action).__name__}, expected gga.protocol.Action"
                )
            if self.strict_validate:
                try:
                    action = validate_official_action(action, obs, tools)
                except Exception:
                    self.validation_failures += 1
                    raise
        except Exception as exc:  # noqa: BLE001 — matches gga_inference_server fallback
            self.fallback_skips += 1
            action = fallback_action(
                {
                    "fallback": f"{type(exc).__name__}: {str(exc)[:180]}",
                    "frame": obs.frame,
                }
            )
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        self.latencies_ms.append(elapsed_ms)
        if elapsed_ms > DECISION_LIMIT_S * 1000.0:
            self.timeout_warnings += 1
        return action

    def close(self) -> None:
        self.agent.close()

    def summary(self) -> dict[str, Any]:
        if self.latencies_ms:
            arr = np.asarray(self.latencies_ms, dtype=np.float64)
            mean_ms = float(arr.mean())
            p95_ms = float(np.percentile(arr, 95))
            max_ms = float(arr.max())
        else:
            mean_ms = p95_ms = max_ms = 0.0
        return {
            "architecture_id": self.agent.architecture_id,
            "decisions": len(self.latencies_ms),
            "fallback_skips": self.fallback_skips,
            "validation_failures": self.validation_failures,
            "timeout_warnings": self.timeout_warnings,
            "mean_latency_ms": round(mean_ms, 3),
            "p95_latency_ms": round(p95_ms, 3),
            "max_latency_ms": round(max_ms, 3),
            "agent_diagnostics": self.agent.diagnostics(),
        }
