"""Unit & smoke tests for paired interleaved A/B evaluation (`scripts/paired_eval.py`)."""

from __future__ import annotations

import json
from pathlib import Path

from architectures.arch2_split_reflex_planner.agent import SplitReflexPlannerAgent
from architectures.arch2_split_reflex_planner.config import Arch2Config
from eval_games.readers import DomEvalReader, delete_eval_reader, register_eval_reader
from scripts.paired_eval import ArmConfig, paired_bootstrap_ci, run_paired_ab


def test_paired_bootstrap_ci_promotion_gate() -> None:
    # Clear improvement on every game -> ci_low > 0 -> promote_b=True
    a = [0.10, 0.20, 0.15, 0.05, 0.30, 0.12, 0.08, 0.22]
    b = [0.40, 0.55, 0.35, 0.25, 0.65, 0.42, 0.30, 0.50]
    summary = paired_bootstrap_ci(a, b, confidence=0.90, n_resamples=2_000, seed=7)
    assert summary.n_games == 8
    assert summary.wins_b == 8
    assert summary.ties == 0
    assert summary.losses_b == 0
    assert summary.mean_delta > 0.20
    assert summary.ci_low > 0.0
    assert summary.promote_b is True

    # Identical arms -> ci_low == 0 -> promote_b=False (strictly > 0)
    tie_summary = paired_bootstrap_ci(a, a, confidence=0.90, n_resamples=1_000, seed=7)
    assert tie_summary.ties == 8
    assert tie_summary.ci_low == 0.0
    assert tie_summary.promote_b is False

    # Noisy mixed results spanning 0 -> promote_b=False
    mixed_b = [0.25, 0.05, 0.30, 0.00, 0.15, 0.20, 0.02, 0.35]
    mixed_summary = paired_bootstrap_ci(a, mixed_b, confidence=0.90, n_resamples=2_000, seed=7)
    assert mixed_summary.ci_low <= 0.0
    assert mixed_summary.promote_b is False


def test_run_paired_ab_smoke_with_dom_reader(tmp_path: Path) -> None:
    eval_dir = tmp_path / "eval_games"
    game_dir = eval_dir / "eval_mini_click"
    game_dir.mkdir(parents=True)
    (game_dir / "index.html").write_text(
        """<!doctype html>
<html><body style="margin:0;background:#111;color:#fff;font-family:sans-serif">
<div id="score">0</div>
<button id="btn" style="position:fixed;left:0;top:0;width:100vw;height:100vh;background:#2244aa;color:#fff;font-size:48px">START</button>
<script>
let s = 0;
window.addEventListener('keydown', () => { s += 5; document.getElementById('score').textContent = String(s); });
document.getElementById('btn').addEventListener('click', () => { s += 10; document.getElementById('score').textContent = String(s); });
</script>
</body></html>""",
        encoding="utf-8",
    )
    readers_json = eval_dir / "readers.json"
    register_eval_reader(
        DomEvalReader.from_css_selector("eval_mini_click", "#score", floor=0.0, reference=100.0),
        persist=True,
        readers_json_path=readers_json,
    )
    (eval_dir / "manifest.json").write_text(
        json.dumps(
            {
                "games": [
                    {
                        "game_id": "eval_mini_click",
                        "title": "Mini Click",
                        "genre": "idle_clicker",
                        "entry_rel": "index.html",
                        "viewport": [800, 600],
                        "floor": 0.0,
                        "reference": 100.0,
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    out_json = tmp_path / "paired_report.json"
    report = run_paired_ab(
        ArmConfig(name="mock_a", enable_tier0_plant=False),
        ArmConfig(name="mock_b", enable_tier0_plant=True),
        eval_dir=eval_dir,
        ticks=4,
        clock_mode="pause_the_clock",
        record_video=False,
        out_json=out_json,
        agent_factory=lambda arm: SplitReflexPlannerAgent(
            config=Arch2Config(enable_async_thread=False, enable_tier0_plant=arm.enable_tier0_plant)
        ),
    )
    assert out_json.exists()
    assert len(report["pairs"]) == 1
    pair = report["pairs"][0]
    assert pair["arm_a"]["error"] is None
    assert pair["arm_b"]["error"] is None
    assert pair["arm_a"]["raw_score"] >= 10.0
    assert pair["arm_b"]["raw_score"] >= 10.0
    assert "ci_low" in report["bootstrap"]
    delete_eval_reader("eval_mini_click", readers_json_path=readers_json)
