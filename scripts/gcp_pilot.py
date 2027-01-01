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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Autonomous GCP Spot GPU Pilot over IAP SSH.")
    parser.add_argument("--project", default=DEFAULT_PROJECT)
    parser.add_argument("--zone", default=DEFAULT_ZONE)
    parser.add_argument("--instance", default=DEFAULT_INSTANCE)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_serve = sub.add_parser("serve")
    p_serve.add_argument("--model", required=True)
    p_serve.add_argument("--port", type=int, default=18080)
    p_serve.add_argument("--max-model-len", type=int, default=4096)
    p_serve.add_argument("--mem-util", default="")

    p_eval = sub.add_parser("eval")
    p_eval.add_argument("--label", required=True)
    p_eval.add_argument("--ticks", type=int, default=25)
    p_eval.add_argument("--seed", type=int, default=42)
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
    p_cycle.add_argument("--baseline-report", default=str(DEFAULT_BASELINE_REPORT))
    p_cycle.add_argument("--save-report", default=None)

    sub.add_parser("down", help="Delete the GCP Spot VM cleanly so zero charges continue.")

    args = parser.parse_args(argv)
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
        rec = eval_served_model(
            label=args.label,
            ticks=args.ticks,
            seed=args.seed,
            baseline_report=Path(args.baseline_report),
        )
        if args.save_report:
            sp = Path(args.save_report)
            sp.parent.mkdir(parents=True, exist_ok=True)
            sp.write_text(json.dumps(rec, indent=2), encoding="utf-8")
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
        serve_model_gcp(
            model=str(metrics["merged_dir"]),
            instance=args.instance,
            zone=args.zone,
            project=args.project,
        )
        rec = eval_served_model(
            label=args.run_name,
            ticks=args.ticks,
            baseline_report=Path(args.baseline_report),
        )
        if args.save_report:
            sp = Path(args.save_report)
            sp.parent.mkdir(parents=True, exist_ok=True)
            sp.write_text(json.dumps(rec, indent=2), encoding="utf-8")
        return 0
    if args.cmd == "down":
        delete_spot_vm(instance=args.instance, zone=args.zone, project=args.project)
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
