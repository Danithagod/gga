"""Dual-mode local Playwright harness + official-protocol deterministic CPU simulator.

Both environments emit genuine official `gga.protocol.Observation` objects
(JPEG bytes, 4-frame `obs.frames`, up to 8-frame `obs.history`, `obs.held`,
`obs.program`, `obs.program_left_s`, `obs.last_action`, `obs.info`) and accept
genuine official `gga.protocol.Action` objects validated by `gga.protocol.validate()`.

Hardened to match Kaggle's real `generalist-gaming-agent/gga/{browser,lockstep,game,inputs}.py`:
- Serves local single-file or multi-file HTML5 game bundles over an ephemeral
  loopback HTTP server (`http://127.0.0.1:<port>/<token>/...`) instead of `file://`.
- Launches Chromium with Kaggle's exact offline & WebGL/ANGLE/SwiftShader args.
- Injects official `LOCKSTEP_JS`, `SEED_JS`, `NO_FULLSCREEN_JS`, and pre-load
  `CANVAS_CSS`/`NO_SCROLL_CSS` in BOTH `PAUSE_THE_CLOCK` and `REALTIME_20FPS`.
- Dispatches full official inputs including `mouse.wheel` (`wheelSeen`), US
  Shift-character typing (`_press`), `<canvas>` auto-focus, and `pointerAt`.
- Supports configurable `simulated_latency_ticks` (`d = 0` for Pause-the-Clock,
  `d = 1..2` for D2' real-time RTC training/DAgger) and genuine `obs.history`.
"""

from __future__ import annotations

import functools
import secrets
import threading
import time
from collections import deque
from dataclasses import dataclass
from enum import Enum
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import quote, unquote, urlsplit

import numpy as np
from gga.browser import CHROMIUM_ARGS, DEFAULT_SEED
from gga.game import pick_history
from gga.inputs import MODIFIERS, SHIFTED, _SHIFTS, _WITH_SHIFT
from gga.inputs import _key as official_physical_key
from gga.protocol import HISTORY_FRAMES

from env.sequence_executor import OfficialSequenceExecutor, TickExecutionReport
from env.train_state import (
    TRAIN_STATE_READ_JS,
    TRAIN_STATE_RESET_JS,
    TrainState,
    official_lockstep_init_js,
    official_no_fullscreen_init_js,
    official_seed_init_js,
    official_style_init_js,
    validate_train_state_payload,
)
from gga_core.official import (
    CADENCE_FRAMES,
    DEFAULT_EPISODE_S,
    FPS,
    MAX_KEYS,
    MAX_STEPS,
    WATCHDOG_S,
    Action,
    Observation,
    ToolSpec,
    tools as official_tools,
)
from gga_core.protocol_helpers import (
    Genre,
    Phase,
    encode_rgb_to_image_bytes,
)


class ClockMode(str, Enum):
    """Execution clock mode for the local training/eval harness."""

    PAUSE_THE_CLOCK = "pause_the_clock"
    REALTIME_20FPS = "realtime_20fps"


@dataclass(frozen=True)
class HarnessConfig:
    """Configuration for the dual-mode Playwright GGA harness."""

    clock_mode: ClockMode = ClockMode.REALTIME_20FPS
    viewport: tuple[int, int] = (1600, 1000)
    full_viewport: bool = False
    episode_seconds: float = DEFAULT_EPISODE_S
    headless: bool = True
    read_train_state: bool = False
    seed: int = DEFAULT_SEED
    simulated_latency_ticks: int = 0  # 0 for Pause-the-Clock; 1-2 to simulate D2' reply lag


