"""Autonomous GCP Spot GPU Orchestrator (`gcp_pilot.py`) over IAP SSH.

Reuses the exact battle-tested remote scripts (`scripts/remote/colab_serve_vllm.py`,
`colab_stop_vllm.py`, `colab_train_sft.py`) and sealed 9-game `eval_served_model()`
harness from `scripts/colab_pilot.py`, executed over policy-compliant `--tunnel-through-iap`
SSH/SCP on a private (`--no-address`) GCP Spot GPU VM.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from scripts.colab_pilot import (  # noqa: E402
    DEFAULT_BASELINE_REPORT,
    DEFAULT_CHECKPOINTS_DIR,
    DEFAULT_ENDPOINT_FILE,
    REMOTE_SCRIPTS_DIR,
    eval_served_model,
    parse_gga_json_from_output,
)

DEFAULT_PROJECT = "project-8bcab535-f082-4670-91e"
DEFAULT_ZONE = "us-central1-a"
DEFAULT_INSTANCE = "gga-spot-l4"
DEFAULT_VENV_PY = "/content/venv/bin/python"
DEFAULT_GCS_BUCKET = "gs://gga-checkpoints-project-8bcab535-f082-4670-91e"
DEFAULT_VM_SCOPES = (
    "https://www.googleapis.com/auth/devstorage.read_write,"
    "https://www.googleapis.com/auth/logging.write,"
    "https://www.googleapis.com/auth/monitoring.write"
)


def resolve_gcloud_bin() -> str:
    found = shutil.which("gcloud")
    if found:
        return found
    for cand in (
        Path(os.environ.get("LOCALAPPDATA", "")) / "Google" / "Cloud SDK" / "google-cloud-sdk" / "bin" / "gcloud.cmd",
        Path(r"C:\Program Files (x86)\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd"),
        Path(r"C:\Program Files\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd"),
    ):
        if cand.is_file():
            return str(cand)
    return "gcloud"


def _run_cmd(args: list[str], *, stream: bool = True, check: bool = True) -> tuple[int, str]:
    resolved = list(args)
    if resolved and resolved[0] == "gcloud":
        resolved[0] = resolve_gcloud_bin()
    proc = subprocess.Popen(
        resolved,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    chunks: list[str] = []
    assert proc.stdout is not None
    for line in proc.stdout:
        chunks.append(line)
        if stream:
            sys.stdout.write(line)
            sys.stdout.flush()
    rc = proc.wait()
    full = "".join(chunks)
    if check and rc != 0:
        raise RuntimeError(f"Command failed (exit {rc}): {' '.join(args[:8])}...\n{full[-1000:]}")
    return rc, full


def ssh_bash(
    script: str,
    *,
    instance: str = DEFAULT_INSTANCE,
    zone: str = DEFAULT_ZONE,
    project: str = DEFAULT_PROJECT,
    stream: bool = True,
    check: bool = True,
) -> tuple[int, str]:
    b64 = base64.b64encode(script.encode("utf-8")).decode("ascii")
    return _run_cmd(
        [
            "gcloud",
            "compute",
            "ssh",
            instance,
            f"--project={project}",
            f"--zone={zone}",
            "--tunnel-through-iap",
            "--quiet",
            f"--command=echo {b64} | base64 -d | bash",
        ],
        stream=stream,
        check=check,
    )


def scp_to_remote(
    local_path: Path,
    remote_path: str,
    *,
    instance: str = DEFAULT_INSTANCE,
    zone: str = DEFAULT_ZONE,
    project: str = DEFAULT_PROJECT,
) -> None:
    size_bytes = local_path.stat().st_size
    rc, out = ssh_bash(
        f"mkdir -p \"$(dirname '{remote_path}')\" && "
        f"[ -f '{remote_path}' ] && [ \"$(stat -c%s '{remote_path}')\" = '{size_bytes}' ] && echo ALREADY_OK || echo NEED_SCP",
        instance=instance,
        zone=zone,
        project=project,
        stream=False,
        check=False,
    )
    if rc == 0 and "ALREADY_OK" in out:
        print(f"[gcp_pilot] Reusing cached remote file {remote_path} ({size_bytes / 1e6:.1f} MB)", flush=True)
        return
    print(f"[gcp_pilot] SCP {local_path.name} ({size_bytes / 1e6:.1f} MB) -> {instance}:{remote_path}...", flush=True)
    _run_cmd(
        [
            "gcloud",
            "compute",
            "scp",
            str(local_path),
            f"{instance}:{remote_path}",
            f"--project={project}",
            f"--zone={zone}",
            "--tunnel-through-iap",
            "--quiet",
        ],
        stream=True,
        check=True,
    )


def scp_from_remote(
    remote_path: str,
    local_path: Path,
    *,
    instance: str = DEFAULT_INSTANCE,
    zone: str = DEFAULT_ZONE,
    project: str = DEFAULT_PROJECT,
) -> None:
    local_path.parent.mkdir(parents=True, exist_ok=True)
    print(f"[gcp_pilot] SCP {instance}:{remote_path} -> {local_path}...", flush=True)
    _run_cmd(
        [
            "gcloud",
            "compute",
            "scp",
            f"{instance}:{remote_path}",
            str(local_path),
            f"--project={project}",
            f"--zone={zone}",
            "--tunnel-through-iap",
            "--quiet",
        ],
        stream=True,
        check=True,
    )


def exec_remote_py(
    script_path: Path,
    *,
    env: dict[str, str] | None = None,
    instance: str = DEFAULT_INSTANCE,
    zone: str = DEFAULT_ZONE,
    project: str = DEFAULT_PROJECT,
    venv_py: str = DEFAULT_VENV_PY,
) -> dict[str, Any]:
    remote_script = f"/content/scripts/{script_path.name}"
    scp_to_remote(script_path, remote_script, instance=instance, zone=zone, project=project)
    env_exports = "\n".join(f"export {k}={json.dumps(str(v))}" for k, v in (env or {}).items())
    cmd = (
        "set -e\n"
        'export PATH="/content/venv/bin:$HOME/.local/bin:$PATH"\n'
        f"{env_exports}\n"
        f"{venv_py} {remote_script}\n"
    )
    _, out = ssh_bash(cmd, instance=instance, zone=zone, project=project, stream=True, check=True)
    return parse_gga_json_from_output(out)


def serve_model_gcp(
    *,
    model: str,
    instance: str = DEFAULT_INSTANCE,
    zone: str = DEFAULT_ZONE,
    project: str = DEFAULT_PROJECT,
    port: int = 18080,
    max_model_len: int = 4096,
    mem_util: str = "",
    endpoint_file: Path = DEFAULT_ENDPOINT_FILE,
) -> dict[str, Any]:
    ensure_instance_running(instance=instance, zone=zone, project=project)
    env: dict[str, str] = {
        "GGA_SERVE_MODEL": model,
        "GGA_SERVE_PORT": str(port),
        "GGA_MAX_MODEL_LEN": str(max_model_len),
    }
    if endpoint_file.is_file():
        try:
            prev = json.loads(endpoint_file.read_text(encoding="utf-8"))
            if prev.get("api_key"):
                env["GGA_API_KEY"] = str(prev["api_key"])
        except Exception:
            pass
    if mem_util:
        env["GGA_MEM_UTIL"] = mem_util
    meta = exec_remote_py(
        REMOTE_SCRIPTS_DIR / "colab_serve_vllm.py",
        env=env,
        instance=instance,
        zone=zone,
        project=project,
    )
    meta["session"] = f"gcp:{project}/{zone}/{instance}"
    meta["updated_at"] = time.time()
    endpoint_file.parent.mkdir(parents=True, exist_ok=True)
    endpoint_file.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"\n[gcp_pilot] Live endpoint saved -> {endpoint_file}", flush=True)
    print(f"  VLM URL : {meta['vlm_url']}\n  Model   : {meta['model']}\n  GPU     : {meta.get('gpu_name')}", flush=True)
    return meta


def ensure_instance_running(
    *,
    instance: str = DEFAULT_INSTANCE,
    zone: str = DEFAULT_ZONE,
    project: str = DEFAULT_PROJECT,
) -> None:
    """Start the Spot VM if it is TERMINATED/STOPPED and wait until SSH responds."""
    _, status_out = _run_cmd(
        [
            "gcloud",
            "compute",
            "instances",
            "describe",
            instance,
            f"--project={project}",
            f"--zone={zone}",
            "--format=value(status)",
        ],
        stream=False,
        check=False,
    )
    status = status_out.strip().upper()
    if status != "RUNNING":
        print(f"[gcp_pilot] Instance `{instance}` status={status or 'UNKNOWN'}; starting...", flush=True)
        for attempt in range(1, 8):
            rc, _ = _run_cmd(
                [
                    "gcloud",
                    "compute",
                    "instances",
                    "start",
                    instance,
                    f"--project={project}",
                    f"--zone={zone}",
                    "--quiet",
                ],
                stream=True,
                check=False,
            )
            if rc == 0:
                break
            print(f"[gcp_pilot] Spot start retry {attempt}/7 in 30s...", flush=True)
            time.sleep(30.0)
        else:
            raise RuntimeError(f"Could not restart Spot VM `{instance}` after 7 attempts.")
    # Wait for SSH readiness
    for _ in range(12):
        rc, _ = ssh_bash("echo SSH_OK", instance=instance, zone=zone, project=project, stream=False, check=False)
        if rc == 0:
            return
        time.sleep(5.0)
    raise RuntimeError(f"SSH did not become ready on `{instance}`")


def train_sft_gcp(
    *,
    train_jsonl: Path,
    val_jsonl: Path | None,
    base_model: str,
    run_name: str,
    lr: float = 3e-5,
    epochs: int = 1,
    lora_rank: int = 16,
    lora_dropout: float = 0.05,
    finetune_vision: bool = False,
    responses_only: bool = True,
    instance: str = DEFAULT_INSTANCE,
    zone: str = DEFAULT_ZONE,
    project: str = DEFAULT_PROJECT,
    checkpoints_dir: Path = DEFAULT_CHECKPOINTS_DIR,
) -> dict[str, Any]:
    ensure_instance_running(instance=instance, zone=zone, project=project)
    remote_train = f"/content/datasets/{train_jsonl.name}"
    scp_to_remote(train_jsonl, remote_train, instance=instance, zone=zone, project=project)
    remote_val = ""
    if val_jsonl is not None and val_jsonl.is_file():
        remote_val = f"/content/datasets/{val_jsonl.name}"
        scp_to_remote(val_jsonl, remote_val, instance=instance, zone=zone, project=project)

    env = {
        "GGA_TRAIN_JSONL": remote_train,
        "GGA_VAL_JSONL": remote_val,
        "GGA_BASE_MODEL": base_model,
        "GGA_RUN_NAME": run_name,
        "GGA_LR": str(lr),
        "GGA_EPOCHS": str(epochs),
        "GGA_LORA_RANK": str(lora_rank),
        "GGA_LORA_DROPOUT": str(lora_dropout),
        "GGA_FINETUNE_VISION": "1" if finetune_vision else "0",
        "GGA_RESPONSES_ONLY": "1" if responses_only else "0",
        "GGA_SAVE_STEPS": "100",
    }
    metrics: dict[str, Any] | None = None
    for attempt in range(1, 5):
        print(f"[gcp_pilot] Starting/resuming remote Unsloth BF16 LoRA SFT `{run_name}` on {instance} (attempt {attempt}/4)...", flush=True)
        try:
            metrics = exec_remote_py(
                REMOTE_SCRIPTS_DIR / "colab_train_sft.py",
                env=env,
                instance=instance,
                zone=zone,
                project=project,
            )
            break
        except RuntimeError as exc:
            print(f"[gcp_pilot] Training interrupted (likely Spot preemption): {str(exc)[-250:]}", flush=True)
            if attempt >= 4:
                raise
            time.sleep(15.0)
            ensure_instance_running(instance=instance, zone=zone, project=project)
    assert metrics is not None
    local_run_dir = checkpoints_dir / run_name
    local_run_dir.mkdir(parents=True, exist_ok=True)
    if metrics.get("adapter_zip"):
        local_zip = local_run_dir / "adapter.zip"
        scp_from_remote(str(metrics["adapter_zip"]), local_zip, instance=instance, zone=zone, project=project)
        metrics["local_adapter_zip"] = str(local_zip)
    (local_run_dir / "train_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics


def delete_spot_vm(
    *,
    instance: str = DEFAULT_INSTANCE,
    zone: str = DEFAULT_ZONE,
    project: str = DEFAULT_PROJECT,
) -> None:
    print(f"[gcp_pilot] Deleting Spot VM `{instance}` in {zone} ({project})...", flush=True)
    _run_cmd(
        [
            "gcloud",
            "compute",
            "instances",
            "delete",
            instance,
            f"--project={project}",
            f"--zone={zone}",
            "--quiet",
        ],
        stream=True,
        check=False,
    )


def create_spot_vm(
    *,
    instance: str = DEFAULT_INSTANCE,
    zone: str = DEFAULT_ZONE,
    project: str = DEFAULT_PROJECT,
    machine_type: str = "g2-standard-8",
    image_family: str = "common-cu128-ubuntu-2404-nvidia-570",
    image_project: str = "deeplearning-platform-release",
    boot_disk_size: str = "150GB",
    scopes: str = DEFAULT_VM_SCOPES,
) -> None:
    """Create a private (`--no-address`) IAP-compliant Spot GPU VM with `storage-rw` scope."""
    print(
        f"[gcp_pilot] Creating private Spot VM `{instance}` ({machine_type}, {zone}) with storage-rw scope...",
        flush=True,
    )
    _run_cmd(
        [
            "gcloud",
            "compute",
            "instances",
            "create",
            instance,
            f"--project={project}",
            f"--zone={zone}",
            f"--machine-type={machine_type}",
            "--provisioning-model=SPOT",
            "--instance-termination-action=STOP",
            "--maintenance-policy=TERMINATE",
            "--no-address",
            f"--scopes={scopes}",
            f"--image-family={image_family}",
            f"--image-project={image_project}",
            f"--boot-disk-size={boot_disk_size}",
            "--boot-disk-type=pd-balanced",
            "--metadata=install-nvidia-driver=True",
            "--quiet",
        ],
        stream=True,
        check=True,
    )


def get_vm_scopes(
    *,
    instance: str = DEFAULT_INSTANCE,
    zone: str = DEFAULT_ZONE,
    project: str = DEFAULT_PROJECT,
) -> list[str]:
    _, out = _run_cmd(
        [
            "gcloud",
            "compute",
            "instances",
            "describe",
            instance,
            f"--project={project}",
            f"--zone={zone}",
            "--format=json(serviceAccounts)",
        ],
        stream=False,
        check=True,
    )
    data = json.loads(out or "{}")
    scopes: list[str] = []
    for sa in data.get("serviceAccounts", []) or []:
        scopes.extend(sa.get("scopes", []) or [])
    return scopes


def has_storage_write_scope(scopes: list[str]) -> bool:
    write_scopes = {
        "https://www.googleapis.com/auth/devstorage.read_write",
        "https://www.googleapis.com/auth/devstorage.full_control",
        "https://www.googleapis.com/auth/cloud-platform",
    }
    return any(s in write_scopes for s in scopes)


def gcs_push_from_vm(
    remote_path: str,
    gcs_uri: str,
    *,
    instance: str = DEFAULT_INSTANCE,
    zone: str = DEFAULT_ZONE,
    project: str = DEFAULT_PROJECT,
) -> None:
    """Push a file or directory directly from the VM to GCS over free internal GCP networking."""
    gcs_target = gcs_uri.rstrip("/")
    print(f"[gcp_pilot] VM->GCS internal sync: {instance}:{remote_path} -> {gcs_target}", flush=True)
    script = (
        "set -e\n"
        f"if [ -d '{remote_path}' ]; then\n"
        f"  gcloud storage rsync -r '{remote_path}' '{gcs_target}' --quiet\n"
        f"elif [ -f '{remote_path}' ]; then\n"
        f"  gcloud storage cp '{remote_path}' '{gcs_target}' --quiet\n"
        "else\n"
        f"  echo 'MISSING_REMOTE_PATH: {remote_path}' >&2; exit 2\n"
        "fi\n"
    )
    ssh_bash(script, instance=instance, zone=zone, project=project, stream=True, check=True)


def gcs_pull_to_vm(
    gcs_uri: str,
    remote_path: str,
    *,
    instance: str = DEFAULT_INSTANCE,
    zone: str = DEFAULT_ZONE,
    project: str = DEFAULT_PROJECT,
) -> None:
    """Pull a dataset or merged_16bit checkpoint directly from GCS onto the VM (zero home bandwidth)."""
    ensure_instance_running(instance=instance, zone=zone, project=project)
    gcs_src = gcs_uri.rstrip("/")
    print(f"[gcp_pilot] GCS->VM internal pull: {gcs_src} -> {instance}:{remote_path}", flush=True)
    script = (
        "set -e\n"
        f"mkdir -p '{remote_path}'\n"
        f"gcloud storage rsync -r '{gcs_src}' '{remote_path}' --quiet\n"
    )
    ssh_bash(script, instance=instance, zone=zone, project=project, stream=True, check=True)


def gcs_upload_local(local_path: Path, gcs_uri: str) -> None:
    """Upload a local file (e.g., eval report, ledger, adapter.zip) to GCS."""
    print(f"[gcp_pilot] Local->GCS upload: {local_path} -> {gcs_uri}", flush=True)
    _run_cmd(
        ["gcloud", "storage", "cp", str(local_path), gcs_uri, "--quiet"],
        stream=True,
        check=True,
    )


def archive_vm_artifacts_to_gcs(
    pairs: list[tuple[str, str]],
    *,
    instance: str = DEFAULT_INSTANCE,
    zone: str = DEFAULT_ZONE,
    project: str = DEFAULT_PROJECT,
    downgrade_to_cpu: bool = False,
    cpu_machine_type: str = "e2-standard-4",
) -> None:
    """Ensure the VM has `storage-rw` scope and sync `(remote_path, gcs_uri)` directly to GCS.

    If the running VM was created with `devstorage.read_only`, this cleanly stops the VM,
    optionally switches it to a cheap CPU machine (`e2-standard-4` — zero Spot GPU contention,
    ~$0.001 for 2 minutes while keeping the exact 150 GB boot disk), upgrades the instance's
    OAuth scope to `devstorage.read_write`, restarts it, and runs internal GCP->GCS rsync.
    """
    scopes = get_vm_scopes(instance=instance, zone=zone, project=project)
    if not has_storage_write_scope(scopes):
        print(
            f"[gcp_pilot] VM `{instance}` lacks storage-rw scope; stopping to attach storage-rw"
            + (f" and switch to {cpu_machine_type}..." if downgrade_to_cpu else "..."),
            flush=True,
        )
        _run_cmd(
            [
                "gcloud",
                "compute",
                "instances",
                "stop",
                instance,
                f"--project={project}",
                f"--zone={zone}",
                "--quiet",
            ],
            stream=True,
            check=True,
        )
        if downgrade_to_cpu:
            _run_cmd(
                [
                    "gcloud",
                    "compute",
                    "instances",
                    "set-machine-type",
                    instance,
                    f"--machine-type={cpu_machine_type}",
                    f"--project={project}",
                    f"--zone={zone}",
                    "--quiet",
                ],
                stream=True,
                check=True,
            )
        _run_cmd(
            [
                "gcloud",
                "compute",
                "instances",
                "set-service-account",
                instance,
                f"--scopes={DEFAULT_VM_SCOPES}",
                f"--project={project}",
                f"--zone={zone}",
                "--quiet",
            ],
            stream=True,
            check=True,
        )
    ensure_instance_running(instance=instance, zone=zone, project=project)
    for remote_path, gcs_uri in pairs:
        gcs_push_from_vm(remote_path, gcs_uri, instance=instance, zone=zone, project=project)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Autonomous GCP Spot GPU Pilot over IAP SSH.")
    parser.add_argument("--project", default=DEFAULT_PROJECT)
    parser.add_argument("--zone", default=DEFAULT_ZONE)
    parser.add_argument("--instance", default=DEFAULT_INSTANCE)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_up = sub.add_parser("up", help="Create a private IAP-compliant Spot GPU VM with storage-rw.")
    p_up.add_argument("--machine-type", default="g2-standard-8")
    p_up.add_argument("--boot-disk-size", default="150GB")

    p_serve = sub.add_parser("serve")
    p_serve.add_argument("--model", required=True)
    p_serve.add_argument("--port", type=int, default=18080)
    p_serve.add_argument("--max-model-len", type=int, default=4096)
    p_serve.add_argument("--mem-util", default="")

    p_eval = sub.add_parser("eval")
    p_eval.add_argument("--label", required=True)
    p_eval.add_argument("--ticks", type=int, default=25)
    p_eval.add_argument("--seed", type=int, default=42)
    p_eval.add_argument("--tier0", action="store_true")
    p_eval.add_argument("--s1-output-format", default="json", choices=["json", "dsl"])
    p_eval.add_argument("--s2-url", default=None)
    p_eval.add_argument("--s2-model", default=None)
    p_eval.add_argument("--s2-api-key-env", default=None)
    p_eval.add_argument("--async-s2", action="store_true")
    p_eval.add_argument("--no-s2", action="store_true")
    p_eval.add_argument("--baseline-report", default=str(DEFAULT_BASELINE_REPORT))
    p_eval.add_argument("--save-report", default=None)

    p_cycle = sub.add_parser("cycle")
    p_cycle.add_argument("--train-jsonl", required=True)
    p_cycle.add_argument("--val-jsonl", default=None)
    p_cycle.add_argument("--base-model", required=True)
    p_cycle.add_argument("--run-name", required=True)
    p_cycle.add_argument("--lr", type=float, default=3e-5)
    p_cycle.add_argument("--epochs", type=int, default=1)
    p_cycle.add_argument("--lora-rank", type=int, default=16)
    p_cycle.add_argument("--vision-layers", action="store_true")
    p_cycle.add_argument("--ticks", type=int, default=25)
    p_cycle.add_argument("--tier0", action="store_true")
    p_cycle.add_argument("--s1-output-format", default="json", choices=["json", "dsl"])
    p_cycle.add_argument("--s2-url", default=None)
    p_cycle.add_argument("--s2-model", default=None)
    p_cycle.add_argument("--s2-api-key-env", default=None)
    p_cycle.add_argument("--async-s2", action="store_true")
    p_cycle.add_argument("--no-s2", action="store_true")
    p_cycle.add_argument("--baseline-report", default=str(DEFAULT_BASELINE_REPORT))
    p_cycle.add_argument("--save-report", default=None)
    p_cycle.add_argument("--gcs-bucket", default="", help="Optional gs:// bucket to sync merged_16bit after training.")

    p_merge = sub.add_parser("merge-adapter", help="Upload a local adapter.zip and merge into merged_16bit on the VM.")
    p_merge.add_argument("--adapter-zip", required=True)
    p_merge.add_argument("--base-model", required=True)
    p_merge.add_argument("--run-name", required=True)

    p_push = sub.add_parser("gcs-push", help="Push a VM file/dir directly to GCS over internal GCP network.")
    p_push.add_argument("--remote-path", required=True)
    p_push.add_argument("--gcs-uri", required=True)

    p_pull = sub.add_parser("gcs-pull", help="Pull a GCS prefix directly onto the VM.")
    p_pull.add_argument("--gcs-uri", required=True)
    p_pull.add_argument("--remote-path", required=True)

    p_arch = sub.add_parser("archive-to-gcs", help="Archive one or more VM paths to GCS (auto-upgrades scope).")
    p_arch.add_argument("--pair", action="append", required=True, help="REMOTE_PATH=gs://bucket/prefix")
    p_arch.add_argument("--keep-gpu", action="store_true", help="Keep GPU machine type (default; retained for compatibility).")
    p_arch.add_argument("--downgrade-to-cpu", action="store_true", help="Switch non-G2 VMs to e2-standard-4 before archiving.")

    sub.add_parser("down", help="Delete the GCP Spot VM cleanly so zero charges continue.")

    args = parser.parse_args(argv)
    if args.cmd == "up":
        create_spot_vm(
            instance=args.instance,
            zone=args.zone,
            project=args.project,
            machine_type=args.machine_type,
            boot_disk_size=args.boot_disk_size,
        )
        return 0
    if args.cmd == "serve":
        serve_model_gcp(
            model=args.model,
            instance=args.instance,
            zone=args.zone,
            project=args.project,
            port=args.port,
            max_model_len=args.max_model_len,
            mem_util=args.mem_util,
        )
        return 0
    if args.cmd == "eval":
        s2_key = os.environ.get(args.s2_api_key_env) if args.s2_api_key_env else None
        rec = eval_served_model(
            label=args.label,
            ticks=args.ticks,
            seed=args.seed,
            enable_tier0=args.tier0,
            s1_output_format=args.s1_output_format,
            s2_url=args.s2_url,
            s2_model=args.s2_model,
            s2_api_key=s2_key,
            enable_async_s2=args.async_s2,
            self_coach_system2=not args.no_s2,
            baseline_report=Path(args.baseline_report),
        )
        if args.save_report:
            sp = Path(args.save_report)
            sp.parent.mkdir(parents=True, exist_ok=True)
            sp.write_text(json.dumps(rec, indent=2), encoding="utf-8")
        return 0
    if args.cmd == "merge-adapter":
        ensure_instance_running(instance=args.instance, zone=args.zone, project=args.project)
        az = Path(args.adapter_zip)
        remote_zip = f"/content/{args.run_name}_adapter.zip"
        scp_to_remote(az, remote_zip, instance=args.instance, zone=args.zone, project=args.project)
        res = exec_remote_py(
            REMOTE_SCRIPTS_DIR / "merge_adapter_remote.py",
            env={
                "GGA_ADAPTER_ZIP": remote_zip,
                "GGA_BASE_MODEL": args.base_model,
                "GGA_RUN_NAME": args.run_name,
            },
            instance=args.instance,
            zone=args.zone,
            project=args.project,
        )
        print(json.dumps(res, indent=2), flush=True)
        return 0
    if args.cmd == "cycle":
        metrics = train_sft_gcp(
            train_jsonl=Path(args.train_jsonl),
            val_jsonl=Path(args.val_jsonl) if args.val_jsonl else None,
            base_model=args.base_model,
            run_name=args.run_name,
            lr=args.lr,
            epochs=args.epochs,
            lora_rank=args.lora_rank,
            finetune_vision=args.vision_layers,
            instance=args.instance,
            zone=args.zone,
            project=args.project,
        )
        if args.gcs_bucket:
            bucket = args.gcs_bucket.rstrip("/")
            gcs_push_from_vm(
                str(metrics["merged_dir"]),
                f"{bucket}/models/{args.run_name}/merged_16bit",
                instance=args.instance,
                zone=args.zone,
                project=args.project,
            )
        serve_model_gcp(
            model=str(metrics["merged_dir"]),
            instance=args.instance,
            zone=args.zone,
            project=args.project,
        )
        s2_key = os.environ.get(args.s2_api_key_env) if args.s2_api_key_env else None
        rec = eval_served_model(
            label=args.run_name,
            ticks=args.ticks,
            enable_tier0=args.tier0,
            s1_output_format=args.s1_output_format,
            s2_url=args.s2_url,
            s2_model=args.s2_model,
            s2_api_key=s2_key,
            enable_async_s2=args.async_s2,
            self_coach_system2=not args.no_s2,
            baseline_report=Path(args.baseline_report),
        )
        if args.save_report:
            sp = Path(args.save_report)
            sp.parent.mkdir(parents=True, exist_ok=True)
            sp.write_text(json.dumps(rec, indent=2), encoding="utf-8")
        return 0
    if args.cmd == "gcs-push":
        gcs_push_from_vm(
            args.remote_path,
            args.gcs_uri,
            instance=args.instance,
            zone=args.zone,
            project=args.project,
        )
        return 0
    if args.cmd == "gcs-pull":
        gcs_pull_to_vm(
            args.gcs_uri,
            args.remote_path,
            instance=args.instance,
            zone=args.zone,
            project=args.project,
        )
        return 0
    if args.cmd == "archive-to-gcs":
        pairs: list[tuple[str, str]] = []
        for raw in args.pair:
            if "=" not in raw:
                raise ValueError(f"Expected REMOTE_PATH=gs://... pair, got {raw!r}")
            rpath, guri = raw.split("=", 1)
            pairs.append((rpath.strip(), guri.strip()))
        archive_vm_artifacts_to_gcs(
            pairs,
            instance=args.instance,
            zone=args.zone,
            project=args.project,
            downgrade_to_cpu=bool(args.downgrade_to_cpu and not args.keep_gpu),
        )
        return 0
    if args.cmd == "down":
        delete_spot_vm(instance=args.instance, zone=args.zone, project=args.project)
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
