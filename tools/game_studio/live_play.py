"""Live Playwright AI-play session manager for watching Arch 2 (`Qwen3.5-4B`) play in Studio.

Runs real `PlaywrightGGAHarness` (exact Kaggle lockstep engine, supporting staged
games, multi-file bundles, AND read-only official Kaggle sample games) driven by
`SplitReflexPlannerAgent` (connected to local `llama-server` / `vLLM`, or local
deterministic fallback), and streams:
- Real JPEG frames + `[0..1]` predicted `target_xy`
- Live action steps (`keys`, `buttons`, `x`, `y`, `tool`)
- Live latency (`decision_ms`, `vlm_ms`), refusals, `blackboard_goal`, and
  `window.__TRAIN_STATE__` / external `eval_reader` score & phase telemetry
over SSE (`/api/play/runs/{run_id}/stream`) directly onto the Game Studio stage
(and optionally into a visible desktop Chromium window when `headed=True`).

Strictly read-only on game assets and never records training data from official
or `eval_games/` titles.
"""

from __future__ import annotations

import base64
import json
import threading
import time
import uuid
from dataclasses import asdict, dataclass, field
from typing import Any, Callable, Iterator

import httpx

from architectures.arch2_split_reflex_planner.agent import SplitReflexPlannerAgent
from env.playwright_harness import ClockMode, HarnessConfig, PlaywrightGGAHarness
from eval_games.readers import get_eval_reader
from gga_core.base import SafeOfficialAgent
from tools.game_studio.catalog import StudioCatalog, sanitize_public_brief_text
from tools.game_studio.replays import ReplayRecorder

DEFAULT_LOCAL_VLM_URL = "http://127.0.0.1:8080/v1"
DEFAULT_LOCAL_VLM_MODEL = "Qwen/Qwen3.5-4B"

_OVERLAY_SHOW_JS = r"""([tx, ty, label]) => {
  let root = document.getElementById('__gga_watch_hud__');
  if (!root) {
    root = document.createElement('div');
    root.id = '__gga_watch_hud__';
    root.style.cssText = 'position:fixed;inset:0;pointer-events:none;z-index:2147483647;font-family:monospace;';
    root.innerHTML =
      '<div id="__gga_watch_pill__" style="position:fixed;top:10px;right:12px;padding:6px 10px;border-radius:8px;background:rgba(15,18,24,0.84);color:#e6f4ff;border:1px solid rgba(125,211,252,0.55);font-size:12px;line-height:1.35;backdrop-filter:blur(4px);max-width:460px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;"></div>' +
      '<div id="__gga_watch_dot__" style="position:fixed;width:24px;height:24px;margin:-12px 0 0 -12px;border-radius:50%;border:2.5px solid #38bdf8;box-shadow:0 0 12px rgba(56,189,248,0.85);display:none;"></div>';
    (document.body || document.documentElement).appendChild(root);
  }
  root.style.display = 'block';
  const pill = document.getElementById('__gga_watch_pill__');
  if (pill) pill.textContent = label;
  const dot = document.getElementById('__gga_watch_dot__');
  if (dot) {
    if (typeof tx === 'number' && typeof ty === 'number') {
      dot.style.display = 'block';
      dot.style.left = (tx * 100).toFixed(2) + '%';
      dot.style.top = (ty * 100).toFixed(2) + '%';
    } else {
      dot.style.display = 'none';
    }
  }
}"""

_OVERLAY_HIDE_JS = r"""() => {
  const root = document.getElementById('__gga_watch_hud__');
  if (root) root.style.display = 'none';
}"""


