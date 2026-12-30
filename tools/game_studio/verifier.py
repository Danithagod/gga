"""Automated Static + Offline Playwright `LOCKSTEP_JS` Verifier for GGA Game Studio.

Runs up to 5 checks per candidate game:
1. Offline CSP / Network Cleanliness (0 external URLs)
2. Canvas Presence & Non-Blank Frame (exact Kaggle luma stddev rule)
3. Input Responsiveness (4-shot `LOCKSTEP_JS` probe: Init, Opened, Active, Reset)
4. `window.__TRAIN_STATE__` Contract Validation
5. Deterministic `reset()` Verification

Works in two tiers:
- Static check (`run_static_qa`) always runs instantly ($0, no Playwright needed).
- Full browser probe (`run_playwright_qa`) runs when `playwright` is installed,
  saving 4 probe screenshots (`probe_0_init.jpg` .. `probe_3_reset.jpg`).
"""

from __future__ import annotations

import functools
import io
import re
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import numpy as np

from gga.browser import CHROMIUM_ARGS, DEFAULT_SEED

from data_engine.game_factory import validate_generated_game_html
from env.train_state import (
    TRAIN_STATE_READ_JS,
    TRAIN_STATE_RESET_JS,
    VISIBLE_DEBUG_LEAK_JS,
    official_lockstep_init_js,
    official_no_fullscreen_init_js,
    official_seed_init_js,
    official_style_init_js,
    validate_train_state_payload,
)

_EXTERNAL_URL_RE = re.compile(r"""https?://[^\s"'`<>)]+""", re.IGNORECASE)
_BENIGN_URL_PREFIXES = (
    "http://www.w3.org/",
    "https://www.w3.org/",
    "http://creativecommons.org/",
    "https://creativecommons.org/",
    "http://opensource.org/",
    "https://opensource.org/",
    "https://mit-license.org/",
    "https://spdx.org/",
)
_HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
_JS_BLOCK_COMMENT_RE = re.compile(r"/\*.*?\*/", re.DOTALL)
_JS_LINE_COMMENT_RE = re.compile(r"(^|[^\w:'\"])//[^\n]*", re.MULTILINE)


def _detect_external_resource_urls(html_text: str) -> list[str]:
    """Detect real external network URLs while ignoring XML namespaces & license comments."""
    cleaned = _HTML_COMMENT_RE.sub("", html_text)
    cleaned = _JS_BLOCK_COMMENT_RE.sub("", cleaned)
    cleaned = _JS_LINE_COMMENT_RE.sub(r"\1", cleaned)
    found: set[str] = set()
    for url in _EXTERNAL_URL_RE.findall(cleaned):
        low = url.lower()
        if any(low.startswith(prefix) for prefix in _BENIGN_URL_PREFIXES):
            continue
        found.add(url)
    return sorted(found)


def run_static_qa(html_text: str, *, qa_profile: str = "train") -> dict[str, Any]:
    """Instant $0 static HTML5 verification against offline & profile contracts.

    `qa_profile="train"` requires `window.__TRAIN_STATE__` + `reset()` for RL/oracle runs.
    `qa_profile="eval"` is for untouched human MIT eval games: enforces offline purity and
    canvas/DOM presence without falsely failing because human games omit `__TRAIN_STATE__`.
    """
    profile = "eval" if qa_profile == "eval" else "train"
    external_urls = _detect_external_resource_urls(html_text)
    lower = html_text.lower()
    has_canvas = "<canvas" in lower or "<svg" in lower
    has_train_state = "window.__train_state__" in lower
    has_train_keys = has_train_state and all(
        k in html_text for k in ("score", "delta_score", "phase", "game_over")
    )
    has_reset = "reset" in html_text and has_train_state

    errors: list[str] = []
    if profile == "train":
        res = validate_generated_game_html(html_text)
        # Filter out false-positive benign XML namespace URL errors if our refined check passed
        for err in res.errors:
            if "external" in err.lower() and not external_urls:
                continue
            errors.append(err)
    else:
        if external_urls:
            errors.append(f"External URLs found: {', '.join(external_urls[:3])}")
        if not has_canvas:
            errors.append("Missing <canvas> or <svg> rendering surface")

    checks: dict[str, dict[str, Any]] = {
        "offline_clean": {
            "passed": len(external_urls) == 0,
            "detail": "0 external URLs" if not external_urls else f"{len(external_urls)} external URL(s) detected",
        },
        "canvas_present": {
            "passed": has_canvas,
            "detail": "<canvas> surface found" if "<canvas" in lower else ("<svg> surface found" if has_canvas else "Missing <canvas> element"),
        },
    }
    if profile == "train":
        checks["train_state_declared"] = {
            "passed": has_train_keys,
            "detail": "window.__TRAIN_STATE__ keys present" if has_train_keys else "Missing window.__TRAIN_STATE__",
        }
        checks["reset_declared"] = {
            "passed": has_reset,
            "detail": "reset() hook declared" if has_reset else "Missing reset() hook",
        }
    else:
        checks["eval_purity_profile"] = {
            "passed": True,
            "detail": "Untouched human eval profile (window.__TRAIN_STATE__ not required)",
        }

    passed = len(errors) == 0 and all(c["passed"] for c in checks.values())
    return {
        "mode": "static",
        "qa_profile": profile,
        "passed": passed,
        "checks": checks,
        "errors": errors,
        "external_urls": external_urls,
        "byte_size": len(html_text.encode("utf-8")),
        "verified_at": time.time(),
    }


