"""Pi Coding Agent (`@earendil-works/pi-coding-agent`) RPC bridge & orchestrator.

Links GGA Game Studio to the open-source Pi coding agent over Pi's native
JSONL stdin/stdout RPC protocol (`pi --mode rpc`), allowing:
- Another AI agent (orchestrator) or CLI script to programmatically prompt,
  steer, follow-up, abort, and inspect live progress of Pi coding runs.
- GGA Game Studio's browser UI to stream live Pi tool executions (`read`,
  `edit`, `write`), assistant output, token/cost stats, and automatically
  reload the game viewport whenever Pi commits a new revision.

Safety & GGA anti-leakage guarantees:
- Pi runs inside a strictly scoped per-game scratch directory
  (`studio_workspace/candidates/<game_id>/work/`) with `read,edit,write` tools
  only by default (`allow_shell=False`).
- Official Kaggle sample games (`read_only=True`) are never editable.
- Every Pi code edit sets `was_llm_modified=True`, preserving the strict
  Eval-Purity Lock so synthetic/LLM-edited games can never enter `eval_games/`.
"""

from __future__ import annotations

import base64
import json
import os
import shutil
import subprocess
import threading
import time
import uuid
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path
from typing import Any, Callable

from gga_core.protocol_helpers import Genre
from tools.game_studio.catalog import GameEntry, StudioCatalog, sanitize_game_id
from tools.game_studio.spend_ledger import SpendLedger
from tools.game_studio.verifier import run_static_qa

PI_GGA_SYSTEM_APPEND = """You are working inside a strictly scoped GGA Game Studio game workspace.

Files in your current working directory (your `cwd` IS already the game's `work/` folder — always pass bare filenames like `index.html`, `brief.json`, and `STUDIO_CONTEXT.md` to `read`/`edit`/`write`, never prefix with `work/` or `/`):
- `index.html`: The complete, 100% offline, single-file HTML5 game you must create or edit.
- `brief.json`: JSON metadata `{title, genre, viewport: [W, H], description, controls}` shown to blind evaluation agents (`obs.info`). NEVER mention `window.__TRAIN_STATE__`, `player_xy`, `goal_xy`, `delta_score`, or internal RL hooks inside `brief.json`.
- `STUDIO_CONTEXT.md`: Read-only snapshot of live telemetry, QA report, and console errors (do not rely on it at runtime).

Mandatory GGA HTML5 engineering rules for `index.html`:
1. 100% OFFLINE SINGLE-FILE HTML5: Zero external <script>, <link>, CDN URLs, fonts, images, or fetch() calls to http(s)://.
2. EXACT KAGGLE LOGICAL VIEWPORT: `html, body { margin: 0; padding: 0; width: 100%; height: 100%; overflow: hidden; }` and a prominent `<canvas>` with `tabindex="0"` matching the target viewport width/height.
3. PLAYABLE UNIVERSAL CONTROLS: Clean start screen dismissed by clicking the canvas OR pressing Space/Enter; Arrow keys / WASD / Mouse; clear game-over restart via Space/Enter/R/Click AND `window.__TRAIN_STATE__.reset()`. Prevent default scrolling on Arrow/Space keys.
4. UNIFORM HIDDEN RL HOOK (`window.__TRAIN_STATE__`, NEVER rendered as visible debug text):
   window.__TRAIN_STATE__ = {
     score: <number>,
     delta_score: <number since last tick>,
     phase: "menu" | "active" | "dialogue" | "game_over",
     game_over: <boolean>,
     player_xy: [x_norm, y_norm],
     goal_xy: [x_norm, y_norm],
     reset: () => { /* deterministic full reset */ }
   };

Workflow:
- Use `read` on `STUDIO_CONTEXT.md` and `index.html` first when editing an existing game.
- Use `edit` (preferred for surgical edits) or `write` (for full rewrites / brand-new games) on `index.html` and optionally `brief.json`.
- Keep changes clean, self-contained, and end with a concise summary of what you built or fixed.
"""


@dataclass
class PiRuntimeInfo:
    """Discovery snapshot of the local Pi CLI installation."""

    installed: bool
    version: str | None = None
    command: list[str] = field(default_factory=list)
    cli_path: str | None = None
    models: list[dict[str, Any]] = field(default_factory=list)
    default_model: str | None = None
    error: str | None = None
    checking: bool = False  # Discovery is still running, so "not installed" is not final.

    @property
    def ready(self) -> bool:
        return bool(self.installed and self.models)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def resolve_pi_command() -> tuple[list[str], str | None]:
    """Resolve an executable command list for `pi` cleanly on Windows/macOS/Linux.

    Prefer invoking `node <dist/bundle/cli.js>` directly on Windows so binary
    stdin/stdout JSONL pipes avoid `.cmd`/PowerShell quoting and orphan-process issues.
    """
    override = os.environ.get("PI_CLI_PATH")
    node_exe = shutil.which("node")
    if override and Path(override).is_file():
        p = Path(override)
        if p.suffix.lower() in (".js", ".mjs", ".cjs") and node_exe:
            return [node_exe, str(p)], str(p)
        return [str(p)], str(p)

    # Check standard global npm locations for `@earendil-works/pi-coding-agent`
    candidate_js_paths: list[Path] = []
    appdata = os.environ.get("APPDATA")
    if appdata:
        candidate_js_paths.append(
            Path(appdata) / "npm" / "node_modules" / "@earendil-works" / "pi-coding-agent" / "dist" / "bundle" / "cli.js"
        )
        candidate_js_paths.append(
            Path(appdata) / "npm" / "node_modules" / "@earendil-works" / "pi-coding-agent" / "dist" / "cli.js"
        )

    pi_bin = shutil.which("pi")
    if pi_bin:
        pi_path = Path(pi_bin).resolve()
        # Look next to npm shim (Windows: .../npm/pi.cmd -> .../npm/node_modules/...)
        for rel in (
            Path("node_modules/@earendil-works/pi-coding-agent/dist/bundle/cli.js"),
            Path("../lib/node_modules/@earendil-works/pi-coding-agent/dist/bundle/cli.js"),
        ):
            candidate_js_paths.append((pi_path.parent / rel).resolve())

    if node_exe:
        for js_path in candidate_js_paths:
            if js_path.is_file():
                return [node_exe, str(js_path)], str(js_path)

    if pi_bin:
        return [pi_bin], pi_bin
    return [], None


def _build_pi_subprocess_env() -> dict[str, str]:
    """Build child-process environment for Pi, filling in fresh Windows User env vars.

    When a user configures API keys via Windows User Environment (`setx` / System
    Settings, e.g. `VULTR_INFERENCE_API_KEY`) after the IDE
    session started, the parent process's `os.environ` can be stale. Reading
    missing entries from `HKCU\\Environment` lets Pi extensions see newly added
    provider credentials without requiring a full IDE restart, while preserving
    any explicit overrides already set in `os.environ`.
    """
    env = dict(os.environ)
    if os.name == "nt":
        try:
            import winreg

            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
                idx = 0
                while True:
                    try:
                        name, val, _reg_type = winreg.EnumValue(key, idx)
                        idx += 1
                    except OSError:
                        break
                    if (
                        isinstance(name, str)
                        and isinstance(val, str)
                        and name
                        and name not in env
                        and name.upper() != "PATH"
                    ):
                        env[name] = os.path.expandvars(val)
        except OSError:
            pass
    return env


PREFERRED_PI_DEFAULT_MODELS: tuple[str, ...] = (
    "vultr/deepseek-v4.1-flash-1214",
    "vultr/deepseek-v4.1-flash-1214:free",
)


