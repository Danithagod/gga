"""Unit tests for Arch 1, Arch 2, Arch 3 under the official GGA v1.3 contract."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from architectures.arch1_surprise_kv.agent import SurpriseKVAgent
from architectures.arch1_surprise_kv.config import Arch1Config
from architectures.arch1_surprise_kv.kv_cache import BeliefBlock, ThreeBandKVCache
from architectures.arch1_surprise_kv.surprise import compute_cosine_surprise
from architectures.arch2_split_reflex_planner.agent import SplitReflexPlannerAgent
from architectures.arch2_split_reflex_planner.blackboard import SharedBlackboard
from architectures.arch2_split_reflex_planner.config import Arch2Config
from architectures.arch2_split_reflex_planner.rtc_scheduler import RTCScheduler
from architectures.arch2_split_reflex_planner.train import compute_system1_loss_numpy
from architectures.arch3_latent_world_option_critic.agent import LatentOptionCriticAgent
from architectures.arch3_latent_world_option_critic.config import Arch3Config
from architectures.arch3_latent_world_option_critic.heads import Option
from architectures.arch3_latent_world_option_critic.state_bank import (
    BAND_SLICES,
    LatentStateBank,
)
from architectures.arch3_latent_world_option_critic.train import (
    compute_arch3_multitask_loss_numpy,
)
from env.playwright_harness import DeterministicSimHarness
from gga.agent_worker import load_agent as official_load_agent
from gga_core.base import SafeOfficialAgent
from gga_core.official import Agent as OfficialAgentProtocol
from gga_core.protocol_helpers import make_sequence_step, validate_official_action
from gga_core.registry import build_agent, list_architectures
from kaggle.submission_entry import KaggleSubmissionAgent
from scripts.benchmark_architectures import run_all_benchmarks


def test_arch1_deltanet_guard_kv_bounds_and_dual_mode() -> None:
    with pytest.raises(ValueError, match="DeltaNet"):
        Arch1Config(model_id="Qwen/Qwen3.5-4B")

    cfg = Arch1Config.from_yaml(
        Path("architectures/arch1_surprise_kv/configs/default.yaml")
    )
    assert cfg.model_id == "google/gemma-4-E4B-it"

    v = np.array([1.0, 0.0, 0.0], dtype=np.float32)
    assert compute_cosine_surprise(v, v) == pytest.approx(0.0, abs=1e-6)
    assert compute_cosine_surprise(v, -v) == pytest.approx(2.0, abs=1e-6)

    # 3-Band KV cache stays O(1) bounded across 25 frames, safe when `game_id` is omitted
    kv = ThreeBandKVCache(
        band_a_max_tokens=256,
        band_b_max_tokens=128,
        band_c_window_frames=3,
        visual_tokens_per_frame=140,
    )
    kv.reset_episode({"description": "Hidden private game", "controls": "WASD", "width": 1600, "height": 900})
    assert "hidden_game" in kv.band_a_text
    for f in range(25):
        kv.push_visual_frame(frame=f)
        assert kv.total_tokens <= kv.max_token_cap
    assert kv.band_c_frames == (22, 23, 24)
    assert kv.evicted_visual_frames == 22

    kv.overwrite_belief(BeliefBlock(goal="Beat boss", hierarchy=["dodge", "attack"]))
    assert "[GOAL] Beat boss" in kv.band_b_text

    # Agent emits valid official `skip` on tick 0 calibration and Fast Mode actions afterward
    sim = DeterministicSimHarness(max_ticks=10, viewport=(1600, 900))
    obs = sim.reset()
    tools = sim.tools()
    agent = SurpriseKVAgent(config=cfg)
    assert isinstance(agent, OfficialAgentProtocol)

    a0 = validate_official_action(agent.step(obs, tools), obs, tools)
    assert a0.tool == "skip"
    assert agent.recalibration_calls == 1

    obs, _, _, _ = sim.step(a0)
    a1 = validate_official_action(agent.step(obs, tools), obs, tools)
    assert a1.tool != "skip"
    assert agent.fast_mode_calls >= 1


def test_arch2_vram_guard_blackboard_rtc_and_loss() -> None:
    with pytest.raises(ValueError, match="VRAM"):
        Arch2Config(system1_vram_gb=40.0, system2_vram_gb=70.0)

    cfg = Arch2Config.from_yaml(
        Path("architectures/arch2_split_reflex_planner/configs/default.yaml")
    )
    cfg.enable_async_thread = False
    assert cfg.system1_vram_gb + cfg.system2_vram_gb <= 96.0

    bb = SharedBlackboard()
    v0 = bb.read().version
    snap = bb.update(goal="Clear wave 1", target_spec="red turret")
    assert snap.version == v0 + 1

    rtc = RTCScheduler(inference_delay_ticks=1, execution_stride_ticks=2, chunk_horizon_steps=5)
    d0 = rtc.inspect(turn=1, program_left_s=0.0)
    assert d0.should_emit_new_chunk is True
    steps = [make_sequence_step(keys=["ArrowRight"], duration_ms=200) for _ in range(5)]
    a0 = rtc.commit_chunk(turn=1, steps=steps)
    assert a0.tool == "sequence" and len(a0.params["steps"]) == 5  # smooth hold without forced release stutter
    a0_rel = rtc.commit_chunk(turn=1, steps=steps, append_release=True)
    assert a0_rel.tool == "sequence" and len(a0_rel.params["steps"]) == 6  # explicit trailing release step

    d1 = rtc.inspect(turn=2, program_left_s=0.8)
    assert d1.should_emit_new_chunk is False and len(d1.inflight_prefix) == 1

    d2 = rtc.inspect(turn=3, program_left_s=0.6)
    assert d2.should_emit_new_chunk is True

    loss = compute_system1_loss_numpy(
        action_logits=np.array([[2.0, 0.0], [0.0, 2.0]]),
        action_targets=np.array([0, 1]),
        pred_xy=np.array([[0.5, 0.5], [0.2, 0.8]]),
        target_xy=np.array([[0.5, 0.5], [0.4, 0.6]]),
        lambda_xy=2.0,
    )
    assert loss.xy_l1_loss == pytest.approx(0.1)
    assert loss.total_loss == pytest.approx(loss.ce_loss + 2.0 * loss.xy_l1_loss)

    sim = DeterministicSimHarness(max_ticks=12, viewport=(640, 640))
    obs = sim.reset()
    tools = sim.tools()
    agent = SplitReflexPlannerAgent(config=cfg)
    try:
        for _ in range(12):
            act = validate_official_action(agent.step(obs, tools), obs, tools)
            obs, _, _, _ = sim.step(act)
        diag = agent.diagnostics()
        assert diag["rtc_chunks_emitted"] >= 1
        assert diag["system2_updates"] >= 1
    finally:
        agent.close()


def test_arch3_param_budget_16_slots_soft_prompts_and_loss() -> None:
    cfg = Arch3Config.from_yaml(
        Path("architectures/arch3_latent_world_option_critic/configs/default.yaml")
    )
    assert cfg.num_slots == 16
    assert set(BAND_SLICES.keys()) == {
        "phase",
        "progress_hazard",
        "option_router",
        "goal_memory",
    }

    with pytest.raises(ValueError, match="max_trainable_params"):
        Arch3Config(slot_dim=2048, vision_dim=2048, llm_embed_dim=4096, num_layers=3)

    bank = LatentStateBank(config=cfg)
    h1 = bank.update(np.ones((4, cfg.vision_dim), dtype=np.float32))
    assert h1.shape == (16, cfg.slot_dim)
    assert bank.goal_memory_slots(h1).shape == (4, cfg.slot_dim)

    loss = compute_arch3_multitask_loss_numpy(
        phase_logits=np.zeros((2, 5)),
        phase_targets=np.array([0, 1]),
        score_delta_logits=np.zeros((2, 3)),
        score_delta_targets=np.array([1, 2]),
        urgency_preds=np.array([0.5, 0.5]),
        urgency_targets=np.array([0.0, 1.0]),
        option_logits=np.zeros((2, 5)),
        option_targets=np.array([0, 4]),
        action_logits=np.zeros((2, 6)),
        action_targets=np.array([0, 1]),
    )
    assert loss.total_loss > 0.0

    sim = DeterministicSimHarness(max_ticks=10, viewport=(1600, 1000))
    obs = sim.reset()
    tools = sim.tools()
    agent = LatentOptionCriticAgent(config=cfg)
    assert agent.trainable_parameter_count() < cfg.max_trainable_params
    for _ in range(10):
        act = validate_official_action(agent.step(obs, tools), obs, tools)
        obs, _, _, _ = sim.step(act)
    assert agent.last_head_outputs is not None
    assert agent.last_head_outputs.soft_prompts.shape == (4, cfg.llm_embed_dim)
    assert set(agent.option_counts.keys()) == {o.value for o in Option}


def test_persistent_multi_game_reset_relaunch_and_official_loader() -> None:
    # Verify official `gga.agent_worker.load_agent` loads our drop-in `kaggle/agent.py`
    loaded = official_load_agent("kaggle/agent.py")
    assert isinstance(loaded, OfficialAgentProtocol)
    try:
        # Run TWO consecutive games with DIFFERENT viewports + a mid-episode reload on ONE Agent()
        for key in ("arch1", "arch2", "arch3"):
            agent = build_agent(key)
            safe = SafeOfficialAgent(agent, strict_validate=True)
            try:
                sim1 = DeterministicSimHarness(max_ticks=4, viewport=(640, 640))
                obs1 = sim1.reset()
                tools1 = sim1.tools()
                for t in range(3):
                    act = safe.step(obs1, tools1)
                    dropped = [{"tool": act.tool, "code": "reload", "reason": "reload"}] if t == 1 else None
                    obs1, _, _, _ = sim1.step(act, inject_dropped=dropped)
                assert agent.diagnostics()["games_seen"] == 1
                assert agent.diagnostics()["game_restarts"] == 1

                # Game 2 starts at elapsed_s=0.0 with different viewport (1600x900)
                sim2 = DeterministicSimHarness(max_ticks=4, viewport=(1600, 900))
                obs2 = sim2.reset()
                tools2 = sim2.tools()
                act2 = safe.step(obs2, tools2)
                validate_official_action(act2, obs2, tools2)
                assert agent.diagnostics()["games_seen"] == 2
                assert safe.validation_failures == 0
                assert safe.fallback_skips == 0
            finally:
                safe.close()

        # Verify KaggleSubmissionAgent + benchmark across all 3 architectures
        for key in ("arch1", "arch2", "arch3"):
            sub = KaggleSubmissionAgent(arch_key=key)
            try:
                sim = DeterministicSimHarness(max_ticks=3, viewport=(1600, 900))
                obs = sim.reset()
                act = sub.step(obs, sim.tools())
                validate_official_action(act, obs, sim.tools())
                rep = sub.report()
                assert rep["within_startup_cap"] is True
                assert rep["validation_failures"] == 0
            finally:
                sub.close()

        results = run_all_benchmarks(ticks=15, seed=7, viewport=(640, 640))
        assert [s.key for s in list_architectures()] == ["arch1", "arch2", "arch3"]
        assert len(results) == 3
        assert all(r["decisions"] == 15 and r["refusals"] == 0 and r["fallback_skips"] == 0 for r in results)
    finally:
        if hasattr(loaded, "close"):
            loaded.close()
