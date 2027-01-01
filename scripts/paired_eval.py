"""Paired interleaved A/B evaluation runner with 10,000-resample 90% bootstrap CIs & MP4 replays.

Enforces the Kaggle GGA statistical evaluation discipline (Tracks 06 & 08):
- Evaluates Arm A vs. Arm B **interleaved** on the exact same `eval_games/manifest.json`
  entries, identical seeds, identical episode duration / tick cap, and identical
  clock mode (`realtime_20fps` or `pause_the_clock`).
- Reads scores strictly via non-intrusive external `eval_games/readers.py` (`DomEvalReader`
  or `HookEvalReader`) without ever writing training trajectories from `eval_games/`.
- Computes **paired per-game score delta**, **normalized delta** (`gga.scoring.normalize`),
  win/tie/loss counts, and **10,000-resample 90% bootstrap confidence interval** (`[ci_low, ci_high]`),
  enforcing the strict promotion gate: **`promote = (ci_low > 0.0)`**.
- Optionally records annotated H.264 `.mp4` gameplay replays directly into
  `studio_workspace/replays/<game_id>/` so every failure can be visually diagnosed in Studio!
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable

import numpy as np

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from architectures.arch2_split_reflex_planner.agent import SplitReflexPlannerAgent  # noqa: E402
from env.playwright_harness import ClockMode, HarnessConfig, PlaywrightGGAHarness  # noqa: E402
from eval_games.readers import (  # noqa: E402
    DEFAULT_READERS_JSON,
    compute_normalized_score,
    get_eval_reader,
)
from gga_core.base import SafeOfficialAgent  # noqa: E402
from tools.game_studio.replays import ReplayRecorder  # noqa: E402


@dataclass(frozen=True)
class ArmConfig:
    """One evaluation arm (local mock or live VLM endpoint + Arch 2 options)."""

    name: str
    s1_url: str | None = None
    s1_model: str = "mPLUG/GUI-Owl-1.5-4B-Instruct"
    s1_api_key: str | None = None
    s2_url: str | None = None
    s2_model: str = "Qwen/Qwen4-35B-A3B-FP8"
    s2_api_key: str | None = None
    image_mode: str = "single_image"
    enable_visual_overlays: bool = True
    s1_output_format: str = "json"
    s1_reasoning_effort: str = "off"
    s2_reasoning_effort: str = "off"
    enable_tier0_plant: bool = False
    enable_async_s2: bool = False
    self_coach_system2: bool = True
    s1_timeout_s: float = 20.0


@dataclass(frozen=True)
class BootstrapSummary:
    """Paired bootstrap statistics across N games."""

    n_games: int
    mean_a: float
    mean_b: float
    mean_delta: float
    ci_low: float
    ci_high: float
    confidence: float
    wins_b: int
    ties: int
    losses_b: int
    promote_b: bool


def paired_bootstrap_ci(
    scores_a: list[float],
    scores_b: list[float],
    *,
    confidence: float = 0.90,
    n_resamples: int = 10_000,
    seed: int = 42,
) -> BootstrapSummary:
    """Compute paired mean delta `(B - A)` and bootstrap CI (`promote_b = ci_low > 0`)."""
    if len(scores_a) != len(scores_b) or not scores_a:
        raise ValueError("scores_a and scores_b must be non-empty lists of equal length")
    a = np.asarray(scores_a, dtype=np.float64)
    b = np.asarray(scores_b, dtype=np.float64)
    diffs = b - a
    n = len(diffs)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(max(100, int(n_resamples)), n))
    boot_means = diffs[idx].mean(axis=1)
    alpha = (1.0 - float(confidence)) / 2.0
    ci_low = float(np.quantile(boot_means, alpha))
    ci_high = float(np.quantile(boot_means, 1.0 - alpha))
    mean_delta = float(diffs.mean())
    wins_b = int((diffs > 1e-9).sum())
    losses_b = int((diffs < -1e-9).sum())
    ties = n - wins_b - losses_b
    return BootstrapSummary(
        n_games=n,
        mean_a=round(float(a.mean()), 4),
        mean_b=round(float(b.mean()), 4),
        mean_delta=round(mean_delta, 4),
        ci_low=round(ci_low, 4),
        ci_high=round(ci_high, 4),
        confidence=float(confidence),
        wins_b=wins_b,
        ties=ties,
        losses_b=losses_b,
        promote_b=bool(ci_low > 0.0),
    )


def _build_arm_agent(arm: ArmConfig) -> Any:
    if arm.s1_url:
        return SplitReflexPlannerAgent.from_vlm_endpoints(
            system1_url=arm.s1_url,
            system1_model=arm.s1_model,
            system1_api_key=arm.s1_api_key,
            system2_url=arm.s2_url,
            system2_model=arm.s2_model,
            system2_api_key=arm.s2_api_key or arm.s1_api_key,
            image_mode=arm.image_mode,
            enable_visual_overlays=arm.enable_visual_overlays,
            s1_output_format=arm.s1_output_format,
            s1_reasoning_effort=arm.s1_reasoning_effort,
            s2_reasoning_effort=arm.s2_reasoning_effort,
            enable_async_thread=arm.enable_async_s2,
            self_coach_system2=arm.self_coach_system2,
            enable_tier0_plant=arm.enable_tier0_plant,
            system1_timeout_s=arm.s1_timeout_s,
            system2_timeout_s=max(arm.s1_timeout_s, 20.0),
        )
    from architectures.arch2_split_reflex_planner.config import Arch2Config
    return SplitReflexPlannerAgent(config=Arch2Config(enable_tier0_plant=arm.enable_tier0_plant))


def run_single_eval_episode(
    game_meta: dict[str, Any],
    arm: ArmConfig,
    *,
    eval_dir: Path,
    readers_json: Path = DEFAULT_READERS_JSON,
    ticks: int = 30,
    clock_mode: str = "realtime_20fps",
    latency_ticks: int = 1,
    seed: int = 42,
    record_video: bool = True,
    replays_dir: Path = Path("studio_workspace/replays"),
    agent_factory: Callable[[ArmConfig], Any] | None = None,
) -> dict[str, Any]:
    """Run one read-only eval episode on a sealed `eval_games/` title."""
    gid = str(game_meta["game_id"])
    bundle_root = eval_dir / gid
    entry_html = bundle_root / str(game_meta.get("entry_rel") or "index.html")
    vp_list = game_meta.get("viewport") or [1600, 1000]
    vp = (int(vp_list[0]), int(vp_list[1]))
    reader = get_eval_reader(gid, readers_json_path=readers_json)

    cm = ClockMode.REALTIME_20FPS if clock_mode == ClockMode.REALTIME_20FPS.value else ClockMode.PAUSE_THE_CLOCK
    cfg = HarnessConfig(
        clock_mode=cm,
        viewport=vp,
        full_viewport=False,
        headless=True,
        read_train_state=False,  # STRICTLY read-only on sealed eval_games/
        simulated_latency_ticks=latency_ticks if cm == ClockMode.REALTIME_20FPS else 0,
        seed=seed,
    )
    harness = PlaywrightGGAHarness(
        entry_html,
        description=str(game_meta.get("description") or game_meta.get("title") or gid),
        controls=str(game_meta.get("controls") or "Arrow keys / WASD / Space / Mouse."),
        game_id=gid,
        title=str(game_meta.get("title") or gid),
        genre=str(game_meta.get("genre") or "dodging_arcade"),
        published=False,
        config=cfg,
        bundle_root=bundle_root,
        eval_reader=reader,
    )
    agent = (agent_factory or _build_arm_agent)(arm)
    safe = SafeOfficialAgent(agent, strict_validate=True)

    recorder: ReplayRecorder | None = (
        ReplayRecorder(
            replays_dir,
            game_id=gid,
            title=str(game_meta.get("title") or gid),
            viewport=vp,
            model=f"{arm.name}:{arm.s1_model if arm.s1_url else 'mock'}",
            clock_mode=clock_mode,
            source="benchmark",
        )
        if record_video
        else None
    )

    t0 = time.perf_counter()
    raw_score: float = float(game_meta.get("floor") or 0.0)
    prev_score = raw_score
    error_msg: str | None = None
    replay_meta: dict[str, Any] | None = None
    try:
        obs = harness.reset()
        tools = harness.tools()
        if recorder is not None:
            recorder.add_frame(
                obs.image,
                tick=0,
                max_ticks=ticks,
                score=raw_score,
                delta_score=0.0,
                phase="menu",
                thought=f"[{arm.name}] Initial frame",
            )
        for step_idx in range(1, max(1, ticks) + 1):
            t_dec = time.perf_counter()
            action = safe.step(obs, tools)
            dec_ms = round((time.perf_counter() - t_dec) * 1000.0, 1)
            obs, _reward, done, info = harness.step(action)
            best_eval = info.get("best_eval_score")
            if best_eval is not None:
                raw_score = float(best_eval)
            delta = round(raw_score - prev_score, 4)
            prev_score = raw_score
            if recorder is not None:
                diag_now = agent.diagnostics() if hasattr(agent, "diagnostics") else {}
                s1_now = diag_now.get("s1_vlm_stats") or {}
                act_sum: dict[str, Any] = {"tool": action.tool, "keys": [], "buttons": []}
                if action.tool == "sequence":
                    st0 = (action.params.get("steps") or [{}])[0]
                    if isinstance(st0, dict):
                        act_sum = {
                            "tool": "sequence",
                            "keys": list(st0.get("keys") or []),
                            "buttons": list(st0.get("buttons") or []),
                            "x": st0.get("x"),
                            "y": st0.get("y"),
                        }
                pred = getattr(getattr(agent, "system1", None), "last_prediction", None)
                recorder.add_frame(
                    obs.image,
                    tick=step_idx,
                    max_ticks=ticks,
                    score=raw_score,
                    delta_score=delta,
                    phase="active",
                    action_summary=act_sum,
                    target_xy=list(pred.target_xy) if (pred and pred.target_xy) else None,
                    thought=str(diag_now.get("last_thought") or ""),
                    blackboard_goal=str(diag_now.get("blackboard_goal") or ""),
                    decision_ms=dec_ms,
                    vlm_requests_ok=int(s1_now.get("requests_ok") or 0),
                    vlm_fallbacks=int(s1_now.get("fallback_count") or 0),
                    vlm_last_error=s1_now.get("last_error"),
                )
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

    norm_score = compute_normalized_score(
        raw_score,
        scoring={"floor": game_meta.get("floor", 0.0), "reference": game_meta.get("reference", 100.0)},
        reader=reader,
    )
    if norm_score is None:
        norm_score = 0.0

    return {
        "arm": arm.name,
        "game_id": gid,
        "genre": game_meta.get("genre"),
        "raw_score": round(raw_score, 4),
        "norm_score": round(float(norm_score), 4),
        "decisions": summary["decisions"],
        "mean_latency_ms": summary["mean_latency_ms"],
        "wall_s": round(time.perf_counter() - t0, 2),
        "replay_id": replay_meta["replay_id"] if replay_meta else None,
        "replay_video_url": replay_meta["video_url"] if replay_meta else None,
        "error": error_msg,
    }


def run_paired_ab(
    arm_a: ArmConfig,
    arm_b: ArmConfig,
    *,
    eval_dir: Path = Path("eval_games"),
    manifest_path: Path | None = None,
    games: list[str] | None = None,
    max_games: int = 20,
    ticks: int = 30,
    clock_mode: str = "realtime_20fps",
    seed: int = 42,
    record_video: bool = True,
    replays_dir: Path = Path("studio_workspace/replays"),
    out_json: Path | None = None,
    agent_factory: Callable[[ArmConfig], Any] | None = None,
) -> dict[str, Any]:
    """Run interleaved paired A/B evaluation (`A_i` then `B_i` on each game `i`) + 90% CI."""
    mpath = manifest_path or (eval_dir / "manifest.json")
    manifest = json.loads(mpath.read_text(encoding="utf-8"))
    all_games = list(manifest.get("games") or [])
    if games:
        wanted = set(games)
        selected = [g for g in all_games if g.get("game_id") in wanted]
    else:
        selected = all_games[: max(1, int(max_games))]
    if not selected:
        raise ValueError(f"No games found in {mpath}")

    readers_json = eval_dir / "readers.json"
    pairs: list[dict[str, Any]] = []
    scores_a: list[float] = []
    scores_b: list[float] = []

    for idx, gmeta in enumerate(selected, start=1):
        gid = str(gmeta["game_id"])
        print(f"[{idx}/{len(selected)}] Paired eval `{gid}` ({gmeta.get('genre')})...", flush=True)
        # Alternate execution order on odd/even games to eliminate time-drift bias
        if idx % 2 == 1:
            res_a = run_single_eval_episode(
                gmeta, arm_a, eval_dir=eval_dir, readers_json=readers_json,
                ticks=ticks, clock_mode=clock_mode, seed=seed,
                record_video=record_video, replays_dir=replays_dir, agent_factory=agent_factory,
            )
            res_b = run_single_eval_episode(
                gmeta, arm_b, eval_dir=eval_dir, readers_json=readers_json,
                ticks=ticks, clock_mode=clock_mode, seed=seed,
                record_video=record_video, replays_dir=replays_dir, agent_factory=agent_factory,
            )
        else:
            res_b = run_single_eval_episode(
                gmeta, arm_b, eval_dir=eval_dir, readers_json=readers_json,
                ticks=ticks, clock_mode=clock_mode, seed=seed,
                record_video=record_video, replays_dir=replays_dir, agent_factory=agent_factory,
            )
            res_a = run_single_eval_episode(
                gmeta, arm_a, eval_dir=eval_dir, readers_json=readers_json,
                ticks=ticks, clock_mode=clock_mode, seed=seed,
                record_video=record_video, replays_dir=replays_dir, agent_factory=agent_factory,
            )
        scores_a.append(res_a["norm_score"])
        scores_b.append(res_b["norm_score"])
        delta = round(res_b["norm_score"] - res_a["norm_score"], 4)
        pairs.append({"game_id": gid, "genre": gmeta.get("genre"), "arm_a": res_a, "arm_b": res_b, "delta_norm": delta})
        print(
            f"   -> {gid:<28} | A={res_a['norm_score']:6.3f} | B={res_b['norm_score']:6.3f} | "
            f"delta={delta:+7.3f}",
            flush=True,
        )

    boot = paired_bootstrap_ci(scores_a, scores_b, confidence=0.90, n_resamples=10_000, seed=seed)
    report = {
        "created_at": time.time(),
        "clock_mode": clock_mode,
        "ticks": ticks,
        "seed": seed,
        "arm_a": asdict(arm_a),
        "arm_b": asdict(arm_b),
        "bootstrap": asdict(boot),
        "pairs": pairs,
    }
    if out_json is not None:
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(
        f"\n=== Paired Bootstrap ({int(boot.confidence * 100)}% CI) ===\n"
        f"A ({arm_a.name})={boot.mean_a:.4f} | B ({arm_b.name})={boot.mean_b:.4f} | "
        f"Delta={boot.mean_delta:+.4f} CI=[{boot.ci_low:+.4f}, {boot.ci_high:+.4f}] | "
        f"W/T/L={boot.wins_b}/{boot.ties}/{boot.losses_b} | PROMOTE_B={boot.promote_b}",
        flush=True,
    )
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Paired interleaved A/B evaluator with 90% bootstrap CI.")
    parser.add_argument("--eval-dir", default="eval_games")
    parser.add_argument("--games", nargs="*", default=None)
    parser.add_argument("--max-games", type=int, default=20)
    parser.add_argument("--ticks", type=int, default=30)
    parser.add_argument("--clock-mode", default="realtime_20fps", choices=["realtime_20fps", "pause_the_clock"])
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--a-name", default="baseline")
    parser.add_argument("--a-url", default=None)
    parser.add_argument("--a-model", default="mPLUG/GUI-Owl-1.5-4B-Instruct")
    parser.add_argument("--a-dsl", action="store_true")
    parser.add_argument("--a-tier0", action="store_true")
    parser.add_argument("--b-name", default="candidate")
    parser.add_argument("--b-url", default=None)
    parser.add_argument("--b-model", default="mPLUG/GUI-Owl-1.5-4B-Instruct")
    parser.add_argument("--b-dsl", action="store_true")
    parser.add_argument("--b-tier0", action="store_true")
    parser.add_argument("--no-video", action="store_true")
    parser.add_argument("--out-json", default="studio_workspace/paired_eval_report.json")
    args = parser.parse_args(argv)

    arm_a = ArmConfig(
        name=args.a_name, s1_url=args.a_url, s1_model=args.a_model,
        s1_output_format="dsl" if args.a_dsl else "json",
        enable_tier0_plant=args.a_tier0,
    )
    arm_b = ArmConfig(
        name=args.b_name, s1_url=args.b_url, s1_model=args.b_model,
        s1_output_format="dsl" if args.b_dsl else "json",
        enable_tier0_plant=args.b_tier0,
    )
    run_paired_ab(
        arm_a,
        arm_b,
        eval_dir=Path(args.eval_dir),
        games=args.games,
        max_games=args.max_games,
        ticks=args.ticks,
        clock_mode=args.clock_mode,
        seed=args.seed,
        record_video=not args.no_video,
        out_json=Path(args.out_json),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
