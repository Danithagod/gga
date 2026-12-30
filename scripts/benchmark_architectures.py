"""Side-by-side smoke test & latency benchmark across Arch 1, Arch 2, and Arch 3.

Runs all three registered architectures on the identical `DeterministicSimHarness`
speaking the EXACT official `generalist-gaming-agent/gga/protocol.py` v1.3
contract (`Observation`, `ToolSpec`, `Action`, `gga.protocol.validate()`).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from env.playwright_harness import DeterministicSimHarness  # noqa: E402
from gga_core.base import SafeOfficialAgent  # noqa: E402
from gga_core.registry import build_agent, list_architectures  # noqa: E402


def benchmark_architecture(
    arch_key: str,
    *,
    ticks: int = 40,
    seed: int = 42,
    viewport: tuple[int, int] = (640, 640),
) -> dict[str, Any]:
    sim = DeterministicSimHarness(max_ticks=ticks, seed=seed, viewport=viewport)
    obs = sim.reset()
    tools = sim.tools()
    agent = build_agent(arch_key)
    safe = SafeOfficialAgent(agent, strict_validate=True)
    tool_counts: dict[str, int] = {}
    total_reward = 0.0

    try:
        for _ in range(ticks):
            action = safe.step(obs, tools)
            tool_counts[action.tool] = tool_counts.get(action.tool, 0) + 1
            obs, reward, done, _info = sim.step(action)
            total_reward += reward
            if done:
                break
    finally:
        safe.close()

    summary = safe.summary()
    summary["score"] = round(total_reward, 3)
    summary["tool_counts"] = tool_counts
    summary["cancellations"] = sim.executor.total_cancellations
    summary["skips_executed"] = sim.executor.total_skips
    summary["refusals"] = sim.executor.total_refusals
    return summary


def run_all_benchmarks(
    *,
    ticks: int = 40,
    seed: int = 42,
    viewport: tuple[int, int] = (640, 640),
) -> list[dict[str, Any]]:
    return [
        benchmark_architecture(spec.key, ticks=ticks, seed=seed, viewport=viewport)
        for spec in list_architectures()
    ]


def _print_table(results: list[dict[str, Any]]) -> None:
    header = (
        f"{'Architecture':<36} | {'Ticks':>5} | {'Score':>6} | "
        f"{'Mean ms':>8} | {'P95 ms':>8} | {'Skips':>5} | {'Cancels':>7} | {'Refused':>7}"
    )
    print(header)
    print("-" * len(header))
    for r in results:
        print(
            f"{r['architecture_id']:<36} | {r['decisions']:>5} | {r['score']:>6.2f} | "
            f"{r['mean_latency_ms']:>8.3f} | {r['p95_latency_ms']:>8.3f} | "
            f"{r['skips_executed']:>5} | {r['cancellations']:>7} | {r['refusals']:>7}"
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Benchmark Arch 1, Arch 2, and Arch 3 under official GGA v1.3 protocol."
    )
    parser.add_argument("--ticks", type=int, default=40, help="Number of 200 ms grid points.")
    parser.add_argument("--seed", type=int, default=42, help="Deterministic simulator seed.")
    parser.add_argument("--width", type=int, default=640, help="Viewport width (e.g. 1600, 640).")
    parser.add_argument("--height", type=int, default=640, help="Viewport height (e.g. 1000, 900, 640).")
    args = parser.parse_args(argv)
    results = run_all_benchmarks(
        ticks=args.ticks,
        seed=args.seed,
        viewport=(args.width, args.height),
    )
    _print_table(results)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
