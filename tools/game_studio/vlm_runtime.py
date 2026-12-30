"""Studio-managed local VLM (`llama-server`) controller and hardware resource monitor.

Provides:
- Persisted runtime settings (`studio_workspace/vlm_settings.json`)
- Auto-discovery of local GGUF models & `mmproj` vision projectors in `checkpoints/`
- Safe start / stop / restart of `llama-server` (and detection of already-running
  external `llama-server` instances on the configured loopback port)
- Bounded log ring buffer (`deque(maxlen=250)`) for live diagnostics
- Fast GPU (NVIDIA `nvidia-smi`), CPU, RAM, and Disk telemetry via `psutil`
"""

from __future__ import annotations

import atexit
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from collections import deque
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Callable

import psutil

from scripts.serve_arch2_local import (
    DEFAULT_LLAMA_BIN,
    DEFAULT_MMPROJ_PATH,
    DEFAULT_MODEL_PATH,
    build_llama_server_cmd,
)
from tools.game_studio.live_play import probe_local_vlm

_REPO_ROOT = Path(__file__).resolve().parents[2]
_CHECKPOINTS_DIR = _REPO_ROOT / "checkpoints"
_ALLOWED_HOSTS = {"127.0.0.1", "localhost"}

# Prime psutil's non-blocking CPU percent counter once at module load.
try:
    psutil.cpu_percent(interval=None)
except Exception:
    pass


def _parse_float(raw: str) -> float | None:
    s = raw.strip()
    if not s or s.upper() in ("[N/A]", "N/A", "NONE", "[NOT SUPPORTED]"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _rel_or_abs(path: Path, root: Path = _REPO_ROOT) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return str(path.resolve())


def _resolve_checkpoint_path(raw: str | None, root: Path = _REPO_ROOT) -> Path | None:
    if not raw or not str(raw).strip():
        return None
    p = Path(str(raw).strip())
    if not p.is_absolute():
        p = (root / p).resolve()
    else:
        p = p.resolve()
    return p


def discover_gguf_assets(
    checkpoints_dir: Path = _CHECKPOINTS_DIR,
    llama_bin: Path = DEFAULT_LLAMA_BIN,
) -> dict[str, Any]:
    """Scan `checkpoints/` for GGUF weights, vision mmproj files, and `llama-server`."""
    models: list[dict[str, Any]] = []
    mmprojs: list[dict[str, Any]] = []
    if checkpoints_dir.is_dir():
        for p in sorted(checkpoints_dir.rglob("*.gguf")):
            if not p.is_file():
                continue
            size_bytes = p.stat().st_size
            item = {
                "path": _rel_or_abs(p),
                "name": p.name,
                "size_mb": round(size_bytes / (1024 * 1024), 1),
                "size_gb": round(size_bytes / (1024**3), 2),
            }
            if "mmproj" in p.name.lower():
                mmprojs.append(item)
            else:
                models.append(item)
    return {
        "binary_available": llama_bin.is_file(),
        "binary_path": _rel_or_abs(llama_bin),
        "models": models,
        "mmprojs": mmprojs,
    }


def _query_nvidia_gpus() -> list[dict[str, Any]]:
    if shutil.which("nvidia-smi") is None:
        return []
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        proc = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=name,memory.used,memory.total,utilization.gpu,temperature.gpu,power.draw,power.limit",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            timeout=2.0,
            check=False,
            creationflags=creationflags,
        )
    except Exception:
        return []
    if proc.returncode != 0:
        return []

    gpus: list[dict[str, Any]] = []
    for idx, line in enumerate(proc.stdout.splitlines()):
        parts = [c.strip() for c in line.split(",")]
        if len(parts) < 5:
            continue
        name = parts[0]
        vram_used = _parse_float(parts[1]) or 0.0
        vram_total = _parse_float(parts[2]) or 0.0
        util = _parse_float(parts[3])
        temp = _parse_float(parts[4])
        power_w = _parse_float(parts[5]) if len(parts) > 5 else None
        power_limit_w = _parse_float(parts[6]) if len(parts) > 6 else None
        vram_pct = round((vram_used / vram_total) * 100.0, 1) if vram_total > 0 else 0.0
        gpus.append(
            {
                "index": idx,
                "name": name,
                "vram_used_mb": round(vram_used, 1),
                "vram_total_mb": round(vram_total, 1),
                "vram_free_mb": round(max(0.0, vram_total - vram_used), 1),
                "vram_percent": vram_pct,
                "util_percent": round(util, 1) if util is not None else None,
                "temp_c": round(temp, 1) if temp is not None else None,
                "power_w": round(power_w, 1) if power_w is not None else None,
                "power_limit_w": round(power_limit_w, 1) if power_limit_w is not None else None,
            }
        )
    return gpus