def _serve_local_bundle(
    root_dir: Path,
    token: str,
    patched: dict[str, bytes] | None = None,
) -> tuple[ThreadingHTTPServer, int]:
    """Serve a single-file or multi-file local HTML5 game bundle over loopback HTTP."""
    patched_map = dict(patched or {})

    class _BundleHandler(SimpleHTTPRequestHandler):
        def log_message(self, *args: Any) -> None:
            pass

        def list_directory(self, path: Any) -> None:
            self.send_error(404)

        def translate_path(self, path: str) -> str:
            clean = unquote(urlsplit(path).path)
            if not clean.startswith(f"/{token}/"):
                return str(root_dir / "__nonexistent_forbidden__")
            rel = clean.removeprefix(f"/{token}/")
            return super().translate_path("/" + rel)

        def do_GET(self) -> None:
            clean = unquote(urlsplit(self.path).path)
            if not clean.startswith(f"/{token}/"):
                self.send_error(404)
                return
            rel = clean.removeprefix(f"/{token}/").lstrip("/")
            if rel in patched_map:
                body = patched_map[rel]
                self.send_response(200)
                self.send_header("Content-Type", self.guess_type(rel))
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            super().do_GET()

    handler = functools.partial(_BundleHandler, directory=str(root_dir))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, server.server_address[1]


