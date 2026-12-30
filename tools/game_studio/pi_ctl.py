"""Programmatic CLI Orchestrator for Pi Coding Agent inside GGA Game Studio.

Designed so an external orchestrator (e.g., Antigravity, automation scripts, or
human terminal workflows) can prompt Pi, watch structured live progress, steer,
follow up, or abort — while GGA Game Studio (`http://127.0.0.1:8765`) mirrors
every tool call, diff, and QA result live in the user's browser!

Examples:
    python -m tools.game_studio.pi_ctl status
    python -m tools.game_studio.pi_ctl models
    python -m tools.game_studio.pi_ctl prompt neon_drift_001 "Add boost particles and combo HUD" --wait
    python -m tools.game_studio.pi_ctl generate "Neon top-down mech arena" --genre top_down_shooter --viewport 1600x1000 --wait
    python -m tools.game_studio.pi_ctl watch pi_17355_ab12cd --wait
    python -m tools.game_studio.pi_ctl steer pi_17355_ab12cd "Keep hitbox forgiving and add screen shake"
    python -m tools.game_studio.pi_ctl abort pi_17355_ab12cd
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from typing import Any

import httpx

DEFAULT_STUDIO_URL = "http://127.0.0.1:8765"


def _parse_viewport(raw: str) -> list[int]:
    parts = raw.lower().replace("*", "x").split("x")
    if len(parts) != 2:
        raise ValueError(f"Invalid viewport '{raw}'. Expected WIDTHxHEIGHT (e.g. 1600x1000).")
    return [int(parts[0].strip()), int(parts[1].strip())]


def _studio_reachable(base_url: str, timeout_s: float = 1.5) -> bool:
    try:
        r = httpx.get(f"{base_url.rstrip('/')}/api/health", timeout=timeout_s)
        return r.status_code == 200
    except Exception:
        return False


def _http_json(
    method: str,
    base_url: str,
    path: str,
    *,
    payload: dict[str, Any] | None = None,
    params: dict[str, Any] | None = None,
    timeout_s: float = 30.0,
) -> dict[str, Any]:
    url = f"{base_url.rstrip('/')}{path}"
    resp = httpx.request(method, url, json=payload, params=params, timeout=timeout_s)
    try:
        data = resp.json()
    except Exception:
        resp.raise_for_status()
        return {"raw": resp.text}
    if resp.status_code >= 400:
        detail = data.get("detail") if isinstance(data, dict) else resp.text
        raise RuntimeError(f"Studio API {resp.status_code}: {detail}")
    return data


def _print_event_human(ev: dict[str, Any]) -> None:
    kind = ev.get("kind", "")
    summary = ev.get("summary", "")
    if kind == "text_delta":
        sys.stdout.write(summary)
        sys.stdout.flush()
    elif kind == "thinking_delta":
        return
    else:
        sys.stdout.write(f"\n[{ev.get('seq', '?')}:{kind}] {summary}\n")
        sys.stdout.flush()


def _watch_remote_run(
    base_url: str,
    run_id: str,
    *,
    wait: bool,
    as_json: bool,
    poll_interval_s: float = 0.4,
) -> dict[str, Any]:
    since_seq = 0
    while True:
        snap = _http_json("GET", base_url, f"/api/pi/runs/{run_id}", params={"since_seq": since_seq})
        events = snap.get("events") or []
        for ev in events:
            since_seq = max(since_seq, int(ev.get("seq", 0)))
            if not as_json:
                _print_event_human(ev)
        status = snap.get("status")
        if not wait or status in ("completed", "aborted", "failed"):
            return snap
        time.sleep(poll_interval_s)


def _print_summary(snap: dict[str, Any], *, as_json: bool) -> None:
    if as_json:
        print(json.dumps(snap, indent=2, ensure_ascii=False))
        return
    print(f"\n--- Pi Run Summary ({snap.get('run_id')}) ---")
    print(f"Game: {snap.get('game_id')} | Mode: {snap.get('mode')} | Status: {snap.get('status')}")
    if snap.get("pi_provider") or snap.get("pi_model"):
        print(f"Model: {snap.get('pi_provider') or ''}/{snap.get('pi_model') or ''}")
    print(
        f"Turns: {snap.get('turns', 0)} | Tools: {len(snap.get('tool_calls') or [])} | "
        f"Code Updated: {snap.get('code_updated')} | Revision: v{snap.get('new_revision')}"
    )
    qa = snap.get("qa_report") or {}
    if qa:
        print(f"Static QA: {'PASS' if qa.get('passed') else 'FAIL'}")
    usage = snap.get("usage") or {}
    if usage:
        tok = usage.get("totalTokens")
        cost = (usage.get("cost") or {}).get("total") if isinstance(usage.get("cost"), dict) else None
        extra = f"Tokens: {tok}" + (f" | Cost: ${cost:.4f}" if isinstance(cost, (int, float)) else "")
        print(extra)
    if snap.get("error"):
        print(f"Error: {snap['error']}")
    if snap.get("latency_ms") is not None:
        print(f"Latency: {snap['latency_ms']} ms")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="python -m tools.game_studio.pi_ctl",
        description="Programmatic orchestrator CLI for Pi Coding Agent in GGA Game Studio.",
    )
    p.add_argument(
        "--url",
        default=DEFAULT_STUDIO_URL,
        help=f"Running GGA Game Studio base URL (default: {DEFAULT_STUDIO_URL}).",
    )
    p.add_argument(
        "--standalone",
        action="store_true",
        help="Run Pi directly against local studio_workspace without calling the HTTP server.",
    )
    p.add_argument("--json", dest="as_json", action="store_true", help="Emit machine-readable JSON output.")

    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status", help="Show Pi CLI installation, version, ready models, and active runs.")
    sub.add_parser("models", help="List available models discovered inside Pi.")

    p_runs = sub.add_parser("runs", help="List orchestrated Pi runs.")
    p_runs.add_argument("--game-id", default=None)
    p_runs.add_argument("--status", default=None)
    p_runs.add_argument("--limit", type=int, default=20)

    p_prompt = sub.add_parser("prompt", help="Send a coding instruction to Pi for an existing staged game.")
    p_prompt.add_argument("game_id", help="Target game_id in GGA Game Studio (e.g. neon_drift_001).")
    p_prompt.add_argument("instruction", help="Natural-language coding instruction for Pi.")
    p_prompt.add_argument("--model", default=None, help="Optional Pi model (e.g. vultr/deepseek-v4.1-flash-1214).")
    p_prompt.add_argument("--provider", default=None, help="Optional explicit Pi provider name.")
    p_prompt.add_argument("--thinking", default=None, choices=["off", "minimal", "low", "medium", "high", "xhigh", "max"])
    p_prompt.add_argument("--allow-shell", action="store_true", help="Opt-in to enable Pi's bash tool inside workdir.")
    p_prompt.add_argument("--wait", action="store_true", help="Stream progress and wait until Pi settles.")

    p_gen = sub.add_parser("generate", help="Ask Pi to build a brand-new offline HTML5 game from scratch.")
    p_gen.add_argument("prompt", help="Creative brief & mechanics for the new HTML5 game.")
    p_gen.add_argument("--genre", default="dodging_arcade", help="One of the 10 GGA genres.")
    p_gen.add_argument("--viewport", default="1600x1000", help="Logical viewport WxH (default: 1600x1000).")
    p_gen.add_argument("--game-id", default=None, help="Optional custom game_id.")
    p_gen.add_argument("--model", default=None, help="Optional Pi model.")
    p_gen.add_argument("--provider", default=None, help="Optional explicit Pi provider.")
    p_gen.add_argument("--thinking", default=None, choices=["off", "minimal", "low", "medium", "high", "xhigh", "max"])
    p_gen.add_argument("--allow-shell", action="store_true")
    p_gen.add_argument("--wait", action="store_true", help="Stream progress and wait until Pi settles.")

    p_watch = sub.add_parser("watch", help="Inspect or stream progress of a Pi run by run_id.")
    p_watch.add_argument("run_id")
    p_watch.add_argument("--wait", action="store_true", help="Keep polling until completed/aborted/failed.")

    p_steer = sub.add_parser("steer", help="Send a live steering message to a running Pi agent.")
    p_steer.add_argument("run_id")
    p_steer.add_argument("message")

    p_follow = sub.add_parser("follow-up", help="Queue a follow-up message on a running Pi agent.")
    p_follow.add_argument("run_id")
    p_follow.add_argument("message")

    p_abort = sub.add_parser("abort", help="Abort a running Pi agent cleanly.")
    p_abort.add_argument("run_id")

    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    use_remote = (not args.standalone) and _studio_reachable(args.url)

    if use_remote:
        return _run_remote(args)
    return _run_standalone(args)


def _run_remote(args: argparse.Namespace) -> int:
    url = args.url
    if args.cmd == "status":
        data = _http_json("GET", url, "/api/pi/status")
        if args.as_json:
            print(json.dumps(data, indent=2))
        else:
            rt = data.get("runtime") or {}
            print(f"Studio: {url} (connected)")
            print(f"Pi CLI: installed={rt.get('installed')} version={rt.get('version')} path={rt.get('cli_path')}")
            print(f"Default model: {rt.get('default_model')} | Ready models: {len(rt.get('models') or [])}")
            print(f"Active runs: {data.get('active_runs', 0)} | Total tracked runs: {data.get('total_runs', 0)}")
        return 0

    if args.cmd == "models":
        data = _http_json("GET", url, "/api/pi/status", params={"refresh": "true"})
        models = (data.get("runtime") or {}).get("models") or []
        if args.as_json:
            print(json.dumps(models, indent=2))
        else:
            for m in models:
                print(
                    f"- {m['id']} (name={m.get('name')}, reasoning={m.get('reasoning')}, "
                    f"images={m.get('supports_images')}, ctx={m.get('context_window')})"
                )
            if not models:
                print("No ready models reported by Pi. Run `pi auth login <provider> --api-key`.")
        return 0

    if args.cmd == "runs":
        params: dict[str, Any] = {"limit": args.limit}
        if args.game_id:
            params["game_id"] = args.game_id
        if args.status:
            params["status"] = args.status
        data = _http_json("GET", url, "/api/pi/runs", params=params)
        runs = data.get("runs") or []
        if args.as_json:
            print(json.dumps(runs, indent=2))
        else:
            for r in runs:
                print(
                    f"{r['run_id']}  [{r['status']:9s}]  {r['mode']:8s}  {r['game_id']}  "
                    f"turns={r.get('turns', 0)} tools={len(r.get('tool_calls') or [])} "
                    f"rev=v{r.get('new_revision')} :: {r.get('instruction', '')[:60]}"
                )
            if not runs:
                print("No Pi runs recorded yet.")
        return 0

    if args.cmd == "prompt":
        snap = _http_json(
            "POST",
            url,
            "/api/pi/runs",
            payload={
                "mode": "edit",
                "game_id": args.game_id,
                "instruction": args.instruction,
                "provider": args.provider,
                "model": args.model,
                "thinking_level": args.thinking,
                "allow_shell": args.allow_shell,
            },
        )
        run_id = snap["run_id"]
        if args.wait:
            final = _watch_remote_run(url, run_id, wait=True, as_json=args.as_json)
            _print_summary(final, as_json=args.as_json)
            return 0 if final.get("status") == "completed" else 1
        _print_summary(snap, as_json=args.as_json)
        return 0

    if args.cmd == "generate":
        vp = _parse_viewport(args.viewport)
        snap = _http_json(
            "POST",
            url,
            "/api/pi/runs",
            payload={
                "mode": "generate",
                "game_id": args.game_id,
                "instruction": args.prompt,
                "genre": args.genre,
                "viewport": vp,
                "provider": args.provider,
                "model": args.model,
                "thinking_level": args.thinking,
                "allow_shell": args.allow_shell,
            },
        )
        run_id = snap["run_id"]
        if args.wait:
            final = _watch_remote_run(url, run_id, wait=True, as_json=args.as_json)
            _print_summary(final, as_json=args.as_json)
            return 0 if final.get("status") == "completed" else 1
        _print_summary(snap, as_json=args.as_json)
        return 0

    if args.cmd == "watch":
        snap = _watch_remote_run(url, args.run_id, wait=args.wait, as_json=args.as_json)
        _print_summary(snap, as_json=args.as_json)
        return 0

    if args.cmd == "steer":
        snap = _http_json("POST", url, f"/api/pi/runs/{args.run_id}/steer", payload={"message": args.message})
        _print_summary(snap, as_json=args.as_json)
        return 0

    if args.cmd == "follow-up":
        snap = _http_json("POST", url, f"/api/pi/runs/{args.run_id}/follow-up", payload={"message": args.message})
        _print_summary(snap, as_json=args.as_json)
        return 0

    if args.cmd == "abort":
        snap = _http_json("POST", url, f"/api/pi/runs/{args.run_id}/abort")
        _print_summary(snap, as_json=args.as_json)
        return 0

    raise ValueError(f"Unsupported command: {args.cmd}")


def _run_standalone(args: argparse.Namespace) -> int:
    from tools.game_studio.catalog import StudioCatalog
    from tools.game_studio.pi_bridge import PiOrchestrator

    cat = StudioCatalog()
    orch = PiOrchestrator(cat)

    if args.cmd == "status":
        rt = orch.runtime_info(refresh=True).to_dict()
        runs = orch.list_runs()
        out = {
            "mode": "standalone",
            "runtime": rt,
            "active_runs": sum(1 for r in runs if r["status"] in ("queued", "running")),
            "total_runs": len(runs),
        }
        print(json.dumps(out, indent=2))
        return 0

    if args.cmd == "models":
        rt = orch.runtime_info(refresh=True).to_dict()
        print(json.dumps(rt.get("models") or [], indent=2))
        return 0

    if args.cmd == "runs":
        runs = orch.list_runs(game_id=args.game_id, status=args.status, limit=args.limit)
        print(json.dumps(runs, indent=2))
        return 0

    if args.cmd == "prompt":
        snap = orch.start_edit_run(
            args.game_id,
            args.instruction,
            provider=args.provider,
            model=args.model,
            thinking_level=args.thinking,
            allow_shell=args.allow_shell,
            wait=True,
        )
        _print_summary(snap, as_json=args.as_json)
        return 0 if snap.get("status") == "completed" else 1

    if args.cmd == "generate":
        vp = _parse_viewport(args.viewport)
        snap = orch.start_generate_run(
            prompt=args.prompt,
            genre=args.genre,
            viewport=(vp[0], vp[1]),
            game_id=args.game_id,
            provider=args.provider,
            model=args.model,
            thinking_level=args.thinking,
            allow_shell=args.allow_shell,
            wait=True,
        )
        _print_summary(snap, as_json=args.as_json)
        return 0 if snap.get("status") == "completed" else 1

    if args.cmd == "watch":
        snap = orch.get_run(args.run_id)
        _print_summary(snap, as_json=args.as_json)
        return 0

    raise RuntimeError(
        f"Command '{args.cmd}' requires the live GGA Game Studio server running at {args.url}."
    )


if __name__ == "__main__":
    raise SystemExit(main())
