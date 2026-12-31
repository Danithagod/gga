"""Tests for all P0/P1 harness hardening fixes + live headless Chromium Playwright probes."""

from __future__ import annotations

import base64
import io
import json
import threading
import time
from pathlib import Path

import numpy as np
import pytest

from architectures.arch2_split_reflex_planner.blackboard import SharedBlackboard
from architectures.arch2_split_reflex_planner.rtc_scheduler import RTCScheduler
from architectures.arch2_split_reflex_planner.system2_planner import AsyncSystem2Planner
from data_engine.oracle_distill import filter_trajectories_for_training
from data_engine.prompts import build_game_factory_prompt
from env.playwright_harness import ClockMode, HarnessConfig, PlaywrightGGAHarness
from env.sequence_executor import OfficialSequenceExecutor
from env.train_state import TrainStateValidationError, validate_train_state_payload
from gga_core.base import BaseGGAAgent
from gga_core.dataset import SubgoalNode, TrajectoryRecord, TrajectoryStep
from gga_core.official import Action, Observation
from gga_core.protocol_helpers import (
    Genre,
    Phase,
    denormalize_action_sequence_coords,
    encode_rgb_to_image_bytes,
    normalize_action_sequence_coords,
)
from tools.game_studio.catalog import StudioCatalog
from tools.game_studio.starter_games import NEON_DRIFT_HTML
from tools.game_studio.verifier import playwright_available, run_playwright_qa
from training.adaption.export import (
    PromptLeakageError,
    assert_no_privileged_leak_in_prompt,
    export_sft_jsonl,
    export_sft_train_val_jsonl,
)


def test_train_state_rejects_nan_and_pixel_coords() -> None:
    with pytest.raises(TrainStateValidationError, match="finite"):
        validate_train_state_payload(
            {"score": float("nan"), "delta_score": 0, "phase": "active", "game_over": False}
        )
    with pytest.raises(TrainStateValidationError, match="normalized"):
        validate_train_state_payload(
            {
                "score": 10,
                "delta_score": 10,
                "phase": "active",
                "game_over": False,
                "player_xy": [800, 500],
            }
        )
    ok = validate_train_state_payload(
        {
            "score": 10,
            "delta_score": 5,
            "phase": "active",
            "game_over": False,
            "player_xy": [0.5, 0.68],
            "goal_xy": [0.75, 0.25],
        }
    )
    assert ok.player_xy == (0.5, 0.68)


def test_sequence_executor_enforces_held_state_refusals_and_wheel() -> None:
    ex = OfficialSequenceExecutor(viewport=(1600, 1000))
    # Hold Control down, then try to scroll -> official gga/inputs.py refuses zoom scroll!
    rep1 = ex.submit_and_advance(Action("key_down", {"key": "Control"}))
    assert rep1.ok is True
    assert "Control" in ex.held()["keys"]

    rep_bad = ex.submit_and_advance(Action("scroll", {"x": 800, "y": 500, "dy": 120}))
    assert rep_bad.ok is False
    assert "zoom" in (rep_bad.error or "").lower()

    # Release Control, then scroll succeeds and records wheel impulse in active_states
    ex.submit_and_advance(Action("key_up", {"key": "Control"}))
    rep_ok = ex.submit_and_advance(Action("scroll", {"x": 800, "y": 500, "dy": 120}))
    assert rep_ok.ok is True
    assert any(st.get("wheel") == [0, 120] for st in rep_ok.active_states)