def select_preferred_pi_default_model(
    models: list[dict[str, Any]],
    raw_default: str | None = None,
) -> str | None:
    """Choose the default Pi model for GGA Studio, preferring cost-effective DeepSeek over Kimi."""
    override = (os.environ.get("GGA_PI_DEFAULT_MODEL") or "").strip()
    if override:
        return override
    ids = [str(m.get("id") or "") for m in models if m.get("id")]
    id_set = set(ids)
    for pref in PREFERRED_PI_DEFAULT_MODELS:
        if pref in id_set:
            return pref
    # Any available non-free DeepSeek model next, then free DeepSeek
    ds_paid = [mid for mid in ids if "deepseek" in mid.lower() and not mid.lower().endswith(":free")]
    if ds_paid:
        return ds_paid[0]
    ds_any = [mid for mid in ids if "deepseek" in mid.lower()]
    if ds_any:
        return ds_any[0]
    return raw_default or (ids[0] if ids else None)


def discover_pi_runtime(*, probe_models: bool = True, timeout_s: float = 12.0) -> PiRuntimeInfo:
    """Inspect installed Pi CLI, version, and ready models via fast RPC handshake."""
    cmd, cli_path = resolve_pi_command()
    if not cmd:
        return PiRuntimeInfo(
            installed=False,
            error="Pi CLI not found. Install with: npm install -g @earendil-works/pi-coding-agent",
        )

    sub_env = _build_pi_subprocess_env()
    version: str | None = None
    try:
        v_res = subprocess.run(
            [*cmd, "--version"],
            capture_output=True,
            text=True,
            timeout=timeout_s,
            env=sub_env,
            check=False,
        )
        if v_res.returncode == 0:
            version = v_res.stdout.strip().splitlines()[-1].strip() if v_res.stdout.strip() else None
    except Exception as exc:
        return PiRuntimeInfo(installed=False, command=cmd, cli_path=cli_path, error=str(exc))

    models: list[dict[str, Any]] = []
    default_model: str | None = None
    err: str | None = None

    if probe_models:
        proc: subprocess.Popen[bytes] | None = None
        try:
            # Keep extensions enabled so provider packages (e.g. @vultr/model-provider-pi)
            # register their live catalogs during RPC startup.
            proc = subprocess.Popen(
                [*cmd, "--mode", "rpc", "--no-session", "--no-mcp", "--no-tools"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=sub_env,
            )
            assert proc.stdin is not None and proc.stdout is not None
            payload = (
                json.dumps({"id": "probe-state", "type": "get_state"}) + "\n"
                + json.dumps({"id": "probe-models", "type": "get_available_models"}) + "\n"
            ).encode("utf-8")
            proc.stdin.write(payload)
            proc.stdin.flush()

            responses: dict[str, dict[str, Any]] = {}
            deadline = time.monotonic() + timeout_s
            while len(responses) < 2 and time.monotonic() < deadline:
                raw = proc.stdout.readline()
                if not raw:
                    break
                try:
                    rec = json.loads(raw.decode("utf-8", errors="replace").strip())
                except json.JSONDecodeError:
                    continue
                if rec.get("type") == "response" and rec.get("id") in ("probe-state", "probe-models"):
                    responses[str(rec["id"])] = rec

            state_data = (responses.get("probe-state") or {}).get("data") or {}
            st_model = state_data.get("model")
            if isinstance(st_model, dict) and st_model.get("id"):
                prov = st_model.get("provider")
                default_model = f"{prov}/{st_model['id']}" if prov else str(st_model["id"])

            mod_data = (responses.get("probe-models") or {}).get("data") or {}
            for m in mod_data.get("models") or []:
                if not isinstance(m, dict) or not m.get("id"):
                    continue
                prov = str(m.get("provider") or "")
                mid = str(m["id"])
                full_id = f"{prov}/{mid}" if prov else mid
                models.append(
                    {
                        "id": full_id,
                        "provider": prov,
                        "model_id": mid,
                        "name": str(m.get("name") or mid),
                        "reasoning": bool(m.get("reasoning", False)),
                        "supports_images": "image" in (m.get("input") or []),
                        "context_window": int(m.get("contextWindow") or 0),
                        "cost": m.get("cost"),
                    }
                )
            default_model = select_preferred_pi_default_model(models, default_model)
        except Exception as exc:
            err = f"Failed to probe Pi RPC models: {exc}"
        finally:
            if proc is not None:
                try:
                    if proc.stdin:
                        proc.stdin.close()
                except Exception:
                    pass
                try:
                    proc.wait(timeout=2.0)
                except Exception:
                    proc.kill()

    return PiRuntimeInfo(
        installed=True,
        version=version,
        command=cmd,
        cli_path=cli_path,
        models=models,
        default_model=default_model,
        error=err,
    )


def _split_provider_model(model_spec: str | None) -> tuple[str | None, str | None]:
    """Parse `'groq/qwen/qwen3.8-27b'` or `'deepseek/deepseek-chat'` into `(provider, model)`."""
    if not model_spec or not model_spec.strip():
        return None, None
    s = model_spec.strip()
    if "/" not in s:
        return None, s
    known_providers = {
        "anthropic",
        "openai",
        "deepseek",
        "groq",
        "gemini",
        "google",
        "openrouter",
        "xai",
        "mistral",
        "cerebras",
        "together",
        "fireworks",
        "vultr",
        "adaption",
        "moonshot",
        "kimi",
        "nvidia",
        "ollama",
        "llama-cpp",
        "custom",
    }
    first, rest = s.split("/", 1)
    if first.lower() in known_providers:
        return first, rest
    return None, s


def _parse_data_url_image(screenshot_b64: str | None) -> dict[str, str] | None:
    """Convert raw base64 or data URL into Pi RPC `ImageContent` object."""
    if not screenshot_b64:
        return None
    s = screenshot_b64.strip()
    mime = "image/jpeg"
    data = s
    if s.startswith("data:"):
        header, _, b64_part = s.partition(",")
        data = b64_part
        if ";" in header:
            mime = header[5:].split(";", 1)[0] or "image/jpeg"
    if not data:
        return None
    # Validate base64 cleanly at boundary
    try:
        base64.b64decode(data[:64] + "===", validate=False)
    except Exception:
        return None
    return {"type": "image", "data": data, "mimeType": mime}


@dataclass
class PiRunEvent:
    """Normalized progress event emitted by an orchestrated Pi run."""

    seq: int
    ts: float
    kind: str
    summary: str
    data: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class PiRunState:
    """Mutable live state of one orchestrated Pi coding-agent run."""

    run_id: str
    mode: str  # "edit" | "generate"
    game_id: str
    instruction: str
    status: str = "queued"  # "queued" | "running" | "completed" | "aborted" | "failed"
    pi_provider: str | None = None
    pi_model: str | None = None
    thinking_level: str | None = None
    allow_shell: bool = False
    started_at: float = field(default_factory=time.time)
    finished_at: float | None = None
    latency_ms: float | None = None
    active_tool: str | None = None
    turns: int = 0
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    assistant_text: str = ""
    thinking_text: str = ""
    usage: dict[str, Any] = field(default_factory=dict)
    code_updated: bool = False
    new_revision: int | None = None
    diff: str = ""
    qa_report: dict[str, Any] = field(default_factory=dict)
    entry: dict[str, Any] = field(default_factory=dict)
    error: str | None = None
    stderr_tail: list[str] = field(default_factory=list)
    events: list[PiRunEvent] = field(default_factory=list)
    # Generation-only hints
    genre: str = "dodging_arcade"
    viewport: list[int] = field(default_factory=lambda: [1600, 1000])

    def to_snapshot(self, *, since_seq: int = 0, include_events: bool = True) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "run_id": self.run_id,
            "mode": self.mode,
            "game_id": self.game_id,
            "instruction": self.instruction,
            "status": self.status,
            "pi_provider": self.pi_provider,
            "pi_model": self.pi_model,
            "thinking_level": self.thinking_level,
            "allow_shell": self.allow_shell,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "latency_ms": self.latency_ms,
            "active_tool": self.active_tool,
            "turns": self.turns,
            "tool_calls": list(self.tool_calls),
            "assistant_text": self.assistant_text,
            "thinking_text": self.thinking_text[-2000:],
            "usage": dict(self.usage),
            "code_updated": self.code_updated,
            "new_revision": self.new_revision,
            "diff": self.diff,
            "qa_report": self.qa_report,
            "entry": self.entry,
            "error": self.error,
            "stderr_tail": list(self.stderr_tail[-10:]),
            "last_seq": self.events[-1].seq if self.events else 0,
            "event_count": len(self.events),
            "genre": self.genre,
            "viewport": list(self.viewport),
        }
        if include_events:
            payload["events"] = [e.to_dict() for e in self.events if e.seq > since_seq]
        return payload


