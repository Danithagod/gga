"""Turnkey Pause-the-Clock Oracle Distillation CLI -> Adaption & Unsloth SFT JSONL.

Runs a strong teacher VLM (e.g., Colab G4 `Qwen/Qwen4-35B-A3B-FP8` with
`--teacher-reasoning high` or DeepSeek/GUI-Owl) in **Pause-the-Clock** mode across
approved `train_games/` (Studio catalog `status='train'` + optional disjoint
`train_games/mit_human/`), strictly blocking any `eval_games/` path, then:
1. Captures real JPEG frames + `[0..1000]` normalized teacher actions + thoughts.
2. Filters out zero-score / menu-trapped / high-refusal episodes and subsamples
   redundant steady-state holds via `filter_trajectories_for_training()`.
3. Exports **strictly `game_id`-disjoint** train/val splits in BOTH formats:
   - Adaption multimodal SFT (`arch2_s1_train.jsonl`, `arch2_s1_val.jsonl`)
   - Unsloth OpenAI `messages` (`arch2_s1_unsloth_train.jsonl`, `arch2_s1_unsloth_val.jsonl`)
     ready to drop straight into Colab Cell 6 for BF16 LoRA SFT + 16-bit merge!

Usage (Colab G4 teacher -> Training Run #1 dataset):
    python scripts/run_oracle_distill.py \
      --teacher-url https://<colab>.trycloudflare.com/v1 \
      --teacher-model Qwen/Qwen4-35B-A3B-FP8 \
      --teacher-api-key gga-... \
      --teacher-reasoning low \
      --ticks 40 --episodes-per-game 2 \
      --out-dir studio_workspace/distill_run1
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from architectures.arch2_split_reflex_planner.agent import SplitReflexPlannerAgent  # noqa: E402
from architectures.arch2_split_reflex_planner.config import Arch2Config  # noqa: E402
from data_engine.oracle_distill import filter_trajectories_for_training  # noqa: E402
from env.playwright_harness import ClockMode, HarnessConfig, PlaywrightGGAHarness  # noqa: E402
from eval_games.readers import DomEvalReader  # noqa: E402
from gga_core.base import SafeOfficialAgent  # noqa: E402
from gga_core.dataset import (  # noqa: E402
    SubgoalNode,
    TrajectoryRecord,
    TrajectoryStep,
    assert_not_eval_game,
)
from gga_core.protocol_helpers import Genre, Phase  # noqa: E402
from tools.game_studio.catalog import StudioCatalog, sanitize_public_brief_text  # noqa: E402
from training.adaption.export import (  # noqa: E402
    export_sft_jsonl,
    export_unsloth_messages_jsonl,
    split_records_by_game_id,
)


@dataclass(frozen=True)
class TrainGameSource:
    """One verified training game entry (either Studio synthetic or disjoint MIT human)."""

    game_id: str
    title: str
    genre: str
    html_path: Path
    bundle_root: Path | None
    viewport: tuple[int, int]
    full_viewport: bool
    description: str
    controls: str
    read_train_state: bool
    dom_reader: DomEvalReader | None = None
    logical_path: str = ""


def discover_training_games(
    *,
    include_studio: bool = True,
    include_mit_human: bool = True,
    mit_manifest_path: Path = Path("train_games/mit_human/manifest.json"),
    only_game_ids: list[str] | None = None,
    max_games: int = 60,
    eval_root: Path = Path("eval_games"),
) -> list[TrainGameSource]:
    """Collect verified non-eval training games from Studio (`status='train'`) & disjoint MIT dir."""
    sources: list[TrainGameSource] = []
    seen: set[str] = set()
    wanted = set(only_game_ids) if only_game_ids else None

    if include_studio:
        cat = StudioCatalog()
        for e in cat.list_entries():
            if e.read_only or e.status not in ("train", "qa_pass"):
                continue
            if "broken_repair_test" in e.game_id:
                continue
            if wanted is not None and e.game_id not in wanted:
                continue
            html_path, serve_root = cat.entry_file_path(e.game_id)
            assert_not_eval_game(html_path, eval_root=eval_root)
            sources.append(
                TrainGameSource(
                    game_id=e.game_id,
                    title=e.title,
                    genre=e.genre,
                    html_path=html_path,
                    bundle_root=serve_root if e.is_bundle else None,
                    viewport=(int(e.viewport[0]), int(e.viewport[1])),
                    full_viewport=bool(e.full_viewport),
                    description=sanitize_public_brief_text(e.description or e.title),
                    controls=sanitize_public_brief_text(e.controls or "Arrow keys / WASD / Space / Mouse."),
                    read_train_state=True,
                    dom_reader=None,
                    logical_path=f"train_games/{e.genre}/{e.game_id}.html",
                )
            )
            seen.add(e.game_id)

    if include_mit_human and mit_manifest_path.is_file():
        raw = json.loads(mit_manifest_path.read_text(encoding="utf-8"))
        base_dir = mit_manifest_path.parent
        for g in raw.get("games") or []:
            gid = str(g.get("game_id") or "")
            if not gid or gid in seen:
                continue
            if wanted is not None and gid not in wanted:
                continue
            b_root = base_dir / str(g.get("bundle_rel") or "")
            html_path = b_root / str(g.get("entry_rel") or "index.html")
            if not html_path.is_file():
                continue
            assert_not_eval_game(html_path, eval_root=eval_root)
            dr_raw = g.get("dom_score_reader")
            dom_reader = DomEvalReader.from_dict(dr_raw) if isinstance(dr_raw, dict) else None
            vp = g.get("viewport") or [1600, 1000]
            sources.append(
                TrainGameSource(
                    game_id=gid,
                    title=str(g.get("title") or gid),
                    genre=str(g.get("genre") or "dodging_arcade"),
                    html_path=html_path,
                    bundle_root=b_root,
                    viewport=(int(vp[0]), int(vp[1])),
                    full_viewport=False,
                    description=sanitize_public_brief_text(str(g.get("description") or gid)),
                    controls=sanitize_public_brief_text(str(g.get("controls") or "Arrow keys / WASD / Space / Mouse.")),
                    read_train_state=False,
                    dom_reader=dom_reader,
                    logical_path=f"train_games/mit_human/{g.get('genre', 'arcade')}/{gid}.html",
                )
            )
            seen.add(gid)

    return sources[: max(1, int(max_games))]


def collect_oracle_episode(
    game: TrainGameSource,
    *,
    episode_idx: int,
    frames_root: Path,
    ticks: int = 40,
    seed: int = 42,
    agent_factory: Callable[[], Any],
    eval_root: Path = Path("eval_games"),
) -> tuple[TrajectoryRecord | None, dict[str, Any]]:
    """Run one Pause-the-Clock teacher rollout and build a canonical `TrajectoryRecord`."""
    assert_not_eval_game(game.html_path, eval_root=eval_root)
    assert_not_eval_game(game.logical_path or str(game.html_path), eval_root=eval_root)

    cfg = HarnessConfig(
        clock_mode=ClockMode.PAUSE_THE_CLOCK,
        viewport=game.viewport,
        full_viewport=game.full_viewport,
        headless=True,
        read_train_state=game.read_train_state,
        simulated_latency_ticks=0,
        seed=seed + episode_idx * 101,
    )
    harness = PlaywrightGGAHarness(
        game.html_path,
        description=game.description,
        controls=game.controls,
        game_id=game.game_id,
        title=game.title,
        genre=game.genre,
        published=False,
        config=cfg,
        bundle_root=game.bundle_root,
        eval_reader=game.dom_reader,
    )
    agent = agent_factory()
    s2_backend = getattr(getattr(agent, "system2", None), "backend", None)
    if s2_backend is not None and hasattr(s2_backend, "record_examples"):
        s2_backend.record_examples = True
    safe = SafeOfficialAgent(agent, strict_validate=True)

    ep_id = f"distill_{game.game_id}_ep{episode_idx}_{int(time.time())}"
    ep_frames_dir = frames_root / ep_id
    ep_frames_dir.mkdir(parents=True, exist_ok=True)

    t0 = time.perf_counter()
    traj_steps: list[TrajectoryStep] = []
    max_score = 0.0
    prev_score = 0.0
    prev_frame_path: str | None = None
    error_msg: str | None = None

    try:
        obs = harness.reset()
        tools = harness.tools()
        for step_idx in range(max(1, int(ticks))):
            fp = ep_frames_dir / f"frame_{step_idx:04d}.jpg"
            fp.write_bytes(obs.image)
            frame_paths = ([prev_frame_path, str(fp)] if prev_frame_path else [str(fp)])
            prev_frame_path = str(fp)

            action = safe.step(obs, tools)
            next_obs, reward, done, info = harness.step(action)
            ts = info.get("train_state")
            if ts is not None:
                score_now = float(ts.score)
                phase_now = ts.phase
            else:
                best_ev = info.get("best_eval_score")
                score_now = float(best_ev) if best_ev is not None else prev_score
                phase_now = Phase.ACTIVE
            delta_now = round(score_now - prev_score, 4)
            prev_score = score_now
            max_score = max(max_score, score_now)

            if action.tool == "sequence":
                seq_steps = list(action.params.get("steps") or [])
            else:
                seq_steps = []

            if seq_steps:
                bb = agent.blackboard.read()
                pred = getattr(getattr(agent, "system1", None), "last_prediction", None)
                thought_str = str(getattr(pred, "thought", "") or "")[:240]
                traj_steps.append(
                    TrajectoryStep(
                        frame=int(obs.frame or step_idx * 4),
                        elapsed_s=float(obs.elapsed_s),
                        frame_paths=frame_paths,
                        phase=phase_now,
                        goal=bb.goal,
                        subgoal_hierarchy=[SubgoalNode(label=s, status="active") for s in bb.subgoal_hierarchy[:3]],
                        accomplished=[],
                        target_xy=pred.target_xy if pred is not None else None,
                        action_sequence=seq_steps,
                        viewport=game.viewport,
                        score=score_now,
                        delta_score=float(delta_now if delta_now != 0.0 else reward),
                        urgency=0.8 if delta_now > 0 else 0.45,
                        option_label="oracle_teacher",
                        source="oracle",
                        held=dict(obs.held or {}),
                        inflight_prefix=list(obs.program or [])[:2],
                        last_action=dict(obs.last_action or {}),
                        remaining_s=float((obs.info or {}).get("remaining_s", 590.0)),
                        metadata={"thought": thought_str},
                    )
                )

            obs = next_obs
            if done:
                break
    except Exception as exc:
        error_msg = f"{type(exc).__name__}: {exc}"
    finally:
        safe.close()
        harness.close()

    record: TrajectoryRecord | None = None
    if traj_steps:
        try:
            genre_enum = Genre(game.genre)
        except ValueError:
            genre_enum = Genre.DODGING_ARCADE
        record = TrajectoryRecord(
            episode_id=ep_id,
            game_id=game.game_id,
            game_path=game.logical_path or f"train_games/{game.genre}/{game.game_id}.html",
            genre=genre_enum,
            brief_description=game.description.replace(game.game_id, "the game"),
            brief_controls=game.controls.replace(game.game_id, "the game"),
            clock_mode="pause_the_clock",
            viewport=game.viewport,
            steps=traj_steps,
        )

    s2_examples: list[dict[str, Any]] = []
    if s2_backend is not None and hasattr(s2_backend, "recorded_examples"):
        for ex in s2_backend.recorded_examples:
            s2_examples.append({**ex, "game_id": game.game_id, "genre": game.genre})

    telemetry = {
        "episode_id": ep_id,
        "game_id": game.game_id,
        "genre": game.genre,
        "steps_collected": len(traj_steps),
        "s2_examples_collected": len(s2_examples),
        "max_score": round(max_score, 4),
        "wall_s": round(time.perf_counter() - t0, 2),
        "error": error_msg,
        "_s2_examples": s2_examples,
    }
    return record, telemetry


def run_distillation_pipeline(
    games: list[TrainGameSource],
    *,
    out_dir: Path,
    agent_factory: Callable[[], Any],
    ticks: int = 40,
    episodes_per_game: int = 1,
    require_positive_score: bool = True,
    val_fraction: float = 0.15,
    image_mode: str = "single_image",
    output_format: str = "json",
    enable_visual_overlays: bool = True,
    seed: int = 42,
    eval_root: Path = Path("eval_games"),
    concurrency: int = 1,
) -> dict[str, Any]:
    """Collect teacher trajectories, filter, and export Adaption + Unsloth JSONL datasets."""
    out_dir.mkdir(parents=True, exist_ok=True)
    frames_root = out_dir / "frames"
    records: list[TrajectoryRecord] = []
    episodes_log: list[dict[str, Any]] = []

    jobs: list[tuple[int, TrainGameSource, int]] = []
    idx = 0
    for game in games:
        for ep in range(max(1, int(episodes_per_game))):
            idx += 1
            jobs.append((idx, game, ep))
    total_runs = len(jobs)

    def _run_job(job: tuple[int, TrainGameSource, int]) -> tuple[int, TrajectoryRecord | None, dict[str, Any]]:
        run_i, g, ep_i = job
        print(
            f"[{run_i}/{total_runs}] Oracle distill `{g.game_id}` ({g.genre}, ep {ep_i + 1}/{episodes_per_game}, {ticks} ticks)...",
            flush=True,
        )
        rec, tel = collect_oracle_episode(
            g,
            episode_idx=ep_i,
            frames_root=frames_root,
            ticks=ticks,
            seed=seed,
            agent_factory=agent_factory,
            eval_root=eval_root,
        )
        print(
            f"   -> [{run_i}/{total_runs}] {g.game_id:<28} steps={tel['steps_collected']:3d} | "
            f"max_score={tel['max_score']:7.2f} | wall={tel['wall_s']:5.1f}s | err={tel['error']}",
            flush=True,
        )
        return run_i, rec, tel

    workers = max(1, int(concurrency))
    if workers == 1:
        for job in jobs:
            _, rec, tel = _run_job(job)
            episodes_log.append(tel)
            if rec is not None:
                records.append(rec)
    else:
        ordered_results: list[tuple[int, TrajectoryRecord | None, dict[str, Any]]] = []
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futs = [pool.submit(_run_job, job) for job in jobs]
            for fut in as_completed(futs):
                ordered_results.append(fut.result())
        ordered_results.sort(key=lambda x: x[0])
        for _, rec, tel in ordered_results:
            episodes_log.append(tel)
            if rec is not None:
                records.append(rec)

    kept, frep = filter_trajectories_for_training(
        records,
        require_positive_score=require_positive_score,
        max_menu_fraction=0.50,
        steady_state_keep_stride=2,
        prune_idle_steps=True,
        eval_root=str(eval_root),
    )

    train_recs, val_recs = split_records_by_game_id(kept, val_fraction=val_fraction, seed=seed) if kept else ([], [])
    kept_ep_ids = {r.episode_id for r in kept}
    train_gids = {r.game_id for r in train_recs}
    val_gids = {r.game_id for r in val_recs}
    s2_train_ex: list[dict[str, Any]] = []
    s2_val_ex: list[dict[str, Any]] = []
    clean_ep_log: list[dict[str, Any]] = []
    for tel in episodes_log:
        ep_s2 = tel.pop("_s2_examples", [])
        clean_ep_log.append(tel)
        if tel.get("episode_id") in kept_ep_ids:
            if tel.get("game_id") in train_gids:
                s2_train_ex.extend(ep_s2)
            elif tel.get("game_id") in val_gids:
                s2_val_ex.extend(ep_s2)
    episodes_log = clean_ep_log

    adaption_train = export_sft_jsonl(
        train_recs,
        out_dir / "arch2_s1_train.jsonl",
        arch_target="arch2_s1",
        embed_images_base64=True,
        image_mode=image_mode,
        normalize_action_coords=True,
        output_format=output_format,
        enable_visual_overlays=enable_visual_overlays,
        eval_root=eval_root,
    )
    adaption_val = export_sft_jsonl(
        val_recs,
        out_dir / "arch2_s1_val.jsonl",
        arch_target="arch2_s1",
        embed_images_base64=True,
        image_mode=image_mode,
        normalize_action_coords=True,
        output_format=output_format,
        enable_visual_overlays=enable_visual_overlays,
        eval_root=eval_root,
        min_recommended_rows=50,
    )
    unsloth_train = export_unsloth_messages_jsonl(
        train_recs,
        out_dir / "arch2_s1_unsloth_train.jsonl",
        arch_target="arch2_s1",
        image_mode=image_mode,
        normalize_action_coords=True,
        output_format=output_format,
        enable_visual_overlays=enable_visual_overlays,
        include_system_prompt=True,
        include_coord_qa_replay=True,
        coord_qa_stride=7,
        s2_coach_examples=s2_train_ex,
        eval_root=eval_root,
    )
    unsloth_val = export_unsloth_messages_jsonl(
        val_recs,
        out_dir / "arch2_s1_unsloth_val.jsonl",
        arch_target="arch2_s1",
        image_mode=image_mode,
        normalize_action_coords=True,
        output_format=output_format,
        enable_visual_overlays=enable_visual_overlays,
        include_system_prompt=True,
        include_coord_qa_replay=False,
        s2_coach_examples=s2_val_ex,
        eval_root=eval_root,
        min_recommended_rows=50,
    )

    summary = {
        "created_at": time.time(),
        "games_targeted": len(games),
        "episodes_collected": len(records),
        "episodes_kept": frep.episodes_kept,
        "episodes_dropped": frep.episodes_dropped,
        "drop_reasons": frep.drop_reasons,
        "steps_in": frep.steps_in,
        "steps_kept": frep.steps_kept,
        "train_rows": adaption_train.rows_written,
        "val_rows": adaption_val.rows_written,
        "unsloth_train_rows": unsloth_train.rows_written,
        "unsloth_val_rows": unsloth_val.rows_written,
        "s2_train_rows": len(s2_train_ex),
        "s2_val_rows": len(s2_val_ex),
        "outputs": {
            "adaption_train": adaption_train.output_path,
            "adaption_val": adaption_val.output_path,
            "unsloth_train": unsloth_train.output_path,
            "unsloth_val": unsloth_val.output_path,
        },
        "image_mode": image_mode,
        "output_format": output_format,
        "enable_visual_overlays": enable_visual_overlays,
        "episodes": episodes_log,
    }
    manifest_file = out_dir / "distill_manifest.json"
    manifest_file.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(
        f"\n=== Oracle Distillation Complete ===\n"
        f"Kept {frep.episodes_kept}/{frep.episodes_in} episodes ({frep.steps_kept}/{frep.steps_in} steps)\n"
        f"Train rows: {adaption_train.rows_written} | Val rows: {adaption_val.rows_written}\n"
        f"Unsloth train JSONL -> {unsloth_train.output_path}\n"
        f"Adaption train JSONL -> {adaption_train.output_path}",
        flush=True,
    )
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Pause-the-Clock Oracle Distillation -> Adaption + Unsloth JSONL.")
    parser.add_argument("--teacher-url", default=None, help="OpenAI-compatible teacher VLM URL (omit with --mock or --vultr-deepseek).")
    parser.add_argument("--teacher-model", default="Qwen/Qwen4-35B-A3B-FP8")
    parser.add_argument("--teacher-api-key", default=None)
    parser.add_argument("--teacher-api-key-env", default=None, help="Env/HKCU variable holding the teacher API key.")
    parser.add_argument("--vultr-deepseek", action="store_true", help="Use Vultr Inference `deepseek-v4.1-flash-1214` (reads VULTR_INFERENCE_API_KEY).")
    parser.add_argument("--adaption-glm", action="store_true", help="Use Adaption Labs `glm-5.3-flash` multimodal teacher (reads ADAPTION_API_KEY).")
    parser.add_argument("--adaption-model", default=None, help="Use any Adaption Labs multimodal model (e.g. `glm-5.3-flash`, `qwen3.5-397b`, `qwen4-35b-a3b`).")
    parser.add_argument("--teacher-reasoning", default="off", choices=["off", "low", "medium", "high"])
    parser.add_argument("--teacher-timeout", type=float, default=30.0)
    parser.add_argument("--mock", action="store_true", help="Run with local CPU mock teacher for pipeline verification.")
    parser.add_argument("--games", nargs="*", default=None)
    parser.add_argument("--max-games", type=int, default=40)
    parser.add_argument("--no-studio", action="store_true")
    parser.add_argument("--no-mit", action="store_true")
    parser.add_argument("--scored-only", action="store_true", help="Skip MIT games without an auto-discovered DOM score hook.")
    parser.add_argument("--concurrency", type=int, default=1, help="Parallel Playwright workers hitting vLLM continuous batching (e.g. 3-4 on A100).")
    parser.add_argument("--ticks", type=int, default=40)
    parser.add_argument("--episodes-per-game", type=int, default=1)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--allow-zero-score", action="store_true")
    parser.add_argument("--dsl", action="store_true", help="Export completions in terse 1-line S1 DSL format.")
    parser.add_argument("--image-mode", default="single_image", choices=["single_image", "motion_strip", "multi_image"])
    parser.add_argument("--out-dir", default="studio_workspace/distill_run1")
    args = parser.parse_args(argv)

    if args.vultr_deepseek:
        args.teacher_url = "https://api.vultrinference.com/v1"
        if args.teacher_model == "Qwen/Qwen4-35B-A3B-FP8":
            args.teacher_model = "deepseek-v4.1-flash-1214"
        args.teacher_api_key_env = args.teacher_api_key_env or "VULTR_INFERENCE_API_KEY"
    elif args.adaption_glm or args.adaption_model:
        args.teacher_url = "https://api.prod.adaptionlabs.ai/api/v1"
        args.teacher_model = args.adaption_model or "glm-5.3-flash"
        args.teacher_api_key_env = args.teacher_api_key_env or "ADAPTION_API_KEY"

    if not args.mock and not args.teacher_url:
        parser.error("Provide --teacher-url, --vultr-deepseek, --adaption-glm, or --mock for dry-run verification.")

    resolved_key = args.teacher_api_key
    if not resolved_key and args.teacher_api_key_env:
        from architectures.arch2_split_reflex_planner.vlm_client import VLMHTTPConfig

        resolved_key = VLMHTTPConfig(
            base_url=args.teacher_url,
            model=args.teacher_model,
            api_key_env=args.teacher_api_key_env,
        ).resolved_api_key()
        if resolved_key == "EMPTY":
            parser.error(f"Could not resolve API key from env/registry variable {args.teacher_api_key_env!r}.")

    games = discover_training_games(
        include_studio=not args.no_studio,
        include_mit_human=not args.no_mit,
        only_game_ids=args.games,
        max_games=args.max_games,
    )
    if args.scored_only:
        games = [g for g in games if g.read_train_state or g.dom_reader is not None]
    if not games:
        print("No training games discovered!", file=sys.stderr)
        return 1

    def _make_teacher() -> Any:
        if args.mock:
            return SplitReflexPlannerAgent(config=Arch2Config(enable_async_thread=False, enable_tier0_plant=False))
        return SplitReflexPlannerAgent.from_vlm_endpoints(
            system1_url=args.teacher_url,
            system1_model=args.teacher_model,
            system1_api_key=resolved_key,
            image_mode=args.image_mode,
            enable_visual_overlays=True,
            s1_output_format="dsl" if args.dsl else "json",
            s1_reasoning_effort=args.teacher_reasoning,
            s2_reasoning_effort=args.teacher_reasoning,
            enable_async_thread=False,
            self_coach_system2=True,
            enable_tier0_plant=False,  # Collect pure visual-action teacher labels for S1 distillation
            system1_timeout_s=args.teacher_timeout,
            system2_timeout_s=max(args.teacher_timeout, 30.0),
        )

    run_distillation_pipeline(
        games,
        out_dir=Path(args.out_dir),
        agent_factory=_make_teacher,
        ticks=args.ticks,
        episodes_per_game=args.episodes_per_game,
        require_positive_score=not args.allow_zero_score,
        image_mode=args.image_mode,
        output_format="dsl" if args.dsl else "json",
        seed=args.seed,
        concurrency=args.concurrency,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
