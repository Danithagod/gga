"""Unit & security tests for Tier-0 perception, AST-hardened 20 Hz sandbox, ViCoR, and APC Supervisor."""

from __future__ import annotations

import time
from typing import Any

import numpy as np
import pytest

from architectures.arch2_split_reflex_planner.agent import SplitReflexPlannerAgent
from architectures.arch2_split_reflex_planner.blackboard import BlackboardSnapshot
from architectures.arch2_split_reflex_planner.config import Arch2Config
from architectures.arch2_split_reflex_planner.system1_reflex import ReflexPrediction
from architectures.arch2_split_reflex_planner.tier0_controller import (
    APCSupervisor,
    ControlMode,
    SandboxedController,
    SandboxSecurityError,
    SandboxTimeoutError,
    validate_controller_ast,
)
from architectures.arch2_split_reflex_planner.tier0_perception import CtlTracker
from gga_core.official import Observation, ToolSpec
from gga_core.protocol_helpers import encode_rgb_to_image_bytes, make_sequence_step


def _make_scene(
    *,
    width: int = 320,
    height: int = 200,
    player_xy: tuple[int, int] = (100, 120),
    gold_xy: tuple[int, int] = (240, 120),
    hud_score_color: tuple[int, int, int] = (240, 240, 240),
    flash: bool = False,
) -> np.ndarray:
    if flash:
        return np.full((height, width, 3), 250, dtype=np.uint8)
    img = np.full((height, width, 3), 18, dtype=np.uint8)
    # Top HUD bar
    img[2:12, 10:80] = hud_score_color
    # Green player square
    px, py = player_xy
    img[max(20, py - 10) : min(height - 16, py + 10), max(4, px - 10) : min(width - 4, px + 10)] = (40, 235, 60)
    # Gold target square
    gx, gy = gold_xy
    img[max(20, gy - 10) : min(height - 16, gy + 10), max(4, gx - 10) : min(width - 4, gx + 10)] = (250, 210, 30)
    return img


def test_ctl_tracker_blobs_ego_discovery_and_hud_heartbeat() -> None:
    tracker = CtlTracker()
    f0 = _make_scene(player_xy=(100, 120), gold_xy=(240, 120), hud_score_color=(240, 240, 240))
    f1 = _make_scene(player_xy=(132, 120), gold_xy=(240, 120), hud_score_color=(50, 250, 80))

    t0 = time.perf_counter()
    tracker.update(f0, viewport=(1600, 1000), elapsed_s=0.2, remaining_s=599.8, last_keys=[])
    tracker.update(f1, viewport=(1600, 1000), elapsed_s=0.4, remaining_s=599.6, last_keys=["ArrowRight"])
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    assert elapsed_ms < 100.0
    assert tracker.hud_changed() is True
    blobs = tracker.blobs()
    assert len(blobs) >= 2
    golds = tracker.find("gold")
    assert len(golds) >= 1
    assert golds[0]["x"] > 650.0
    me = tracker.me()
    assert me is not None
    assert me["vx"] > 50.0  # moved right in response to ArrowRight
    moving = tracker.moving(min_speed=10.0)
    assert len(moving) >= 1


@pytest.mark.parametrize(
    "malicious_code",
    [
        "import os\ndef decide(st, s): return []",
        "from sys import exit\ndef decide(st, s): return []",
        "def decide(st, s):\n    return ().__class__.__bases__[0].__subclasses__()",
        "def decide(st, s):\n    return open('README.md').read()",
        "def decide(st, s):\n    return eval('1+1')",
        "def decide(st, s):\n    return __builtins__['open']('x')",
        "def decide(st, s):\n    return s._t.blobs()",
        "class Evil:\n    pass\ndef decide(st, s): return []",
        "def decide(st, s):\n    try:\n        return []\n    except BaseException:\n        return []",
    ],
)
def test_ast_sandbox_blocks_escapes(malicious_code: str) -> None:
    with pytest.raises(SandboxSecurityError):
        validate_controller_ast(malicious_code)


def test_ast_sandbox_kills_infinite_loop_fast() -> None:
    bad_loop = (
        "def decide(state, s):\n"
        "    x = 0\n"
        "    while True:\n"
        "        x += 1\n"
        "    return [{'keys': ['Space'], 'duration_ms': 200}]\n"
    )
    ctl = SandboxedController(bad_loop, max_loop_iters=1_500, kill_ms=40.0)
    tracker = CtlTracker()
    tracker.update(_make_scene(), viewport=(1600, 1000))
    t0 = time.perf_counter()
    with pytest.raises(SandboxTimeoutError):
        ctl.step_controller(tracker, viewport=(1600, 1000))
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert elapsed_ms < 150.0