MAX_EVENTS_IN_MEMORY = 400
ABORT_GRACE_S = 10.0
MAX_HANDLES_IN_MEMORY = 60
DEFAULT_MAX_CONCURRENT_RUNS = 3


class ConcurrentRunError(RuntimeError):
    """Raised when a second active Pi run is requested for the same game_id."""


class _ActiveRunHandle:
    """Internal synchronized handle wrapping a live Pi RPC child process."""

    def __init__(self, state: PiRunState) -> None:
        self.state = state
        self.lock = threading.Lock()
        self.cond = threading.Condition(self.lock)
        self.done_event = threading.Event()
        self.process: subprocess.Popen[bytes] | None = None
        self._stdin_lock = threading.Lock()
        self._cmd_counter = 0
        self._next_seq = (state.events[-1].seq if state.events else 0) + 1
        self.abort_requested = False
        self.staged_brief: dict[str, Any] = {}

    def next_cmd_id(self, prefix: str = "cmd") -> str:
        with self._stdin_lock:
            self._cmd_counter += 1
            return f"{prefix}-{self._cmd_counter}"

    def send_rpc(self, payload: dict[str, Any]) -> bool:
        proc = self.process
        if proc is None or proc.stdin is None or proc.poll() is not None:
            return False
        line = (json.dumps(payload, ensure_ascii=False) + "\n").encode("utf-8")
        with self._stdin_lock:
            try:
                proc.stdin.write(line)
                proc.stdin.flush()
                return True
            except OSError:
                return False

    def kill(self) -> None:
        proc = self.process
        if proc is not None and proc.poll() is None:
            try:
                proc.kill()
            except OSError:
                pass

    def emit(self, kind: str, summary: str, data: dict[str, Any] | None = None) -> PiRunEvent:
        with self.cond:
            if kind == "text_delta":
                # Under one lock, so a snapshot never holds text whose event is still to come.
                self.state.assistant_text += summary
            seq = self._next_seq
            self._next_seq += 1
            ev = PiRunEvent(seq=seq, ts=time.time(), kind=kind, summary=summary, data=data or {})
            self.state.events.append(ev)
            if len(self.state.events) > MAX_EVENTS_IN_MEMORY:
                del self.state.events[:-MAX_EVENTS_IN_MEMORY]
            self.cond.notify_all()
            return ev


RpcCmdFactory = Callable[[dict[str, Any]], list[str]]


