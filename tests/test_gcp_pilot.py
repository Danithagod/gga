"""Unit tests for the autonomous GCP Spot GPU & GCS orchestrator (`scripts/gcp_pilot.py`)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts import gcp_pilot


def test_has_storage_write_scope() -> None:
    assert gcp_pilot.has_storage_write_scope(["https://www.googleapis.com/auth/devstorage.read_only"]) is False
    assert gcp_pilot.has_storage_write_scope(["https://www.googleapis.com/auth/devstorage.read_write"]) is True
    assert gcp_pilot.has_storage_write_scope(["https://www.googleapis.com/auth/cloud-platform"]) is True


def test_create_spot_vm_uses_no_address_and_storage_rw(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[list[str]] = []

    def fake_run(args: list[str], *, stream: bool = True, check: bool = True) -> tuple[int, str]:
        del stream, check
        calls.append(args)
        return 0, ""

    monkeypatch.setattr(gcp_pilot, "_run_cmd", fake_run)
    gcp_pilot.create_spot_vm(instance="test-l4", zone="us-central1-a", project="demo-proj")

    assert len(calls) == 1
    cmd = calls[0]
    assert "--no-address" in cmd
    assert "--provisioning-model=SPOT" in cmd
    assert any("devstorage.read_write" in a for a in cmd)


def test_archive_vm_artifacts_upgrades_read_only_scope_and_downgrades_to_cpu(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cmds: list[list[str]] = []
    ssh_scripts: list[str] = []

    def fake_run(args: list[str], *, stream: bool = True, check: bool = True) -> tuple[int, str]:
        del stream, check
        cmds.append(args)
        if "describe" in args and "--format=json(serviceAccounts)" in args:
            return 0, json.dumps(
                {"serviceAccounts": [{"scopes": ["https://www.googleapis.com/auth/devstorage.read_only"]}]}
            )
        if "describe" in args and "--format=value(status)" in args:
            return 0, "RUNNING\n"
        return 0, ""

    def fake_ssh(script: str, **kwargs: object) -> tuple[int, str]:
        del kwargs
        ssh_scripts.append(script)
        return 0, "SSH_OK"

    monkeypatch.setattr(gcp_pilot, "_run_cmd", fake_run)
    monkeypatch.setattr(gcp_pilot, "ssh_bash", fake_ssh)

    gcp_pilot.archive_vm_artifacts_to_gcs(
        [
            ("/content/run6/merged_16bit", "gs://gga-bucket/models/run6/merged_16bit"),
            ("/content/datasets/train.jsonl", "gs://gga-bucket/datasets/train.jsonl"),
        ],
        instance="gga-spot-l4",
        downgrade_to_cpu=True,
    )

    verbs = [c[3] for c in cmds if len(c) > 3 and c[1] == "compute" and c[2] == "instances"]
    assert "stop" in verbs
    assert "set-machine-type" in verbs
    assert "set-service-account" in verbs
    assert any("gcloud storage rsync -r '/content/run6/merged_16bit'" in s for s in ssh_scripts)
    assert any("gcloud storage cp '/content/datasets/train.jsonl'" in s for s in ssh_scripts)


def test_archive_vm_skips_stop_when_storage_rw_already_present(monkeypatch: pytest.MonkeyPatch) -> None:
    cmds: list[list[str]] = []
    ssh_scripts: list[str] = []

    def fake_run(args: list[str], *, stream: bool = True, check: bool = True) -> tuple[int, str]:
        del stream, check
        cmds.append(args)
        if "describe" in args and "--format=json(serviceAccounts)" in args:
            return 0, json.dumps(
                {"serviceAccounts": [{"scopes": ["https://www.googleapis.com/auth/devstorage.read_write"]}]}
            )
        if "describe" in args and "--format=value(status)" in args:
            return 0, "RUNNING\n"
        return 0, ""

    def fake_ssh(script: str, **kwargs: object) -> tuple[int, str]:
        del kwargs
        ssh_scripts.append(script)
        return 0, "SSH_OK"

    monkeypatch.setattr(gcp_pilot, "_run_cmd", fake_run)
    monkeypatch.setattr(gcp_pilot, "ssh_bash", fake_ssh)

    gcp_pilot.archive_vm_artifacts_to_gcs(
        [("/content/run6/merged_16bit", "gs://gga-bucket/models/run6/merged_16bit")],
        instance="gga-spot-l4",
    )

    verbs = [c[3] for c in cmds if len(c) > 3 and c[1] == "compute" and c[2] == "instances"]
    assert "stop" not in verbs
    assert "set-service-account" not in verbs
    assert any("gcloud storage rsync -r '/content/run6/merged_16bit'" in s for s in ssh_scripts)


def test_gcs_upload_local(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    calls: list[list[str]] = []

    def fake_run(args: list[str], *, stream: bool = True, check: bool = True) -> tuple[int, str]:
        del stream, check
        calls.append(args)
        return 0, ""

    monkeypatch.setattr(gcp_pilot, "_run_cmd", fake_run)
    f = tmp_path / "report.json"
    f.write_text("{}", encoding="utf-8")
    gcp_pilot.gcs_upload_local(f, "gs://gga-bucket/reports/report.json")
    assert calls == [["gcloud", "storage", "cp", str(f), "gs://gga-bucket/reports/report.json", "--quiet"]]