class PlaywrightGGAHarness:
    """Dual-mode Kaggle-faithful Playwright harness for `train_games/` and `eval_games/`."""

    def __init__(
        self,
        game_url_or_path: str | Path,
        *,
        description: str,
        controls: str,
        game_id: str | None = None,
        title: str | None = None,
        genre: str | None = None,
        published: bool = False,
        config: HarnessConfig | None = None,
        bundle_root: str | Path | None = None,
        eval_reader: Any | None = None,
    ) -> None:
        self.config = config or HarnessConfig()
        self.description = description
        self.controls = controls
        self.game_id = game_id
        self.title = title
        self.genre = genre
        self.published = published
        self.eval_reader = eval_reader

        raw = str(game_url_or_path)
        self._local_path: Path | None = None
        self._bundle_root: Path | None = Path(bundle_root).resolve() if bundle_root else None
        if raw.startswith(("http://", "https://")):
            self.target_url = raw
        else:
            p = Path(raw).resolve()
            if p.is_dir():
                p = p / "index.html"
            self._local_path = p
            if self._bundle_root is None:
                self._bundle_root = p.parent
            self.target_url = ""

        self.executor = OfficialSequenceExecutor(viewport=self.config.viewport)
        self._http_server: ThreadingHTTPServer | None = None
        self._http_port: int | None = None
        self._playwright: Any = None
        self._browser: Any = None
        self._context: Any = None
        self._page: Any = None
        self._episode_start_wall: float = 0.0
        self._last_action: dict[str, Any] = {}
        self._sent_keys: dict[str, str] = {}
        self._frame_ring: deque[tuple[int, float, bytes]] = deque(maxlen=64)
        self._last_handed_frame: int = 0
        self._last_grid_image: bytes = b""
        self._last_eval_score: float | None = None
        self.best_eval_score: float | None = None
        self._allow_navigation: bool = True

    def tools(self) -> list[ToolSpec]:
        return official_tools(*self.config.viewport)

    def _info(self, elapsed_s: float) -> dict[str, Any]:
        w, h = self.config.viewport
        info: dict[str, Any] = {
            "description": self.description,
            "controls": self.controls,
            "remaining_s": round(max(0.0, self.config.episode_seconds - elapsed_s), 2),
            "width": w,
            "height": h,
            "fps": FPS,
            "grid_frames": CADENCE_FRAMES,
            "watchdog_frames": round(WATCHDOG_S * FPS),
            "max_keys": MAX_KEYS,
            "max_steps": MAX_STEPS,
        }
        if self.published and self.game_id:
            info["game_id"] = self.game_id
            info["title"] = self.title or self.game_id
            info["genre"] = self.genre or ""
        return info

    def _ensure_http_server(self) -> str:
        if self._local_path is None:
            return self.target_url
        if self._http_server is None:
            root = self._bundle_root or self._local_path.parent
            patched: dict[str, bytes] = {}
            if self.eval_reader is not None and hasattr(self.eval_reader, "build_patched_files"):
                patched = self.eval_reader.build_patched_files(root)
            token = secrets.token_hex(12)
            self._http_server, self._http_port = _serve_local_bundle(
                root, token, patched=patched
            )
            rel_entry = self._local_path.relative_to(root).as_posix()
            quoted_rel = "/".join(quote(part) for part in rel_entry.split("/"))
            self.target_url = f"http://127.0.0.1:{self._http_port}/{token}/{quoted_rel}"
        return self.target_url

    def _ensure_browser(self) -> None:
        if self._page is not None:
            return
        try:
            from playwright.sync_api import sync_playwright
        except ImportError as exc:
            raise RuntimeError(
                "Playwright is not installed. Run `pip install playwright && "
                "python -m playwright install chromium`."
            ) from exc

        self._ensure_http_server()
        w, h = self.config.viewport
        self._playwright = sync_playwright().start()
        self._browser = self._playwright.chromium.launch(
            headless=self.config.headless,
            args=list(CHROMIUM_ARGS),
        )
        self._context = self._browser.new_context(
            viewport={"width": w, "height": h},
            device_scale_factor=1,
            timezone_id="UTC",
            locale="en-US",
        )
        # Match official gga/browser.py init-script stack in ALL clock modes
        self._context.add_init_script(official_lockstep_init_js())
        self._context.add_init_script(official_seed_init_js(self.config.seed))
        self._context.add_init_script(official_no_fullscreen_init_js())
        self._context.add_init_script(
            official_style_init_js(full_viewport=self.config.full_viewport)
        )
        if self.eval_reader is not None and hasattr(self.eval_reader, "build_patched_files"):
            from eval_games.readers import OBSERVER_JS

            self._context.add_init_script(OBSERVER_JS)
        self._page = self._context.new_page()
        game_page = self._page
        self._context.on("page", lambda p: None if p is game_page else p.close())
        # Prevent accidental clicks on header "Back to Hub" <a> links from destroying game context
        def _guard_nav(route: Any) -> None:
            if not self._allow_navigation and route.request.is_navigation_request() and route.request.frame == game_page.main_frame:
                route.abort("blockedbyclient")
            else:
                route.continue_()
        self._page.route("**/*", _guard_nav)

    def _capture_jpeg(self) -> bytes:
        assert self._page is not None
        return bytes(self._page.screenshot(type="jpeg", quality=85))

    def read_train_state(self) -> TrainState | None:
        if not self.config.read_train_state or self._page is None:
            return None
        payload = self._page.evaluate(TRAIN_STATE_READ_JS)
        return validate_train_state_payload(payload)

    def reset(self) -> Observation:
        self._ensure_browser()
        assert self._page is not None
        self.executor.reset()
        self._last_action = {}
        self._sent_keys.clear()
        self._frame_ring.clear()
        self._last_handed_frame = 0
        self._last_eval_score = None
        self.best_eval_score = None
        url = self._ensure_http_server()
        self._allow_navigation = True
        try:
            self._page.goto(url, wait_until="load")
        finally:
            self._allow_navigation = False
        if self.config.read_train_state:
            try:
                self._page.evaluate(TRAIN_STATE_RESET_JS)
            except Exception:
                pass
        # Settle initial 4 frames on virtual lockstep clock
        self._page.evaluate("() => globalThis.__ggaLockstep.run(4)")
        self._episode_start_wall = time.monotonic()
        img = self._capture_jpeg()
        self._last_grid_image = img
        self._frame_ring.append((0, 0.0, img))
        return Observation(
            image=img,
            elapsed_s=0.0,
            info=self._info(0.0),
            frames=[(0.0, img)],
            held=self.executor.held(),
            program_left_s=0.0,
            last_action={},
            frame=0,
            program=[],
            history=[],
        )

    def _press_key_official(self, key: str, current_keys: set[str]) -> None:
        """Press `key` matching `gga/inputs.py:_press` US-keyboard Shift semantics."""
        assert self._page is not None
        shift_held = any(k in _SHIFTS for k in current_keys)
        sent = _WITH_SHIFT.get(official_physical_key(key), key) if shift_held else key
        typed_shift = (not shift_held) and (key in SHIFTED)
        if typed_shift:
            self._page.keyboard.down("Shift")
        try:
            self._page.keyboard.down(sent)
        finally:
            if typed_shift:
                self._page.keyboard.up("Shift")
        self._sent_keys[key] = sent

    def _sync_state_to_page(self, prev_state: dict[str, Any], next_state: dict[str, Any]) -> None:
        assert self._page is not None
        prev_keys = set(prev_state["keys"])
        next_keys = set(next_state["keys"])
        prev_btns = set(prev_state["buttons"])
        next_btns = set(next_state["buttons"])

        # 1. Release dropped buttons before moving pointer
        for btn in sorted(prev_btns - next_btns):
            self._page.mouse.up(button=btn)

        # 2. Pointer move + lockstep pointer confirmation
        if next_state["pointer"] is not None and next_state["pointer"] != prev_state["pointer"]:
            px, py = next_state["pointer"]
            self._page.mouse.move(px, py)
            try:
                self._page.evaluate(
                    "([x, y]) => globalThis.__ggaLockstep && globalThis.__ggaLockstep.pointerAt(x, y)",
                    [px, py],
                )
            except Exception:
                pass

        # 3. Focus canvas on key change + modifier-safe release/press
        if prev_keys != next_keys:
            try:
                self._page.evaluate("() => document.querySelector('canvas')?.focus()")
            except Exception:
                pass
        for key in sorted(prev_keys - next_keys, key=lambda k: (k in MODIFIERS, k)):
            self._page.keyboard.up(self._sent_keys.pop(key, key))
        cur_held = prev_keys & next_keys
        for key in sorted(next_keys - prev_keys, key=lambda k: (k not in MODIFIERS, k)):
            self._press_key_official(key, cur_held)
            cur_held.add(key)

        # 4. Newly pressed mouse buttons
        for btn in sorted(next_btns - prev_btns):
            self._page.mouse.down(button=btn)

        # 5. Mouse wheel scroll + lockstep confirmation
        wheel = next_state.get("wheel")
        if isinstance(wheel, list) and len(wheel) == 2 and (wheel[0] or wheel[1]):
            self._page.mouse.wheel(wheel[0], wheel[1])
            try:
                self._page.evaluate(
                    "() => globalThis.__ggaLockstep && globalThis.__ggaLockstep.wheelSeen()"
                )
            except Exception:
                pass

    def _run_frame_list(
        self,
        prev_held: dict[str, Any],
        states: tuple[dict[str, Any], ...],
        end_frame: int,
    ) -> tuple[dict[str, Any], list[tuple[float, bytes]]]:
        assert self._page is not None
        strip: list[tuple[float, bytes]] = []
        n = len(states)
        for idx, state in enumerate(states):
            self._sync_state_to_page(prev_held, state)
            prev_held = state
            t_frame = time.monotonic()
            self._page.evaluate("() => globalThis.__ggaLockstep.run(1)")
            if self.config.clock_mode == ClockMode.REALTIME_20FPS:
                rem = (1.0 / FPS) - (time.monotonic() - t_frame)
                if rem > 0.001:
                    time.sleep(rem)
            fnum = end_frame - n + idx + 1
            t_s = round(fnum / FPS, 3)
            jpg = self._capture_jpeg()
            self._frame_ring.append((fnum, t_s, jpg))
            strip.append((t_s, jpg))
        return prev_held, strip

    def step(self, action: Action) -> tuple[Observation, float, bool, dict[str, Any]]:
        assert self._page is not None
        prev_held = self.executor.held()
        delay_ticks = max(0, int(self.config.simulated_latency_ticks))

        # Optional D2' latency simulation: advance `delay_ticks` grid intervals under the
        # ALREADY running program before the new reply lands on the grid!
        for _ in range(delay_ticks):
            lag_rep = self.executor.submit_and_advance(Action("skip", {}))
            prev_held, _ = self._run_frame_list(prev_held, lag_rep.active_states, lag_rep.frame)

        # Capture grid-point pre-input image (matches gga/protocol.py:113), then apply reply
        report = self.executor.submit_and_advance(action)
        prev_held, frames_strip = self._run_frame_list(
            prev_held, report.active_states, report.frame
        )

        # Build official `obs.history`: frames strictly between previous handout and `obs.frames`
        first_hist = self._last_handed_frame + 1
        last_hist = report.frame - len(frames_strip)
        kept = [
            pic for pic in self._frame_ring if first_hist <= pic[0] <= last_hist
        ]
        hist_picked = pick_history(kept, first_hist, last_hist, HISTORY_FRAMES) if kept and last_hist >= first_hist else []
        history = [(t_s, jpg) for _, t_s, jpg in hist_picked]
        self._last_handed_frame = report.frame

        elapsed_s = round(report.frame / FPS, 2)
        self._last_action = {
            "tool": action.tool,
            "ok": report.ok,
            "error": report.error,
            "frame": report.frame,
            "received_frame": report.frame - CADENCE_FRAMES,
            "run_frame": report.frame - CADENCE_FRAMES,
            "wall_latency_s": round(delay_ticks * (CADENCE_FRAMES / FPS), 3),
        }
        if report.replaced_previous:
            self._last_action["replaced"] = {
                "tool": action.tool,
                "released": {"keys": [], "buttons": []},
            }

        train_state = self.read_train_state()
        eval_reading: dict[str, Any] | None = None
        if train_state is not None:
            reward = train_state.delta_score
        elif self.eval_reader is not None:
            from eval_games.readers import read_eval_score

            eval_reading = read_eval_score(self._page, self.eval_reader)
            val = eval_reading.get("value") if eval_reading.get("metric_valid") else None
            if isinstance(val, (int, float)):
                fval = float(val)
                prev = self._last_eval_score
                reward = (fval - prev) if prev is not None else 0.0
                self._last_eval_score = fval
                agg = getattr(self.eval_reader, "aggregation", "max")
                if self.best_eval_score is None:
                    self.best_eval_score = fval
                elif agg == "min":
                    self.best_eval_score = min(self.best_eval_score, fval)
                else:
                    self.best_eval_score = max(self.best_eval_score, fval)
            else:
                reward = 0.0
        else:
            reward = 0.0
        done = elapsed_s >= self.config.episode_seconds or (
            train_state.game_over if train_state is not None else False
        )
        obs = Observation(
            image=frames_strip[-1][1],
            elapsed_s=elapsed_s,
            info=self._info(elapsed_s),
            frames=frames_strip,
            held=self.executor.held(),
            program_left_s=report.program_left_s,
            last_action=dict(self._last_action),
            frame=report.frame,
            program=self.executor.program_snapshot(),
            history=history,
        )
        return obs, reward, done, {
            "execution_report": report,
            "train_state": train_state,
            "eval_reading": eval_reading,
            "best_eval_score": self.best_eval_score,
        }

    def close(self) -> None:
        for obj in (self._context, self._browser, self._playwright):
            if obj is not None:
                try:
                    obj.close() if hasattr(obj, "close") else obj.stop()
                except Exception:
                    pass
        if self._http_server is not None:
            try:
                self._http_server.shutdown()
                self._http_server.server_close()
            except Exception:
                pass
        self._http_server = None
        self._page = None
        self._context = None
        self._browser = None
        self._playwright = None


