"""Tests for Studio LocalVlmRuntime, hardware resource telemetry, and /api/vlm/* routes."""

from __future__ import annotations

import io
import time
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from tools.game_studio.catalog import StudioCatalog
from tools.game_studio.server import create_app
from tools.game_studio.vlm_runtime import (
    LocalVlmRuntime,
    VlmSettings,
    discover_gguf_assets,
    read_system_resources,
)


class _FakeProc:
    def __init__(self, pid: int = 42424, exit_code: int | None = None) -> None:
        self.pid = pid
        self._rc = exit_code
        self.returncode = exit_code
        self.stdout = io.StringIO("llama_server: listening on 127.0.0.1:8080\n")
        self.terminated = False

    def poll(self) -> int | None:
        return self._rc

    def terminate(self) -> None:
        self.terminated = True
        self._rc = 0
        self.returncode = 0

    def kill(self) -> None:
        self.terminated = True
        self._rc = -9
        self.returncode = -9

    def wait(self, timeout: float | None = None) -> int:
        return self._rc or 0


def test_vlm_settings_validation() -> None:
    VlmSettings().validate()
    with pytest.raises(ValueError, match="loopback"):
        VlmSettings(host="0.0.0.0").validate()
    with pytest.raises(ValueError, match="Port"):
        VlmSettings(port=80).validate()
    with pytest.raises(ValueError, match="Context"):
        VlmSettings(ctx_size=64).validate()
    with pytest.raises(ValueError, match="GPU layers"):
        VlmSettings(n_gpu_layers=-1).validate()


def test_discover_gguf_assets_and_system_resources(tmp_path: Path) -> None:
    ck = tmp_path / "checkpoints"
    (ck / "qwen").mkdir(parents=True)
    (ck / "qwen" / "Qwen3.5-4B-Q4_K_M.gguf").write_bytes(b"GGUF" + b"\x00" * 1024)
    (ck / "qwen" / "mmproj-F16.gguf").write_bytes(b"GGUF" + b"\x00" * 512)
    fake_bin = ck / "llama-server.exe"
    fake_bin.write_bytes(b"MZ")

    assets = discover_gguf_assets(ck, fake_bin)
    assert assets["binary_available"] is True
    assert len(assets["models"]) == 1
    assert assets["models"][0]["name"] == "Qwen3.5-4B-Q4_K_M.gguf"
    assert len(assets["mmprojs"]) == 1
    assert assets["mmprojs"][0]["name"] == "mmproj-F16.gguf"

    res = read_system_resources(tmp_path)
    assert res["cpu"]["cores_logical"] >= 1
    assert res["ram"]["total_gb"] > 0
    assert res["disk"]["total_gb"] > 0
    assert isinstance(res["gpus"], list)


def test_local_vlm_runtime_lifecycle_and_api(tmp_path: Path) -> None:
    ck = tmp_path / "checkpoints"
    (ck / "qwen").mkdir(parents=True)
    model_file = ck / "qwen" / "Qwen3.5-4B-Q4_K_M.gguf"
    mm_file = ck / "qwen" / "mmproj-F16.gguf"
    model_file.write_bytes(b"GGUF")
    mm_file.write_bytes(b"GGUF")
    fake_bin = ck / "llama-server.exe"
    fake_bin.write_bytes(b"MZ")

    launched_cmds: list[list[str]] = []
    procs: list[_FakeProc] = []
    reachable = {"ok": False}

    def _probe(url: str) -> dict[str, Any]:
        return {
            "reachable": reachable["ok"],
            "base_url": url,
            "models": ["Qwen/Qwen3.5-4B"] if reachable["ok"] else [],
            "default_model": "Qwen/Qwen3.5-4B",
        }

    def _launch(cmd: list[str]) -> _FakeProc:
        launched_cmds.append(cmd)
        p = _FakeProc(pid=55000 + len(procs))
        procs.append(p)
        reachable["ok"] = True
        return p

    fake_resources = {
        "timestamp": 1.0,
        "gpus": [
            {
                "index": 0,
                "name": "NVIDIA GeForce RTX 2070",
                "vram_used_mb": 5600.0,
                "vram_total_mb": 8192.0,
                "vram_free_mb": 2592.0,
                "vram_percent": 68.4,
                "util_percent": 22.0,
                "temp_c": 61.0,
                "power_w": 45.0,
                "power_limit_w": None,
            }
        ],
        "cpu": {"percent": 15.0, "cores_logical": 16, "cores_physical": 8},
        "ram": {"used_gb": 12.0, "total_gb": 32.0, "available_gb": 20.0, "percent": 37.5},
        "disk": {"drive": "D:", "free_gb": 60.0, "used_gb": 140.0, "total_gb": 200.0, "percent": 70.0},
    }

    rt = LocalVlmRuntime(
        tmp_path / "studio_ws",
        checkpoints_dir=ck,
        llama_bin=fake_bin,
        probe_fn=_probe,
        resource_fn=lambda: fake_resources,
        process_launcher=_launch,
    )
    cat = StudioCatalog(
        workspace_dir=tmp_path / "studio_ws",
        train_games_dir=tmp_path / "train_games",
        eval_games_dir=tmp_path / "eval_games",
        seed_starters_if_empty=False,
        include_official_samples=False,
    )
    app = create_app(catalog=cat, vlm_runtime=rt, auto_frames=False)
    client = TestClient(app)

    # Initial status is stopped and exposes hardware resources
    r0 = client.get("/api/vlm/status?include_logs=true")
    assert r0.status_code == 200
    d0 = r0.json()
    assert d0["state"] == "stopped"
    assert d0["resources"]["gpus"][0]["name"] == "NVIDIA GeForce RTX 2070"

    # Update settings persists to disk
    r_cfg = client.post(
        "/api/vlm/settings",
        json={
            "port": 8085,
            "ctx_size": 8192,
            "n_gpu_layers": 32,
            "model_path": str(model_file),
            "mmproj_path": str(mm_file),
            "enable_mtp": False,
        },
    )
    assert r_cfg.status_code == 200
    assert r_cfg.json()["settings"]["port"] == 8085
    assert r_cfg.json()["settings"]["ctx_size"] == 8192
    assert r_cfg.json()["settings"]["enable_mtp"] is False
    assert (tmp_path / "studio_ws" / "vlm_settings.json").is_file()

    # Invalid host rejected cleanly with 400
    r_bad = client.post("/api/vlm/settings", json={"host": "0.0.0.0"})
    assert r_bad.status_code == 400

    # Start launches command with saved settings (and no draft-mtp when disabled)
    r_start = client.post("/api/vlm/start")
    assert r_start.status_code == 200
    assert len(launched_cmds) == 1
    assert "--port" in launched_cmds[0] and "8085" in launched_cmds[0]
    assert "--spec-type" not in launched_cmds[0]
    time.sleep(0.1)

    r_run = client.get("/api/vlm/status?include_logs=true")
    assert r_run.json()["state"] == "running"
    assert r_run.json()["managed_by_studio"] is True
    assert r_run.json()["pid"] == 55000
    assert any("Launching:" in ln for ln in r_run.json()["logs"])

    # Standalone resources endpoint
    r_res = client.get("/api/system/resources")
    assert r_res.status_code == 200
    assert r_res.json()["ram"]["total_gb"] == 32.0

    # Stop terminates cleanly
    reachable["ok"] = False
    r_stop = client.post("/api/vlm/stop")
    assert r_stop.status_code == 200
    assert r_stop.json()["state"] == "stopped"
    assert procs[0].terminated is True
