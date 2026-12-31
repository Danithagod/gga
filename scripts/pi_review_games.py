"""Batch Pi visual review & UI/instruction simplification pass for GGA Game Studio games.

For each selected game (`train` and/or `qa_pass`):
1. Stitches its 4 Studio Playwright probe frames (`init`, `opened`, `active`, `reset`)
   into a crisp labeled 2x2 contact sheet (white gutters + bold headers) and attaches it
   to a Pi edit run (`vultr/deepseek-v4.1-flash-1214`, vision-capable).
2. Instructs Pi to:
   - Verify the game is genuinely playable, winnable/scorable, responsive, and bug-free.
   - Simplify the screen layout, instructions, and HUD so text is large, short,
     high-contrast, uncluttered, and immediately readable at a glance.
   - Preserve 100% offline single-file HTML5, exact logical viewport, zero scrollbars,
     and accurate `window.__TRAIN_STATE__` + concise `brief.json`.
3. Re-runs full 7-check headless Chromium QA (`run_playwright_qa(..., qa_profile="train")`)
   and refreshes all 4 Studio probe frames.
4. Runs 1 surgical auto-repair on any QA regression, and automatically rolls back to the
   pre-review revision if QA still fails — guaranteeing zero broken games.
5. Re-exports `train_games/` manifests so approved training games stay 100% synced.
"""

from __future__ import annotations

import argparse
import base64
import io
import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from tools.game_studio.batch_factory import build_repair_instruction  # noqa: E402
from tools.game_studio.catalog import StudioCatalog  # noqa: E402
from tools.game_studio.pi_bridge import PiOrchestrator  # noqa: E402
from tools.game_studio.spend_ledger import BudgetExceededError, SpendLedger  # noqa: E402
from tools.game_studio.verifier import run_playwright_qa  # noqa: E402

_PROBE_SLOTS: tuple[tuple[str, str], ...] = (
    ("probe_0_init.jpg", "[1] INIT / TITLE"),
    ("probe_1_opened.jpg", "[2] OPENED"),
    ("probe_2_active.jpg", "[3] ACTIVE PLAY"),
    ("probe_3_reset.jpg", "[4] AFTER RESET"),
)

_REVIEW_INSTRUCTION = (
    "VISUAL AUDIT & UI SIMPLIFICATION PASS:\n"
    "Look closely at the attached 2x2 contact sheet ([1] INIT/TITLE, [2] OPENED, [3] ACTIVE PLAY, [4] AFTER RESET) "
    "and inspect `index.html` + `brief.json`:\n"
    "1. LEGIT PLAYABILITY CHECK: Confirm the game actually starts cleanly, responds smoothly to the declared controls, "
    "is genuinely fair/scorable (not impossible or instant-death), and updates `window.__TRAIN_STATE__` (`score`, "
    "`delta_score`, `phase`, `game_over`, `player_xy`, `goal_xy`, `reset`) accurately. Fix any gameplay, input, "
    "collision, or scoring bug you find.\n"
    "2. SIMPLIFY SCREEN, HUD & INSTRUCTIONS FOR INSTANT READABILITY:\n"
    "   - Remove verbose paragraphs, flavor walls of text, clutter, and tiny illegible fonts.\n"
    "   - Make the title/start screen ultra-clean: bold Title + 1 short line of controls (e.g. `WASD Move · Space Shoot`) "
    "+ one large, high-contrast centered `START` button (also triggered by Space/Enter/Click).\n"
    "   - Keep the in-game HUD minimal, large, crisp, and high-contrast (Score, Lives/HP/Timer, and a tiny 1-line "
    "control reminder that NEVER overlaps the playfield or clips at viewport edges).\n"
    "   - Make player avatar, targets/collectibles, and hazards visually distinct with strong figure-ground contrast.\n"
    "   - Ensure the Game Over overlay is super clear (`GAME OVER`, final score, `PRESS SPACE OR CLICK TO RESTART`) "
    "and never leaves an ambiguous restart button on screen during active play.\n"
    "3. PRESERVE STRICT CONTRACTS: 100% offline single-file HTML5, exact viewport with zero scrollbars, zero console "
    "errors, and concise plain-language `description` & `controls` in `brief.json`.\n"
    "At the end of your reply, include a short 1-line verdict starting with `VERDICT: LEGIT` or `VERDICT: FIXED` "
    "or `VERDICT: CONCERN` summarizing what you simplified or fixed."
)