def test_motion_strip_normalized_coords_leak_guard_and_disjoint_split(tmp_path: Path) -> None:
    # Create 2 distinct synthetic frames on disk
    f0 = tmp_path / "f0.jpg"
    f1 = tmp_path / "f1.jpg"
    arr0 = np.full((80, 120, 3), 20, dtype=np.uint8)
    arr1 = np.full((80, 120, 3), 90, dtype=np.uint8)
    f0.write_bytes(encode_rgb_to_image_bytes(arr0))
    f1.write_bytes(encode_rgb_to_image_bytes(arr1))

    # Test coordinate round-trip across variable viewports
    steps_raw = [{"keys": ["Space"], "buttons": ["left"], "x": 800, "y": 500, "duration_ms": 200}]
    normed = normalize_action_sequence_coords(steps_raw, (1600, 1000))
    assert 498 <= normed[0]["x"] <= 502 and 498 <= normed[0]["y"] <= 502
    reprojected = denormalize_action_sequence_coords(normed, (640, 640))
    assert 318 <= reprojected[0]["x"] <= 322 and 318 <= reprojected[0]["y"] <= 322

    # Build 4 games for disjoint train/val split + motion-strip SFT export
    records: list[TrajectoryRecord] = []
    for idx in range(4):
        gid = f"synth_game_{idx:02d}"
        step = TrajectoryStep(
            frame=8,
            elapsed_s=0.4,
            frame_paths=[str(f0), str(f1)],
            phase=Phase.ACTIVE,
            goal="Collect power cells",
            subgoal_hierarchy=[SubgoalNode("track_cell", "active")],
            accomplished=["started"],
            target_xy=(0.5, 0.5),
            action_sequence=steps_raw,
            viewport=(1600, 1000),
            score=20.0,
            delta_score=10.0,
            held={"keys": ["ArrowRight"], "buttons": [], "pointer": [800, 500]},
            inflight_prefix=[{"keys": ["ArrowRight"], "duration_ms": 200}],
            last_action={"tool": "sequence", "ok": True},
            remaining_s=599.6,
        )
        records.append(
            TrajectoryRecord(
                episode_id=f"ep_{idx}",
                game_id=gid,
                game_path=f"train_games/racing/{gid}.html",
                genre=Genre.RACING,
                brief_description="Steer and collect energy cells.",
                brief_controls="Arrow keys + Space.",
                clock_mode="pause_the_clock",
                viewport=(1600, 1000),
                steps=[step],
            )
        )

    out_sft = tmp_path / "sft.jsonl"
    summary = export_sft_jsonl(records, out_sft, arch_target="arch2_s1", image_mode="motion_strip")
    assert summary.image_mode == "motion_strip"
    assert summary.coord_space == "norm_1000"
    row = json.loads(out_sft.read_text(encoding="utf-8").splitlines()[0])
    assert "Currently Held Inputs:" in row["prompt"]
    assert "Inflight Prefix ([0..1000]):" in row["prompt"]
    assert "Last Action Outcome:" in row["prompt"]
    assert "synth_game_" not in row["prompt"]  # Hidden game_id NEVER leaks into prompt!
    # Motion strip JPEG width should be > single frame width (120 * 2 + 2 = 242)
    from PIL import Image

    img_bytes = base64.b64decode(row["image"].split(",", 1)[1])
    with Image.open(io.BytesIO(img_bytes)) as im:
        assert im.width >= 240

    # Disjoint game_id train/val split
    tr_sum, va_sum = export_sft_train_val_jsonl(records, tmp_path / "splits", val_fraction=0.25)
    tr_ids = {json.loads(l)["game_id"] for l in Path(tr_sum.output_path).read_text(encoding="utf-8").splitlines()}
    va_ids = {json.loads(l)["game_id"] for l in Path(va_sum.output_path).read_text(encoding="utf-8").splitlines()}
    assert tr_ids and va_ids and tr_ids.isdisjoint(va_ids)

    # Privileged leak sanitizer catches forbidden tokens & game_id
    with pytest.raises(PromptLeakageError):
        assert_no_privileged_leak_in_prompt("Use window.__TRAIN_STATE__ to win")
    with pytest.raises(PromptLeakageError):
        assert_no_privileged_leak_in_prompt("Playing secret_game_99 now", game_id="secret_game_99")


