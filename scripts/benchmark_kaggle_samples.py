"""Local end-to-end Playwright benchmark on the 4 official Kaggle sample games & `eval_games/`.

Drives real headless Chromium (`LOCKSTEP_JS`, `SEED_JS`, `NO_FULLSCREEN_JS`,
loopback HTTP serving, `obs.history`, optional D2' reply latency ticks) against:
- Official Kaggle public sample games (`asteroid_capitalist`, `blarglike`,
  `cavebots`, `off_line`) — strictly read-only, never modified or trained on!
- Any untouched human MIT games registered in `eval_games/manifest.json` (with
  external non-intrusive score readers from `eval_games/readers.py`).

Supports benchmarking Arch 2 (or Arch 1 / Arch 3) with either:
- Live OpenAI-compatible VLM HTTP servers (`--s1-url`, `--s2-url`, llama.cpp / vLLM / Ollama)
- Default local deterministic backends (for fast zero-GPU harness & protocol regression checks)

Example usage:
    # 1. Print copy-paste llama.cpp / vLLM server commands for local RTX 2070 (8 GB) or Kaggle RTX Pro 6000
    python scripts/benchmark_kaggle_samples.py --print-serve-commands

    # 2. Fast end-to-end Playwright smoke benchmark across all 4 official Kaggle samples
    python scripts/benchmark_kaggle_samples.py --ticks 15 --latency-ticks 1

    # 3. Live Arch 2 VLM benchmark against local llama-server / vLLM
    python scripts/benchmark_kaggle_samples.py --arch arch2 --ticks 60 \
      --s1-url http://127.0.0.1:8080/v1 --s1-model Qwen/Qwen3.5-4B \
      --s2-url http://127.0.0.1:8081/v1 --s2-model Qwen/Qwen3.6-35B-A3B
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
from env.playwright_harness import ClockMode, HarnessConfig, PlaywrightGGAHarness  # noqa: E402
from eval_games.readers import compute_normalized_score, get_eval_reader  # noqa: E402
from gga_core.base import SafeOfficialAgent  # noqa: E402
from gga_core.official import OFFICIAL_GGA_ROOT, load_games  # noqa: E402
from gga_core.registry import build_agent  # noqa: E402


def _frame_diff_pct(jpg_a: bytes, jpg_b: bytes) -> float:
    a = np.asarray(Image.open(io.BytesIO(jpg_a)).convert("RGB"), dtype=np.int16)
    b = np.asarray(Image.open(io.BytesIO(jpg_b)).convert("RGB"), dtype=np.int16)
    if a.shape != b.shape:
        return 100.0
    return round(float((np.abs(a - b).mean(axis=-1) > 8.0).mean() * 100.0), 2)


def _load_eval_manifest_targets(manifest_path: Path) -> list[dict[str, Any]]:
    if not manifest_path.is_file():
        return []
    raw = json.loads(manifest_path.read_text(encoding="utf-8"))
    targets: list[dict[str, Any]] = []
    for row in raw.get("games", []):
        entry_html = Path(row["entry_html"])
        if not entry_html.is_absolute():
            entry_html = (_REPO_ROOT / entry_html).resolve()
        if not entry_html.is_file():
            continue
        bundle_root_raw = row.get("bundle_root")
        bundle_root = (
            (_REPO_ROOT / bundle_root_raw).resolve()
            if bundle_root_raw and not Path(bundle_root_raw).is_absolute()
            else (Path(bundle_root_raw).resolve() if bundle_root_raw else entry_html.parent)
        )
        brief = row.get("brief") or {}
        targets.append(
            {
                "game_id": row["game_id"],
                "title": row.get("title") or row["game_id"],
                "genre": row.get("genre", ""),
                "entry_path": entry_html,
                "bundle_root": bundle_root,
                "viewport": tuple(row.get("viewport", [1600, 1000])),
                "full_viewport": bool(row.get("full_viewport", False)),
                "description": brief.get("description", ""),
                "controls": brief.get("controls", ""),
                "published": False,
                "scoring": row.get("scoring"),
                "source": "eval_manifest",
            }
        )
    return targets


def _load_official_targets(selected_ids: list[str] | None = None) -> list[dict[str, Any]]:
    specs = load_games()
    assets_root = OFFICIAL_GGA_ROOT / "assets"
    ids = selected_ids or sorted(specs.keys())
    targets: list[dict[str, Any]] = []
    for gid in ids:
        if gid not in specs:
            raise ValueError(f"Unknown official Kaggle sample game '{gid}'. Available: {sorted(specs)}")
        spec = specs[gid]
        targets.append(
            {
                "game_id": spec.id,
                "title": spec.title,
                "genre": spec.genre,
                "entry_path": (assets_root / spec.entry).resolve(),
                "bundle_root": assets_root.resolve(),
                "viewport": tuple(spec.viewport),
                "full_viewport": bool(spec.full_viewport),
                "description": spec.description,
                "controls": spec.controls,
                "published": bool(spec.published),
                "scoring": spec.scoring,
                "source": "official_sample",
            }
        )
    return targets


def _build_benchmark_agent(
    *,
    arch_key: str,
    s1_url: str | None,
    s1_model: str,
    s2_url: str | None,
    s2_model: str,
    image_mode: str,
    s1_api_key: str | None,
    s2_api_key: str | None,
    s1_timeout_s: float,
    s2_timeout_s: float,
) -> Any:
    if s1_url or s2_url:
        if arch_key != "arch2":
            raise ValueError("--s1-url / --s2-url live VLM HTTP endpoints are wired to --arch arch2.")
        if s1_url:
            return SplitReflexPlannerAgent.from_vlm_endpoints(
                system1_url=s1_url,
                system1_model=s1_model,
                system2_url=s2_url,
                system2_model=s2_model,
                image_mode=image_mode,
                enable_async_thread=True,
                system1_api_key=s1_api_key,
                system2_api_key=s2_api_key,
                system1_timeout_s=s1_timeout_s,
                system2_timeout_s=s2_timeout_s,
            )
    return build_agent(arch_key)


def benchmark_single_target(
    target: dict[str, Any],
    *,
    arch_key: str = "arch2",
    ticks: int = 20,
    clock_mode: ClockMode = ClockMode.PAUSE_THE_CLOCK,
    latency_ticks: int = 1,
    s1_url: str | None = None,
    s1_model: str = "Qwen/Qwen3.5-4B",
    s2_url: str | None = None,
    s2_model: str = "Qwen/Qwen3.6-35B-A3B",
    image_mode: str = "motion_strip",
    s1_api_key: str | None = None,
    s2_api_key: str | None = None,
    s1_timeout_s: float = 2.5,
    s2_timeout_s: float = 12.0,
    headless: bool = True,
) -> dict[str, Any]:
    """Run one Playwright lockstep episode on a Kaggle sample or eval game."""
    reader = get_eval_reader(target["game_id"])
    cfg = HarnessConfig(
        clock_mode=clock_mode,
        viewport=target["viewport"],
        full_viewport=target["full_viewport"],
        headless=headless,
        read_train_state=False,
        simulated_latency_ticks=latency_ticks,
    )
    harness = PlaywrightGGAHarness(
        target["entry_path"],
        description=target["description"],
        controls=target["controls"],
        game_id=target["game_id"],
        title=target["title"],
        genre=target["genre"],
        published=target["published"],
        config=cfg,
        bundle_root=target["bundle_root"],
        eval_reader=reader,
    )
    agent = _build_benchmark_agent(
        arch_key=arch_key,
        s1_url=s1_url,
        s1_model=s1_model,
        s2_url=s2_url,
        s2_model=s2_model,
        image_mode=image_mode,
        s1_api_key=s1_api_key,
        s2_api_key=s2_api_key,
        s1_timeout_s=s1_timeout_s,
        s2_timeout_s=s2_timeout_s,
    )
    safe = SafeOfficialAgent(agent, strict_validate=True)

    t0 = time.perf_counter()
    tool_counts: dict[str, int] = {}
    history_samples = 0
    max_visual_delta = 0.0
    first_img = b""
    last_img = b""
    best_eval_score: float | None = None
    error_msg: str | None = None

    try:
        obs = harness.reset()
        first_img = obs.image
        last_img = obs.image
        tools = harness.tools()
        for _ in range(max(1, ticks)):
            action = safe.step(obs, tools)
            tool_counts[action.tool] = tool_counts.get(action.tool, 0) + 1
            obs, _reward, done, step_info = harness.step(action)
            last_img = obs.image
            if obs.history:
                history_samples += len(obs.history)
            max_visual_delta = max(max_visual_delta, _frame_diff_pct(first_img, last_img))
            if step_info.get("best_eval_score") is not None:
                best_eval_score = float(step_info["best_eval_score"])
            if done:
                break
    except Exception as exc:
        error_msg = f"{type(exc).__name__}: {exc}"
    finally:
        safe.close()
        harness.close()

    wall_s = round(time.perf_counter() - t0, 2)
    summary = safe.summary()
    diag = agent.diagnostics()
    norm_score = compute_normalized_score(
        best_eval_score,
        scoring=target.get("scoring"),
        reader=reader,
    )
    return {
        "game_id": target["game_id"],
        "source": target["source"],
        "viewport": list(target["viewport"]),
        "architecture_id": summary["architecture_id"],
        "ticks_requested": ticks,
        "decisions": summary["decisions"],
        "wall_s": wall_s,
        "mean_latency_ms": summary["mean_latency_ms"],
        "p95_latency_ms": summary["p95_latency_ms"],
        "skips": harness.executor.total_skips,
        "cancellations": harness.executor.total_cancellations,
        "refusals": harness.executor.total_refusals,
        "visual_delta_pct": max_visual_delta,
        "history_frames_seen": history_samples,
        "has_eval_reader": reader is not None,
        "raw_score": best_eval_score,
        "normalized_score": norm_score,
        "tool_counts": tool_counts,
        "diagnostics": diag,
        "error": error_msg,
    }


def print_serve_commands() -> None:
    print(
        """
