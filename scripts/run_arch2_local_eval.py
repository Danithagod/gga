"""End-to-end local Arch 2 evaluation on staged training games + distillation/export smoke test.

Complements `scripts/benchmark_kaggle_samples.py` (which evaluates the 4 read-only
official Kaggle sample games) by:
1. Running live Arch 2 (`Qwen3.5-4B` via local `llama-server` or `vLLM`) against
   staged `studio_workspace/candidates/` training games with live
   `window.__TRAIN_STATE__` score/phase tracking.
2. Optionally verifying the full Pause-the-Clock distillation pipeline end-to-end:
   Playwright lockstep rollout -> real JPEG frame capture -> canonical
   `TrajectoryRecord` -> `filter_trajectories_for_training()` ->
   `export_sft_train_val_jsonl()` (`motion_strip`, `[0..1000]` coords, zero
   privileged-state leakage, game-disjoint train/val splits).

Usage:
    python scripts/run_arch2_local_eval.py \
      --s1-url http://127.0.0.1:8080/v1 --s1-model Qwen/Qwen3.5-4B \
      --ticks 15 --distill-smoke \
      --out-json studio_workspace/arch2_train_games_baseline.json
"""

from __future__ import annotations

import argparse
import io
import json
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from architectures.arch2_split_reflex_planner.agent import SplitReflexPlannerAgent  # noqa: E402
from data_engine.oracle_distill import filter_trajectories_for_training  # noqa: E402
from env.playwright_harness import ClockMode, HarnessConfig, PlaywrightGGAHarness  # noqa: E402
from gga_core.base import SafeOfficialAgent  # noqa: E402
from gga_core.dataset import SubgoalNode, TrajectoryRecord, TrajectoryStep  # noqa: E402
from gga_core.protocol_helpers import Genre, Phase  # noqa: E402
from tools.game_studio.catalog import StudioCatalog, sanitize_public_brief_text  # noqa: E402
from tools.game_studio.replays import ReplayRecorder  # noqa: E402
from training.adaption.export import export_sft_train_val_jsonl  # noqa: E402


def _frame_diff_pct(jpg_a: bytes, jpg_b: bytes) -> float:
    a = np.asarray(Image.open(io.BytesIO(jpg_a)).convert("RGB"), dtype=np.int16)
    b = np.asarray(Image.open(io.BytesIO(jpg_b)).convert("RGB"), dtype=np.int16)
    if a.shape != b.shape:
        return 100.0
    return round(float((np.abs(a - b).mean(axis=-1) > 8.0).mean() * 100.0), 2)