def build_probe_contact_sheet_data_url(probes_dir: Path, tile_w: int = 480) -> str | None:
    """Stitch up to 4 Studio probe JPEGs into a crisp 2x2 white-gutter contact sheet."""
    tiles: list[tuple[str, Image.Image]] = []
    for fname, label in _PROBE_SLOTS:
        p = probes_dir / fname
        if p.is_file():
            try:
                im = Image.open(p).convert("RGB")
                tiles.append((label, im))
            except Exception:
                continue
    if not tiles:
        return None

    gutter = 10
    hdr_h = 24
    aspect = tiles[0][1].height / max(1, tiles[0][1].width)
    tile_h = max(160, min(360, int(round(tile_w * aspect))))
    cols = 2 if len(tiles) >= 2 else 1
    rows = 2 if len(tiles) >= 3 else 1
    out_w = cols * tile_w + (cols + 1) * gutter
    out_h = rows * (tile_h + hdr_h) + (rows + 1) * gutter
    sheet = Image.new("RGB", (out_w, out_h), (242, 244, 248))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()

    for idx, (label, im) in enumerate(tiles[:4]):
        r, c = divmod(idx, 2)
        x0 = gutter + c * (tile_w + gutter)
        y0 = gutter + r * (tile_h + hdr_h + gutter)
        draw.rectangle([(x0, y0), (x0 + tile_w, y0 + hdr_h)], fill=(22, 26, 34))
        draw.text((x0 + 8, y0 + 6), label, fill=(248, 250, 252), font=font)
        resized = im.resize((tile_w, tile_h), Image.Resampling.BILINEAR)
        sheet.paste(resized, (x0, y0 + hdr_h))

    buf = io.BytesIO()
    sheet.save(buf, format="JPEG", quality=82, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def _run_qa(catalog: StudioCatalog, game_id: str) -> dict[str, Any]:
    entry = catalog.get_entry(game_id)
    html_path, serve_root = catalog.entry_file_path(game_id)
    qa = run_playwright_qa(
        html_path,
        catalog.probes_dir(game_id),
        viewport=(entry.viewport[0], entry.viewport[1]),
        full_viewport=entry.full_viewport,
        qa_profile=entry.qa_profile,
        bundle_root=serve_root if entry.is_bundle else None,
    )
    catalog.save_qa_report(game_id, qa)
    return qa


def _extract_verdict(text: str) -> str:
    for line in reversed((text or "").splitlines()):
        stripped = line.strip()
        if "VERDICT:" in stripped.upper():
            return stripped[:200]
    cleaned = " ".join((text or "").split())
    return cleaned[:180] if cleaned else "(no summary)"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run Pi visual audit & UI simplification across Studio games.")
    parser.add_argument("--statuses", nargs="+", default=["train", "qa_pass"], help="Statuses to review.")
    parser.add_argument("--games", nargs="*", default=None, help="Optional explicit game IDs.")
    parser.add_argument("--model", default="vultr/deepseek-v4.1-flash-1214")
    parser.add_argument("--workers", type=int, default=3, help="Concurrent Pi review workers.")
    parser.add_argument("--run-timeout", type=float, default=420.0)
    parser.add_argument("--max-usd", type=float, default=0.80)
    parser.add_argument("--qa-only", action="store_true", help="Run Chromium QA (+ 1 auto-repair + rollback) without re-running the initial Pi edit.")
    parser.add_argument("--workspace-dir", default="studio_workspace")
    args = parser.parse_args(argv)

    catalog = StudioCatalog(workspace_dir=args.workspace_dir)
    ledger = SpendLedger(Path(args.workspace_dir) / "spend_ledger.json")
    pi = PiOrchestrator(
        catalog,
        spend_ledger=ledger,
        run_timeout_s=args.run_timeout,
        max_concurrent_runs=max(1, args.workers),
    )

    if args.games:
        targets = [catalog.get_entry(g) for g in args.games]
    else:
        allowed = set(args.statuses)
        targets = [
            e for e in catalog.list_entries()
            if not e.read_only and e.status in allowed
        ]

    session_start = time.time()
    session_perf0 = time.perf_counter()
    print_lock = threading.Lock()
    qa_lock = threading.Lock()
    results: list[dict[str, Any]] = []

    def _log(msg: str) -> None:
        with print_lock:
            print(msg, flush=True)

    _log(
        f"Starting Pi visual audit & UI simplification on {len(targets)} games "
        f"(model={args.model}, workers={args.workers}, cap=${args.max_usd:.2f})..."
    )

    def _review_one(idx: int, game_id: str) -> dict[str, Any]:
        t0 = time.perf_counter()
        entry_before = catalog.get_entry(game_id)
        prev_rev = entry_before.current_revision
        prev_status = entry_before.status
        item: dict[str, Any] = {
            "game_id": game_id,
            "title": entry_before.title,
            "genre": entry_before.genre,
            "status_before": prev_status,
            "rev_before": prev_rev,
            "rev_after": prev_rev,
            "qa_passed": False,
            "rolled_back": False,
            "repaired": False,
            "cost_usd": 0.0,
            "duration_s": 0.0,
            "verdict": "",
            "error": None,
        }

        try:
            ledger.check_budget(session_start_ts=session_start, max_session_usd=args.max_usd)
        except BudgetExceededError as exc:
            item["error"] = str(exc)
            return item

        try:
            if not args.qa_only:
                sheet_b64 = build_probe_contact_sheet_data_url(catalog.probes_dir(game_id))
                _log(f"[{idx}/{len(targets)}] Reviewing `{game_id}` ({entry_before.genre}, v{prev_rev}, sheet={'yes' if sheet_b64 else 'no'})...")
                snap = pi.start_edit_run(
                    game_id,
                    _REVIEW_INSTRUCTION,
                    model=args.model,
                    screenshot_b64=sheet_b64,
                    wait=True,
                )
                ev = ledger.record_from_pi_run(snap, operation="review_simplify")
                item["cost_usd"] = round(item["cost_usd"] + ev.cost_usd, 6)
                item["verdict"] = _extract_verdict(str(snap.get("assistant_text") or ""))
                if snap.get("status") != "completed":
                    item["error"] = str(snap.get("error") or f"Pi status={snap.get('status')}")
                    item["duration_s"] = round(time.perf_counter() - t0, 2)
                    _log(f"  -> {game_id}: PI FAILED ({item['error']}) | ${item['cost_usd']:.4f} | {item['duration_s']:.1f}s")
                    return item
            else:
                _log(f"[{idx}/{len(targets)}] Verifying `{game_id}` (v{prev_rev}) via Chromium QA...")
                rollback_target = max(0, prev_rev - 1) if prev_rev > 0 else 0

            # Run real headless Chromium QA serially (avoids Playwright resource spikes)
            with qa_lock:
                qa = _run_qa(catalog, game_id)

            if not qa.get("passed"):
                failed_checks = [
                    k for k, v in (qa.get("checks") or {}).items()
                    if isinstance(v, dict) and not v.get("passed")
                ]
                _log(f"  -> {game_id}: QA failed ({', '.join(failed_checks)}); running 1 auto-repair...")
                rep_snap = pi.start_edit_run(
                    game_id,
                    build_repair_instruction(qa, 1),
                    model=args.model,
                    console_errors=list(qa.get("console_errors") or [])[:10],
                    wait=True,
                )
                rep_ev = ledger.record_from_pi_run(rep_snap, operation="repair")
                item["cost_usd"] = round(item["cost_usd"] + rep_ev.cost_usd, 6)
                item["repaired"] = True
                with qa_lock:
                    qa = _run_qa(catalog, game_id)

            item["qa_passed"] = bool(qa.get("passed"))
            if not item["qa_passed"]:
                # Safety rollback so we NEVER break an already-working game
                rb_rev = rollback_target if args.qa_only else prev_rev
                with qa_lock:
                    catalog.rollback_revision(game_id, rb_rev)
                    _run_qa(catalog, game_id)
                item["rolled_back"] = True
                item["error"] = f"QA failed after simplification; rolled back to v{rb_rev}."

            entry_after = catalog.get_entry(game_id)
            item["rev_after"] = entry_after.current_revision
            item["duration_s"] = round(time.perf_counter() - t0, 2)
            state_lbl = "ROLLED BACK" if item["rolled_back"] else ("PASS" if item["qa_passed"] else "FAIL")
            _log(
                f"  -> {game_id}: {state_lbl} | v{prev_rev}->v{item['rev_after']} | "
                f"${item['cost_usd']:.4f} | {item['duration_s']:.1f}s | {item['verdict'][:90]}"
            )
            return item
        except Exception as exc:
            item["error"] = f"{type(exc).__name__}: {exc}"
            item["duration_s"] = round(time.perf_counter() - t0, 2)
            _log(f"  -> {game_id}: ERROR ({item['error']})")
            return item

    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        futs = [pool.submit(_review_one, i, e.game_id) for i, e in enumerate(targets, start=1)]
        for fut in as_completed(futs):
            results.append(fut.result())

    # Keep train_games/ synced with updated revisions
    catalog.export_manifests()
    results.sort(key=lambda r: r["game_id"])

    report = {
        "started_at": session_start,
        "duration_s": round(time.perf_counter() - session_perf0, 2),
        "model": args.model,
        "total_reviewed": len(results),
        "qa_passed": sum(1 for r in results if r["qa_passed"] and not r["rolled_back"]),
        "rolled_back": sum(1 for r in results if r["rolled_back"]),
        "errors": sum(1 for r in results if r["error"]),
        "session_cost_usd": round(sum(r["cost_usd"] for r in results), 6),
        "ledger_total_usd": ledger.total_usd(),
        "items": results,
    }
    out_dir = Path(args.workspace_dir) / "factory_runs"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"pi_review_{int(session_start)}.json"
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    _log(
        f"\n=== Pi Review Summary ===\n"
        f"Passed: {report['qa_passed']}/{report['total_reviewed']} | "
        f"Rolled back: {report['rolled_back']} | "
        f"Spend: ${report['session_cost_usd']:.4f} | "
        f"Report: {out_path}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