_GPU_CACHE_LOCK = threading.Lock()
_GPU_CACHE_TS = 0.0
_GPU_CACHE_VAL: list[dict[str, Any]] = []


def read_system_resources(workspace_dir: Path | None = None) -> dict[str, Any]:
    """Snapshot GPU VRAM/utilization, CPU, System RAM, and workspace disk space."""
    global _GPU_CACHE_TS, _GPU_CACHE_VAL

    now = time.monotonic()
    with _GPU_CACHE_LOCK:
        if now - _GPU_CACHE_TS >= 1.0:
            _GPU_CACHE_VAL = _query_nvidia_gpus()
            _GPU_CACHE_TS = now
        gpus = list(_GPU_CACHE_VAL)

    vm = psutil.virtual_memory()
    cpu_pct = round(float(psutil.cpu_percent(interval=None)), 1)
    disk_target = workspace_dir if (workspace_dir and workspace_dir.exists()) else _REPO_ROOT
    du = shutil.disk_usage(str(disk_target))
    drive_label = disk_target.resolve().drive or "/"

    return {
        "timestamp": time.time(),
        "gpus": gpus,
        "cpu": {
            "percent": cpu_pct,
            "cores_logical": psutil.cpu_count(logical=True) or os.cpu_count() or 1,
            "cores_physical": psutil.cpu_count(logical=False) or 1,
        },
        "ram": {
            "used_gb": round(vm.used / (1024**3), 2),
            "total_gb": round(vm.total / (1024**3), 2),
            "available_gb": round(vm.available / (1024**3), 2),
            "percent": round(float(vm.percent), 1),
        },
        "disk": {
            "drive": drive_label,
            "free_gb": round(du.free / (1024**3), 1),
            "used_gb": round(du.used / (1024**3), 1),
            "total_gb": round(du.total / (1024**3), 1),
            "percent": round((du.used / du.total) * 100.0, 1) if du.total > 0 else 0.0,
        },
    }


@dataclass
class VlmSettings:
    """Persisted launch configuration for local `llama-server`."""

    host: str = "127.0.0.1"
    port: int = 8080
    model_path: str = _rel_or_abs(DEFAULT_MODEL_PATH)
    mmproj_path: str | None = _rel_or_abs(DEFAULT_MMPROJ_PATH)
    alias: str = "Qwen/Qwen3.5-4B"
    ctx_size: int = 4096
    n_gpu_layers: int = 99
    parallel: int = 1
    enable_mtp: bool = True
    reasoning_budget: int = 0
    image_min_tokens: int = 0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @property
    def base_url(self) -> str:
        return f"http://{self.host}:{self.port}/v1"

    def validate(self) -> None:
        if self.host not in _ALLOWED_HOSTS:
            raise ValueError(f"Host must be loopback ({sorted(_ALLOWED_HOSTS)}), got '{self.host}'.")
        if not (1024 <= int(self.port) <= 65535):
            raise ValueError(f"Port must be between 1024 and 65535, got {self.port}.")
        if not (512 <= int(self.ctx_size) <= 65536):
            raise ValueError(f"Context size must be between 512 and 65536, got {self.ctx_size}.")
        if not (0 <= int(self.n_gpu_layers) <= 999):
            raise ValueError(f"GPU layers (-ngl) must be between 0 and 999, got {self.n_gpu_layers}.")
        if not (1 <= int(self.parallel) <= 8):
            raise ValueError(f"Parallel slots must be between 1 and 8, got {self.parallel}.")
        if not (-1 <= int(self.reasoning_budget) <= 4096):
            raise ValueError(f"Reasoning budget must be between -1 and 4096, got {self.reasoning_budget}.")
        if not (0 <= int(self.image_min_tokens) <= 4096):
            raise ValueError(f"image_min_tokens must be between 0 and 4096, got {self.image_min_tokens}.")
        if not str(self.alias).strip():
            raise ValueError("Model alias cannot be empty.")