def _luma_stats(jpeg_bytes: bytes) -> tuple[float, float, bool]:
    """Compute (mean, stddev, is_blank) matching `generalist-gaming-agent/gga/browser.py`."""
    from PIL import Image, ImageStat

    img = Image.open(io.BytesIO(jpeg_bytes)).convert("L")
    stat = ImageStat.Stat(img)
    mean, std = float(stat.mean[0]), float(stat.stddev[0])
    is_blank = std < 5.0 and not (10.0 < mean < 245.0)
    return mean, std, is_blank


def _pixel_diff_pct(jpg_a: bytes, jpg_b: bytes) -> float:
    from PIL import Image

    a = np.asarray(Image.open(io.BytesIO(jpg_a)).convert("RGB"), dtype=np.int16)
    b = np.asarray(Image.open(io.BytesIO(jpg_b)).convert("RGB"), dtype=np.int16)
    if a.shape != b.shape:
        return 100.0
    changed = np.abs(a - b).mean(axis=-1) > 8.0
    return round(float(changed.mean() * 100.0), 1)


def _serve_single_dir(directory: Path) -> tuple[ThreadingHTTPServer, int]:
    class _QuietHandler(SimpleHTTPRequestHandler):
        def log_message(self, *args: Any) -> None:
            pass

    handler = functools.partial(_QuietHandler, directory=str(directory))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, server.server_address[1]


def playwright_available() -> bool:
    import importlib.util

    return importlib.util.find_spec("playwright") is not None


