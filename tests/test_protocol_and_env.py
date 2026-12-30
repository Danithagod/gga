"""Unit tests verifying alignment with official `generalist-gaming-agent/gga/` v1.3."""

from __future__ import annotations

from pathlib import Path

import pytest

import gga
from data_engine.config import DeepSeekBudgetConfig
from data_engine.dagger import FailureTrigger, FailureWindowDetector
from data_engine.game_factory import build_genre_factory_plan, validate_generated_game_html
from data_engine.oracle_distill import parse_oracle_response_to_step
from data_engine.prompts import oracle_prefix_sha256
from env.official_runner import build_official_runner_command, list_official_sample_games
from env.playwright_harness import DeterministicSimHarness
from env.sequence_executor import OfficialSequenceExecutor
from env.train_state import (
    TrainState,
    TrainStateValidationError,
    official_lockstep_init_js,
    validate_train_state_payload,
)
from gga_core.base import BaseGGAAgent, SafeOfficialAgent
from gga_core.dataset import (
    DataLeakageError,
    SubgoalNode,
    TrajectoryRecord,
    TrajectoryStep,
    assert_not_eval_game,
    load_trajectory_jsonl,
    save_trajectory_jsonl,
)
from gga_core.official import (
    API_VERSION,
    OFFICIAL_GGA_ROOT,
    Action,
    Observation,
    ToolSpec,
    aggregate_scores,
    normalize_score,
    validate,
)
from gga_core.protocol_helpers import (
    Genre,
    Phase,
    make_sequence_action,
    make_sequence_step,
    norm_to_pixel,
    pixel_to_norm,
    validate_official_action,
)


def test_official_gga_package_is_not_shadowed() -> None:
    assert API_VERSION == "1.3"
    gga_file = Path(gga.__file__).resolve()
    assert gga_file.parent == (OFFICIAL_GGA_ROOT / "gga").resolve()

    sample_games = list_official_sample_games()
    assert set(sample_games.keys()) == {
        "asteroid_capitalist",
        "blarglike",
        "cavebots",
        "off_line",
    }
    assert sample_games["cavebots"].viewport == (1600, 900)
    assert sample_games["off_line"].viewport == (640, 640)
    assert "__ggaLockstep" in official_lockstep_init_js()

    cmd = build_official_runner_command(agent_path="kaggle/agent.py", game_id="off_line", minutes=1)
    assert "gga.runner" in cmd and "--game" in cmd and "off_line" in cmd


def test_official_sequence_executor_and_variable_viewports() -> None:
    # Variable viewport coordinate round-trip (off_line 640x640 and cavebots 1600x900)
    assert norm_to_pixel(0.5, 0.5, 640, 640) == (320, 320)
    assert norm_to_pixel(1.0, 1.0, 1600, 900) == (1599, 899)
    xn, yn = pixel_to_norm(320, 320, 640, 640)
    assert 0.49 <= xn <= 0.51 and 0.49 <= yn <= 0.51

    # Official validator rejects out-of-viewport pixel coordinates
    with pytest.raises(ValueError):
        validate("click", {"x": 700, "y": 300}, 640, 640)

    exe = OfficialSequenceExecutor(viewport=(640, 640))
    seq = make_sequence_action(
        [
            make_sequence_step(keys=["ArrowRight"], duration_ms=200),
            make_sequence_step(keys=["ArrowRight"], duration_ms=200),
            make_sequence_step(keys=["Space"], duration_ms=200),
        ],
        append_release=True,
    )
    r0 = exe.submit_and_advance(seq)
    assert r0.ok is True
    assert r0.replaced_previous is False
    assert r0.program_left_s > 0.0
    assert "ArrowRight" in r0.active_states[0]["keys"]

    # `skip` lets the running program continue unobstructed
    r1 = exe.submit_and_advance(Action("skip", {}))
    assert r1.ok is True and r1.replaced_previous is False
    assert "ArrowRight" in r1.active_states[0]["keys"]

    # Any non-`skip` replaces the running program immediately
    r2 = exe.submit_and_advance(Action("press_key", {"key": "ArrowLeft", "hold_ms": 200}))
    assert r2.ok is True and r2.replaced_previous is True
    assert "ArrowLeft" in r2.active_states[0]["keys"]