def _find_external_llama_process(port: int) -> psutil.Process | None:
    """Safely locate an external `llama-server` listening on `port`."""
    target_port = str(port)
    for proc in psutil.process_iter(["pid", "name", "cmdline"]):
        try:
            name = (proc.info.get("name") or "").lower()
            if not name.startswith("llama-server"):
                continue
            cmdline = proc.info.get("cmdline") or []
            proc_port = "8080"
            for i, arg in enumerate(cmdline):
                if arg in ("--port", "-p") and i + 1 < len(cmdline):
                    proc_port = str(cmdline[i + 1])
                    break
                if arg.startswith("--port="):
                    proc_port = arg.split("=", 1)[1]
                    break
            if proc_port == target_port:
                return proc
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return None


class LocalVlmRuntime:
    """Manages local `llama-server` lifecycle, settings, logs, and resource snapshots."""

    def __init__(
        self,
        workspace_dir: Path,
        *,
        checkpoints_dir: Path = _CHECKPOINTS_DIR,
        llama_bin: Path = DEFAULT_LLAMA_BIN,
        probe_fn: Callable[[str], dict[str, Any]] | None = None,
        resource_fn: Callable[[], dict[str, Any]] | None = None,
        process_launcher: Callable[[list[str]], Any] | None = None,
    ) -> None:
        self.workspace_dir = Path(workspace_dir)
        self.workspace_dir.mkdir(parents=True, exist_ok=True)
        self.settings_path = self.workspace_dir / "vlm_settings.json"
        self.checkpoints_dir = Path(checkpoints_dir)
        self.llama_bin = Path(llama_bin)
        self._probe_fn = probe_fn or (lambda url: probe_local_vlm(url, timeout_s=0.55))
        self._resource_fn = resource_fn or (lambda: read_system_resources(self.workspace_dir))
        self._process_launcher = process_launcher

        self._lock = threading.Lock()
        self._settings = self._load_settings()
        self._proc: Any | None = None
        self._started_at: float | None = None
        self._state: str = "stopped"  # "stopped" | "starting" | "running" | "error"
        self._last_error: str | None = None
        self._logs: deque[str] = deque(maxlen=250)

        atexit.register(self._cleanup_managed_only)

    def _load_settings(self) -> VlmSettings:
        defaults = VlmSettings()
        if not self.settings_path.is_file():
            return defaults
        try:
            raw = json.loads(self.settings_path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                return defaults
            s = VlmSettings(
                host=str(raw.get("host", defaults.host)),
                port=int(raw.get("port", defaults.port)),
                model_path=str(raw.get("model_path", defaults.model_path)),
                mmproj_path=raw.get("mmproj_path", defaults.mmproj_path),
                alias=str(raw.get("alias", defaults.alias)),
                ctx_size=int(raw.get("ctx_size", defaults.ctx_size)),
                n_gpu_layers=int(raw.get("n_gpu_layers", defaults.n_gpu_layers)),
                parallel=int(raw.get("parallel", defaults.parallel)),
                enable_mtp=bool(raw.get("enable_mtp", defaults.enable_mtp)),
                reasoning_budget=int(raw.get("reasoning_budget", defaults.reasoning_budget)),
                image_min_tokens=int(raw.get("image_min_tokens", defaults.image_min_tokens)),
            )
            s.validate()
            return s
        except Exception:
            return defaults

    def _save_settings(self, settings: VlmSettings) -> None:
        self.settings_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.settings_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(settings.to_dict(), indent=2), encoding="utf-8")
        tmp.replace(self.settings_path)

    def get_settings(self) -> dict[str, Any]:
        with self._lock:
            return self._settings.to_dict()

    def update_settings(self, patch: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            cur = self._settings.to_dict()
            for key in (
                "host",
                "port",
                "model_path",
                "mmproj_path",
                "alias",
                "ctx_size",
                "n_gpu_layers",
                "parallel",
                "enable_mtp",
                "reasoning_budget",
                "image_min_tokens",
            ):
                if key in patch and patch[key] is not None:
                    cur[key] = patch[key]
                elif key == "mmproj_path" and key in patch and patch[key] in (None, ""):
                    cur[key] = None
            updated = VlmSettings(
                host=str(cur["host"]).strip(),
                port=int(cur["port"]),
                model_path=str(cur["model_path"]).strip(),
                mmproj_path=str(cur["mmproj_path"]).strip() if cur.get("mmproj_path") else None,
                alias=str(cur["alias"]).strip(),
                ctx_size=int(cur["ctx_size"]),
                n_gpu_layers=int(cur["n_gpu_layers"]),
                parallel=int(cur["parallel"]),
                enable_mtp=bool(cur["enable_mtp"]),
                reasoning_budget=int(cur["reasoning_budget"]),
                image_min_tokens=int(cur["image_min_tokens"]),
            )
            updated.validate()
            self._settings = updated
            self._save_settings(updated)
            return updated.to_dict()

    def _append_log(self, line: str) -> None:
        clean = line.rstrip("\r\n")
        if clean:
            with self._lock:
                self._logs.append(clean)

    def _is_managed_alive(self) -> bool:
        return self._proc is not None and self._proc.poll() is None

    def _read_output_loop(self, proc: Any) -> None:
        stream = getattr(proc, "stdout", None)
        if stream is None:
            return
        try:
            for line in iter(stream.readline, ""):
                if not line:
                    break
                self._append_log(line)
        except Exception:
            pass

    def _watch_startup(self, proc: Any, base_url: str) -> None:
        deadline = time.monotonic() + 120.0
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                rc = proc.returncode
                with self._lock:
                    if self._proc is proc:
                        tail = self._logs[-1] if self._logs else f"llama-server exited with code {rc}"
                        self._state = "error"
                        self._last_error = f"Exited (code {rc}): {tail}"
                return
            info = self._probe_fn(base_url)
            if info.get("reachable"):
                with self._lock:
                    if self._proc is proc:
                        self._state = "running"
                        self._last_error = None
                return
            time.sleep(0.6)

        with self._lock:
            if self._proc is proc and self._state == "starting":
                self._state = "error"
                self._last_error = "Timed out waiting for llama-server /health after 120s."

    def start(self) -> dict[str, Any]:
        with self._lock:
            settings = VlmSettings(**self._settings.to_dict())
            if self._is_managed_alive() and self._state in ("starting", "running"):
                pass_already = True
            else:
                pass_already = False

        if pass_already:
            return self.status(include_logs=True, include_resources=False)

        # If an external llama-server is already healthy on this exact port, report it cleanly
        probe = self._probe_fn(settings.base_url)
        if probe.get("reachable"):
            return self.status(include_logs=True, include_resources=False)

        model_path = _resolve_checkpoint_path(settings.model_path)
        if model_path is None or (self._process_launcher is None and not model_path.is_file()):
            raise FileNotFoundError(f"Model GGUF not found: {settings.model_path}")
        mmproj_path = _resolve_checkpoint_path(settings.mmproj_path) if settings.mmproj_path else None
        if mmproj_path is not None and self._process_launcher is None and not mmproj_path.is_file():
            raise FileNotFoundError(f"Vision mmproj GGUF not found: {settings.mmproj_path}")
        if self._process_launcher is None and not self.llama_bin.is_file():
            raise FileNotFoundError(f"llama-server binary not found: {self.llama_bin}")

        cmd = build_llama_server_cmd(
            llama_bin=self.llama_bin,
            model_path=model_path,
            mmproj_path=mmproj_path if mmproj_path is not None else model_path,
            host=settings.host,
            port=settings.port,
            ctx_size=settings.ctx_size,
            n_gpu_layers=settings.n_gpu_layers,
            parallel=settings.parallel,
            enable_mtp=settings.enable_mtp,
            reasoning_budget=settings.reasoning_budget,
            image_min_tokens=settings.image_min_tokens,
            alias=settings.alias,
        )
        # If no mmproj selected, strip --mmproj <path>
        if mmproj_path is None and "--mmproj" in cmd:
            idx = cmd.index("--mmproj")
            del cmd[idx : idx + 2]

        with self._lock:
            self._logs.clear()
            self._logs.append(f"[studio] Launching: {' '.join(cmd)}")
            self._last_error = None
            self._state = "starting"
            self._started_at = time.time()

        if self._process_launcher is not None:
            proc = self._process_launcher(cmd)
        else:
            creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
                creationflags=creationflags,
            )

        with self._lock:
            self._proc = proc

        threading.Thread(target=self._read_output_loop, args=(proc,), daemon=True, name="vlm-log-reader").start()
        threading.Thread(target=self._watch_startup, args=(proc, settings.base_url), daemon=True, name="vlm-health-watch").start()
        return self.status(include_logs=True, include_resources=False)

    def stop(self) -> dict[str, Any]:
        with self._lock:
            proc = self._proc
            port = self._settings.port
            self._proc = None
            self._started_at = None
            self._state = "stopped"
            self._last_error = None

        if proc is not None and proc.poll() is None:
            self._append_log("[studio] Stopping managed llama-server...")
            try:
                proc.terminate()
                proc.wait(timeout=4.0)
            except Exception:
                try:
                    proc.kill()
                    proc.wait(timeout=2.0)
                except Exception:
                    pass
        elif self._process_launcher is None:
            ext = _find_external_llama_process(port)
            if ext is not None:
                self._append_log(f"[studio] Stopping external llama-server (PID {ext.pid}) on port {port}...")
                try:
                    ext.terminate()
                    ext.wait(timeout=4.0)
                except Exception:
                    try:
                        ext.kill()
                        ext.wait(timeout=2.0)
                    except Exception:
                        pass

        return self.status(include_logs=True, include_resources=False)

    def restart(self) -> dict[str, Any]:
        self.stop()
        time.sleep(0.25)
        return self.start()

    def _cleanup_managed_only(self) -> None:
        with self._lock:
            proc = self._proc
            self._proc = None
        if proc is not None and proc.poll() is None:
            try:
                proc.terminate()
                proc.wait(timeout=2.0)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass

    def status(
        self,
        *,
        include_logs: bool = False,
        include_resources: bool = True,
        include_assets: bool = True,
    ) -> dict[str, Any]:
        with self._lock:
            settings = VlmSettings(**self._settings.to_dict())
            proc = self._proc
            managed_alive = self._is_managed_alive()
            internal_state = self._state
            started_at = self._started_at
            last_error = self._last_error
            logs = list(self._logs)[-80:] if include_logs else None

        probe = self._probe_fn(settings.base_url)
        reachable = bool(probe.get("reachable"))
        models_loaded = list(probe.get("models") or [])

        pid: int | None = None
        uptime_s: float | None = None
        proc_ram_mb: float | None = None
        managed_by_studio = False

        if managed_alive and proc is not None:
            managed_by_studio = True
            pid = getattr(proc, "pid", None)
            uptime_s = round(max(0.0, time.time() - started_at), 1) if started_at else None
            state = "running" if reachable else ("starting" if internal_state == "starting" else "running")
            if pid and self._process_launcher is None:
                try:
                    proc_ram_mb = round(psutil.Process(pid).memory_info().rss / (1024 * 1024), 1)
                except Exception:
                    pass
        elif reachable:
            state = "running"
            if self._process_launcher is None:
                ext = _find_external_llama_process(settings.port)
                if ext is not None:
                    try:
                        pid = ext.pid
                        uptime_s = round(max(0.0, time.time() - ext.create_time()), 1)
                        proc_ram_mb = round(ext.memory_info().rss / (1024 * 1024), 1)
                    except Exception:
                        pass
        elif internal_state == "error":
            state = "error"
        else:
            state = "stopped"

        out: dict[str, Any] = {
            "state": state,
            "reachable": reachable,
            "managed_by_studio": managed_by_studio,
            "pid": pid,
            "uptime_s": uptime_s,
            "process_ram_mb": proc_ram_mb,
            "base_url": settings.base_url,
            "models_loaded": models_loaded,
            "default_model": probe.get("default_model") or settings.alias,
            "last_error": last_error,
            "settings": settings.to_dict(),
        }
        if include_assets:
            out["assets"] = discover_gguf_assets(self.checkpoints_dir, self.llama_bin)
        if include_resources:
            out["resources"] = self._resource_fn()
        if include_logs:
            out["logs"] = logs or []
        return out
