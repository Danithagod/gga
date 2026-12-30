"""Architecture 2 Agent: Split Reflex Actor + Async Action-Chunking Planner (GGA v1.3)."""

from __future__ import annotations

import os
from typing import Any

from architectures.arch2_split_reflex_planner.blackboard import SharedBlackboard
from architectures.arch2_split_reflex_planner.config import Arch2Config
from architectures.arch2_split_reflex_planner.rtc_scheduler import RTCScheduler
from architectures.arch2_split_reflex_planner.system1_reflex import (
    LocalMockSystem1Backend,
    System1BackendProtocol,
    System1ReflexActor,
)
from architectures.arch2_split_reflex_planner.system2_planner import (
    AsyncSystem2Planner,
    LocalMockSystem2Backend,
    System2BackendProtocol,
)
from architectures.arch2_split_reflex_planner.vlm_client import (
    OpenAIVLMSystem1Backend,
    OpenAIVLMSystem2Backend,
    VLMHTTPConfig,
)
from gga_core.base import BaseGGAAgent
from gga_core.official import Action, Observation, ToolSpec


class SplitReflexPlannerAgent(BaseGGAAgent):
    """Architecture 2 persistent multi-game policy: System 1 (5 Hz RTC) + Async System 2."""

    architecture_id = "arch2_split_reflex_planner"

    def __init__(
        self,
        config: Arch2Config | None = None,
        system1_backend: System1BackendProtocol | None = None,
        system2_backend: System2BackendProtocol | None = None,
    ) -> None:
        super().__init__()
        self.config = config or Arch2Config()
        self._owned_closables: list[Any] = []

        s1_url = self.config.system1_endpoint or os.environ.get("GGA_S1_BASE_URL")
        if system1_backend is None and s1_url:
            s1_model = os.environ.get("GGA_S1_MODEL") or self.config.system1_model_id
            s1_backend = OpenAIVLMSystem1Backend(
                VLMHTTPConfig(
                    base_url=s1_url,
                    model=s1_model,
                    api_key_env=self.config.system1_api_key_env or "GGA_S1_API_KEY",
                    timeout_s=self.config.system1_timeout_s,
                    max_tokens=256,
                    temperature=0.0,
                    image_mode=self.config.vlm_image_mode,
                    max_image_dim=self.config.vlm_max_image_dim,
                    extra_body={"chat_template_kwargs": {"enable_thinking": False}},
                ),
                fallback_backend=LocalMockSystem1Backend(),
            )
            system1_backend = s1_backend
            self._owned_closables.append(s1_backend)

        s2_url = self.config.system2_endpoint or os.environ.get("GGA_S2_BASE_URL")
        if system2_backend is None and s2_url:
            s2_model = os.environ.get("GGA_S2_MODEL") or self.config.system2_model_id
            s2_backend = OpenAIVLMSystem2Backend(
                VLMHTTPConfig(
                    base_url=s2_url,
                    model=s2_model,
                    api_key_env=self.config.system2_api_key_env or "GGA_S2_API_KEY",
                    timeout_s=self.config.system2_timeout_s,
                    max_tokens=384,
                    temperature=0.1,
                    image_mode="multi_image",
                    max_image_dim=self.config.vlm_max_image_dim,
                ),
                fallback_backend=LocalMockSystem2Backend(),
            )
            system2_backend = s2_backend
            self._owned_closables.append(s2_backend)

        self.blackboard = SharedBlackboard()
        self.rtc = RTCScheduler(
            inference_delay_ticks=self.config.inference_delay_ticks,
            execution_stride_ticks=self.config.execution_stride_ticks,
            chunk_horizon_steps=self.config.chunk_horizon_steps,
        )
        self.system1 = System1ReflexActor(
            backend=system1_backend,
            horizon_steps=self.config.chunk_horizon_steps,
        )
        self.system2 = AsyncSystem2Planner(
            blackboard=self.blackboard,
            backend=system2_backend,
            period_seconds=self.config.system2_period_seconds,
            enable_thread=self.config.enable_async_thread,
        )
        self._force_splice_next: bool = False
        self.system2.start()

    @classmethod
    def from_vlm_endpoints(
        cls,
        *,
        system1_url: str,
        system1_model: str = "Qwen/Qwen3.5-4B",
        system2_url: str | None = None,
        system2_model: str = "Qwen/Qwen3.6-35B-A3B",
        image_mode: str = "motion_strip",
        enable_async_thread: bool = True,
        system1_api_key: str | None = None,
        system2_api_key: str | None = None,
        system1_timeout_s: float = 2.5,
        system2_timeout_s: float = 12.0,
    ) -> SplitReflexPlannerAgent:
        """Convenience constructor wiring live llama.cpp / vLLM / OpenAI endpoints."""
        cfg = Arch2Config(
            system1_model_id=system1_model,
            system2_model_id=system2_model,
            enable_async_thread=enable_async_thread,
            vlm_image_mode=image_mode,
            system1_timeout_s=system1_timeout_s,
            system2_timeout_s=system2_timeout_s,
        )
        s1 = OpenAIVLMSystem1Backend(
            VLMHTTPConfig(
                base_url=system1_url,
                model=system1_model,
                api_key=system1_api_key,
                timeout_s=system1_timeout_s,
                image_mode=image_mode,
                extra_body={"chat_template_kwargs": {"enable_thinking": False}},
            ),
            fallback_backend=LocalMockSystem1Backend(),
        )
        s2: System2BackendProtocol | None = None
        if system2_url:
            s2 = OpenAIVLMSystem2Backend(
                VLMHTTPConfig(
                    base_url=system2_url,
                    model=system2_model,
                    api_key=system2_api_key,
                    timeout_s=system2_timeout_s,
                    temperature=0.1,
                ),
                fallback_backend=LocalMockSystem2Backend(),
            )
        agent = cls(config=cfg, system1_backend=s1, system2_backend=s2)
        agent._owned_closables.append(s1)
        if s2 is not None:
            agent._owned_closables.append(s2)
        return agent

    def on_new_game(self, obs: Observation, tools: list[ToolSpec]) -> None:
        del tools
        self.blackboard.reset()
        self.rtc.reset()
        self.system1.reset()
        self.system2.reset_game()
        self._force_splice_next = True
        self.system2.submit_observation(obs, urgent=True)

    def on_game_restarted(self, obs: Observation, tools: list[ToolSpec]) -> None:
        del tools
        self.rtc.reset()
        self._force_splice_next = True
        self.system2.submit_observation(obs, urgent=True)

    def decide(self, obs: Observation, tools: list[ToolSpec]) -> Action:
        refused_prev = bool(obs.last_action and obs.last_action.get("ok") is False)
        self.system2.submit_observation(obs, urgent=refused_prev)
        if not self.config.enable_async_thread and (self._game_turn == 1 or self._game_turn % 10 == 0):
            self.system2.step_once_sync()

        force = self._force_splice_next or refused_prev
        self._force_splice_next = False

        rtc_decision = self.rtc.inspect(
            turn=self._game_turn,
            program_left_s=obs.program_left_s,
            official_program=obs.program,
            force_emit=force,
        )
        if not rtc_decision.should_emit_new_chunk:
            return self.rtc.emit_skip(turn=self._game_turn)

        snapshot = self.blackboard.read()
        prediction = self.system1.infer(
            obs=obs,
            blackboard=snapshot,
            inflight_prefix=rtc_decision.inflight_prefix,
            tools=tools,
        )
        return self.rtc.commit_chunk(turn=self._game_turn, steps=prediction.steps)

    def close(self) -> None:
        self.system2.stop()
        for item in self._owned_closables:
            if hasattr(item, "close"):
                try:
                    item.close()
                except Exception:
                    pass
        self._owned_closables.clear()

    def diagnostics(self) -> dict[str, Any]:
        snap = self.blackboard.read()
        out: dict[str, Any] = {
            **super().diagnostics(),
            "system1_model": self.config.system1_model_id,
            "system2_model": self.config.system2_model_id,
            "system1_forward_passes": self.system1.forward_passes,
            "system2_updates": self.system2.updates_completed,
            "system2_stale_dropped": self.system2.stale_updates_dropped,
            "blackboard_version": snap.version,
            "blackboard_goal": snap.goal,
            "rtc_chunks_emitted": self.rtc.chunks_emitted,
            "rtc_skips_emitted": self.rtc.skips_emitted,
        }
        if hasattr(self.system1.backend, "stats"):
            out["s1_vlm_stats"] = self.system1.backend.stats()
        if hasattr(self.system2.backend, "stats"):
            out["s2_vlm_stats"] = self.system2.backend.stats()
        return out