def run_playwright_qa(
    html_path: Path,
    probes_dir: Path,
    *,
    viewport: tuple[int, int] = (1600, 1000),
    full_viewport: bool = False,
    qa_profile: str = "train",
    bundle_root: Path | None = None,
    eval_reader: Any | None = None,
) -> dict[str, Any]:
    """Run full headless Chromium probe under Kaggle offline rules + `LOCKSTEP_JS`."""
    profile = "eval" if qa_profile == "eval" else "train"
    html_text = html_path.read_text(encoding="utf-8", errors="replace")
    static = run_static_qa(html_text, qa_profile=profile)
    if not playwright_available():
        static["note"] = (
            "Playwright not installed in this environment; showing static QA. "
            "Install with `pip install playwright && playwright install chromium` for automated 4-shot browser probes."
        )
        return static

    from playwright.sync_api import sync_playwright
    from urllib.parse import quote

    w, h = viewport
    probes_dir.mkdir(parents=True, exist_ok=True)
    serve_root = (bundle_root or html_path.parent).resolve()
    rel_entry = html_path.resolve().relative_to(serve_root).as_posix()
    server, port = _serve_single_dir(serve_root)
    quoted_rel = "/".join(quote(part) for part in rel_entry.split("/"))
    url = f"http://127.0.0.1:{port}/{quoted_rel}"
    console_errors: list[str] = []
    blocked_urls: list[str] = []
    probe_files: list[dict[str, Any]] = []
    eval_reading: dict[str, Any] | None = None

    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(
                headless=True,
                args=list(CHROMIUM_ARGS),
            )
            ctx = browser.new_context(
                viewport={"width": w, "height": h},
                device_scale_factor=1,
                timezone_id="UTC",
                locale="en-US",
            )
            # Match Kaggle gga/browser.py init-script order (before page scripts run!)
            ctx.add_init_script(official_lockstep_init_js())
            ctx.add_init_script(official_seed_init_js(DEFAULT_SEED))
            ctx.add_init_script(official_no_fullscreen_init_js())
            ctx.add_init_script(official_style_init_js(full_viewport=full_viewport))
            page = ctx.new_page()

            def _route(route: Any) -> None:
                req_url = route.request.url
                if req_url.startswith((f"http://127.0.0.1:{port}/", "data:", "blob:")):
                    route.continue_()
                else:
                    blocked_urls.append(req_url)
                    route.abort()

            page.route("**/*", _route)
            page.on("pageerror", lambda err: console_errors.append(f"pageerror: {err}"))
            page.on(
                "console",
                lambda msg: console_errors.append(f"console.error: {msg.text}")
                if msg.type == "error"
                else None,
            )

            page.goto(url, wait_until="load", timeout=30_000)
            page.evaluate("() => globalThis.__ggaLockstep.run(10)")

            # Shot 0: Init
            jpg0 = bytes(page.screenshot(type="jpeg", quality=82))
            (probes_dir / "probe_0_init.jpg").write_bytes(jpg0)
            mean0, std0, blank0 = _luma_stats(jpg0)
            probe_files.append({"id": "init", "label": "1. Init (0.5s)", "file": "probe_0_init.jpg", "delta_pct": 0.0})

            # Idle-score inflation check (before any gameplay inputs): 25 frames idle
            idle_score_ok = True
            idle_score_detail = "Score stays 0 on idle"
            if profile == "train":
                try:
                    ts_init = validate_train_state_payload(page.evaluate(TRAIN_STATE_READ_JS))
                    page.evaluate("() => globalThis.__ggaLockstep.run(25)")
                    ts_idle = validate_train_state_payload(page.evaluate(TRAIN_STATE_READ_JS))
                    if ts_idle.score > ts_init.score:
                        idle_score_ok = False
                        idle_score_detail = f"Idle score inflated ({ts_init.score} -> {ts_idle.score})"
                except Exception:
                    pass

            # Shot 1: Opener (center click + Space)
            page.mouse.click(w // 2, h // 2)
            page.keyboard.press("Space")
            page.evaluate("() => globalThis.__ggaLockstep.run(20)")
            jpg1 = bytes(page.screenshot(type="jpeg", quality=82))
            (probes_dir / "probe_1_opened.jpg").write_bytes(jpg1)
            diff1 = _pixel_diff_pct(jpg0, jpg1)
            probe_files.append({"id": "opened", "label": f"2. Opened (1.5s · Δ {diff1}%)", "file": "probe_1_opened.jpg", "delta_pct": diff1})

            # Shot 2: Active control sweep
            page.keyboard.down("ArrowRight")
            page.evaluate("() => globalThis.__ggaLockstep.run(25)")
            page.keyboard.up("ArrowRight")
            page.keyboard.down("ArrowUp")
            page.evaluate("() => globalThis.__ggaLockstep.run(15)")
            page.keyboard.up("ArrowUp")
            jpg2 = bytes(page.screenshot(type="jpeg", quality=82))
            (probes_dir / "probe_2_active.jpg").write_bytes(jpg2)
            diff2 = _pixel_diff_pct(jpg1, jpg2)
            probe_files.append({"id": "active", "label": f"3. Active (3.5s · Δ {diff2}%)", "file": "probe_2_active.jpg", "delta_pct": diff2})

            # Check for accidental visible debug text leakage on screen
            visible_leak_hits: list[str] = []
            try:
                visible_leak_hits = list(page.evaluate(VISIBLE_DEBUG_LEAK_JS) or [])
            except Exception:
                visible_leak_hits = []

            # Optional external non-intrusive score reader check for eval profile
            if profile == "eval" and eval_reader is not None:
                try:
                    from eval_games.readers import read_eval_score

                    eval_reading = read_eval_score(page, eval_reader)
                except Exception as exc:
                    eval_reading = {"state": "unavailable", "value": None, "metric_valid": False, "reason": str(exc)}

            # Read & strictly validate __TRAIN_STATE__ (finite + [0, 1] xy bounds)
            train_state_ok = False
            train_state_detail = "Missing window.__TRAIN_STATE__"
            train_state_snapshot: dict[str, Any] | None = None
            try:
                raw_ts = page.evaluate(TRAIN_STATE_READ_JS)
                validated = validate_train_state_payload(raw_ts, strict_unit_bounds=True)
                train_state_ok = True
                train_state_snapshot = raw_ts
                train_state_detail = f"phase={validated.phase.value}, score={validated.score}, xy_ok=True"
            except Exception as exc:
                train_state_detail = str(exc)

            # Shot 3: Deterministic reset()
            reset_ok = False
            reset_detail = "reset() not available"
            try:
                page.evaluate(TRAIN_STATE_RESET_JS)
                page.evaluate("() => globalThis.__ggaLockstep.run(5)")
                after_reset = validate_train_state_payload(page.evaluate(TRAIN_STATE_READ_JS))
                reset_ok = (not after_reset.game_over) and (after_reset.score == 0.0)
                reset_detail = (
                    f"reset OK (phase={after_reset.phase.value}, score={after_reset.score})"
                    if reset_ok
                    else f"reset did not clear state (phase={after_reset.phase.value}, score={after_reset.score}, game_over={after_reset.game_over})"
                )
            except Exception as exc:
                reset_detail = str(exc)

            jpg3 = bytes(page.screenshot(type="jpeg", quality=82))
            (probes_dir / "probe_3_reset.jpg").write_bytes(jpg3)
            probe_files.append({"id": "reset", "label": f"4. Reset ({'PASS' if reset_ok else 'FAIL'})", "file": "probe_3_reset.jpg", "delta_pct": _pixel_diff_pct(jpg2, jpg3)})

            browser.close()
    finally:
        server.shutdown()
        server.server_close()

    checks = {
        "offline_clean": {
            "passed": len(blocked_urls) == 0 and len(static["external_urls"]) == 0,
            "detail": "0 blocked URLs" if not blocked_urls else f"Blocked {len(blocked_urls)} external request(s)",
        },
        "canvas_non_blank": {
            "passed": (not blank0) and len(console_errors) == 0,
            "detail": f"{w}x{h}, σ={std0:.1f}, {len(console_errors)} console err(s)",
        },
        "input_responsive": {
            "passed": max(diff1, diff2) > 0.5,
            "detail": f"Δopen={diff1}%, Δactive={diff2}%",
        },
        "no_debug_text_leak": {
            "passed": len(visible_leak_hits) == 0,
            "detail": "0 leaked debug tokens" if not visible_leak_hits else f"Visible debug tokens: {', '.join(visible_leak_hits)}",
        },
    }
    if profile == "train":
        checks["train_state_valid"] = {
            "passed": train_state_ok,
            "detail": train_state_detail,
        }
        checks["idle_score_clean"] = {
            "passed": idle_score_ok,
            "detail": idle_score_detail,
        }
        checks["reset_verified"] = {
            "passed": reset_ok,
            "detail": reset_detail,
        }
    else:
        checks["eval_purity_profile"] = {
            "passed": True,
            "detail": "Untouched human eval profile (no __TRAIN_STATE__ required)",
        }
        if eval_reader is not None:
            reader_ok = bool(eval_reading and eval_reading.get("metric_valid"))
            checks["eval_reader_valid"] = {
                "passed": reader_ok,
                "detail": (
                    f"value={eval_reading.get('value')}, state={eval_reading.get('state')}"
                    if reader_ok and eval_reading
                    else f"reader failed: {(eval_reading or {}).get('reason', 'unavailable')}"
                ),
            }
    return {
        "mode": "playwright_lockstep",
        "qa_profile": profile,
        "passed": all(c["passed"] for c in checks.values()),
        "checks": checks,
        "console_errors": console_errors,
        "blocked_urls": blocked_urls,
        "train_state": train_state_snapshot,
        "eval_reading": eval_reading,
        "probes": probe_files,
        "verified_at": time.time(),
    }