class PiOrchestrator:
    """Manages orchestrated Pi RPC runs, live progress streams, steering & catalog sync."""

    def __init__(
        self,
        catalog: StudioCatalog,
        *,
        rpc_cmd_factory: RpcCmdFactory | None = None,
        run_timeout_s: float = 300.0,
        max_concurrent_runs: int = DEFAULT_MAX_CONCURRENT_RUNS,
        max_handles_in_memory: int = MAX_HANDLES_IN_MEMORY,
        spend_ledger: SpendLedger | None = None,
    ) -> None:
        self.catalog = catalog
        self._rpc_cmd_factory = rpc_cmd_factory
        self.run_timeout_s = run_timeout_s
        self.max_concurrent_runs = max(1, int(max_concurrent_runs))
        self.max_handles_in_memory = max(5, int(max_handles_in_memory))
        self._concurrency_sem = threading.Semaphore(self.max_concurrent_runs)
        self.runs_dir = self.catalog.workspace_dir / "pi_runs"
        self.runs_dir.mkdir(parents=True, exist_ok=True)
        self.spend_ledger = spend_ledger or SpendLedger(self.catalog.workspace_dir / "spend_ledger.json")

        self._lock = threading.Lock()
        self._handles: dict[str, _ActiveRunHandle] = {}
        self._runtime_cache: PiRuntimeInfo | None = None
        self._runtime_cached_at: float = 0.0
        self._runtime_lock = threading.Lock()  # One discovery at a time.
        self._runtime_refreshing = False

        self._load_persisted_runs()

    # ── Runtime discovery ─────────────────────────────────────────────────

    def runtime_info(self, *, refresh: bool = False) -> PiRuntimeInfo:
        """Return cached Pi CLI & model discovery, waiting only if there is no usable answer.

        A working result older than 60s is returned at once and refreshed in the background.
        """
        if not refresh:
            cached = self._runtime_cache
            if cached is not None and self._runtime_is_fresh():
                return cached
            if cached is not None and cached.ready:
                self._refresh_runtime_async()
                return cached
        with self._runtime_lock:
            if not refresh and self._runtime_cache is not None and self._runtime_is_fresh():
                return self._runtime_cache  # Another thread finished while this one waited.
            return self._discover_runtime_locked()

    def runtime_info_nowait(self) -> PiRuntimeInfo:
        """Like `runtime_info`, but never waits; `checking` is set until discovery finishes."""
        cached = self._runtime_cache
        if cached is not None and self._runtime_is_fresh():
            return cached
        self._refresh_runtime_async()
        if cached is None:
            return PiRuntimeInfo(installed=False, checking=True)
        return cached if cached.ready else replace(cached, checking=True)

    def _runtime_is_fresh(self) -> bool:
        return (time.time() - self._runtime_cached_at) < 60.0

    def _looks_incomplete(self, info: PiRuntimeInfo) -> bool:
        """A provider extension that loads too slowly is missing from the list, and the default model with it."""
        if not info.installed:
            return False
        if self._runtime_cache is not None:
            return len(info.models) < len(self._runtime_cache.models)
        override = (os.environ.get("GGA_PI_DEFAULT_MODEL") or "").strip()
        return bool(info.models) and not override and "deepseek" not in (info.default_model or "").lower()

    def _discover_runtime_locked(self) -> PiRuntimeInfo:
        try:
            info = discover_pi_runtime(probe_models=True)
            if self._looks_incomplete(info):
                again = discover_pi_runtime(probe_models=True)
                if len(again.models) > len(info.models):
                    info = again
        except Exception as exc:
            info = PiRuntimeInfo(installed=False, error=str(exc))
        self._runtime_cache = info
        self._runtime_cached_at = time.time()
        return info

    def _refresh_runtime_async(self) -> None:
        with self._lock:
            if self._runtime_refreshing:
                return
            self._runtime_refreshing = True

        def _work() -> None:
            try:
                with self._runtime_lock:
                    if self._runtime_cache is None or not self._runtime_is_fresh():
                        self._discover_runtime_locked()
            finally:
                self._runtime_refreshing = False

        threading.Thread(target=_work, name="pi-discovery", daemon=True).start()

    # ── Persistence ───────────────────────────────────────────────────────

    def _run_meta_path(self, run_id: str) -> Path:
        return self.runs_dir / f"{run_id}.json"

    def _persist_run(self, state: PiRunState) -> None:
        try:
            snap = state.to_snapshot(since_seq=0, include_events=True)
            # Keep persisted event payload compact (truncate huge text_delta bursts)
            if len(snap["events"]) > 400:
                snap["events"] = snap["events"][-400:]
            self._run_meta_path(state.run_id).write_text(
                json.dumps(snap, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
            if state.status in ("completed", "failed", "aborted") and self.spend_ledger is not None:
                self.spend_ledger.record_from_pi_run(snap)
        except Exception:
            pass

    def _load_persisted_runs(self) -> None:
        # Only hydrate the most recent completed runs into RAM; older runs remain lazy-loadable from disk.
        files = sorted(
            self.runs_dir.glob("pi_*.json"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )[: self.max_handles_in_memory]
        for path in reversed(files):
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
                st = self._state_from_dict(raw, force_aborted_if_running=True)
                handle = _ActiveRunHandle(st)
                handle.done_event.set()
                self._handles[st.run_id] = handle
            except Exception:
                continue

    @staticmethod
    def _state_from_dict(raw: dict[str, Any], *, force_aborted_if_running: bool = False) -> PiRunState:
        events = [PiRunEvent(**e) for e in (raw.get("events") or [])[-MAX_EVENTS_IN_MEMORY:]]
        status = str(raw.get("status") or "failed")
        if force_aborted_if_running and status in ("queued", "running"):
            status = "aborted"
        return PiRunState(
            run_id=str(raw["run_id"]),
            mode=str(raw.get("mode", "edit")),
            game_id=str(raw.get("game_id", "")),
            instruction=str(raw.get("instruction", "")),
            status=status,
            pi_provider=raw.get("pi_provider"),
            pi_model=raw.get("pi_model"),
            thinking_level=raw.get("thinking_level"),
            allow_shell=bool(raw.get("allow_shell", False)),
            started_at=float(raw.get("started_at") or time.time()),
            finished_at=raw.get("finished_at"),
            latency_ms=raw.get("latency_ms"),
            active_tool=None,
            turns=int(raw.get("turns") or 0),
            tool_calls=list(raw.get("tool_calls") or []),
            assistant_text=str(raw.get("assistant_text") or ""),
            thinking_text=str(raw.get("thinking_text") or ""),
            usage=dict(raw.get("usage") or {}),
            code_updated=bool(raw.get("code_updated", False)),
            new_revision=raw.get("new_revision"),
            diff=str(raw.get("diff") or ""),
            qa_report=dict(raw.get("qa_report") or {}),
            entry=dict(raw.get("entry") or {}),
            error=raw.get("error"),
            stderr_tail=list(raw.get("stderr_tail") or []),
            events=events,
            genre=str(raw.get("genre") or "dodging_arcade"),
            viewport=list(raw.get("viewport") or [1600, 1000]),
        )

    def _evict_old_handles_locked(self) -> None:
        if len(self._handles) <= self.max_handles_in_memory:
            return
        finished = [
            (rid, h.state.finished_at or h.state.started_at)
            for rid, h in self._handles.items()
            if h.done_event.is_set()
        ]
        finished.sort(key=lambda item: item[1])
        excess = len(self._handles) - self.max_handles_in_memory
        for rid, _ in finished[:excess]:
            self._handles.pop(rid, None)

    def _assert_no_active_game_run_locked(self, game_id: str) -> None:
        for h in self._handles.values():
            if h.state.game_id == game_id and h.state.status in ("queued", "running"):
                raise ConcurrentRunError(
                    f"Game '{game_id}' already has an active Pi run ({h.state.run_id}). "
                    "Wait for it to finish, steer it, or abort it first."
                )

    # ── Workspace staging ─────────────────────────────────────────────────

    def _stage_edit_workdir(
        self,
        entry: GameEntry,
        *,
        live_state: dict[str, Any] | None,
        console_errors: list[str] | None,
    ) -> tuple[Path, str, Path]:
        gdir = self.catalog._game_dir(entry.game_id)
        workdir = gdir / "work"
        sessions_dir = gdir / "pi_sessions"
        workdir.mkdir(parents=True, exist_ok=True)
        sessions_dir.mkdir(parents=True, exist_ok=True)

        current_html = self.catalog.read_html(entry.game_id)
        qa_before = self.catalog.read_qa_report(entry.game_id) or run_static_qa(
            current_html, qa_profile=entry.qa_profile
        )

        (workdir / "index.html").write_text(current_html, encoding="utf-8")
        brief_obj = {
            "title": entry.title,
            "genre": entry.genre,
            "viewport": list(entry.viewport),
            "description": entry.description,
            "controls": entry.controls,
        }
        (workdir / "brief.json").write_text(json.dumps(brief_obj, indent=2), encoding="utf-8")

        ctx_md = (
            f"# GGA Game Studio Context: `{entry.game_id}` (v{entry.current_revision})\n\n"
            f"- Title: {entry.title}\n"
            f"- Genre: {entry.genre}\n"
            f"- Viewport: {entry.viewport[0]}x{entry.viewport[1]}\n"
            f"- Description: {entry.description}\n"
            f"- Controls: {entry.controls}\n\n"
            f"## Current Automated QA Report\n```json\n{json.dumps(qa_before, indent=2)[:2500]}\n```\n\n"
            f"## Live `window.__TRAIN_STATE__`\n```json\n{json.dumps(live_state or {}, indent=2)}\n```\n\n"
            f"## Live Console Errors\n```json\n{json.dumps(console_errors or [], indent=2)}\n```\n"
        )
        (workdir / "STUDIO_CONTEXT.md").write_text(ctx_md, encoding="utf-8")
        return workdir, current_html, sessions_dir

    def _stage_generate_workdir(
        self,
        *,
        game_id: str,
        genre: str,
        viewport: tuple[int, int],
        prompt: str,
    ) -> tuple[Path, Path]:
        base_dir = self.runs_dir / f"staging_{game_id}_{uuid.uuid4().hex[:6]}"
        workdir = base_dir / "work"
        sessions_dir = base_dir / "pi_sessions"
        workdir.mkdir(parents=True, exist_ok=True)
        sessions_dir.mkdir(parents=True, exist_ok=True)

        brief_obj = {
            "title": game_id.replace("_", " ").title(),
            "genre": genre,
            "viewport": [int(viewport[0]), int(viewport[1])],
            "description": prompt[:200],
            "controls": "Click or Space to start. Arrow keys / WASD / Mouse to play, R to reset.",
        }
        (workdir / "brief.json").write_text(json.dumps(brief_obj, indent=2), encoding="utf-8")
        ctx_md = (
            f"# Create New GGA Game: `{game_id}`\n\n"
            f"- Target Genre: `{genre}`\n"
            f"- Target Logical Viewport: `{viewport[0]}x{viewport[1]}`\n"
            f"- Action: Write a complete, 100% offline, single-file HTML5 game to `index.html` "
            f"and update `brief.json` with polished title, description, and controls.\n"
        )
        (workdir / "STUDIO_CONTEXT.md").write_text(ctx_md, encoding="utf-8")
        return workdir, sessions_dir

    # ── Command building ──────────────────────────────────────────────────

    def _build_rpc_command(
        self,
        *,
        workdir: Path,
        sessions_dir: Path,
        pi_provider: str | None,
        pi_model: str | None,
        thinking_level: str | None,
        allow_shell: bool,
    ) -> list[str]:
        if self._rpc_cmd_factory is not None:
            return self._rpc_cmd_factory(
                {
                    "workdir": str(workdir),
                    "sessions_dir": str(sessions_dir),
                    "pi_provider": pi_provider,
                    "pi_model": pi_model,
                    "thinking_level": thinking_level,
                    "allow_shell": allow_shell,
                }
            )

        base_cmd, _ = resolve_pi_command()
        if not base_cmd:
            raise RuntimeError(
                "Pi CLI is not installed or not on PATH. Install via: npm install -g @earendil-works/pi-coding-agent"
            )

        sys_file = workdir.parent / "gga_pi_system.md"
        sys_file.write_text(PI_GGA_SYSTEM_APPEND, encoding="utf-8")

        tools = "read,edit,write,bash" if allow_shell else "read,edit,write"
        cmd = [
            *base_cmd,
            "--mode",
            "rpc",
            "--session-dir",
            str(sessions_dir),
            "--tools",
            tools,
            "--no-mcp",
            "--no-skills",
            "--no-prompt-templates",
            "--no-themes",
            "--no-context-files",
            "--append-system-prompt",
            str(sys_file),
        ]
        if pi_provider and pi_model:
            cmd.extend(["--provider", pi_provider, "--model", pi_model])
        elif pi_model:
            cmd.extend(["--model", pi_model])
        if thinking_level:
            cmd.extend(["--thinking", thinking_level])
        return cmd

    def _resolve_model_target(
        self,
        provider: str | None,
        model: str | None,
    ) -> tuple[str | None, str | None]:
        """Resolve explicit or default DeepSeek model so Pi never falls back to expensive Kimi."""
        if provider:
            return provider, model
        if model and model.strip() and model.strip() != "pi-default":
            return _split_provider_model(model)
        if self._rpc_cmd_factory is not None:
            return None, None
        rt = self.runtime_info(refresh=False)
        if rt.default_model:
            return _split_provider_model(rt.default_model)
        return None, None

    # ── Public Orchestration API ──────────────────────────────────────────

    def start_edit_run(
        self,
        game_id: str,
        instruction: str,
        *,
        model: str | None = None,
        provider: str | None = None,
        thinking_level: str | None = None,
        live_state: dict[str, Any] | None = None,
        console_errors: list[str] | None = None,
        screenshot_b64: str | None = None,
        allow_shell: bool = False,
        wait: bool = False,
    ) -> dict[str, Any]:
        """Start an orchestrated Pi coding run on an existing staged game."""
        entry = self.catalog.get_entry(game_id)
        if entry.read_only:
            raise ValueError(
                f"Official sample game '{game_id}' is read-only. Select or create a staged game instead."
            )

        pi_prov, pi_mod = self._resolve_model_target(provider, model)
        workdir, baseline_html, sessions_dir = self._stage_edit_workdir(
            entry, live_state=live_state, console_errors=console_errors
        )

        run_id = f"pi_{int(time.time())}_{uuid.uuid4().hex[:6]}"
        state = PiRunState(
            run_id=run_id,
            mode="edit",
            game_id=game_id,
            instruction=instruction,
            status="queued",
            pi_provider=pi_prov,
            pi_model=pi_mod,
            thinking_level=thinking_level,
            allow_shell=allow_shell,
            genre=entry.genre,
            viewport=list(entry.viewport),
        )
        handle = _ActiveRunHandle(state)
        handle.staged_brief = json.loads((workdir / "brief.json").read_text(encoding="utf-8"))
        with self._lock:
            self._assert_no_active_game_run_locked(game_id)
            self._handles[run_id] = handle
            self._evict_old_handles_locked()

        self.catalog.append_chat_message(
            game_id,
            "user",
            instruction,
            meta={
                "provider": "pi",
                "model": model or pi_mod or "pi-default",
                "run_id": run_id,
                "had_screenshot": bool(screenshot_b64),
            },
        )

        prompt_text = (
            f"TASK ON `{game_id}` (target viewport {entry.viewport[0]}x{entry.viewport[1]}, genre `{entry.genre}`):\n"
            f"{instruction}\n\n"
            "First read `STUDIO_CONTEXT.md` and `index.html`, then apply your edits to `index.html` "
            "(and `brief.json` if title/description/controls/viewport changed). "
            "Keep the game 100% offline with accurate live `window.__TRAIN_STATE__`."
        )

        thread = threading.Thread(
            target=self._run_worker,
            kwargs={
                "handle": handle,
                "workdir": workdir,
                "sessions_dir": sessions_dir,
                "prompt_text": prompt_text,
                "baseline_html": baseline_html,
                "screenshot_b64": screenshot_b64,
            },
            name=f"pi-run-{run_id}",
            daemon=True,
        )
        thread.start()

        if wait:
            return self.wait_for_run(run_id)
        return handle.state.to_snapshot()

    def start_generate_run(
        self,
        *,
        prompt: str,
        genre: str = "dodging_arcade",
        viewport: tuple[int, int] = (1600, 1000),
        game_id: str | None = None,
        model: str | None = None,
        provider: str | None = None,
        thinking_level: str | None = None,
        allow_shell: bool = False,
        wait: bool = False,
    ) -> dict[str, Any]:
        """Start an orchestrated Pi run that writes a brand-new HTML5 game from scratch."""
        vw, vh = int(viewport[0]), int(viewport[1])
        gid = sanitize_game_id(game_id or f"{genre}_{int(time.time()) % 100000}")
        existing_ids = {e.game_id for e in self.catalog.list_entries()}
        if gid in existing_ids:
            gid = f"{gid}_{uuid.uuid4().hex[:4]}"

        pi_prov, pi_mod = self._resolve_model_target(provider, model)
        workdir, sessions_dir = self._stage_generate_workdir(
            game_id=gid, genre=genre, viewport=(vw, vh), prompt=prompt
        )

        run_id = f"pi_{int(time.time())}_{uuid.uuid4().hex[:6]}"
        state = PiRunState(
            run_id=run_id,
            mode="generate",
            game_id=gid,
            instruction=prompt,
            status="queued",
            pi_provider=pi_prov,
            pi_model=pi_mod,
            thinking_level=thinking_level,
            allow_shell=allow_shell,
            genre=genre,
            viewport=[vw, vh],
        )
        handle = _ActiveRunHandle(state)
        with self._lock:
            self._handles[run_id] = handle
            self._evict_old_handles_locked()

        prompt_text = (
            f"CREATE A BRAND-NEW 100% OFFLINE SINGLE-FILE HTML5 GAME IN `index.html`.\n"
            f"- Game ID: `{gid}`\n"
            f"- Genre: `{genre}`\n"
            f"- Exact Logical Viewport: `{vw}x{vh}`\n"
            f"- Creative Brief:\n{prompt}\n\n"
            "Write the complete playable HTML5 game to `index.html` and update `brief.json` "
            "with a clean `title`, `genre`, `viewport`, `description`, and `controls`. "
            "Ensure accurate live `window.__TRAIN_STATE__` (score, delta_score, phase, game_over, "
            "player_xy, goal_xy, reset)."
        )

        thread = threading.Thread(
            target=self._run_worker,
            kwargs={
                "handle": handle,
                "workdir": workdir,
                "sessions_dir": sessions_dir,
                "prompt_text": prompt_text,
                "baseline_html": "",
                "screenshot_b64": None,
            },
            name=f"pi-gen-{run_id}",
            daemon=True,
        )
        thread.start()

        if wait:
            return self.wait_for_run(run_id)
        return handle.state.to_snapshot()

    def steer(self, run_id: str, message: str) -> dict[str, Any]:
        """Send a live mid-run steering instruction to Pi over RPC stdin."""
        handle = self._get_handle(run_id)
        if handle.state.status not in ("queued", "running"):
            raise ValueError(f"Run '{run_id}' is not active (status={handle.state.status}).")
        cmd_id = handle.next_cmd_id("steer")
        ok = handle.send_rpc({"id": cmd_id, "type": "steer", "message": message})
        if not ok:
            raise RuntimeError(f"Pi process for run '{run_id}' is no longer accepting commands.")
        handle.emit("steer_sent", f"Steer sent: {message[:120]}", {"message": message})
        return handle.state.to_snapshot(include_events=False)

    def follow_up(self, run_id: str, message: str) -> dict[str, Any]:
        """Queue a follow-up instruction on a live Pi RPC run."""
        handle = self._get_handle(run_id)
        if handle.state.status not in ("queued", "running"):
            raise ValueError(f"Run '{run_id}' is not active (status={handle.state.status}).")
        cmd_id = handle.next_cmd_id("follow")
        ok = handle.send_rpc({"id": cmd_id, "type": "follow_up", "message": message})
        if not ok:
            raise RuntimeError(f"Pi process for run '{run_id}' is no longer accepting commands.")
        handle.emit("follow_up_sent", f"Follow-up queued: {message[:120]}", {"message": message})
        return handle.state.to_snapshot(include_events=False)

    def abort(self, run_id: str) -> dict[str, Any]:
        """Abort an active Pi RPC run cleanly."""
        handle = self._get_handle(run_id)
        if handle.state.status not in ("queued", "running"):
            return handle.state.to_snapshot(include_events=False)
        handle.abort_requested = True  # A run still waiting for its turn stops when it gets one.
        cmd_id = handle.next_cmd_id("abort")
        if handle.send_rpc({"id": cmd_id, "type": "abort"}):
            # If Pi does not wind down by itself, end the process.
            grace = threading.Timer(ABORT_GRACE_S, handle.kill)
            grace.daemon = True
            grace.start()
        handle.emit("abort_requested", "Abort requested by orchestrator")
        return handle.state.to_snapshot(include_events=False)

    def get_run(self, run_id: str, *, since_seq: int = 0) -> dict[str, Any]:
        handle = self._get_handle(run_id)
        with handle.lock:
            return handle.state.to_snapshot(since_seq=since_seq, include_events=True)

    def list_runs(
        self,
        *,
        game_id: str | None = None,
        status: str | None = None,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        with self._lock:
            handles = list(self._handles.values())
        items: list[dict[str, Any]] = []
        for h in handles:
            with h.lock:
                st = h.state
                if game_id and st.game_id != game_id:
                    continue
                if status and st.status != status:
                    continue
                items.append(st.to_snapshot(include_events=False))
        items.sort(key=lambda r: float(r.get("started_at") or 0.0), reverse=True)
        return items[: max(1, min(limit, 200))]

    def wait_for_run(self, run_id: str, *, timeout_s: float | None = None) -> dict[str, Any]:
        handle = self._get_handle(run_id)
        handle.done_event.wait(timeout=timeout_s or (self.run_timeout_s + 10.0))
        return self.get_run(run_id, since_seq=0)

    def iter_run_events(self, run_id: str, *, since_seq: int = 0, heartbeat_s: float = 15.0):
        """Blocking generator yielding `(event_dict | None)` for SSE streaming."""
        handle = self._get_handle(run_id)
        cursor = since_seq
        while True:
            batch: list[dict[str, Any]] = []
            finished = False
            with handle.cond:
                while True:
                    new_events = [e.to_dict() for e in handle.state.events if e.seq > cursor]
                    if new_events:
                        batch = new_events
                        cursor = new_events[-1]["seq"]
                        break
                    if handle.done_event.is_set():
                        finished = True
                        break
                    notified = handle.cond.wait(timeout=heartbeat_s)
                    if not notified:
                        # Heartbeat keep-alive
                        break
            if batch:
                for ev in batch:
                    yield ev
            elif finished:
                break
            else:
                yield None

    def _get_handle(self, run_id: str) -> _ActiveRunHandle:
        with self._lock:
            handle = self._handles.get(run_id)
        if handle is not None:
            return handle
        # Lazy-load evicted historical run from disk
        meta_path = self._run_meta_path(run_id)
        if meta_path.is_file():
            raw = json.loads(meta_path.read_text(encoding="utf-8"))
            st = self._state_from_dict(raw)
            h = _ActiveRunHandle(st)
            h.done_event.set()
            return h
        raise KeyError(f"Unknown Pi run '{run_id}'.")

    # ── Background RPC Worker ─────────────────────────────────────────────

    def _run_worker(
        self,
        *,
        handle: _ActiveRunHandle,
        workdir: Path,
        sessions_dir: Path,
        prompt_text: str,
        baseline_html: str,
        screenshot_b64: str | None,
    ) -> None:
        t0 = time.perf_counter()
        st = handle.state
        proc: subprocess.Popen[bytes] | None = None
        sem_acquired = False
        watchdog: threading.Timer | None = None

        try:
            self._concurrency_sem.acquire()
            sem_acquired = True
            if handle.abort_requested:
                self._finish_aborted(handle, t0)
                return
            cmd = self._build_rpc_command(
                workdir=workdir,
                sessions_dir=sessions_dir,
                pi_provider=st.pi_provider,
                pi_model=st.pi_model,
                thinking_level=st.thinking_level,
                allow_shell=st.allow_shell,
            )
            with handle.lock:
                st.status = "running"
            handle.emit(
                "run_started",
                f"Starting Pi ({st.mode}) on {st.game_id}",
                {"game_id": st.game_id, "mode": st.mode, "model": st.pi_model or "default"},
            )

            proc = subprocess.Popen(
                cmd,
                cwd=str(workdir),
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=_build_pi_subprocess_env(),
            )
            handle.process = proc
            # Reading Pi's output blocks while Pi is silent, so the time limit needs its own clock.
            watchdog = threading.Timer(self.run_timeout_s + 1.0, handle.kill)
            watchdog.daemon = True
            watchdog.start()

            # Drain stderr on a daemon thread so pipes never block
            def _drain_stderr() -> None:
                assert proc is not None and proc.stderr is not None
                for raw_err in proc.stderr:
                    line = raw_err.decode("utf-8", errors="replace").rstrip()
                    if line:
                        with handle.lock:
                            st.stderr_tail.append(line)
                            if len(st.stderr_tail) > 40:
                                st.stderr_tail = st.stderr_tail[-40:]

            err_thread = threading.Thread(target=_drain_stderr, daemon=True)
            err_thread.start()

            # Query initial model state, then send prompt
            state_id = handle.next_cmd_id("state")
            prompt_id = handle.next_cmd_id("prompt")
            handle.send_rpc({"id": state_id, "type": "get_state"})

            prompt_cmd: dict[str, Any] = {
                "id": prompt_id,
                "type": "prompt",
                "message": prompt_text,
            }
            img = _parse_data_url_image(screenshot_b64)
            if img is not None:
                prompt_cmd["images"] = [img]
            handle.send_rpc(prompt_cmd)
            if handle.abort_requested:  # Asked for while Pi was starting.
                handle.send_rpc({"id": handle.next_cmd_id("abort"), "type": "abort"})

            assert proc.stdout is not None
            settled = False
            aborted = False
            deadline = time.monotonic() + self.run_timeout_s
            text_buf: list[str] = []
            last_text_flush = time.monotonic()

            def _flush_text_buf() -> None:
                nonlocal last_text_flush
                if text_buf:
                    chunk = "".join(text_buf)
                    text_buf.clear()
                    last_text_flush = time.monotonic()
                    handle.emit("text_delta", chunk, {"delta": chunk})

            while time.monotonic() < deadline:
                raw_line = proc.stdout.readline()
                if not raw_line:
                    break
                text_line = raw_line.decode("utf-8", errors="replace").rstrip("\r\n")
                if not text_line:
                    continue
                try:
                    rec = json.loads(text_line)
                except json.JSONDecodeError:
                    continue
                if not isinstance(rec, dict):
                    continue

                rtype = str(rec.get("type") or "")
                if rtype == "response":
                    cmd_name = str(rec.get("command") or "")
                    if cmd_name == "get_state" and rec.get("success"):
                        m = (rec.get("data") or {}).get("model") or {}
                        if isinstance(m, dict) and m.get("id"):
                            with handle.lock:
                                st.pi_provider = str(m.get("provider") or st.pi_provider or "")
                                st.pi_model = str(m["id"])
                    elif cmd_name == "prompt" and not rec.get("success"):
                        raise RuntimeError(str(rec.get("error") or "Pi rejected prompt command."))
                    elif cmd_name == "prompt" and (rec.get("data") or {}).get("disposition") == "handled":
                        settled = True
                        break
                    continue

                if rtype == "turn_start":
                    with handle.lock:
                        st.turns += 1
                    handle.emit("turn_start", f"Turn {st.turns} started", {"turn": st.turns})

                elif rtype == "message_update":
                    usage = rec.get("usage")
                    if isinstance(usage, dict) and usage:
                        with handle.lock:
                            st.usage = usage
                    ame = rec.get("assistantMessageEvent") or {}
                    atype = str(ame.get("type") or "")
                    if atype == "text_delta":
                        delta = str(ame.get("delta") or "")
                        if delta:
                            text_buf.append(delta)
                            if (time.monotonic() - last_text_flush) >= 0.12 or sum(len(x) for x in text_buf) >= 256:
                                _flush_text_buf()
                    elif atype == "thinking_delta":
                        delta = str(ame.get("delta") or "")
                        if delta:
                            with handle.lock:
                                st.thinking_text = (st.thinking_text + delta)[-4000:]
                    elif atype == "toolcall_start":
                        _flush_text_buf()
                        tname = str(ame.get("toolName") or "tool")
                        handle.emit("toolcall_start", f"Preparing tool: {tname}", {"tool": tname})

                elif rtype == "message_end":
                    _flush_text_buf()
                    msg = rec.get("message") or {}
                    if isinstance(msg, dict) and msg.get("role") == "assistant":
                        if msg.get("stopReason") == "error" and msg.get("errorMessage"):
                            with handle.lock:
                                st.error = str(msg["errorMessage"])
                            handle.emit("provider_error", str(msg["errorMessage"]))
                        # Reconcile authoritative text blocks
                        parts: list[str] = []
                        for blk in msg.get("content") or []:
                            if isinstance(blk, dict) and blk.get("type") == "text" and blk.get("text"):
                                parts.append(str(blk["text"]))
                        if parts:
                            with handle.lock:
                                st.assistant_text = "\n".join(parts)
                        if isinstance(msg.get("usage"), dict):
                            with handle.lock:
                                st.usage = msg["usage"]

                elif rtype == "tool_execution_start":
                    tname = str(rec.get("toolName") or "tool")
                    args = rec.get("args") or {}
                    target = ""
                    if isinstance(args, dict):
                        raw_target = str(args.get("path") or args.get("file_path") or args.get("command") or "")
                        if raw_target:
                            try:
                                p_tgt = Path(raw_target)
                                target = str(p_tgt.relative_to(workdir)).replace("\\", "/") if p_tgt.is_absolute() else raw_target
                            except Exception:
                                target = Path(raw_target).name if ("/" in raw_target or "\\" in raw_target) else raw_target
                    label = f"{tname} {target}".strip()
                    with handle.lock:
                        st.active_tool = label
                        st.tool_calls.append(
                            {
                                "id": rec.get("toolCallId"),
                                "tool": tname,
                                "target": target,
                                "status": "running",
                            }
                        )
                    handle.emit(
                        "tool_start",
                        f"Running {label}",
                        {"tool": tname, "target": target, "toolCallId": rec.get("toolCallId")},
                    )

                elif rtype == "tool_execution_end":
                    tname = str(rec.get("toolName") or "tool")
                    tcid = rec.get("toolCallId")
                    is_err = bool(rec.get("isError", False))
                    dur = rec.get("durationMs")
                    with handle.lock:
                        st.active_tool = None
                        matched = False
                        if tcid is not None:
                            for tc in st.tool_calls:
                                if tc.get("id") == tcid:
                                    tc["status"] = "error" if is_err else "ok"
                                    tc["duration_ms"] = dur
                                    matched = True
                                    break
                        if not matched:
                            for tc in st.tool_calls:
                                if tc.get("tool") == tname and tc.get("status") == "running":
                                    tc["status"] = "error" if is_err else "ok"
                                    tc["duration_ms"] = dur
                                    break
                    handle.emit(
                        "tool_end",
                        f"Finished {tname} ({'error' if is_err else 'ok'})",
                        {"tool": tname, "isError": is_err, "durationMs": dur, "toolCallId": tcid},
                    )

                elif rtype == "turn_end":
                    handle.emit("turn_end", f"Turn {st.turns} finished", {"turn": st.turns})

                elif rtype == "auto_retry_start":
                    handle.emit(
                        "retry",
                        f"Retrying attempt {rec.get('attempt')}/{rec.get('maxAttempts')}: {rec.get('errorMessage', '')}",
                        rec,
                    )

                elif rtype == "agent_settled":
                    _flush_text_buf()
                    settled = True
                    aborted = bool(rec.get("aborted", False))
                    break

            _flush_text_buf()

            # Graceful shutdown via stdin EOF
            try:
                if proc.stdin:
                    proc.stdin.close()
            except Exception:
                pass
            try:
                proc.wait(timeout=5.0)
            except Exception:
                proc.kill()

            if aborted or (handle.abort_requested and not settled):
                self._finish_aborted(handle, t0)
                return

            if not settled:
                rc = proc.returncode
                detail = st.error or (st.stderr_tail[-1] if st.stderr_tail else f"exit code {rc}")
                if time.monotonic() >= deadline:
                    raise TimeoutError(f"Pi run timed out after {self.run_timeout_s:.0f}s.")
                raise RuntimeError(f"Pi subprocess exited before settling ({detail}).")
            if st.error:
                raise RuntimeError(st.error)

            # Reconcile workdir artifacts into StudioCatalog + run QA
            self._commit_workdir_results(
                handle=handle,
                workdir=workdir,
                baseline_html=baseline_html,
                t0=t0,
            )

        except Exception as exc:
            err_msg = str(exc)
            if st.stderr_tail and st.stderr_tail[-1] not in err_msg:
                err_msg = f"{err_msg} | stderr: {st.stderr_tail[-1]}"
            with handle.lock:
                st.status = "failed"
                st.error = err_msg
                st.active_tool = None
                st.finished_at = time.time()
                st.latency_ms = round((time.perf_counter() - t0) * 1000.0, 1)
            handle.emit("run_failed", err_msg, {"error": err_msg})
            self._persist_run(st)
            self._note_unfinished(st, f"This run failed: {err_msg}")
        finally:
            if watchdog is not None:
                watchdog.cancel()
            if proc is not None and proc.poll() is None:
                try:
                    proc.kill()
                except Exception:
                    pass
            handle.process = None
            handle.done_event.set()
            if sem_acquired:
                self._concurrency_sem.release()
            with handle.cond:
                handle.cond.notify_all()

    def _finish_aborted(self, handle: _ActiveRunHandle, t0: float) -> None:
        st = handle.state
        with handle.lock:
            st.status = "aborted"
            st.active_tool = None
            st.finished_at = time.time()
            st.latency_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        handle.emit("run_aborted", "Pi run aborted.")
        self._persist_run(st)
        self._note_unfinished(st, "You stopped this run. The game was not changed.")

    def _note_unfinished(self, st: PiRunState, text: str) -> None:
        """Answer the request in the chat even when the run did not finish."""
        if st.mode != "edit":
            return
        try:
            self.catalog.get_entry(st.game_id)
            self.catalog.append_chat_message(
                st.game_id,
                "assistant",
                text,
                meta={
                    "provider": "pi",
                    "model": f"pi:{st.pi_provider}/{st.pi_model}" if st.pi_provider and st.pi_model else "pi",
                    "run_id": st.run_id,
                    "status": st.status,
                    "code_updated": False,
                    "tool_calls": [f"{tc['tool']} {tc.get('target', '')}".strip() for tc in st.tool_calls],
                },
            )
        except (KeyError, OSError):
            pass  # The game was deleted; there is no chat to write to.

    def _commit_workdir_results(
        self,
        *,
        handle: _ActiveRunHandle,
        workdir: Path,
        baseline_html: str,
        t0: float,
    ) -> None:
        st = handle.state
        index_path = workdir / "index.html"
        brief_path = workdir / "brief.json"
        new_html = index_path.read_text(encoding="utf-8") if index_path.is_file() else ""
        brief_data: dict[str, Any] = {}
        if brief_path.is_file():
            try:
                parsed = json.loads(brief_path.read_text(encoding="utf-8"))
                if isinstance(parsed, dict):
                    brief_data = parsed
            except json.JSONDecodeError:
                brief_data = {}

        author_tag = f"pi:{st.pi_provider}/{st.pi_model}" if st.pi_provider and st.pi_model else f"pi:{st.pi_model or 'default'}"
        valid_genres = {g.value for g in Genre}

        if st.mode == "generate":
            if len(new_html.strip()) < 50:
                raise RuntimeError("Pi finished without writing a valid HTML5 game to index.html.")
            vp = brief_data.get("viewport")
            vp_tuple = (
                (int(vp[0]), int(vp[1]))
                if isinstance(vp, list) and len(vp) == 2
                else (int(st.viewport[0]), int(st.viewport[1]))
            )
            g_val = str(brief_data.get("genre") or st.genre)
            if g_val not in valid_genres:
                g_val = st.genre
            entry = self.catalog.create_game(
                game_id=st.game_id,
                title=str(brief_data.get("title") or st.game_id.replace("_", " ").title()),
                genre=g_val,
                html=new_html,
                source="deepseek_factory",
                license_name="MIT",
                viewport=vp_tuple,
                description=str(brief_data.get("description") or st.instruction[:200]),
                controls=str(brief_data.get("controls") or ""),  # Left empty so the UI can flag it.
                was_llm_modified=True,
                note=f"[{author_tag}] Generated via Pi",
            )
            qa = run_static_qa(new_html)
            entry = self.catalog.save_qa_report(st.game_id, qa)
            self.catalog.append_chat_message(
                st.game_id,
                "user",
                f"[Pi Generate {g_val} @ {vp_tuple[0]}x{vp_tuple[1]}] {st.instruction}",
                meta={"provider": "pi", "run_id": st.run_id},
            )
            self.catalog.append_chat_message(
                st.game_id,
                "assistant",
                st.assistant_text.strip() or f"Generated {st.game_id} via Pi.",
                meta={
                    "provider": "pi",
                    "model": author_tag,
                    "run_id": st.run_id,
                    "code_updated": True,
                    "revision": 0,
                    "tool_calls": [f"{tc['tool']} {tc.get('target', '')}".strip() for tc in st.tool_calls],
                },
            )
            with handle.lock:
                st.code_updated = True
                st.new_revision = 0
                st.diff = ""
                st.qa_report = qa
                st.entry = entry.to_public_dict()
                st.status = "completed"
                st.active_tool = None
                st.finished_at = time.time()
                st.latency_ms = round((time.perf_counter() - t0) * 1000.0, 1)
            handle.emit(
                "run_completed",
                f"Generated {st.game_id} (QA {'PASS' if qa.get('passed') else 'FAIL'})",
                {"game_id": st.game_id, "revision": 0, "qa_passed": bool(qa.get("passed"))},
            )
            self._persist_run(st)
            return

        # Edit mode
        code_updated = False
        entry = self.catalog.get_entry(st.game_id)
        if len(new_html.strip()) > 40 and new_html.strip() != baseline_html.strip():
            entry = self.catalog.add_revision(
                st.game_id,
                new_html,
                note=f"[{author_tag}] {st.instruction[:100]}",
                author=author_tag,
                mark_llm_modified=True,
            )
            code_updated = True

        # Only what Pi changed: the brief may have been edited in the Studio while Pi worked.
        brief_data = {k: v for k, v in brief_data.items() if handle.staged_brief.get(k) != v}
        if brief_data:
            g_val = brief_data.get("genre")
            vp = brief_data.get("viewport")
            vp_list = [int(vp[0]), int(vp[1])] if isinstance(vp, list) and len(vp) == 2 else None
            entry = self.catalog.update_brief(
                st.game_id,
                title=brief_data.get("title"),
                genre=g_val if g_val in valid_genres else None,
                description=brief_data.get("description"),
                controls=brief_data.get("controls"),
                viewport=vp_list,
            )

        qa = run_static_qa(self.catalog.read_html(st.game_id), qa_profile=entry.qa_profile)
        entry = self.catalog.save_qa_report(st.game_id, qa)
        diff_text = self.catalog.unified_diff(st.game_id)
        self.catalog.append_chat_message(
            st.game_id,
            "assistant",
            st.assistant_text.strip() or (f"Updated {st.game_id} to v{entry.current_revision}." if code_updated else "Completed Pi run."),
            meta={
                "provider": "pi",
                "model": author_tag,
                "run_id": st.run_id,
                "code_updated": code_updated,
                "revision": entry.current_revision,
                "tool_calls": [f"{tc['tool']} {tc.get('target', '')}".strip() for tc in st.tool_calls],
            },
        )
        with handle.lock:
            st.code_updated = code_updated
            st.new_revision = entry.current_revision
            st.diff = diff_text
            st.qa_report = qa
            st.entry = entry.to_public_dict()
            st.status = "completed"
            st.active_tool = None
            st.finished_at = time.time()
            st.latency_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        handle.emit(
            "run_completed",
            f"Completed {st.game_id} (v{entry.current_revision}, code_updated={code_updated}, QA={'PASS' if qa.get('passed') else 'FAIL'})",
            {
                "game_id": st.game_id,
                "code_updated": code_updated,
                "revision": entry.current_revision,
                "qa_passed": bool(qa.get("passed")),
            },
        )
        self._persist_run(st)