=== Local RTX 2070 (8 GB VRAM) — Fast Arch 2 System 1 Serving ===
1. llama.cpp (`llama-server`, recommended for 8 GB Windows GPU):
   llama-server --host 127.0.0.1 --port 8080 \\
     -m Qwen3.5-4B-Q4_K_M.gguf --mmproj mmproj-Qwen3.5-4B-F16.gguf \\
     -ngl 99 -c 4096 --flash-attn on

2. Then run Arch 2 live against the 4 official Kaggle sample games:
   python scripts/benchmark_kaggle_samples.py --arch arch2 --ticks 40 \\
     --s1-url http://127.0.0.1:8080/v1 --s1-model Qwen/Qwen3.5-4B \\
     --image-mode motion_strip

=== Kaggle RTX Pro 6000 (96 GB VRAM) — Full Dual-Model Arch 2 ===
  # System 1 (~10 GB VRAM, 5 Hz reflex):
  vllm serve Qwen/Qwen3.5-4B --port 8080 --gpu-memory-utilization 0.16 --max-model-len 4096

  # System 2 (~44 GB VRAM, 0.33 Hz async coach):
  vllm serve Qwen/Qwen3.6-35B-A3B --port 8081 --gpu-memory-utilization 0.55 --max-model-len 8192
""".strip()
    )


def _print_results_table(results: list[dict[str, Any]]) -> None:
    hdr = (
        f"{'Game':<22} | {'Viewport':<9} | {'Dec':>4} | {'Mean ms':>8} | "
        f"{'P95 ms':>8} | {'Refused':>7} | {'ΔVis %':>7} | {'Score':>8} | {'Status'}"
    )
    print(hdr)
    print("-" * len(hdr))
    for r in results:
        vp = f"{r['viewport'][0]}x{r['viewport'][1]}"
        score_str = f"{r['raw_score']:.1f}" if r["raw_score"] is not None else "n/a"
        status = "ERR" if r["error"] else "OK"
        print(
            f"{r['game_id']:<22} | {vp:<9} | {r['decisions']:>4} | "
            f"{r['mean_latency_ms']:>8.2f} | {r['p95_latency_ms']:>8.2f} | "
            f"{r['refusals']:>7} | {r['visual_delta_pct']:>7.1f} | {score_str:>8} | {status}"
        )
        if r["error"]:
            print(f"   -> {r['error']}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Benchmark Arch 2 / Arch 1 / Arch 3 on official Kaggle sample games & eval_games/."
    )
    parser.add_argument("--arch", default="arch2", choices=["arch1", "arch2", "arch3"])
    parser.add_argument(
        "--games",
        nargs="*",
        default=None,
        help="Official game IDs (default: all 4 Kaggle samples: asteroid_capitalist blarglike cavebots off_line).",
    )
    parser.add_argument(
        "--include-eval-manifest",
        action="store_true",
        help="Also benchmark untouched human MIT games in eval_games/manifest.json.",
    )
    parser.add_argument("--ticks", type=int, default=15, help="200 ms decision ticks per game.")
    parser.add_argument(
        "--clock",
        default="pause",
        choices=["pause", "realtime"],
        help="pause (fast lockstep) or realtime (20 FPS paced).",
    )
    parser.add_argument("--latency-ticks", type=int, default=1, help="Simulated D2' reply delay ticks (0..2).")
    parser.add_argument("--s1-url", default=None, help="OpenAI-compatible System 1 base URL (e.g. http://127.0.0.1:8080/v1).")
    parser.add_argument("--s1-model", default="Qwen/Qwen3.5-4B")
    parser.add_argument("--s2-url", default=None, help="Optional OpenAI-compatible System 2 base URL.")
    parser.add_argument("--s2-model", default="Qwen/Qwen3.6-35B-A3B")
    parser.add_argument("--image-mode", default="motion_strip", choices=["motion_strip", "multi_image"])
    parser.add_argument("--s1-api-key", default=None)
    parser.add_argument("--s2-api-key", default=None)
    parser.add_argument("--s1-timeout", type=float, default=2.5)
    parser.add_argument("--s2-timeout", type=float, default=12.0)
    parser.add_argument("--headed", action="store_true", help="Show visible Chromium desktop window while benchmarking.")
    parser.add_argument("--out-json", default=None, help="Optional output path for JSON benchmark report.")
    parser.add_argument("--print-serve-commands", action="store_true")
    args = parser.parse_args(argv)

    if args.print_serve_commands:
        print_serve_commands()
        return 0

    targets = _load_official_targets(args.games)
    if args.include_eval_manifest:
        targets.extend(_load_eval_manifest_targets(_REPO_ROOT / "eval_games" / "manifest.json"))

    clock_mode = ClockMode.REALTIME_20FPS if args.clock == "realtime" else ClockMode.PAUSE_THE_CLOCK
    results: list[dict[str, Any]] = []
    for t in targets:
        res = benchmark_single_target(
            t,
            arch_key=args.arch,
            ticks=args.ticks,
            clock_mode=clock_mode,
            latency_ticks=args.latency_ticks,
            s1_url=args.s1_url,
            s1_model=args.s1_model,
            s2_url=args.s2_url,
            s2_model=args.s2_model,
            image_mode=args.image_mode,
            s1_api_key=args.s1_api_key,
            s2_api_key=args.s2_api_key,
            s1_timeout_s=args.s1_timeout,
            s2_timeout_s=args.s2_timeout,
            headless=not args.headed,
        )
        results.append(res)

    _print_results_table(results)
    if args.out_json:
        out_path = Path(args.out_json)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps({"results": results}, indent=2), encoding="utf-8")
        print(f"\nSaved report -> {out_path}")

    return 1 if any(r["error"] for r in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
