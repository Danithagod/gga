"""Unit tests for the autonomous Colab GPU orchestrator (`scripts/colab_pilot.py`)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from scripts import colab_pilot


def test_parse_gga_json_and_usage() -> None:
    raw = "some noisy logs\nGGA_JSON:{\"vlm_url\": \"https://abc.trycloudflare.com/v1\", \"vram_gb\": 40.0}\n"
    parsed = colab_pilot.parse_gga_json_from_output(raw)
    assert parsed["vlm_url"] == "https://abc.trycloudflare.com/v1"
    assert parsed["vram_gb"] == 40.0

    with pytest.raises(ValueError):
        colab_pilot.parse_gga_json_from_output("no payload here")

    usage = colab_pilot.parse_colab_usage(
        "Current balance: 460.32 compute units\nUsage rate: 9.59/hr\nActive assignments: 1\n"
    )
    assert usage["balance_cu"] == 460.32
    assert usage["usage_rate_per_hr"] == 9.59
    assert usage["active_assignments"] == 1


def test_provision_fallback_and_balance_guard(monkeypatch: pytest.MonkeyPatch) -> None:
    # Balance guard blocks if under threshold
    monkeypatch.setattr(colab_pilot, "get_usage", lambda: {"balance_cu": 20.0})
    with pytest.raises(RuntimeError, match="balance guard"):
        colab_pilot.check_min_balance(50.0)

    # GPU fallback G4 -> A100 succeeds on A100 and bootstraps
    calls: list[list[str]] = []

    def fake_run_cli(args: list[str], *, stream: bool = True, check: bool = True) -> tuple[int, str]:
        del stream
        calls.append(args)
        if args[:2] == ["colab", "status"]:
            return 1, "not found"
        if args[:2] == ["colab", "new"] and "G4" in args:
            return 1, "400 no G4 capacity"
        if args[:2] == ["colab", "new"] and "A100" in args:
            return 0, "Allocated A100"
        if args[:2] == ["colab", "exec"]:
            return 0, 'GGA_JSON:{"gpu_name":"NVIDIA A100-SXM4-40GB","vram_gb":40.0,"compute_cap":"8.0"}'
        return 0, ""

    monkeypatch.setattr(colab_pilot, "get_usage", lambda: {"balance_cu": 450.0})
    monkeypatch.setattr(colab_pilot, "_run_cli", fake_run_cli)

    info = colab_pilot.provision_and_bootstrap(session="gga_test", gpu_order=["G4", "A100", "L4"])
    assert info["requested_gpu"] == "A100"
    assert info["vram_gb"] == 40.0
    assert any(c[:2] == ["colab", "exec"] for c in calls)


def test_serve_and_train_persist_metadata(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    ep_file = tmp_path / "active_gpu_endpoint.json"
    train_file = tmp_path / "train.jsonl"
    val_file = tmp_path / "val.jsonl"
    train_file.write_text('{"messages":[]}\n', encoding="utf-8")
    val_file.write_text('{"messages":[]}\n', encoding="utf-8")
    ckpts = tmp_path / "checkpoints"

    seen_cmds: list[list[str]] = []

    def fake_run_cli(args: list[str], *, stream: bool = True, check: bool = True) -> tuple[int, str]:
        del stream, check
        seen_cmds.append(args)
        if any("colab_serve_vllm.py" in a for a in args):
            return 0, 'GGA_JSON:{"vlm_url":"https://x.trycloudflare.com/v1","model":"m","api_key":"gga-1","gpu_name":"A100"}'
        if any("colab_train_sft.py" in a for a in args):
            return 0, 'GGA_JSON:{"run_name":"run3","merged_dir":"/content/run3/merged_16bit","adapter_zip":"/content/run3/adapter.zip","best_eval_loss":1.42}'
        return 0, ""

    monkeypatch.setattr(colab_pilot, "get_usage", lambda: {"balance_cu": 450.0})
    monkeypatch.setattr(colab_pilot, "_run_cli", fake_run_cli)

    meta = colab_pilot.serve_model(session="gga_gpu", model="m", endpoint_file=ep_file)
    assert meta["vlm_url"] == "https://x.trycloudflare.com/v1"
    assert json.loads(ep_file.read_text(encoding="utf-8"))["api_key"] == "gga-1"

    metrics = colab_pilot.train_sft_remote(
        session="gga_gpu",
        train_jsonl=train_file,
        val_jsonl=val_file,
        run_name="run3",
        checkpoints_dir=ckpts,
    )
    assert metrics["best_eval_loss"] == 1.42
    assert (ckpts / "run3" / "train_metrics.json").is_file()
    assert any(c[:2] == ["colab", "upload"] for c in seen_cmds)
    assert any(c[:2] == ["colab", "download"] for c in seen_cmds)


def test_remote_scripts_syntax_valid() -> None:
    import ast

    for name in ("colab_bootstrap.py", "colab_serve_vllm.py", "colab_stop_vllm.py", "colab_train_sft.py"):
        src = (colab_pilot.REMOTE_SCRIPTS_DIR / name).read_text(encoding="utf-8")
        ast.parse(src, filename=name)