def test_official_scoring_maximize_minimize_and_safe_wrapper() -> None:
    assert normalize_score(50.0, 100.0, "maximize", floor=0.0) == pytest.approx(0.5)
    assert normalize_score(50.0, 25.0, "minimize") == pytest.approx(0.5)
    assert normalize_score(-10.0, 100.0, "maximize") == 0.0
    assert aggregate_scores({"g1": 0.2, "g2": 0.8}) == pytest.approx(0.5)

    class BrokenAgent(BaseGGAAgent):
        architecture_id = "broken"

        def decide(self, obs: Observation, tools: list[ToolSpec]) -> Action:
            raise RuntimeError("boom")

    sim = DeterministicSimHarness(max_ticks=4, viewport=(640, 640))
    obs = sim.reset()
    safe = SafeOfficialAgent(BrokenAgent())
    action = safe.step(obs, sim.tools())
    assert action.tool == "skip"
    assert safe.fallback_skips == 1
    assert "RuntimeError" in action.meta["fallback"]

    # Valid official action passes validate_official_action
    checked = validate_official_action(Action("click", {"x": 320, "y": 320}), obs, sim.tools())
    assert checked.tool == "click"


def test_dataset_roundtrip_and_anti_leakage_guards(tmp_path: Path) -> None:
    with pytest.raises(DataLeakageError):
        assert_not_eval_game(game_path="eval_games/human_puzzle/index.html")
    with pytest.raises(DataLeakageError):
        assert_not_eval_game(
            game_path="generalist-gaming-agent/assets/Racing/off-line/web_build/src/index.html"
        )
    with pytest.raises(DataLeakageError):
        assert_not_eval_game(game_id="off_line")

    rec = TrajectoryRecord(
        episode_id="ep_001",
        game_id="platformer_001",
        game_path="train_games/platformer/platformer_001.html",
        genre=Genre.PLATFORMER,
        brief_description="Jump across platforms.",
        brief_controls="Arrows + Space",
        clock_mode="pause_the_clock",
        viewport=(1600, 1000),
        steps=[
            TrajectoryStep(
                frame=4,
                elapsed_s=0.2,
                frame_paths=["frames/0004.jpg"],
                phase=Phase.ACTIVE,
                goal="Reach flag",
                subgoal_hierarchy=[SubgoalNode("jump_gap", "active")],
                accomplished=["exit_menu"],
                target_xy=(0.75, 0.4),
                action_sequence=[make_sequence_step(keys=["ArrowRight"], duration_ms=200)],
            )
        ],
    )
    out_file = tmp_path / "oracle.jsonl"
    assert save_trajectory_jsonl([rec], out_file) == 1
    loaded = load_trajectory_jsonl(out_file, enforce_training_guard=True)
    assert len(loaded) == 1
    assert loaded[0].steps[0].to_official_action().tool == "sequence"


def test_train_state_and_data_engine_helpers() -> None:
    state = validate_train_state_payload(
        {
            "score": 12.5,
            "delta_score": 2.5,
            "phase": "active",
            "game_over": False,
            "player_xy": [0.2, 0.4],
            "goal_xy": [0.8, 0.5],
        }
    )
    assert state.phase == Phase.ACTIVE

    with pytest.raises(TrainStateValidationError):
        validate_train_state_payload({"score": 1.0})

    budget = DeepSeekBudgetConfig()
    assert budget.total_budget_usd == pytest.approx(190.0)
    assert len(oracle_prefix_sha256()) == 64

    plan = build_genre_factory_plan(total_games=150)
    assert len(plan) == 150 and len({item.genre for item in plan}) == 10

    good_html = """<!doctype html><html><body><canvas id="c"></canvas><script>
    window.__TRAIN_STATE__ = {score: 0, delta_score: 0, phase: 'menu', game_over: false, reset: () => {}};
    </script></body></html>"""
    assert validate_generated_game_html(good_html).passed is True

    bad_html = '<html><body><script src="https://cdn.example.com/lib.js"></script></body></html>'
    assert validate_generated_game_html(bad_html).passed is False

    # Oracle parser validates official GGA v1.3 sequence step dicts
    step = parse_oracle_response_to_step(
        '{"phase":"active","goal":"collect","subgoal_hierarchy":[],"accomplished":[],'
        '"target_xy":[0.4,0.6],"urgency":0.7,"option_label":"track_collect",'
        '"action_sequence":[{"keys":["ArrowRight"],"buttons":[],"duration_ms":200}]}',
        frame=12,
        elapsed_s=0.6,
        frame_paths=["f12.jpg"],
        viewport=(1600, 1000),
    )
    assert step.target_xy == (0.4, 0.6)
    assert step.action_sequence[0]["keys"] == ["ArrowRight"]

    detector = FailureWindowDetector(stagnation_ticks=3, menu_trap_ticks=2, pre_window_ticks=2)
    assert detector.observe(0, TrainState(0, 0, Phase.MENU, False)) is None
    w_menu = detector.observe(1, TrainState(0, 0, Phase.MENU, False))
    assert w_menu is not None and w_menu.trigger == FailureTrigger.MENU_TRAP
    w_death = detector.observe(2, TrainState(0, 0, Phase.GAME_OVER, True))
    assert w_death is not None and w_death.trigger == FailureTrigger.DEATH
