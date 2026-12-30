"""Watch Arch 2 (`Qwen3.5-4B` via local `llama-server`) play ANY game in a visible Chromium window.

Auto-resolves both official Kaggle sample games (`off_line`, `blarglike`,
`cavebots`, `asteroid_capitalist`) AND staged GGA Game Studio games
(`bastion_core_001`, `fac_platformer_001`, `fac_idle_clicker_001`, etc.).

Opens a real visible Chromium window (`headless=False`) with a clean target
reticle and action HUD overlay (hidden during screenshot capture so the VLM
always sees 100% unmodified game pixels) while printing every decision live.

Usage:
    python scripts/watch_arch2_play.py --game bastion_core_001 --ticks 40
    python scripts/watch_arch2_play.py --game off_line --ticks 40
    python scripts/watch_arch2_play.py --game fac_platformer_001 --ticks 50
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from tools.game_studio.catalog import StudioCatalog  # noqa: E402
from tools.game_studio.live_play import (  # noqa: E402
    DEFAULT_LOCAL_VLM_MODEL,
    DEFAULT_LOCAL_VLM_URL,
    LivePlayManager,
    probe_local_vlm,
)


def _resolve_game_id(catalog: StudioCatalog, raw_id: str) -> str:
    entries = {e.game_id: e for e in catalog.list_entries()}
    if raw_id in entries:
        return raw_id
    if f"official_{raw_id}" in entries:
        return f"official_{raw_id}"
    available = ", ".join(sorted(entries.keys()))
    raise ValueError(f"Unknown game '{raw_id}'. Available: {available}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Watch Arch 2 (Qwen3.5-4B-MTP) play a game live in a visible Chromium window."
    )
    parser.add_argument(
        "--game",
        default="bastion_core_001",
        help="Game ID (staged game like bastion_core_001 / fac_platformer_001, or Kaggle sample like off_line / blarglike).",
    )
    parser.add_argument("--ticks", type=int, default=40, help="Number of 200 ms decision ticks.")
    parser.add_argument("--s1-url", default=DEFAULT_LOCAL_VLM_URL, help="OpenAI-compatible System 1 VLM base URL.")
    parser.add_argument("--s1-model", default=DEFAULT_LOCAL_VLM_MODEL)
    parser.add_argument("--s2-url", default=None, help="Optional System 2 VLM base URL.")
    parser.add_argument("--s2-model", default="Qwen/Qwen4-35B-A3B")
    parser.add_argument("--image-mode", default="multi_image", choices=["multi_image", "single_image", "motion_strip"])
    parser.add_argument("--max-image-dim", type=int, default=640)
    parser.add_argument("--clock-mode", default="pause_the_clock", choices=["pause_the_clock", "realtime_20fps"])
    parser.add_argument("--thinking", action="store_true", help="Enable native Qwen3.5 <think> channel (needs reasoning-budget > 0).")
    parser.add_argument("--latency-ticks", type=int, default=0)
    parser.add_argument("--headless", action="store_true", help="Run without opening a visible desktop browser window.")
    parser.add_argument("--mock", action="store_true", help="Use deterministic local CPU mock instead of live VLM.")
    args = parser.parse_args(argv)

    catalog = StudioCatalog()
    gid = _resolve_game_id(catalog, args.game)
    vlm_info = probe_local_vlm(args.s1_url) if not args.mock else {"reachable": False}
    if not args.mock and not vlm_info["reachable"]:
        print(
            f"[WARN] Local VLM server at {args.s1_url} is not reachable — falling back to Arch 2 mock.\n"
            f"       Start it first with: python scripts/serve_arch2_local.py",
            flush=True,
        )

    mgr = LivePlayManager(catalog)
    snap = mgr.start_run(
        gid,
        ticks=args.ticks,
        s1_url=args.s1_url,
        s1_model=args.s1_model,
        s2_url=args.s2_url,
        s2_model=args.s2_model,
        image_mode=args.image_mode,
        max_image_dim=args.max_image_dim,
        clock_mode=args.clock_mode,
        enable_thinking=args.thinking,
        use_vlm=not args.mock,
        headed=not args.headless,
        latency_ticks=args.latency_ticks,
    )
    run_id = snap["run_id"]
    print(
        f"Watching `{gid}` ({snap['viewport'][0]}x{snap['viewport'][1]}) | "
        f"model={snap['model']} | headed={snap['headed']} | ticks={args.ticks} | Ctrl+C to stop",
        flush=True,
    )

    last_tick = -1
    try:
        for frame_snap in mgr.iter_frames(run_id, heartbeat_s=5.0):
            if frame_snap is None:
                continue
            tk = int(frame_snap.get("tick") or 0)
            if tk > last_tick and tk > 0:
                last_tick = tk
                act = frame_snap.get("last_action") or {}
                keys = "+".join(act.get("keys") or []) or (
                    "+".join(act.get("buttons") or []) + f"({act.get('x')},{act.get('y')})"
                    if act.get("buttons")
                    else act.get("tool", "skip")
                )
                print(
                    f"  tick {tk:03d}/{args.ticks:03d} | {frame_snap['last_decision_ms']:6.1f} ms | "
                    f"action={keys:<24} | target={frame_snap.get('target_xy')} | "
                    f"phase={frame_snap.get('phase'):<8} | score={frame_snap.get('score')}",
                    flush=True,
                )
                thought = (frame_snap.get("last_thought") or "").strip()
                if thought:
                    print(f"       thought: {thought[:160]}", flush=True)
    except KeyboardInterrupt:
        print("\nStopping live watch session...", flush=True)
        mgr.stop_run(run_id)

    final = mgr.get_run(run_id, include_frame=False)
    print(
        f"\nFinished `{gid}`: status={final['status']} | ticks={final['tick']} | "
        f"max_score={final['max_score']} | vlm_ok={final['vlm_requests_ok']} | "
        f"vlm_mean_ms={final['vlm_mean_ms']:.1f} | refusals={final['refusals']}",
        flush=True,
    )
    if final.get("error"):
        print(f"Error: {final['error']}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