def test_apc_flash_auto_resume_and_timeout_rollback() -> None:
    ctl_code = (
        "def extract_state(s):\n"
        "    return {'golds': s.find('gold')}\n"
        "def decide(state, s):\n"
        "    return [{'keys': ['ArrowRight'], 'duration_ms': 200}]\n"
    )
    apc = APCSupervisor(flash_min_s=0.4, flash_max_s=5.0, stall_rollback_ticks=50)
    apc.install_mode("controller", source_code=ctl_code)
    tracker = CtlTracker()
    normal = _make_scene()
    flash = _make_scene(flash=True)

    # Warm up >= 3 active ticks
    for t in range(4):
        tracker.update(normal, viewport=(1600, 1000), elapsed_s=t * 0.2)
        res = apc.step(tracker, viewport=(1600, 1000), now_monotonic=10.0 + t * 0.2)
        assert res["handled"] is True
        assert res["mode"] == "controller"

    # Sudden full-screen flash -> pause without dropping controller
    tracker.update(flash, viewport=(1600, 1000), elapsed_s=1.0)
    res_flash = apc.step(tracker, viewport=(1600, 1000), now_monotonic=11.0)
    assert res_flash["handled"] is True
    assert res_flash["mode"] == "controller_flash_pause"
    assert apc.rollbacks == 0

    # Playfield returns to normal after 1.0 s -> Flash Auto-Resume!
    tracker.update(normal, viewport=(1600, 1000), elapsed_s=2.0)
    tracker.update(normal, viewport=(1600, 1000), elapsed_s=2.2)
    res_resume = apc.step(tracker, viewport=(1600, 1000), now_monotonic=12.0)
    assert res_resume["handled"] is True
    assert res_resume["mode"] == "controller"
    assert apc.flash_resumes == 1

    # Now trigger a flash that persists > 5.0 s -> rollback to actor + wake coach
    tracker.update(flash, viewport=(1600, 1000), elapsed_s=3.0)
    apc.step(tracker, viewport=(1600, 1000), now_monotonic=20.0)
    tracker.update(flash, viewport=(1600, 1000), elapsed_s=9.0)
    res_timeout = apc.step(tracker, viewport=(1600, 1000), now_monotonic=26.5)
    assert res_timeout["handled"] is False
    assert res_timeout["wake_coach"] is True
    assert apc.mode == ControlMode.ACTOR
    assert apc.rollbacks == 1


def test_apc_kpi_ledger_rolls_back_to_healthy_generation() -> None:
    good_code = "def decide(st, s):\n    return [{'keys': ['ArrowRight'], 'duration_ms': 200}]\n"
    crashing_code = "def decide(st, s):\n    return 1 / 0\n"
    apc = APCSupervisor(max_errors_before_rollback=1)
    tracker = CtlTracker()

    kpi1 = apc.install_mode("controller", source_code=good_code)
    assert kpi1 is not None
    # Give gen #1 positive HUD progress so it sits healthy in ledger
    f_a = _make_scene(hud_score_color=(240, 240, 240))
    f_b = _make_scene(hud_score_color=(50, 250, 80))
    f_c = _make_scene(hud_score_color=(250, 80, 50))
    for frame in (f_a, f_b, f_c):
        tracker.update(frame, viewport=(1600, 1000))
        res = apc.step(tracker, viewport=(1600, 1000))
        assert res["handled"] is True
    assert apc.is_climbing() is True

    # Install crashing gen #2 -> must auto-rollback to gen #1!
    kpi2 = apc.install_mode("controller", source_code=crashing_code)
    assert kpi2 is not None and kpi2.gen_id == 2
    res_crash = apc.step(tracker, viewport=(1600, 1000))
    assert res_crash["handled"] is False
    assert res_crash["wake_coach"] is True
    assert apc.rollbacks == 1
    assert apc.active_kpi is not None and apc.active_kpi.gen_id == 1
    assert "gen#1" in apc.kpi_summary_line() and "gen#2" in apc.kpi_summary_line()


class _CountingS1Backend:
    accepts_obs_context = True

    def __init__(self) -> None:
        self.calls: int = 0
        self.last_vicor_guide: str = ""

    def predict_chunk(
        self,
        prev_frame_rgb: np.ndarray | None,
        curr_frame_rgb: np.ndarray,
        blackboard: BlackboardSnapshot,
        inflight_prefix: tuple[dict[str, Any], ...],
        horizon_steps: int,
        viewport: tuple[int, int],
        tools: list[ToolSpec],
        **kwargs: Any,
    ) -> ReflexPrediction:
        del prev_frame_rgb, curr_frame_rgb, blackboard, inflight_prefix, horizon_steps, viewport, tools
        self.calls += 1
        self.last_vicor_guide = str(kwargs.get("vicor_guide") or "")
        return ReflexPrediction(
            target_xy=(0.5, 0.5),
            steps=(make_sequence_step(keys=["Space"], duration_ms=200),),
            thought="s1_fired",
        )