class DeterministicSimHarness:
    """Fast pure-NumPy 2D arcade simulator speaking the EXACT official GGA v1.3 protocol.

    Supports variable viewports (e.g., `(1600, 1000)`, `(1600, 900)`, `(640, 640)`),
    produces real official `Observation` instances with JPEG/image bytes + 4-frame
    `obs.frames` + `obs.history` + `obs.held` + `obs.program`, and validates every
    `Action` with the official `gga.protocol.validate()`.
    """

    def __init__(
        self,
        *,
        game_id: str = "sim_arcade_benchmark",
        description: str = "Click Start or press Space/Enter, move green avatar to collect gold orbs, avoid red hazards.",
        controls: str = "Click center or Space/Enter to start; Arrow keys or WASD to move; Space to dash.",
        genre: Genre = Genre.DODGING_ARCADE,
        viewport: tuple[int, int] = (640, 640),
        render_size: tuple[int, int] = (96, 64),
        max_ticks: int = 60,
        seed: int = 42,
        published: bool = False,
    ) -> None:
        self.game_id = game_id
        self.description = description
        self.controls = controls
        self.genre = genre
        self.viewport = viewport
        self.render_w, self.render_h = render_size
        self.max_ticks = max_ticks
        self._seed = seed
        self.published = published
        self._rng = np.random.default_rng(seed)
        self.executor = OfficialSequenceExecutor(viewport=viewport)
        self._tick = 0
        self.score = 0.0
        self.phase = Phase.MENU
        self.player_xy = np.array([0.25, 0.50], dtype=np.float32)
        self.goal_xy = np.array([0.75, 0.50], dtype=np.float32)
        self.hazard_xy = np.array([0.50, 0.20], dtype=np.float32)
        self._hazard_vy = 0.02
        self._last_action: dict[str, Any] = {}

    def tools(self) -> list[ToolSpec]:
        return official_tools(*self.viewport)

    def _info(self, elapsed_s: float) -> dict[str, Any]:
        w, h = self.viewport
        total_s = self.max_ticks * (CADENCE_FRAMES / FPS)
        info: dict[str, Any] = {
            "description": self.description,
            "controls": self.controls,
            "remaining_s": round(max(0.0, total_s - elapsed_s), 2),
            "width": w,
            "height": h,
            "fps": FPS,
            "grid_frames": CADENCE_FRAMES,
            "watchdog_frames": round(WATCHDOG_S * FPS),
            "max_keys": MAX_KEYS,
            "max_steps": MAX_STEPS,
        }
        if self.published:
            info["game_id"] = self.game_id
            info["title"] = self.game_id
            info["genre"] = self.genre.value
        return info

    def _render_rgb(self) -> np.ndarray:
        frame = np.full((self.render_h, self.render_w, 3), 18, dtype=np.uint8)
        if self.phase == Phase.MENU:
            y0, y1 = self.render_h // 3, (2 * self.render_h) // 3
            x0, x1 = self.render_w // 4, (3 * self.render_w) // 4
            frame[y0:y1, x0:x1] = (55, 110, 210)
            frame[y0 + 6 : y1 - 6, x0 + 10 : x1 - 10] = (235, 235, 235)
            return frame

        def draw_square(xy: np.ndarray, radius: int, color: tuple[int, int, int]) -> None:
            cx = int(np.clip(xy[0] * (self.render_w - 1), 0, self.render_w - 1))
            cy = int(np.clip(xy[1] * (self.render_h - 1), 0, self.render_h - 1))
            frame[
                max(0, cy - radius) : min(self.render_h, cy + radius + 1),
                max(0, cx - radius) : min(self.render_w, cx + radius + 1),
            ] = color

        draw_square(self.goal_xy, 4, (245, 200, 45))
        draw_square(self.hazard_xy, 4, (220, 50, 50))
        draw_square(self.player_xy, 4, (60, 220, 110))
        if self.phase == Phase.GAME_OVER:
            frame[:8, :] = (180, 30, 30)
        return frame

    def current_train_state(self, delta_score: float = 0.0) -> TrainState:
        return TrainState(
            score=float(self.score),
            delta_score=float(delta_score),
            phase=self.phase,
            game_over=self.phase == Phase.GAME_OVER,
            player_xy=(float(self.player_xy[0]), float(self.player_xy[1])),
            goal_xy=(float(self.goal_xy[0]), float(self.goal_xy[1])),
            has_reset=True,
        )

    def reset(self) -> Observation:
        self._rng = np.random.default_rng(self._seed)
        self.executor.reset()
        self._tick = 0
        self.score = 0.0
        self.phase = Phase.MENU
        self.player_xy = np.array([0.25, 0.50], dtype=np.float32)
        self.goal_xy = np.array([0.75, 0.50], dtype=np.float32)
        self.hazard_xy = np.array([0.50, 0.20], dtype=np.float32)
        self._hazard_vy = 0.02
        self._last_action = {}
        img = encode_rgb_to_image_bytes(self._render_rgb())
        return Observation(
            image=img,
            elapsed_s=0.0,
            info=self._info(0.0),
            frames=[(0.0, img)],
            held=self.executor.held(),
            program_left_s=0.0,
            last_action={},
            frame=0,
            program=[],
            history=[],
        )

    def _advance_physics_one_frame(self, held_state: dict[str, Any]) -> float:
        keys = set(held_state["keys"])
        buttons = set(held_state["buttons"])
        pointer = held_state["pointer"]

        if self.phase == Phase.MENU:
            if buttons or keys & {"Space", "Enter", "ArrowRight", "d"}:
                self.phase = Phase.ACTIVE
            return 0.0
        if self.phase != Phase.ACTIVE:
            return 0.0

        speed = 0.018  # per 20 FPS frame (~0.072 per 200 ms grid tick)
        if keys & {"ArrowRight", "d"}:
            self.player_xy[0] += speed
        if keys & {"ArrowLeft", "a"}:
            self.player_xy[0] -= speed
        if keys & {"ArrowUp", "w"}:
            self.player_xy[1] -= speed
        if keys & {"ArrowDown", "s"}:
            self.player_xy[1] += speed
        if "Space" in keys:
            self.player_xy[0] += speed * 0.5
        if buttons and pointer is not None:
            w, h = self.viewport
            target = np.array([pointer[0] / max(w - 1, 1), pointer[1] / max(h - 1, 1)], dtype=np.float32)
            diff = target - self.player_xy
            dist = float(np.linalg.norm(diff))
            if dist > 1e-6:
                self.player_xy += (diff / dist) * speed

        self.player_xy = np.clip(self.player_xy, 0.05, 0.95)
        self.hazard_xy[1] += self._hazard_vy
        if self.hazard_xy[1] <= 0.1 or self.hazard_xy[1] >= 0.9:
            self._hazard_vy *= -1.0

        if float(np.linalg.norm(self.player_xy - self.goal_xy)) < 0.12:
            self.score += 1.0
            self.goal_xy = self._rng.uniform(0.15, 0.85, size=2).astype(np.float32)
            return 1.0
        return 0.0

    def step(
        self,
        action: Action,
        *,
        inject_dropped: list[dict[str, Any]] | None = None,
    ) -> tuple[Observation, float, bool, dict[str, Any]]:
        report: TickExecutionReport = self.executor.submit_and_advance(action)
        delta_score = 0.0
        frames_strip: list[tuple[float, bytes]] = []
        for idx, held_state in enumerate(report.active_states):
            delta_score += self._advance_physics_one_frame(held_state)
            fnum = report.frame - len(report.active_states) + idx + 1
            frames_strip.append((round(fnum / FPS, 3), encode_rgb_to_image_bytes(self._render_rgb())))

        self._tick += 1
        elapsed_s = round(report.frame / FPS, 2)
        last_action: dict[str, Any] = {
            "tool": action.tool,
            "ok": report.ok,
            "error": report.error,
            "frame": report.frame,
            "received_frame": report.frame - 1,
            "run_frame": report.frame - 1,
            "wall_latency_s": 0.01,
        }
        if report.replaced_previous:
            last_action["replaced"] = {"tool": action.tool, "released": {"keys": [], "buttons": []}}
        if inject_dropped:
            last_action["dropped"] = list(inject_dropped)
        self._last_action = last_action

        done = self._tick >= self.max_ticks
        obs = Observation(
            image=frames_strip[-1][1],
            elapsed_s=elapsed_s,
            info=self._info(elapsed_s),
            frames=frames_strip,
            held=self.executor.held(),
            program_left_s=report.program_left_s,
            last_action=dict(last_action),
            frame=report.frame,
            program=self.executor.program_snapshot(),
            history=[],
        )
        return obs, delta_score, done, {
            "execution_report": report,
            "train_state": self.current_train_state(delta_score=delta_score),
        }