def probe_local_vlm(
    base_url: str = DEFAULT_LOCAL_VLM_URL,
    *,
    api_key: str | None = None,
    timeout_s: float = 3.0,
) -> dict[str, Any]:
    """Quick non-blocking health check for a local or remote OpenAI-compatible VLM server."""
    base = base_url.rstrip("/")
    root = base[:-3] if base.endswith("/v1") else base
    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    try:
        with httpx.Client(timeout=timeout_s, headers=headers) as client:
            models: list[str] = []
            auth_required = False
            models_ok = False
            error_msg: str | None = None
            try:
                mr = client.get(f"{root}/v1/models")
                if mr.status_code == 200:
                    data = mr.json().get("data") or []
                    models = [str(m.get("id")) for m in data if isinstance(m, dict) and m.get("id")]
                    models_ok = True
                elif mr.status_code in (401, 403):
                    auth_required = True
                    error_msg = f"HTTP {mr.status_code} Unauthorized — paste your Bearer API key."
            except Exception as exc:
                error_msg = f"{type(exc).__name__}: {exc}"

            if auth_required:
                return {
                    "reachable": False,
                    "auth_required": True,
                    "error": error_msg,
                    "base_url": f"{root}/v1",
                    "models": [],
                    "default_model": None,
                }

            health_ok = models_ok
            if not health_ok:
                try:
                    hr = client.get(f"{root}/health")
                    if hr.status_code == 200:
                        try:
                            health_ok = hr.json().get("status") in ("ok", "healthy", True)
                        except Exception:
                            health_ok = True
                except Exception:
                    pass

            return {
                "reachable": health_ok,
                "auth_required": False,
                "error": None if health_ok else error_msg,
                "base_url": f"{root}/v1",
                "models": models,
                "default_model": models[0] if models else None,
            }
    except Exception as exc:
        return {
            "reachable": False,
            "auth_required": False,
            "error": f"{type(exc).__name__}: {exc}",
            "base_url": f"{root}/v1",
            "models": [],
            "default_model": None,
        }


def _frame_data_url(raw: bytes) -> str:
    mime = "image/png" if raw.startswith(b"\x89PNG") else "image/jpeg"
    return f"data:{mime};base64," + base64.b64encode(raw).decode("ascii")


def _summarize_action(action_tool: str, action_params: dict[str, Any]) -> dict[str, Any]:
    if action_tool == "sequence":
        steps = action_params.get("steps") or []
        first = steps[0] if steps and isinstance(steps[0], dict) else {}
        keys = list(first.get("keys") or [])
        buttons = list(first.get("buttons") or [])
        return {
            "tool": "sequence",
            "steps_count": len(steps),
            "keys": keys,
            "buttons": buttons,
            "x": first.get("x"),
            "y": first.get("y"),
            "duration_ms": first.get("duration_ms"),
        }
    return {
        "tool": action_tool,
        "steps_count": 0,
        "keys": list(action_params.get("keys") or ([action_params["key"]] if action_params.get("key") else [])),
        "buttons": [action_params["button"]] if action_params.get("button") else [],
        "x": action_params.get("x"),
        "y": action_params.get("y"),
        "duration_ms": action_params.get("duration_ms"),
    }


@dataclass
class LivePlaySession:
    """Mutable state of one live AI watch session."""

    run_id: str
    game_id: str
    title: str
    viewport: list[int]
    status: str = "starting"  # "starting" | "running" | "completed" | "stopped" | "failed"
    model: str = DEFAULT_LOCAL_VLM_MODEL
    s1_url: str | None = DEFAULT_LOCAL_VLM_URL
    use_vlm: bool = True
    headed: bool = False
    image_mode: str = "single_image"
    clock_mode: str = "pause_the_clock"
    enable_thinking: bool = False
    max_ticks: int = 40
    tick: int = 0
    started_at: float = field(default_factory=time.time)
    finished_at: float | None = None
    score: float = 0.0
    max_score: float = 0.0
    phase: str = "menu"
    game_over: bool = False
    target_xy: list[float] | None = None
    player_xy: list[float] | None = None
    goal_xy: list[float] | None = None
    last_action: dict[str, Any] = field(default_factory=dict)
    last_thought: str = ""
    blackboard_goal: str = ""
    last_decision_ms: float = 0.0
    vlm_mean_ms: float = 0.0
    vlm_requests_ok: int = 0
    vlm_requests_failed: int = 0
    vlm_fallbacks: int = 0
    vlm_last_error: str | None = None
    thinking: bool = False
    refusals: int = 0
    error: str | None = None
    latest_frame_b64: str | None = None
    frame_seq: int = 0
    action_log: list[dict[str, Any]] = field(default_factory=list)
    record_video: bool = True
    replay_id: str | None = None
    replay_video_url: str | None = None

    def to_snapshot(self, *, include_frame: bool = True) -> dict[str, Any]:
        d = asdict(self)
        if not include_frame:
            d["latest_frame_b64"] = None
        return d


