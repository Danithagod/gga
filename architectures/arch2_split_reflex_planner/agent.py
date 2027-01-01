"""Architecture 2 Agent: Split Reflex Actor + Async Action-Chunking Planner (GGA v1.3)."""

from __future__ import annotations

import os
from typing import Any

from architectures.arch2_split_reflex_planner.blackboard import (
    FailureScratchpad,
    SharedBlackboard,
)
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
from architectures.arch2_split_reflex_planner.tier0_controller import (
    APCSupervisor,
    ControlMode,
    SandboxSecurityError,
)
from architectures.arch2_split_reflex_planner.tier0_perception import CtlTracker
from architectures.arch2_split_reflex_planner.vlm_client import (
    OpenAIVLMSystem1Backend,
    OpenAIVLMSystem2Backend,
    VLMHTTPConfig,
)
from gga_core.base import BaseGGAAgent
from gga_core.official import Action, Observation, ToolSpec
from gga_core.protocol_helpers import decode_image_bytes_to_rgb, viewport_of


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
            s1_think = bool(
                self.config.enable_thinking
                or self.config.s1_reasoning_effort not in ("", "off", "none")
            )
            s1_backend = OpenAIVLMSystem1Backend(
                VLMHTTPConfig(
                    base_url=s1_url,
                    model=s1_model,
                    api_key_env=self.config.system1_api_key_env or "GGA_S1_API_KEY",
                    timeout_s=self.config.system1_timeout_s,
                    max_tokens=640 if s1_think else (96 if self.config.s1_output_format == "dsl" else 224),
                    temperature=0.1 if s1_think else 0.0,
                    image_mode=self.config.vlm_image_mode,
                    max_image_dim=self.config.vlm_max_image_dim,
                    enable_visual_overlays=self.config.enable_visual_overlays,
                    output_format=self.config.s1_output_format,
                    reasoning_effort=self.config.s1_reasoning_effort,
                    strict_json_mode=self.config.strict_json_mode,
                    enable_thinking=s1_think,
                    extra_body={} if "adaptionlabs.ai" in s1_url else {"chat_template_kwargs": {"enable_thinking": s1_think}},
                ),
                fallback_backend=LocalMockSystem1Backend(),
            )
            system1_backend = s1_backend
            self._owned_closables.append(s1_backend)

        s2_url = self.config.system2_endpoint or os.environ.get("GGA_S2_BASE_URL")
        s2_think = bool(self.config.s2_reasoning_effort not in ("", "off", "none"))
        if system2_backend is None and s2_url:
            s2_model = os.environ.get("GGA_S2_MODEL") or self.config.system2_model_id
            s2_backend = OpenAIVLMSystem2Backend(
                VLMHTTPConfig(
                    base_url=s2_url,
                    model=s2_model,
                    api_key_env=self.config.system2_api_key_env or "GGA_S2_API_KEY",
                    timeout_s=self.config.system2_timeout_s,
                    max_tokens=1024 if s2_think else 384,
                    temperature=0.1,
                    image_mode="single_image",
                    max_image_dim=self.config.vlm_max_image_dim,
                    reasoning_effort=self.config.s2_reasoning_effort,
                    strict_json_mode=False,
                    enable_thinking=s2_think,
                    extra_body={} if "adaptionlabs.ai" in s2_url else {"chat_template_kwargs": {"enable_thinking": s2_think}},
                ),
                fallback_backend=None,
            )
            system2_backend = s2_backend
            self._owned_closables.append(s2_backend)
        elif system2_backend is None and self.config.self_coach_system2 and isinstance(system1_backend, OpenAIVLMSystem1Backend):
            # Never poison a real VLM with hardcoded LocalMockSystem2Backend ("gold orbs").
            # Reuse the active S1 VLM endpoint as periodic self-coach System 2 when no separate S2 exists.
            s2_backend = OpenAIVLMSystem2Backend(
                VLMHTTPConfig(
                    base_url=system1_backend.config.base_url,
                    model=system1_backend.config.model,
                    api_key=system1_backend.config.api_key,
                    api_key_env=system1_backend.config.api_key_env,
                    timeout_s=max(self.config.system2_timeout_s, system1_backend.config.timeout_s),
                    max_tokens=1024 if s2_think else 384,
                    temperature=0.1,
                    image_mode="single_image",
                    max_image_dim=self.config.vlm_max_image_dim,
                    reasoning_effort=self.config.s2_reasoning_effort,
                    strict_json_mode=False,
                    enable_thinking=s2_think,
                    extra_body={} if "adaptionlabs.ai" in str(system1_backend.config.base_url) else {"chat_template_kwargs": {"enable_thinking": s2_think}},
                ),
                fallback_backend=None,
            )
            system2_backend = s2_backend
            self._owned_closables.append(s2_backend)

        self.blackboard = SharedBlackboard()
        self.scratchpad = FailureScratchpad(max_rules=8, ttl_s=150.0)
        self.tracker = CtlTracker()
        self.apc = APCSupervisor()
        self._last_applied_bb_version: int = 0
        self._last_committed_keys: list[str] = []
        self._tier0_handled_turns: int = 0
        self._vicor_s1_triggers: int = 0
        self._pending_restart_key: str | None = None
        self._pending_restart_turns_left: int = 0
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
        self._last_s2_thumb: Any = None
        self._last_s2_turn: int = 0
        self.system2.start()

    @classmethod
    def from_vlm_endpoints(
        cls,
        *,
        system1_url: str,
        system1_model: str = "Qwen/Qwen3.5-4B",
        system2_url: str | None = None,
        system2_model: str = "Qwen/Qwen4-35B-A3B",
        image_mode: str = "single_image",
        max_image_dim: int = 640,
        enable_visual_overlays: bool = True,
        s1_output_format: str = "json",
        s1_reasoning_effort: str = "off",
        s2_reasoning_effort: str = "off",
        strict_json_mode: bool = False,
        enable_async_thread: bool = True,
        enable_thinking: bool = False,
        self_coach_system2: bool = True,
        enable_tier0_plant: bool = True,
        system1_api_key: str | None = None,
        system2_api_key: str | None = None,
        system1_timeout_s: float = 15.0,
        system2_timeout_s: float = 15.0,
    ) -> SplitReflexPlannerAgent:
        """Convenience constructor wiring live llama.cpp / vLLM / OpenAI endpoints."""
        s1_think = bool(enable_thinking or s1_reasoning_effort not in ("", "off", "none"))
        s2_think = bool(s2_reasoning_effort not in ("", "off", "none"))
        cfg = Arch2Config(
            system1_model_id=system1_model,
            system2_model_id=system2_model,
            enable_async_thread=enable_async_thread,
            vlm_image_mode=image_mode,
            vlm_max_image_dim=max_image_dim,
            enable_visual_overlays=enable_visual_overlays,
            s1_output_format=s1_output_format,
            s1_reasoning_effort=s1_reasoning_effort,
            s2_reasoning_effort=s2_reasoning_effort,
            strict_json_mode=strict_json_mode,
            enable_thinking=s1_think,
            self_coach_system2=self_coach_system2,
            enable_tier0_plant=enable_tier0_plant,
            system1_timeout_s=system1_timeout_s,
            system2_timeout_s=system2_timeout_s,
        )
        s1_key = system1_api_key or os.environ.get("GGA_S1_API_KEY")
        s2_key = system2_api_key or os.environ.get("GGA_S2_API_KEY") or s1_key
        s1 = OpenAIVLMSystem1Backend(
            VLMHTTPConfig(
                base_url=system1_url,
                model=system1_model,
                api_key=s1_key,
                timeout_s=system1_timeout_s,
                max_tokens=640 if s1_think else (96 if s1_output_format == "dsl" else 384),
                temperature=0.1 if s1_think else 0.0,
                image_mode=image_mode,
                max_image_dim=max_image_dim,
                enable_visual_overlays=enable_visual_overlays,
                output_format=s1_output_format,
                reasoning_effort=s1_reasoning_effort,
                strict_json_mode=strict_json_mode,
                enable_thinking=s1_think,
                extra_body={} if "adaptionlabs.ai" in system1_url else {"chat_template_kwargs": {"enable_thinking": s1_think}},
            ),
            fallback_backend=LocalMockSystem1Backend(),
        )
        s2: System2BackendProtocol | None = None
        if system2_url:
            s2 = OpenAIVLMSystem2Backend(
                VLMHTTPConfig(
                    base_url=system2_url,
                    model=system2_model,
                    api_key=s2_key,
                    timeout_s=system2_timeout_s,
                    max_tokens=1024 if s2_think else 384,
                    temperature=0.1,
                    image_mode="single_image",
                    max_image_dim=max_image_dim,
                    reasoning_effort=s2_reasoning_effort,
                    strict_json_mode=False,
                    enable_thinking=s2_think,
                    extra_body={} if "adaptionlabs.ai" in system2_url else {"chat_template_kwargs": {"enable_thinking": s2_think}},
                ),
                fallback_backend=None,
            )
        elif self_coach_system2:
            # Self-coached single-server Arch 2: same local VLM refreshes Blackboard periodically
            s2 = OpenAIVLMSystem2Backend(
                VLMHTTPConfig(
                    base_url=system1_url,
                    model=system1_model,
                    api_key=s1_key,
                    timeout_s=max(system2_timeout_s, system1_timeout_s),
                    max_tokens=1024 if s2_think else 384,
                    temperature=0.1,
                    image_mode="single_image",
                    max_image_dim=max_image_dim,
                    reasoning_effort=s2_reasoning_effort,
                    strict_json_mode=False,
                    enable_thinking=s2_think,
                    extra_body={} if "adaptionlabs.ai" in system1_url else {"chat_template_kwargs": {"enable_thinking": s2_think}},
                ),
                fallback_backend=None,
            )
        agent = cls(config=cfg, system1_backend=s1, system2_backend=s2)
        agent._owned_closables.append(s1)
        if s2 is not None:
            agent._owned_closables.append(s2)
        return agent

    def on_new_game(self, obs: Observation, tools: list[ToolSpec]) -> None:
        del tools
        self.blackboard.reset()
        self.scratchpad.reset()
        self.tracker.reset()
        self.apc.reset()
        self._last_applied_bb_version = 0
        self._last_committed_keys = []
        self.rtc.reset()
        self.system1.reset()
        self.system2.reset_game()
        self._force_splice_next = True
        self._last_s2_thumb = None
        self._last_s2_turn = 0
        self._pending_restart_key = None
        self._pending_restart_turns_left = 0
        self.system2.submit_observation(obs, urgent=True)

    def on_game_restarted(self, obs: Observation, tools: list[ToolSpec]) -> None:
        del tools
        self.tracker.reset()
        self.apc.reset()
        self._last_applied_bb_version = self.blackboard.read().version
        self._last_committed_keys = []
        self.rtc.reset()
        self.system2.bump_scene_epoch()
        self._force_splice_next = True
        self._last_s2_thumb = None
        self._last_s2_turn = 0
        self._pending_restart_key = None
        self._pending_restart_turns_left = 0
        self.system2.submit_observation(obs, urgent=True)

    def _scene_change_metrics(self, obs: Observation) -> tuple[float, float]:
        """Return `(changed_frac, mean_l1)` against the last Coach reference thumbnail."""
        if not obs.image:
            return 0.0, 0.0
        try:
            rgb = decode_image_bytes_to_rgb(obs.image)
            thumb = rgb[::16, ::16, :].astype("float32")
            if self._last_s2_thumb is None or self._last_s2_thumb.shape != thumb.shape:
                self._last_s2_thumb = thumb
                return 1.0, 255.0
            abs_diff = abs(thumb - self._last_s2_thumb)
            mean_l1 = float(abs_diff.mean())
            changed_frac = float((abs_diff.mean(axis=-1) > 12.0).mean())
            return changed_frac, mean_l1
        except Exception:
            return 0.0, 0.0

    def _update_s2_thumb(self, obs: Observation) -> None:
        if not obs.image:
            return
        try:
            rgb = decode_image_bytes_to_rgb(obs.image)
            self._last_s2_thumb = rgb[::16, ::16, :].astype("float32")
        except Exception:
            pass

    def _apply_coach_tier0_update(self, snap: Any) -> None:
        """Install any new Coach-emitted Tier-0 mode/controller safely on the control thread."""
        if not self.config.enable_tier0_plant:
            return
        if snap.version <= self._last_applied_bb_version:
            return
        self._last_applied_bb_version = snap.version
        req_mode = str(getattr(snap, "control_mode", "actor") or "actor").lower()
        req_code = str(getattr(snap, "controller_code", "") or "")
        req_params = snap.controller_params_dict() if hasattr(snap, "controller_params_dict") else {}
        req_vg = str(getattr(snap, "visual_guide", "") or "")
        cur_code = self.apc.active_kpi.source_code if self.apc.active_kpi is not None else ""
        changed = (req_mode != self.apc.mode.value) or (
            req_mode in ("controller", "vicor") and bool(req_code) and req_code != cur_code
        )
        if not changed:
            return
        try:
            self.apc.install_mode(
                req_mode,
                source_code=req_code or None,
                params=req_params,
                visual_guide=req_vg,
            )
        except (SandboxSecurityError, ValueError) as exc:
            self.scratchpad.record_failure(
                "tier0_sandbox",
                f"Rejected unsafe/invalid Tier-0 {req_mode} code: {str(exc)[:90]}",
            )

    def _record_committed_keys(self, steps: tuple[dict[str, Any], ...] | list[dict[str, Any]]) -> None:
        if steps and isinstance(steps[0], dict):
            self._last_committed_keys = [str(k) for k in (steps[0].get("keys") or [])]
        else:
            self._last_committed_keys = []

    def decide(self, obs: Observation, tools: list[ToolSpec]) -> Action:
        vp = viewport_of(obs, tools)
        curr_rgb = decode_image_bytes_to_rgb(obs.image) if obs.image else None
        if curr_rgb is not None and self.config.enable_tier0_plant:
            rem_s = float((obs.info or {}).get("remaining_s", 600.0)) if isinstance(obs.info, dict) else 600.0
            self.tracker.update(
                curr_rgb,
                viewport=vp,
                elapsed_s=float(obs.elapsed_s),
                remaining_s=rem_s,
                last_keys=self._last_committed_keys,
            )

        refused_prev = bool(obs.last_action and obs.last_action.get("ok") is False)
        if refused_prev:
            err_txt = str(obs.last_action.get("error") or "action refused")
            self.scratchpad.record_failure(f"refusal:{err_txt[:32]}", f"Avoid refused action: {err_txt[:90]}")

        # 2-turn restart verification (#769714): wait 2 full turns before blaming a restart key
        if self._pending_restart_key:
            if self.system1._last_changed_frac >= 0.015:
                self._pending_restart_key = None
                self._pending_restart_turns_left = 0
            else:
                self._pending_restart_turns_left -= 1
                if self._pending_restart_turns_left <= 0:
                    self.scratchpad.record_failure(
                        f"start_key:{self._pending_restart_key}",
                        f"Pressing {self._pending_restart_key} to start/restart had no effect after 2 turns",
                    )
                    self._pending_restart_key = None

        # Keep cyclic_loop as a live per-turn hint (passed via system1.loop_detected) rather than
        # polluting the 150s persistent FailureScratchpad after the agent has already broken out.

        cur_snap = self.blackboard.read()
        self._apply_coach_tier0_update(cur_snap)
        menu_goal_active = cur_snap.is_menu_goal()
        stagnant = self.system1.stagnant_turns
        min_gap = 1 if menu_goal_active else 2

        changed_frac, mean_l1 = self._scene_change_metrics(obs)
        thresh_frac = 0.02 if menu_goal_active else 0.08
        thresh_l1 = 2.5 if menu_goal_active else 10.0
        major_scene_cut = (
            changed_frac >= 0.45
            and mean_l1 >= 25.0
            and (self._game_turn - self._last_s2_turn >= 3)
        )
        scene_shifted = (
            (self._game_turn - self._last_s2_turn >= min_gap)
            and (changed_frac >= thresh_frac or mean_l1 >= thresh_l1)
        )
        if scene_shifted:
            self._update_s2_thumb(obs)
        if major_scene_cut:
            self.system2.bump_scene_epoch()
            self._last_s2_turn = self._game_turn

        stuck_needs_coach = (stagnant >= 3 or self.system1.loop_detected or self.system1.is_frozen) and (
            self._game_turn - self._last_s2_turn >= 2
        )

        # Zero-bloat climbing silence (#766900): do not interrupt a healthy climbing Tier-0 controller
        climbing_silent = bool(
            self.config.enable_tier0_plant
            and self.apc.is_climbing()
            and not refused_prev
            and not major_scene_cut
            and not stuck_needs_coach
        )

        active_rules = self.scratchpad.active_rules()
        apc_kpi_line = self.apc.kpi_summary_line() if self.config.enable_tier0_plant else ""
        s2_obs = obs
        if (stagnant >= 2 or active_rules or apc_kpi_line) and isinstance(obs.info, dict):
            s2_info = dict(obs.info)
            if stagnant >= 2:
                s2_info["_stagnant_turns"] = stagnant
            if active_rules:
                s2_info["_failure_rules"] = active_rules
            if apc_kpi_line:
                s2_info["_apc_kpi_line"] = apc_kpi_line
            s2_obs = Observation(
                image=obs.image,
                elapsed_s=obs.elapsed_s,
                info=s2_info,
                frame=obs.frame,
                frames=obs.frames,
                held=obs.held,
                program=obs.program,
                program_left_s=obs.program_left_s,
                last_action=obs.last_action,
            )

        if not climbing_silent:
            urgent_s2 = bool(refused_prev or scene_shifted or stuck_needs_coach)
            self.system2.submit_observation(s2_obs, urgent=urgent_s2)
            if self.config.enable_async_thread and (self._game_turn == 1 or urgent_s2):
                self._last_s2_turn = self._game_turn
            if not self.config.enable_async_thread and (
                self._game_turn == 1
                or scene_shifted
                or refused_prev
                or stuck_needs_coach
                or (self._game_turn - self._last_s2_turn) >= 8
            ):
                if self.system2.step_once_sync():
                    self._last_s2_turn = self._game_turn
                    if self._last_s2_thumb is None:
                        self._update_s2_thumb(obs)
                    self._apply_coach_tier0_update(self.blackboard.read())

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

        # Tier-0 Control Plant (`MODE: controller` / `MODE: vicor`) runs BEFORE S1 VLM (`0 ms` VLM latency!)
        vicor_guide = ""
        if self.config.enable_tier0_plant and self.apc.mode in (ControlMode.CONTROLLER, ControlMode.VICOR):
            tier0_res = self.apc.step(
                self.tracker,
                viewport=vp,
                horizon_steps=self.config.chunk_horizon_steps,
            )
            if tier0_res.get("wake_coach"):
                self.system2.submit_observation(s2_obs, urgent=True)
                if not self.config.enable_async_thread and self.system2.step_once_sync():
                    self._last_s2_turn = self._game_turn
                    self._apply_coach_tier0_update(self.blackboard.read())
            if tier0_res.get("handled"):
                self._tier0_handled_turns += 1
                if curr_rgb is not None:
                    self.system1.observe_external_frame(curr_rgb)
                steps = tuple(tier0_res["steps"])
                self._record_committed_keys(steps)
                return self.rtc.commit_chunk(turn=self._game_turn, steps=steps)
            if tier0_res.get("fire_vicor_s1"):
                self._vicor_s1_triggers += 1
                vicor_guide = str(tier0_res.get("visual_guide") or "")

        snapshot = self.blackboard.read()
        prediction = self.system1.infer(
            obs=obs,
            blackboard=snapshot,
            inflight_prefix=rtc_decision.inflight_prefix,
            tools=tools,
            failure_rules=active_rules,
            vicor_guide=vicor_guide,
        )
        # Arm 2-turn restart verification whenever S1 presses Space/Enter while in a menu/frozen state
        if (menu_goal_active or self.system1.is_frozen) and prediction.steps:
            first_keys = list((prediction.steps[0] or {}).get("keys") or [])
            if len(first_keys) == 1 and first_keys[0] in ("Space", "Enter"):
                self._pending_restart_key = first_keys[0]
                self._pending_restart_turns_left = 2

        self._record_committed_keys(prediction.steps)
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
            "last_thought": getattr(self.system1.last_prediction, "thought", "") or "",
            "rtc_chunks_emitted": self.rtc.chunks_emitted,
            "rtc_skips_emitted": self.rtc.skips_emitted,
            "tier0_enabled": self.config.enable_tier0_plant,
            "tier0_mode": self.apc.mode.value,
            "tier0_handled_turns": self._tier0_handled_turns,
            "tier0_vicor_triggers": self._vicor_s1_triggers,
            "tier0_flash_resumes": self.apc.flash_resumes,
            "tier0_rollbacks": self.apc.rollbacks,
            "tier0_kpi_summary": self.apc.kpi_summary_line(),
        }
        if hasattr(self.system1.backend, "stats"):
            out["s1_vlm_stats"] = self.system1.backend.stats()
        if hasattr(self.system2.backend, "stats"):
            out["s2_vlm_stats"] = self.system2.backend.stats()
        return out
