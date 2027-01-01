"""Tests for disjoint MIT training-game exclusion and Pause-the-Clock Oracle distillation CLI."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from architectures.arch2_split_reflex_planner.agent import SplitReflexPlannerAgent
from architectures.arch2_split_reflex_planner.config import Arch2Config
from eval_games.readers import DomEvalReader
from gga_core.dataset import DataLeakageError
from scripts.import_train_mit_games import is_excluded_by_eval, load_eval_exclusion_sets
from scripts.run_oracle_distill import (
    TrainGameSource,
    collect_oracle_episode,
    run_distillation_pipeline,
)


def test_eval_exclusion_blocks_sealed_repos_and_subgames(tmp_path: Path) -> None:
    eval_dir = tmp_path / "eval_games"
    eval_dir.mkdir()
    (eval_dir / "manifest.json").write_text(
        json.dumps(
            {
                "games": [
                    {"game_id": "eval_ornith15-galaga", "repo": "Kalrkloss/Ornith15-Galaga"},
                    {"game_id": "eval_bytenimble_2048", "repo": "bytenimble/free-html5-games#2048"},
                ]
            }
        ),
        encoding="utf-8",
    )
    ex_repos, ex_slugs = load_eval_exclusion_sets(eval_dir)

    # Exact repo or slug from eval_games -> MUST be blocked
    assert is_excluded_by_eval(
        repo_key="Kalrkloss/Ornith15-Galaga",
        slug="ornith15-galaga",
        excluded_repos=ex_repos,
        excluded_slugs=ex_slugs,
    ) is True
    assert is_excluded_by_eval(
        repo_key="bytenimble/free-html5-games#2048",
        slug="2048",
        excluded_repos=ex_repos,
        excluded_slugs=ex_slugs,
    ) is True

    # Disjoint subgame in same collection -> MUST be allowed!
    assert is_excluded_by_eval(
        repo_key="bytenimble/free-html5-games#snake",
        slug="snake",
        excluded_repos=ex_repos,
        excluded_slugs=ex_slugs,
    ) is False


def test_oracle_distill_blocks_eval_games_and_exports_both_formats(tmp_path: Path) -> None:
    eval_dir = tmp_path / "eval_games"
    eval_dir.mkdir()
    evil_html = eval_dir / "secret_eval.html"
    evil_html.write_text("<html><body>eval</body></html>", encoding="utf-8")

    # Attempting to distill an eval_games path MUST raise ValueError (leakage seal!)
    evil_src = TrainGameSource(
        game_id="secret_eval",
        title="Secret Eval",
        genre="dodging_arcade",
        html_path=evil_html,
        bundle_root=None,
        viewport=(800, 600),
        full_viewport=False,
        description="Eval",
        controls="Keys",
        read_train_state=False,
        logical_path=str(evil_html),
    )
    with pytest.raises(DataLeakageError):
        collect_oracle_episode(
            evil_src,
            episode_idx=0,
            frames_root=tmp_path / "frames",
            ticks=2,
            agent_factory=lambda: SplitReflexPlannerAgent(config=Arch2Config(enable_async_thread=False)),
            eval_root=eval_dir,
        )

    # Real mini train game -> end-to-end Pause-the-Clock distill + Adaption & Unsloth export
    train_dir = tmp_path / "train_games"
    train_dir.mkdir()
    game_html = train_dir / "mini_train.html"
    game_html.write_text(
        """<!doctype html>
<html><body style="margin:0;background:#111;color:#fff">
<div id="pad" style="position:fixed;inset:0;background:#2244aa"></div>
<div id="score" style="position:fixed;top:20px;left:20px;font-size:64px;z-index:10">0</div>
<script>
let sc = 0;
window.addEventListener('pointerdown', () => { sc += 10; document.getElementById('score').textContent = String(sc); });
window.addEventListener('keydown', () => { sc += 5; document.getElementById('score').textContent = String(sc); });
</script>
</body></html>""",
        encoding="utf-8",
    )
    src = TrainGameSource(
        game_id="mini_train_001",
        title="Mini Train",
        genre="dodging_arcade",
        html_path=game_html,
        bundle_root=None,
        viewport=(800, 600),
        full_viewport=False,
        description="Click or press keys to score.",
        controls="Click / Arrow keys",
        read_train_state=False,
        dom_reader=DomEvalReader.from_css_selector("mini_train_001", "#score", floor=0.0, reference=100.0),
        logical_path="train_games/dodging_arcade/mini_train_001.html",
    )
    out_dir = tmp_path / "distill_out"
    summary = run_distillation_pipeline(
        [src],
        out_dir=out_dir,
        agent_factory=lambda: SplitReflexPlannerAgent(
            config=Arch2Config(enable_async_thread=False, enable_tier0_plant=False)
        ),
        ticks=12,
        episodes_per_game=1,
        require_positive_score=False,
        val_fraction=0.0,
        image_mode="single_image",
        output_format="json",
        enable_visual_overlays=True,
        eval_root=eval_dir,
    )

    assert summary["episodes_collected"] == 1
    assert summary["train_rows"] >= 2

    adaption_path = Path(summary["outputs"]["adaption_train"])
    unsloth_path = Path(summary["outputs"]["unsloth_train"])
    assert adaption_path.is_file()
    assert unsloth_path.is_file()

    a_row = json.loads(adaption_path.read_text(encoding="utf-8").splitlines()[0])
    assert a_row["image"].startswith("data:image/jpeg;base64,")
    assert "prompt" in a_row and "completion" in a_row
    comp = json.loads(a_row["completion"])
    assert "steps" in comp and "thought" in comp

    u_row = json.loads(unsloth_path.read_text(encoding="utf-8").splitlines()[0])
    assert "messages" in u_row and [m["role"] for m in u_row["messages"]] == ["system", "user", "assistant"]