class _LiveHandle:
    def __init__(self, state: LivePlaySession) -> None:
        self.state = state
        self.lock = threading.Lock()
        self.cond = threading.Condition(self.lock)
        self.stop_event = threading.Event()
        self.done_event = threading.Event()

    def notify(self) -> None:
        with self.cond:
            self.cond.notify_all()


class LivePlayManager:
    """Runs at most one active Playwright AI watch session at a time cleanly."""

    def __init__(
        self,
        catalog: StudioCatalog,
        *,
        harness_factory: Callable[..., Any] | None = None,
        agent_factory: Callable[..., Any] | None = None,
    ) -> None:
        self.catalog = catalog
        self._harness_factory = harness_factory
        self._agent_factory = agent_factory
        self._lock = threading.Lock()
        self._handles: dict[str, _LiveHandle] = {}
        self._active_run_id: str | None = None

    def active_snapshot(self, *, include_frame: bool = False) -> dict[str, Any] | None:
        with self._lock:
            rid = self._active_run_id
            h = self._handles.get(rid) if rid else None
        if h is None:
            return None
        with h.lock:
            if h.state.status in ("starting", "running"):
                return h.state.to_snapshot(include_frame=include_frame)
        return None

    def get_run(self, run_id: str, *, include_frame: bool = True) -> dict[str, Any]:
        with self._lock:
            h = self._handles.get(run_id)
        if h is None:
            raise KeyError(f"Unknown live-play run '{run_id}'.")
        with h.lock:
            return h.state.to_snapshot(include_frame=include_frame)

    def stop_run(self, run_id: str, *, wait_s: float = 3.0) -> dict[str, Any]:
        with self._lock:
            h = self._handles.get(run_id)
        if h is None:
            raise KeyError(f"Unknown live-play run '{run_id}'.")
        h.stop_event.set()
        h.notify()
        if wait_s > 0:
            h.done_event.wait(timeout=wait_s)
        with h.lock:
            return h.state.to_snapshot(include_frame=False)

    def start_run(
        self,
        game_id: str,
        *,
        ticks: int = 40,
        s1_url: str | None = DEFAULT_LOCAL_VLM_URL,
        s1_model: str = DEFAULT_LOCAL_VLM_MODEL,
        s1_api_key: str | None = None,
        s2_url: str | None = None,
        s2_model: str = "Hcompany/Holo-3.1-35B-A3B",
        s2_api_key: str | None = None,
        image_mode: str = "single_image",
        max_image_dim: int = 640,
        clock_mode: str = "pause_the_clock",
        enable_thinking: bool = False,
        use_vlm: bool = True,
        headed: bool = False,
        latency_ticks: int = 0,
        s1_timeout_s: float = 25.0,
        record_video: bool = True,
    ) -> dict[str, Any]:
        entry = self.catalog.get_entry(game_id)
        # Stop any previous live watch session cleanly first
        prev_rid: str | None = None
        with self._lock:
            if self._active_run_id:
                prev = self._handles.get(self._active_run_id)
                if prev is not None and not prev.done_event.is_set():
                    prev_rid = self._active_run_id
        if prev_rid:
            try:
                self.stop_run(prev_rid, wait_s=5.0)
            except Exception:
                pass

        effective_use_vlm = bool(use_vlm and s1_url)
        if effective_use_vlm and self._agent_factory is None:
            info = probe_local_vlm(s1_url or DEFAULT_LOCAL_VLM_URL, api_key=s1_api_key)
            if info.get("auth_required"):
                raise ValueError(
                    "Remote VLM rejected authentication (401 Unauthorized). "
                    "Paste your Colab Bearer API key in Watch AI and click Test URL first."
                )
            if not info["reachable"]:
                if str(s1_url or "").startswith("https://"):
                    raise ValueError(
                        info.get("error") or f"Remote VLM unreachable at {s1_url}. Check your Colab tunnel URL."
                    )
                effective_use_vlm = False

        run_id = f"play_{int(time.time())}_{uuid.uuid4().hex[:6]}"
        state = LivePlaySession(
            run_id=run_id,
            game_id=entry.game_id,
            title=entry.title or entry.game_id,
            viewport=[int(entry.viewport[0]), int(entry.viewport[1])],
            status="starting",
            model=s1_model if effective_use_vlm else "arch2-local-mock",
            s1_url=s1_url if effective_use_vlm else None,
            use_vlm=effective_use_vlm,
            headed=bool(headed),
            image_mode=image_mode,
            clock_mode=clock_mode,
            enable_thinking=bool(enable_thinking),
            max_ticks=max(1, min(200, int(ticks))),
            record_video=bool(record_video),
        )
        handle = _LiveHandle(state)
        with self._lock:
            self._handles[run_id] = handle
            self._active_run_id = run_id
            # Keep handle registry bounded
            if len(self._handles) > 12:
                oldest = [k for k, v in self._handles.items() if k != run_id and v.done_event.is_set()]
                for k in oldest[:-6]:
                    self._handles.pop(k, None)

        thread = threading.Thread(
            target=self._worker,
            kwargs={
                "handle": handle,
                "s1_url": s1_url if effective_use_vlm else None,
                "s1_model": s1_model,
                "s1_api_key": s1_api_key,
                "s2_url": s2_url,
                "s2_model": s2_model,
                "s2_api_key": s2_api_key,
                "image_mode": image_mode,
                "max_image_dim": max(384, min(1600, int(max_image_dim))),
                "clock_mode": clock_mode,
                "enable_thinking": bool(enable_thinking),
                "headed": bool(headed),
                "latency_ticks": max(0, min(2, int(latency_ticks))),
                "s1_timeout_s": float(s1_timeout_s),
                "record_video": bool(record_video),
            },
            name=f"studio-live-play-{run_id}",
            daemon=True,
        )
        thread.start()
        return state.to_snapshot(include_frame=False)

    def iter_frames(self, run_id: str, *, heartbeat_s: float = 10.0) -> Iterator[dict[str, Any] | None]:
        with self._lock:
            h = self._handles.get(run_id)
        if h is None:
            raise KeyError(f"Unknown live-play run '{run_id}'.")

        last_seq = -1
        while True:
            with h.cond:
                if h.state.frame_seq == last_seq and not h.done_event.is_set():
                    h.cond.wait(timeout=heartbeat_s)
                if h.state.frame_seq != last_seq:
                    last_seq = h.state.frame_seq
                    snap = h.state.to_snapshot(include_frame=True)
                    done = False
                elif h.done_event.is_set():
                    snap = None
                    done = True
                else:
                    snap = None
                    done = False
            if snap is not None:
                yield snap
            elif done:
                return
            else:
                yield None

    def _worker(
        self,
        *,
        handle: _LiveHandle,
        s1_url: str | None,
        s1_model: str,
        s1_api_key: str | None,
        s2_url: str | None,
        s2_model: str,
        s2_api_key: str | None,
        image_mode: str,
        max_image_dim: int,
        clock_mode: str,
        enable_thinking: bool,
        headed: bool,
        latency_ticks: int,
        s1_timeout_s: float,
        record_video: bool,
    ) -> None:
        st = handle.state
        harness: Any = None
        safe: SafeOfficialAgent | None = None
        agent: Any = None
        recorder: ReplayRecorder | None = None
        try:
            entry = self.catalog.get_entry(st.game_id)
            entry_html, serve_root = self.catalog.entry_file_path(st.game_id)
            is_eval_or_official = bool(entry.read_only or entry.qa_profile == "eval")
            eval_reader = (
                get_eval_reader(st.game_id, readers_json_path=self.catalog.readers_json_path())
                if entry.qa_profile == "eval" and not entry.read_only
                else None
            )

            if self._harness_factory is not None:
                harness = self._harness_factory(entry, headed=headed)
            else:
                cm = (
                    ClockMode.REALTIME_20FPS
                    if clock_mode == ClockMode.REALTIME_20FPS.value
                    else ClockMode.PAUSE_THE_CLOCK
                )
                cfg = HarnessConfig(
                    clock_mode=cm,
                    viewport=(int(entry.viewport[0]), int(entry.viewport[1])),
                    full_viewport=bool(entry.full_viewport),
                    headless=not headed,
                    read_train_state=not is_eval_or_official,
                    simulated_latency_ticks=latency_ticks,
                )
                clean_desc = sanitize_public_brief_text(entry.description or entry.title or entry.game_id)
                clean_ctrl = sanitize_public_brief_text(
                    entry.controls or "Click or Space to start; Arrow keys / WASD / Mouse."
                )
                harness = PlaywrightGGAHarness(
                    entry_html,
                    description=clean_desc,
                    controls=clean_ctrl,
                    game_id=entry.game_id.removeprefix("official_") if entry.read_only else entry.game_id,
                    title=entry.title,
                    genre=entry.genre,
                    published=bool(entry.read_only),
                    config=cfg,
                    bundle_root=serve_root if (entry.is_bundle or entry.read_only) else None,
                    eval_reader=eval_reader,
                )

            if self._agent_factory is not None:
                agent = self._agent_factory(s1_url=s1_url, s1_model=s1_model)
            elif s1_url:
                agent = SplitReflexPlannerAgent.from_vlm_endpoints(
                    system1_url=s1_url,
                    system1_model=s1_model,
                    system1_api_key=s1_api_key,
                    system2_url=s2_url,
                    system2_model=s2_model,
                    system2_api_key=s2_api_key or s1_api_key,
                    image_mode=image_mode,
                    max_image_dim=max_image_dim,
                    enable_async_thread=False,
                    enable_thinking=enable_thinking,
                    self_coach_system2=True,
                    system1_timeout_s=s1_timeout_s,
                    system2_timeout_s=max(s1_timeout_s, 20.0),
                )
            else:
                agent = SplitReflexPlannerAgent()

            safe = SafeOfficialAgent(agent, strict_validate=True)
            obs = harness.reset()
            tools = harness.tools()

            if record_video:
                recorder = ReplayRecorder(
                    self.catalog.workspace_dir / "replays",
                    game_id=st.game_id,
                    title=st.title,
                    viewport=(st.viewport[0], st.viewport[1]),
                    model=st.model,
                    clock_mode=clock_mode,
                    source="watch_ai",
                    replay_id=st.run_id,
                )
                recorder.add_frame(
                    obs.image,
                    tick=0,
                    max_ticks=st.max_ticks,
                    score=0.0,
                    delta_score=0.0,
                    phase="menu",
                    thought="Initial frame before tick 1",
                )

            with handle.lock:
                st.status = "running"
                st.latest_frame_b64 = _frame_data_url(obs.image)
                st.frame_seq += 1
            handle.notify()

            prev_score_val = 0.0
            for tick_idx in range(1, st.max_ticks + 1):
                if handle.stop_event.is_set():
                    break

                with handle.lock:
                    st.thinking = True
                    st.frame_seq += 1
                handle.notify()

                t_dec = time.perf_counter()
                action = safe.step(obs, tools)
                dec_ms = round((time.perf_counter() - t_dec) * 1000.0, 1)
                if handle.stop_event.is_set():
                    break

                # Hide headed desktop HUD right before harness.step captures the next frame
                # so VLM observations remain 100% pure game pixels while the HUD stays
                # visible to the user during VLM inference.
                page = getattr(harness, "_page", None)
                if headed and page is not None:
                    try:
                        page.evaluate(_OVERLAY_HIDE_JS)
                    except Exception:
                        pass

                obs, reward, done, step_info = harness.step(action)
                act_sum = _summarize_action(action.tool, action.params or {})
                pred = getattr(getattr(agent, "system1", None), "last_prediction", None)
                target_xy = (
                    [round(float(pred.target_xy[0]), 3), round(float(pred.target_xy[1]), 3)]
                    if pred is not None and pred.target_xy is not None
                    else None
                )
                diag = agent.diagnostics() if hasattr(agent, "diagnostics") else {}
                s1_stats = diag.get("s1_vlm_stats") or {}

                ts = step_info.get("train_state")
                best_eval = step_info.get("best_eval_score")
                score_val = float(ts.score) if ts is not None else (float(best_eval) if best_eval is not None else st.score)
                delta_score_val = round(score_val - prev_score_val, 2)
                prev_score_val = score_val
                phase_val = ts.phase.value if ts is not None else "active"
                game_over_val = bool(ts.game_over) if ts is not None else False
                player_xy = [round(float(ts.player_xy[0]), 3), round(float(ts.player_xy[1]), 3)] if (ts and ts.player_xy) else None
                goal_xy = [round(float(ts.goal_xy[0]), 3), round(float(ts.goal_xy[1]), 3)] if (ts and ts.goal_xy) else None

                if recorder is not None:
                    recorder.add_frame(
                        obs.image,
                        tick=tick_idx,
                        max_ticks=st.max_ticks,
                        score=score_val,
                        delta_score=delta_score_val,
                        phase=phase_val,
                        game_over=game_over_val,
                        action_summary=act_sum,
                        target_xy=target_xy,
                        player_xy=player_xy,
                        goal_xy=goal_xy,
                        thought=str(diag.get("last_thought") or ""),
                        blackboard_goal=str(diag.get("blackboard_goal") or ""),
                        decision_ms=dec_ms,
                        vlm_requests_ok=int(s1_stats.get("requests_ok") or 0),
                        vlm_fallbacks=int(s1_stats.get("fallback_count") or 0),
                        vlm_last_error=s1_stats.get("last_error"),
                    )

                # Update headed desktop Chromium HUD after capture so the user sees live AI telemetry
                if headed and page is not None:
                    keys_txt = "+".join(act_sum["keys"]) if act_sum["keys"] else (
                        "+".join(act_sum["buttons"]) + " click" if act_sum["buttons"] else act_sum["tool"]
                    )
                    hud_label = (
                        f"Arch 2 ({st.model}) · tick {tick_idx}/{st.max_ticks} · {dec_ms:.0f} ms · "
                        f"{keys_txt} · score {score_val:.0f}"
                    )
                    try:
                        page.evaluate(
                            _OVERLAY_SHOW_JS,
                            [target_xy[0] if target_xy else None, target_xy[1] if target_xy else None, hud_label],
                        )
                    except Exception:
                        pass

                frame_url = _frame_data_url(obs.image)
                log_item = {
                    "tick": tick_idx,
                    "ms": dec_ms,
                    "tool": act_sum["tool"],
                    "keys": act_sum["keys"],
                    "buttons": act_sum["buttons"],
                    "x": act_sum["x"],
                    "y": act_sum["y"],
                    "target_xy": target_xy,
                    "thought": str(diag.get("last_thought") or ""),
                    "score": round(score_val, 2),
                    "phase": phase_val,
                }
                with handle.lock:
                    st.tick = tick_idx
                    st.score = round(score_val, 2)
                    st.max_score = round(max(st.max_score, score_val), 2)
                    st.phase = phase_val
                    st.game_over = bool(ts.game_over) if ts is not None else False
                    st.target_xy = target_xy
                    st.player_xy = player_xy
                    st.goal_xy = goal_xy
                    st.last_action = act_sum
                    st.last_thought = str(diag.get("last_thought") or "")
                    st.blackboard_goal = str(diag.get("blackboard_goal") or "")
                    st.last_decision_ms = dec_ms
                    st.vlm_mean_ms = float(s1_stats.get("mean_latency_ms") or 0.0)
                    st.vlm_requests_ok = int(s1_stats.get("requests_ok") or 0)
                    st.vlm_requests_failed = int(s1_stats.get("requests_failed") or 0)
                    st.vlm_fallbacks = int(s1_stats.get("fallback_count") or 0)
                    st.vlm_last_error = s1_stats.get("last_error")
                    st.thinking = False
                    st.refusals = int(getattr(getattr(harness, "executor", None), "total_refusals", 0))
                    st.latest_frame_b64 = frame_url
                    st.action_log.append(log_item)
                    if len(st.action_log) > 20:
                        st.action_log = st.action_log[-20:]
                    st.frame_seq += 1
                handle.notify()

                if done:
                    break

            with handle.lock:
                st.thinking = False
                st.status = "stopped" if handle.stop_event.is_set() else "completed"
                st.finished_at = time.time()
            if recorder is not None:
                meta = recorder.finish(status=st.status)
                if meta:
                    with handle.lock:
                        st.replay_id = str(meta["replay_id"])
                        st.replay_video_url = str(meta["video_url"])
            with handle.lock:
                st.frame_seq += 1
        except Exception as exc:
            if recorder is not None:
                try:
                    meta = recorder.finish(status="failed")
                    if meta:
                        with handle.lock:
                            st.replay_id = str(meta["replay_id"])
                            st.replay_video_url = str(meta["video_url"])
                except Exception:
                    pass
            with handle.lock:
                st.thinking = False
                st.status = "failed"
                st.error = f"{type(exc).__name__}: {exc}"
                st.finished_at = time.time()
                st.frame_seq += 1
        finally:
            if recorder is not None:
                try:
                    recorder.finish(status=st.status)
                except Exception:
                    pass
            if safe is not None:
                try:
                    safe.close()
                except Exception:
                    pass
            if harness is not None:
                try:
                    harness.close()
                except Exception:
                    pass
            handle.done_event.set()
            handle.notify()