def test_trajectory_quality_filter_drops_bad_episodes_and_subsamples_idle() -> None:
    def _step(frame: int, score: float, delta: float, phase: Phase = Phase.ACTIVE, key: str = "ArrowRight") -> TrajectoryStep:
        return TrajectoryStep(
            frame=frame,
            elapsed_s=frame / 20.0,
            frame_paths=[],
            phase=phase,
            goal="play",
            subgoal_hierarchy=[],
            accomplished=[],
            target_xy=(0.5, 0.5),
            action_sequence=[{"keys": [key], "duration_ms": 200}],
            score=score,
            delta_score=delta,
        )

    zero_ep = TrajectoryRecord(
        episode_id="bad_zero",
        game_id="g_bad",
        game_path="train_games/racing/g_bad.html",
        genre=Genre.RACING,
        brief_description="d",
        brief_controls="c",
        clock_mode="pause_the_clock",
        steps=[_step(4, 0.0, 0.0), _step(8, 0.0, 0.0)],
    )
    good_steps = [_step(4, 0.0, 0.0, Phase.MENU, "Space")]
    good_steps.extend(_step(8 + i * 4, 10.0, 10.0 if i == 0 else 0.0, Phase.ACTIVE, "ArrowRight") for i in range(12))
    good_ep = TrajectoryRecord(
        episode_id="good_1",
        game_id="g_good",
        game_path="train_games/racing/g_good.html",
        genre=Genre.RACING,
        brief_description="d",
        brief_controls="c",
        clock_mode="pause_the_clock",
        steps=good_steps,
    )

    kept, rep = filter_trajectories_for_training([zero_ep, good_ep], steady_state_keep_stride=4)
    assert rep.episodes_kept == 1
    assert rep.drop_reasons["zero_score_episode"] == 1
    # Kept menu transition + scoring tick + subsampled steady ticks (< raw 13 steps)
    assert len(kept[0].steps) < len(good_steps)
    assert any(s.delta_score == 10.0 for s in kept[0].steps)


def test_arch2_system2_epoch_guard_prevents_cross_game_blackboard_poisoning() -> None:
    bb = SharedBlackboard()
    entered = threading.Event()
    proceed = threading.Event()

    class _SlowBackend:
        def plan_update(self, info, frame_rgb, frame_num, last_action, current_blackboard):
            entered.set()
            proceed.wait(timeout=3.0)
            return {"goal": "STALE_GAME_1_GOAL"}

    planner = AsyncSystem2Planner(bb, backend=_SlowBackend(), enable_thread=False)
    img = encode_rgb_to_image_bytes(np.zeros((32, 32, 3), dtype=np.uint8))
    planner.submit_observation(Observation(image=img, elapsed_s=0.2, info={"description": "Game 1"}, frame=4))

    t = threading.Thread(target=planner.step_once_sync)
    t.start()
    assert entered.wait(timeout=2.0)

    # Game 2 starts BEFORE Game 1's System 2 finishes!
    bb.reset()
    planner.reset_game()
    bb.update(goal="GAME_2_FRESH_GOAL")
    proceed.set()
    t.join(timeout=2.0)

    assert bb.read().goal == "GAME_2_FRESH_GOAL"
    assert planner.stale_updates_dropped == 1


def test_base_agent_detects_new_game_by_brief_signature_and_rtc_hold() -> None:
    class _DummyAgent(BaseGGAAgent):
        def decide(self, obs, tools):
            return Action("skip", {})

    ag = _DummyAgent()
    img = encode_rgb_to_image_bytes(np.zeros((16, 16, 3), dtype=np.uint8))
    ag.step(Observation(image=img, elapsed_s=0.2, info={"description": "Game A", "width": 1600, "height": 1000}, last_action={"tool": "skip"}), [])
    ag.step(Observation(image=img, elapsed_s=0.2, info={"description": "Game B", "width": 640, "height": 640}, last_action={"tool": "skip"}), [])
    assert ag.diagnostics()["games_seen"] == 2

    rtc = RTCScheduler()
    act = rtc.commit_chunk(1, [{"keys": ["ArrowRight"], "duration_ms": 200}])
    # Default append_release=False avoids involuntary hold-release stutter
    assert len(act.params["steps"]) == 1
    assert act.params["steps"][0]["keys"] == ["ArrowRight"]