class _ScriptedCoachBackend:
    def __init__(self, patch: dict[str, Any]) -> None:
        self.patch = patch

    def plan_update(
        self,
        info: dict[str, Any],
        frame_rgb: np.ndarray,
        frame_num: int,
        last_action: dict[str, Any],
        current_blackboard: BlackboardSnapshot,
    ) -> dict[str, Any]:
        del info, frame_rgb, frame_num, last_action, current_blackboard
        return dict(self.patch)


def _dummy_obs(rgb: np.ndarray, elapsed_s: float = 0.2) -> Observation:
    return Observation(
        image=encode_rgb_to_image_bytes(rgb),
        elapsed_s=elapsed_s,
        info={"width": 1600, "height": 1000, "remaining_s": 599.0},
        frame=1,
    )


def _dummy_tools() -> list[ToolSpec]:
    return [ToolSpec(name="sequence", description="seq", parameters={})]


def test_arch2_agent_runs_tier0_controller_with_zero_s1_calls() -> None:
    s1 = _CountingS1Backend()
    ctl_code = (
        "def extract_state(s):\n"
        "    return {'golds': s.find('gold')}\n"
        "def decide(state, s):\n"
        "    g = state.get('golds') or []\n"
        "    if g and g[0]['x'] > 500:\n"
        "        return [{'keys': ['ArrowRight'], 'duration_ms': 200}]\n"
        "    return [{'keys': ['ArrowLeft'], 'duration_ms': 200}]\n"
    )
    s2 = _ScriptedCoachBackend(
        {
            "goal": "Track gold via 20 Hz controller",
            "control_mode": "controller",
            "controller_code": ctl_code,
        }
    )
    agent = SplitReflexPlannerAgent(
        config=Arch2Config(enable_async_thread=False, enable_tier0_plant=True),
        system1_backend=s1,
        system2_backend=s2,
    )
    tools = _dummy_tools()
    rgb = _make_scene(player_xy=(80, 120), gold_xy=(260, 120))
    obs = _dummy_obs(rgb, elapsed_s=0.2)
    agent.on_new_game(obs, tools)

    # Run 4 turns -> Coach installs controller on turn 1; Tier-0 handles all chunks -> 0 S1 calls!
    for i in range(4):
        act = agent.step(_dummy_obs(rgb, elapsed_s=0.2 * (i + 1)), tools)
        if act.tool == "sequence":
            assert act.params["steps"][0]["keys"] == ["ArrowRight"]
    assert s1.calls == 0
    diag = agent.diagnostics()
    assert diag["tier0_mode"] == "controller"
    assert diag["tier0_handled_turns"] >= 2
    agent.close()


def test_arch2_agent_catches_unsafe_coach_code_and_supports_vicor() -> None:
    s1 = _CountingS1Backend()
    bad_coach = _ScriptedCoachBackend(
        {
            "goal": "Unsafe code test",
            "control_mode": "controller",
            "controller_code": "import os\ndef decide(st, s): return []",
        }
    )
    agent = SplitReflexPlannerAgent(
        config=Arch2Config(enable_async_thread=False, enable_tier0_plant=True),
        system1_backend=s1,
        system2_backend=bad_coach,
    )
    tools = _dummy_tools()
    rgb = _make_scene()
    obs = _dummy_obs(rgb)
    agent.on_new_game(obs, tools)
    act = agent.step(obs, tools)
    assert act.tool == "sequence"
    assert s1.calls == 1  # safely fell back to S1 actor
    assert any("tier0" in r.lower() or "sandbox" in r.lower() or "unsafe" in r.lower() for r in agent.scratchpad.active_rules())
    agent.close()

    # Now test ViCoR mode: triggers S1 with visual_guide ONLY when should_trigger(s) is True
    s1_v = _CountingS1Backend()
    vicor_coach = _ScriptedCoachBackend(
        {
            "goal": "Wait for gold on right then fire S1",
            "control_mode": "vicor",
            "controller_code": "def should_trigger(s):\n    return len(s.find('gold')) > 0\n",
            "visual_guide": "Click the bright gold orb immediately!",
        }
    )
    agent_v = SplitReflexPlannerAgent(
        config=Arch2Config(enable_async_thread=False, enable_tier0_plant=True),
        system1_backend=s1_v,
        system2_backend=vicor_coach,
    )
    agent_v.on_new_game(obs, tools)
    agent_v.step(obs, tools)
    assert s1_v.calls == 1
    assert "bright gold orb" in s1_v.last_vicor_guide
    assert agent_v.diagnostics()["tier0_vicor_triggers"] == 1
    agent_v.close()