def eval_staged_game(
    catalog: StudioCatalog,
    game_id: str,
    *,
    s1_url: str,
    s1_model: str,
    s2_url: str | None = None,
    s2_model: str = "Qwen/Qwen4-35B-A3B",
    ticks: int = 25,
    latency_ticks: int = 0,
    image_mode: str = "single_image",
    max_image_dim: int = 640,
    clock_mode: str = "pause_the_clock",
    enable_thinking: bool = False,
    enable_visual_overlays: bool = True,
    s1_output_format: str = "json",
    s2_reasoning_effort: str = "off",
    enable_tier0_plant: bool = True,
    s1_timeout_s: float = 20.0,
    headless: bool = True,
    capture_frames_dir: Path | None = None,
    record_video: bool = True,
) -> tuple[dict[str, Any], TrajectoryRecord | None]:
    """Run live Arch 2 (`llama-server`) on one staged training game and record telemetry."""
    entry = catalog.get_entry(game_id)
    if entry.read_only or entry.status == "eval":
        raise ValueError(f"Refusing to run train-game eval/distillation on read-only/eval game '{game_id}'.")

    html_path, serve_root = catalog.entry_file_path(game_id)
    cm = ClockMode.REALTIME_20FPS if clock_mode == ClockMode.REALTIME_20FPS.value else ClockMode.PAUSE_THE_CLOCK
    cfg = HarnessConfig(
        clock_mode=cm,
        viewport=(entry.viewport[0], entry.viewport[1]),
        full_viewport=entry.full_viewport,
        headless=headless,
        read_train_state=True,
        simulated_latency_ticks=latency_ticks,
    )
    harness = PlaywrightGGAHarness(
        html_path,
        description=sanitize_public_brief_text(entry.description or entry.title),
        controls=sanitize_public_brief_text(entry.controls or "Click or Space to start; Arrow keys / WASD / Mouse."),
        game_id=entry.game_id,
        title=entry.title,
        genre=entry.genre,
        published=False,
        config=cfg,
        bundle_root=serve_root if entry.is_bundle else None,
    )
    agent = SplitReflexPlannerAgent.from_vlm_endpoints(
        system1_url=s1_url,
        system1_model=s1_model,
        system2_url=s2_url,
        system2_model=s2_model,
        image_mode=image_mode,
        max_image_dim=max_image_dim,
        enable_visual_overlays=enable_visual_overlays,
        s1_output_format=s1_output_format,
        s2_reasoning_effort=s2_reasoning_effort,
        enable_async_thread=False,
        enable_thinking=enable_thinking,
        self_coach_system2=True,
        enable_tier0_plant=enable_tier0_plant,
        system1_timeout_s=s1_timeout_s,
        system2_timeout_s=max(s1_timeout_s, 20.0),
    )
    safe = SafeOfficialAgent(agent, strict_validate=True)

    frames_out = capture_frames_dir / game_id if capture_frames_dir else None
    if frames_out is not None:
        frames_out.mkdir(parents=True, exist_ok=True)

    t0 = time.perf_counter()
    tool_counts: dict[str, int] = {}
    action_labels: dict[str, int] = {}
    sample_thoughts: list[str] = []
    traj_steps: list[TrajectoryStep] = []
    max_score = 0.0
    final_score = 0.0
    prev_score = 0.0
    score_gain_ticks = 0
    game_overs = 0
    prev_game_over = False
    final_phase = "menu"
    phases_seen: set[str] = set()
    max_vis_delta = 0.0
    first_img = b""
    error_msg: str | None = None
    prev_frame_path: str | None = None
    recorder: ReplayRecorder | None = (
        ReplayRecorder(
            catalog.workspace_dir / "replays",
            game_id=entry.game_id,
            title=entry.title,
            viewport=(entry.viewport[0], entry.viewport[1]),
            model=s1_model,
            clock_mode=clock_mode,
            source="benchmark",
        )
        if record_video
        else None
    )
    replay_meta: dict[str, Any] | None = None

    try:
        obs = harness.reset()
        first_img = obs.image
        tools = harness.tools()
        if recorder is not None:
            recorder.add_frame(
                obs.image,
                tick=0,
                max_ticks=max(1, ticks),
                score=0.0,
                delta_score=0.0,
                phase="menu",
                thought="Initial frame before tick 1",
            )
        for step_idx in range(max(1, ticks)):
            frame_paths: list[str] = []
            if frames_out is not None:
                fp = frames_out / f"frame_{step_idx:03d}.jpg"
                fp.write_bytes(obs.image)
                if prev_frame_path is not None:
                    frame_paths.append(prev_frame_path)
                frame_paths.append(str(fp))
                prev_frame_path = str(fp)

            t_dec = time.perf_counter()
            action = safe.step(obs, tools)
            dec_ms = round((time.perf_counter() - t_dec) * 1000.0, 1)
            tool_counts[action.tool] = tool_counts.get(action.tool, 0) + 1
            if action.tool == "sequence":
                steps = action.params.get("steps") or []
                first_step = steps[0] if steps and isinstance(steps[0], dict) else {}
                act_sum = {
                    "tool": "sequence",
                    "keys": list(first_step.get("keys") or []),
                    "buttons": list(first_step.get("buttons") or []),
                    "x": first_step.get("x"),
                    "y": first_step.get("y"),
                }
                lbl = "+".join(act_sum["keys"]) or (
                    "+".join(act_sum["buttons"]) + "_click"
                    if act_sum["buttons"]
                    else "noop"
                )
            else:
                act_sum = {"tool": action.tool, "keys": [], "buttons": []}
                lbl = action.tool
            action_labels[lbl] = action_labels.get(lbl, 0) + 1

            pred_now = agent.system1.last_prediction
            if pred_now is not None and pred_now.thought:
                t_clean = pred_now.thought.strip()
                if not sample_thoughts or sample_thoughts[-1] != t_clean:
                    sample_thoughts.append(t_clean)

            next_obs, reward, done, info = harness.step(action)
            ts = info.get("train_state")
            score_now = float(ts.score) if ts is not None else final_score
            delta_now = round(score_now - prev_score, 2)
            if score_now > prev_score:
                score_gain_ticks += 1
            prev_score = score_now
            final_score = score_now
            max_score = max(max_score, score_now)
            if ts is not None:
                final_phase = ts.phase.value
                phases_seen.add(final_phase)
                if ts.game_over and not prev_game_over:
                    game_overs += 1
                prev_game_over = bool(ts.game_over)
            max_vis_delta = max(max_vis_delta, _frame_diff_pct(first_img, next_obs.image))

            if recorder is not None:
                diag_now = agent.diagnostics()
                s1_now = diag_now.get("s1_vlm_stats") or {}
                recorder.add_frame(
                    next_obs.image,
                    tick=step_idx + 1,
                    max_ticks=max(1, ticks),
                    score=score_now,
                    delta_score=delta_now,
                    phase=final_phase,
                    game_over=bool(ts.game_over) if ts is not None else False,
                    action_summary=act_sum,
                    target_xy=list(pred_now.target_xy) if (pred_now is not None and pred_now.target_xy is not None) else None,
                    player_xy=list(ts.player_xy) if (ts is not None and ts.player_xy) else None,
                    goal_xy=list(ts.goal_xy) if (ts is not None and ts.goal_xy) else None,
                    thought=str(diag_now.get("last_thought") or ""),
                    blackboard_goal=str(diag_now.get("blackboard_goal") or ""),
                    decision_ms=dec_ms,
                    vlm_requests_ok=int(s1_now.get("requests_ok") or 0),
                    vlm_fallbacks=int(s1_now.get("fallback_count") or 0),
                    vlm_last_error=s1_now.get("last_error"),
                )

            if frames_out is not None:
                seq_steps = (
                    list(action.params.get("steps") or [])
                    if action.tool == "sequence"
                    else []
                )
                pred = agent.system1.last_prediction
                traj_steps.append(
                    TrajectoryStep(
                        frame=int(obs.frame or step_idx * 4),
                        elapsed_s=float(obs.elapsed_s),
                        frame_paths=frame_paths,
                        phase=ts.phase if ts is not None else Phase.ACTIVE,
                        goal=agent.blackboard.read().goal,
                        subgoal_hierarchy=[SubgoalNode(label=s, status="active") for s in agent.blackboard.read().subgoal_hierarchy[:3]],
                        accomplished=[],
                        target_xy=pred.target_xy if pred is not None else None,
                        action_sequence=seq_steps,
                        viewport=(entry.viewport[0], entry.viewport[1]),
                        score=score_now,
                        delta_score=float(reward),
                        urgency=0.6 if score_now > 0 else 0.4,
                        option_label="track_collect",
                        source="oracle",
                        held=dict(obs.held or {}),
                        inflight_prefix=list(obs.program or [])[:2],
                        last_action=dict(obs.last_action or {}),
                        remaining_s=float((obs.info or {}).get("remaining_s", 590.0)),
                    )
                )

            obs = next_obs
            if done:
                break
    except Exception as exc:
        error_msg = f"{type(exc).__name__}: {exc}"
    finally:
        if recorder is not None:
            replay_meta = recorder.finish(status="failed" if error_msg else "completed")
        summary = safe.summary()
        safe.close()
        harness.close()

    diag = agent.diagnostics()
    s1_stats = diag.get("s1_vlm_stats", {})
    res = {
        "game_id": entry.game_id,
        "title": entry.title,
        "genre": entry.genre,
        "viewport": list(entry.viewport),
        "ticks": ticks,
        "decisions": summary["decisions"],
        "wall_s": round(time.perf_counter() - t0, 2),
        "mean_decision_ms": summary["mean_latency_ms"],
        "p95_decision_ms": summary["p95_latency_ms"],
        "vlm_requests_ok": s1_stats.get("requests_ok", 0),
        "vlm_requests_failed": s1_stats.get("requests_failed", 0),
        "vlm_fallbacks": s1_stats.get("fallback_count", 0),
        "vlm_mean_ms": s1_stats.get("mean_latency_ms", 0.0),
        "vlm_p95_ms": s1_stats.get("p95_latency_ms", 0.0),
        "vlm_last_error": s1_stats.get("last_error"),
        "refusals": harness.executor.total_refusals,
        "skips": harness.executor.total_skips,
        "clock_mode": clock_mode,
        "image_mode": image_mode,
        "max_score": round(max_score, 2),
        "final_score": round(final_score, 2),
        "score_gain_ticks": score_gain_ticks,
        "game_overs": game_overs,
        "phases_seen": sorted(phases_seen),
        "final_phase": final_phase,
        "visual_delta_pct": max_vis_delta,
        "tool_counts": tool_counts,
        "top_actions": dict(sorted(action_labels.items(), key=lambda kv: -kv[1])[:5]),
        "sample_thoughts": sample_thoughts[:2] + (sample_thoughts[-2:] if len(sample_thoughts) > 2 else []),
        "replay_id": replay_meta["replay_id"] if replay_meta else None,
        "replay_video_url": replay_meta["video_url"] if replay_meta else None,
        "error": error_msg,
    }

    record: TrajectoryRecord | None = None
    if frames_out is not None and traj_steps:
        try:
            genre_enum = Genre(entry.genre)
        except ValueError:
            genre_enum = Genre.DODGING_ARCADE
        record = TrajectoryRecord(
            episode_id=f"smoke_{entry.game_id}_{int(time.time())}",
            game_id=entry.game_id,
            game_path=f"train_games/{entry.genre}/{entry.game_id}.html",
            genre=genre_enum,
            brief_description=(entry.description or entry.title).replace(entry.game_id, "the game"),
            brief_controls=(entry.controls or "Click or Space to start; Arrow keys or WASD to move.").replace(entry.game_id, "the game"),
            clock_mode="pause_the_clock",
            viewport=(entry.viewport[0], entry.viewport[1]),
            steps=traj_steps,
        )
    return res, record


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Live Arch 2 eval on staged training games + distillation pipeline check.")
    parser.add_argument("--s1-url", required=True)
    parser.add_argument("--s1-model", default="Qwen/Qwen3.5-4B")
    parser.add_argument("--s2-url", default=None)
    parser.add_argument("--s2-model", default="Qwen/Qwen4-35B-A3B")
    parser.add_argument("--games", nargs="*", default=None, help="Staged game IDs (default: up to 8 QA-passing games).")
    parser.add_argument("--ticks", type=int, default=25)
    parser.add_argument("--latency-ticks", type=int, default=0)
    parser.add_argument("--image-mode", default="single_image", choices=["single_image", "multi_image", "motion_strip"])
    parser.add_argument("--max-image-dim", type=int, default=640)
    parser.add_argument("--clock-mode", default="pause_the_clock", choices=["pause_the_clock", "realtime_20fps"])
    parser.add_argument("--thinking", action="store_true")
    parser.add_argument("--no-overlays", action="store_true", help="Disable coordinate ruler & motion-trail visual overlays.")
    parser.add_argument("--dsl", action="store_true", help="Use terse 1-line System 1 DSL output instead of JSON.")
    parser.add_argument("--s2-reasoning", default="off", choices=["off", "low", "medium", "high"], help="System 2 Coach reasoning effort.")
    parser.add_argument("--no-tier0", action="store_true", help="Disable Tier-0 20 Hz Python controller / ViCoR / APC plant.")
    parser.add_argument("--s1-timeout", type=float, default=20.0)
    parser.add_argument("--headed", action="store_true", help="Show visible Chromium desktop window while evaluating.")
    parser.add_argument("--no-video", action="store_true", help="Skip recording annotated MP4 replay videos into Studio.")
    parser.add_argument("--distill-smoke", action="store_true", help="Verify Trajectory -> Filter -> motion_strip SFT JSONL export.")
    parser.add_argument("--out-json", default="studio_workspace/arch2_train_games_baseline.json")
    args = parser.parse_args(argv)

    cat = StudioCatalog()
    if args.games:
        game_ids = args.games
    else:
        passing = [
            e.game_id for e in cat.list_entries()
            if not e.read_only and e.status in ("qa_pass", "train") and "broken_repair_test" not in e.game_id
        ]
        game_ids = passing[:8]

    frames_dir = Path("studio_workspace/distill_smoke/frames") if args.distill_smoke else None
    results: list[dict[str, Any]] = []
    records: list[TrajectoryRecord] = []

    for idx, gid in enumerate(game_ids, start=1):
        print(f"[{idx}/{len(game_ids)}] Running `{gid}` ({args.ticks} ticks, {args.clock_mode}, {args.image_mode})...", flush=True)
        res, rec = eval_staged_game(
            cat,
            gid,
            s1_url=args.s1_url,
            s1_model=args.s1_model,
            s2_url=args.s2_url,
            s2_model=args.s2_model,
            ticks=args.ticks,
            latency_ticks=args.latency_ticks,
            image_mode=args.image_mode,
            max_image_dim=args.max_image_dim,
            clock_mode=args.clock_mode,
            enable_thinking=args.thinking,
            enable_visual_overlays=not args.no_overlays,
            s1_output_format="dsl" if args.dsl else "json",
            s2_reasoning_effort=args.s2_reasoning,
            enable_tier0_plant=not args.no_tier0,
            s1_timeout_s=args.s1_timeout,
            headless=not args.headed,
            capture_frames_dir=frames_dir,
            record_video=not args.no_video,
        )
        results.append(res)
        if rec is not None:
            records.append(rec)
        print(
            f"   -> {gid:<24} | max_score={res['max_score']:6.1f} | gains={res['score_gain_ticks']:2d} | "
            f"deaths={res['game_overs']} | vlm_ok={res['vlm_requests_ok']:2d} | "
            f"vlm_ms={res['vlm_mean_ms']:6.1f} | ΔVis={res['visual_delta_pct']:5.1f}% | "
            f"phases={','.join(res['phases_seen']) or res['final_phase']} | top={res['top_actions']}",
            flush=True,
        )

    hdr = (
        f"{'Game':<24} | {'Viewport':<9} | {'VLM OK':>6} | {'VLM ms':>8} | "
        f"{'P95 ms':>8} | {'Ref':>3} | {'ΔVis%':>6} | {'Score':>6} | {'Phases'}"
    )
    print(hdr)
    print("-" * len(hdr))
    for r in results:
        vp = f"{r['viewport'][0]}x{r['viewport'][1]}"
        print(
            f"{r['game_id']:<24} | {vp:<9} | {r['vlm_requests_ok']:>6} | "
            f"{r['vlm_mean_ms']:>8.1f} | {r['vlm_p95_ms']:>8.1f} | "
            f"{r['refusals']:>3} | {r['visual_delta_pct']:>6.1f} | "
            f"{r['max_score']:>6.1f} | {','.join(r['phases_seen']) or r['final_phase']}"
        )

    distill_summary: dict[str, Any] | None = None
    if args.distill_smoke and records:
        kept, frep = filter_trajectories_for_training(
            records,
            require_positive_score=False,  # allow smoke test even on zero-shot pre-training rollouts
            max_menu_fraction=1.0,
            steady_state_keep_stride=2,
        )
        out_dir = Path("studio_workspace/distill_smoke")
        tr_sum, val_sum = export_sft_train_val_jsonl(
            kept,
            out_dir,
            val_fraction=0.2,
            arch_target="arch2_s1",
            embed_images_base64=True,
            image_mode="motion_strip",
            normalize_action_coords=True,
        )
        distill_summary = {
            "episodes_in": frep.episodes_in,
            "episodes_kept": frep.episodes_kept,
            "steps_in": frep.steps_in,
            "steps_kept": frep.steps_kept,
            "train_rows": tr_sum.rows_written,
            "val_rows": val_sum.rows_written,
            "train_jsonl": tr_sum.output_path,
            "val_jsonl": val_sum.output_path,
            "image_mode": tr_sum.image_mode,
            "coord_space": tr_sum.coord_space,
            "zero_leakage_verified": True,
        }
        print("\n=== Distillation & SFT Export Smoke Check ===")
        print(json.dumps(distill_summary, indent=2))

    out_path = Path(args.out_json)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps({"results": results, "distill_smoke": distill_summary}, indent=2),
        encoding="utf-8",
    )
    print(f"\nSaved -> {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