def test_studio_cross_split_duplicate_guard_delete_and_diversity_prompts(tmp_path: Path) -> None:
    cat = StudioCatalog(
        workspace_dir=tmp_path / "ws",
        train_games_dir=tmp_path / "train_games",
        eval_games_dir=tmp_path / "eval_games",
        seed_starters_if_empty=False,
        include_official_samples=False,
    )
    html = (
        "<!doctype html><html><body><canvas width='640' height='640'></canvas>"
        "<script>window.__TRAIN_STATE__={score:0,delta_score:0,phase:'menu',game_over:false,player_xy:[0.5,0.5],goal_xy:[0.7,0.5],reset:()=>{}};</script>"
        "</body></html>"
    )
    cat.create_game(game_id="human_eval_01", title="Eval 1", genre="racing", html=html, source="human_repo", license_name="MIT", was_llm_modified=False)
    cat.triage("human_eval_01", "approve_eval")

    cat.create_game(game_id="dup_train_01", title="Dup 1", genre="racing", html=html, source="deepseek_factory")
    with pytest.raises(ValueError, match="Cross-split leakage blocked"):
        cat.triage("dup_train_01", "approve_train")

    res = cat.delete_game("dup_train_01")
    assert res["deleted"] == "dup_train_01"
    with pytest.raises(KeyError):
        cat.get_entry("dup_train_01")

    p_div = build_game_factory_prompt(Genre.TOWER_DEFENSE, 3)
    assert "Visual Theme:" in p_div and "Primary Control Modality:" in p_div


@pytest.mark.skipif(not playwright_available(), reason="Playwright not installed")
def test_live_chromium_playwright_4shot_qa_and_lockstep_harness(tmp_path: Path) -> None:
    game_html = tmp_path / "neon_drift_test.html"
    game_html.write_text(NEON_DRIFT_HTML, encoding="utf-8")
    probes_dir = tmp_path / "probes"

    report = run_playwright_qa(game_html, probes_dir, viewport=(1600, 1000), qa_profile="train")
    assert report["mode"] == "playwright_lockstep"
    assert report["passed"] is True, report["checks"]
    for key in (
        "offline_clean",
        "canvas_non_blank",
        "input_responsive",
        "no_debug_text_leak",
        "train_state_valid",
        "idle_score_clean",
        "reset_verified",
    ):
        assert report["checks"][key]["passed"] is True, (key, report["checks"][key])
    for fname in ("probe_0_init.jpg", "probe_1_opened.jpg", "probe_2_active.jpg", "probe_3_reset.jpg"):
        assert (probes_dir / fname).is_file()

    # Also test PlaywrightGGAHarness with LOCKSTEP_JS + loopback HTTP + simulated D2' latency + obs.history
    harness = PlaywrightGGAHarness(
        game_html,
        description="Neon Drift",
        controls="Click or Space to start; Arrow keys to steer.",
        config=HarnessConfig(
            clock_mode=ClockMode.PAUSE_THE_CLOCK,
            viewport=(1600, 1000),
            read_train_state=True,
            simulated_latency_ticks=1,
        ),
    )
    try:
        obs0 = harness.reset()
        assert obs0.frame == 0 and len(obs0.image) > 1000
        obs1, _r1, _d1, info1 = harness.step(Action("press_key", {"key": "Space", "hold_ms": 100}))
        assert obs1.frame == 8  # 1 simulated latency tick (4f) + 1 action tick (4f)
        assert len(obs1.history) >= 1  # Real obs.history populated!
        assert info1["train_state"] is not None
        assert info1["train_state"].phase == Phase.ACTIVE
    finally:
        harness.close()
