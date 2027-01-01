"""Zero-friction Autonomous Colab GPU Orchestrator (`colab_pilot.py`).

Eliminates manual Colab browser copy-pasting by driving Google Colab GPU VMs
end-to-end through the authenticated `colab` CLI (`google-colab-cli`):
- `up`        : Provision/reuse a Colab GPU (`G4` -> `A100` -> `L4` fallback) & bootstrap repo/vLLM/cloudflared.
- `status`    : Show Compute Unit balance/rate, active Colab sessions, and active vLLM endpoint health.
- `serve`     : Start/switch vLLM + Cloudflare HTTPS tunnel on the GPU and persist `studio_workspace/active_gpu_endpoint.json`.
- `stop-vllm` : Stop vLLM/cloudflared on the GPU and free VRAM without disconnecting the VM.
- `train`     : Upload local JSONL train/val splits, run Unsloth 16-bit BF16 LoRA SFT (`train_on_responses_only`) + 16-bit merge, and auto-download `adapter.zip` + `train_metrics.json` to `checkpoints/<run_name>/`.
- `eval`      : Serve a model or checkpoint, evaluate on sealed pure-human MIT `eval_games/` (`20 FPS` + Studio `.mp4` replays), compute 90% paired bootstrap CI vs baseline, and append to `studio_workspace/experiments_ledger.jsonl`.
- `cycle`     : Full unattended loop: `train` -> `serve merged_16bit` -> sealed `eval` -> `90% CI` gate!
- `down`      : Cleanly stop vLLM and release the Colab VM (`colab stop`) so zero Compute Units leak.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import httpx

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

REMOTE_SCRIPTS_DIR = _REPO_ROOT / "scripts" / "remote"
DEFAULT_ENDPOINT_FILE = _REPO_ROOT / "studio_workspace" / "active_gpu_endpoint.json"
DEFAULT_LEDGER_FILE = _REPO_ROOT / "studio_workspace" / "experiments_ledger.jsonl"
DEFAULT_CHECKPOINTS_DIR = _REPO_ROOT / "checkpoints"
DEFAULT_BASELINE_REPORT = _REPO_ROOT / "studio_workspace" / "paired_eval_a100_owl4b.json"

DEFAULT_SCORED_EVAL_GAMES: tuple[str, ...] = (
    "eval_platformer",
    "eval_spike-sprint",
    "eval_html-dungeon-crawl",
    "eval_rogue-demo",
    "eval_ornith15-galaga",
    "eval_tower-defense",
    "eval_opensource-rts-game",
    "eval_sparkwell",
    "eval_hearthstead",
)


def parse_gga_json_from_output(output: str) -> dict[str, Any]:
    """Extract the last `GGA_JSON:{...}` structured payload emitted by a remote Colab script."""
    for line in reversed((output or "").splitlines()):
        s = line.strip()
        if s.startswith("GGA_JSON:"):
            return json.loads(s[len("GGA_JSON:") :])
    raise ValueError(f"No `GGA_JSON:` payload found in remote output (tail={output[-300:]!r})")


def parse_colab_usage(text: str) -> dict[str, Any]:
    """Parse `colab usage` output into structured balance, burn rate, and assignment count."""
    bal_m = re.search(r"Current balance:\s*([0-9.]+)", text or "")
    rate_m = re.search(r"Usage rate:\s*([0-9.]+)", text or "")
    act_m = re.search(r"Active assignments:\s*(\d+)", text or "")
    return {
        "balance_cu": float(bal_m.group(1)) if bal_m else None,
        "usage_rate_per_hr": float(rate_m.group(1)) if rate_m else None,
        "active_assignments": int(act_m.group(1)) if act_m else None,
        "raw": (text or "").strip(),
    }


def resolve_colab_bin() -> str:
    """Resolve `colab` CLI executable even when `~/.local/bin` is absent from PATH."""
    found = shutil.which("colab")
    if found:
        return found
    for cand in (
        Path.home() / ".local" / "bin" / "colab.EXE",
        Path.home() / ".local" / "bin" / "colab.exe",
        Path.home() / ".local" / "bin" / "colab",
    ):
        if cand.is_file():
            return str(cand)
    return "colab"


def _run_cli(
    args: list[str],
    *,
    stream: bool = True,
    check: bool = True,
) -> tuple[int, str]:
    """Execute a `colab` CLI command, streaming output live while capturing full text."""
    resolved_args = list(args)
    if resolved_args and resolved_args[0] == "colab":
        resolved_args[0] = resolve_colab_bin()
    proc = subprocess.Popen(
        resolved_args,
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
        raise RuntimeError(f"Command failed (exit {rc}): {' '.join(args)}\n{full[-800:]}")
    return rc, full


def get_usage() -> dict[str, Any]:
    _, out = _run_cli(["colab", "usage"], stream=False, check=False)
    return parse_colab_usage(out)


def check_min_balance(min_balance_cu: float) -> dict[str, Any]:
    usage = get_usage()
    bal = usage.get("balance_cu")
    if bal is not None and min_balance_cu > 0 and bal < min_balance_cu:
        raise RuntimeError(
            f"Colab balance guard tripped: {bal:.2f} CU < min_balance={min_balance_cu:.2f} CU. Aborting."
        )
    return usage


def list_sessions_text() -> str:
    _, out = _run_cli(["colab", "sessions"], stream=False, check=False)
    return out.strip()


def session_exists(session: str) -> bool:
    rc, _ = _run_cli(["colab", "status", "-s", session], stream=False, check=False)
    return rc == 0


def colab_exec_file(
    session: str,
    script_path: Path,
    *,
    env: dict[str, str] | None = None,
    timeout: float = 0.0,
    stream: bool = True,
) -> dict[str, Any]:
    """Run a local Python script on a Colab session and return its parsed `GGA_JSON` result."""
    cmd = ["colab", "exec", "-s", session, "-f", str(script_path), "--timeout", str(timeout)]
    for k, v in (env or {}).items():
        cmd.extend(["--env", f"{k}={v}"])
    _, out = _run_cli(cmd, stream=stream, check=True)
    return parse_gga_json_from_output(out)


def provision_and_bootstrap(
    *,
    session: str = "gga_gpu",
    gpu_order: list[str] | None = None,
    fresh: bool = False,
    min_balance_cu: float = 50.0,
) -> dict[str, Any]:
    """Provision (or reuse) a CLI-managed Colab GPU session and run `colab_bootstrap.py`."""
    usage = check_min_balance(min_balance_cu)
    order = gpu_order or ["G4", "A100", "L4"]

    if fresh and session_exists(session):
        print(f"[colab_pilot] Stopping existing session `{session}` (--fresh)...", flush=True)
        _run_cli(["colab", "stop", "-s", session], stream=True, check=False)

    allocated_gpu = None
    if session_exists(session):
        print(f"[colab_pilot] Reusing live Colab session `{session}`.", flush=True)
    else:
        last_err = ""
        for gpu in order:
            print(f"[colab_pilot] Requesting Colab `{gpu}` session `{session}`...", flush=True)
            rc, out = _run_cli(["colab", "new", "-s", session, "--gpu", gpu], stream=True, check=False)
            if rc == 0:
                allocated_gpu = gpu
                break
            last_err = out[-400:]
            print(f"[colab_pilot] `{gpu}` unavailable; trying next tier...", flush=True)
        else:
            raise RuntimeError(f"Could not allocate any GPU in {order}: {last_err}")

    print(f"[colab_pilot] Bootstrapping `{session}` (git pull + vllm + cloudflared)...", flush=True)
    info = colab_exec_file(session, REMOTE_SCRIPTS_DIR / "colab_bootstrap.py", timeout=0.0)
    info["session"] = session
    info["requested_gpu"] = allocated_gpu
    info["balance_cu"] = usage.get("balance_cu")
    return info


def serve_model(
    *,
    session: str = "gga_gpu",
    model: str = "mPLUG/GUI-Owl-1.5-4B-Instruct",
    port: int = 18080,
    max_model_len: int = 4096,
    api_key: str | None = None,
    mem_util: str = "",
    endpoint_file: Path = DEFAULT_ENDPOINT_FILE,
) -> dict[str, Any]:
    """Start/switch vLLM + Cloudflare HTTPS tunnel on the remote Colab GPU and persist endpoint JSON."""
    env: dict[str, str] = {
        "GGA_SERVE_MODEL": model,
        "GGA_SERVE_PORT": str(port),
        "GGA_MAX_MODEL_LEN": str(max_model_len),
    }
    if api_key:
        env["GGA_API_KEY"] = api_key
    elif endpoint_file.is_file():
        try:
            prev = json.loads(endpoint_file.read_text(encoding="utf-8"))
            if prev.get("api_key"):
                env["GGA_API_KEY"] = str(prev["api_key"])
        except Exception:
            pass
    if mem_util:
        env["GGA_MEM_UTIL"] = mem_util

    meta = colab_exec_file(session, REMOTE_SCRIPTS_DIR / "colab_serve_vllm.py", env=env, timeout=0.0)
    meta["session"] = session
    meta["updated_at"] = time.time()
    endpoint_file.parent.mkdir(parents=True, exist_ok=True)
    endpoint_file.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"\n[colab_pilot] Live endpoint saved -> {endpoint_file}", flush=True)
    print(f"  VLM URL : {meta['vlm_url']}\n  Model   : {meta['model']}\n  GPU     : {meta.get('gpu_name')}", flush=True)
    return meta


def stop_remote_vllm(*, session: str = "gga_gpu") -> dict[str, Any]:
    return colab_exec_file(session, REMOTE_SCRIPTS_DIR / "colab_stop_vllm.py", timeout=60.0)


def _colab_exec_inline(session: str, code: str, *, timeout: float = 120.0, stream: bool = False, check: bool = True) -> tuple[int, str]:
    """Run an inline Python snippet on Colab by writing it to a temp script for `colab exec -f` (with retry)."""
    import tempfile

    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as fh:
        fh.write(code)
        tmp_path = fh.name
    try:
        last_rc, last_out = 1, ""
        for attempt in range(3):
            last_rc, last_out = _run_cli(
                ["colab", "exec", "-s", session, "-f", tmp_path, "--timeout", str(timeout)],
                stream=stream,
                check=False,
            )
            if last_rc == 0:
                return last_rc, last_out
            if "Connection was lost" in last_out and attempt < 2:
                print(f"[colab_pilot] Transient websocket drop; retrying exec ({attempt + 2}/3)...", flush=True)
                time.sleep(3.0)
                continue
            break
        if check and last_rc != 0:
            raise RuntimeError(f"colab exec failed (exit {last_rc}):\n{last_out[-800:]}")
        return last_rc, last_out
    finally:
        try:
            os.remove(tmp_path)
        except OSError:
            pass


def upload_file_reliable(
    session: str,
    local_path: Path,
    remote_path: str,
    *,
    chunk_mb: int = 18,
) -> None:
    """Upload a local file to Colab, automatically chunking files >18 MB to avoid HTTP write timeouts."""
    size_bytes = local_path.stat().st_size
    check_code = (
        f"import os\n"
        f"p = {remote_path!r}\n"
        f"os.makedirs(os.path.dirname(p) or '/content', exist_ok=True)\n"
        f"print('ALREADY_OK' if (os.path.isfile(p) and os.path.getsize(p) == {size_bytes}) else 'NEED_UPLOAD')\n"
    )
    rc_chk, out_chk = _colab_exec_inline(session, check_code, timeout=60.0, stream=False, check=False)
    if rc_chk == 0 and "ALREADY_OK" in out_chk:
        print(f"[colab_pilot] Reusing cached remote file {remote_path} ({size_bytes / 1e6:.1f} MB)", flush=True)
        return
    chunk_bytes = max(1, int(chunk_mb)) * 1024 * 1024
    if size_bytes <= chunk_bytes:
        _run_cli(["colab", "upload", "-s", session, str(local_path), remote_path], stream=True, check=True)
        return

    import tempfile

    n_chunks = (size_bytes + chunk_bytes - 1) // chunk_bytes
    print(
        f"[colab_pilot] Chunked upload ({size_bytes / 1e6:.1f} MB -> {n_chunks} x {chunk_mb} MB) -> {remote_path}",
        flush=True,
    )
    remote_parts: list[str] = []
    with tempfile.TemporaryDirectory(prefix="gga_up_") as tmp:
        tmp_dir = Path(tmp)
        with local_path.open("rb") as src:
            for idx in range(n_chunks):
                data = src.read(chunk_bytes)
                if not data:
                    break
                part_name = f"{local_path.stem}.part{idx:03d}"
                local_part = tmp_dir / part_name
                local_part.write_bytes(data)
                remote_part = f"/tmp/{part_name}"
                for attempt in range(3):
                    rc, out = _run_cli(
                        ["colab", "upload", "-s", session, str(local_part), remote_part],
                        stream=(attempt == 2),
                        check=False,
                    )
                    if rc == 0:
                        break
                    print(f"[colab_pilot] chunk {idx + 1}/{n_chunks} retry {attempt + 1}/3...", flush=True)
                    time.sleep(2.0)
                else:
                    raise RuntimeError(f"Chunk upload failed for {part_name}: {out[-400:]}")
                remote_parts.append(remote_part)
                print(f"  uploaded chunk {idx + 1}/{n_chunks} ({len(data) / 1e6:.1f} MB)", flush=True)

    reassemble_code = (
        "import os\n"
        f"parts = {remote_parts!r}\n"
        f"dst = {remote_path!r}\n"
        "os.makedirs(os.path.dirname(dst) or '/content', exist_ok=True)\n"
        "with open(dst, 'wb') as out:\n"
        "    for p in parts:\n"
        "        with open(p, 'rb') as f:\n"
        "            out.write(f.read())\n"
        "        os.remove(p)\n"
        "print('ASSEMBLED:', dst, os.path.getsize(dst))\n"
    )
    _colab_exec_inline(session, reassemble_code, timeout=120.0, stream=True, check=True)


def train_sft_remote(
    *,
    session: str = "gga_gpu",
    train_jsonl: Path,
    val_jsonl: Path | None = None,
    base_model: str = "mPLUG/GUI-Owl-1.5-4B-Instruct",
    run_name: str = "gga_s1_run",
    lr: float = 3e-5,
    epochs: int = 2,
    lora_rank: int = 16,
    lora_dropout: float = 0.05,
    finetune_vision: bool = False,
    responses_only: bool = True,
    checkpoints_dir: Path = DEFAULT_CHECKPOINTS_DIR,
    min_balance_cu: float = 50.0,
) -> dict[str, Any]:
    """Upload datasets, run Unsloth BF16 LoRA SFT + 16-bit merge, and download adapter.zip locally."""
    check_min_balance(min_balance_cu)
    if not train_jsonl.is_file():
        raise FileNotFoundError(f"Train JSONL not found: {train_jsonl}")

    remote_train = f"/content/datasets/{train_jsonl.name}"
    print(f"[colab_pilot] Uploading {train_jsonl.name} -> {remote_train}...", flush=True)
    upload_file_reliable(session, train_jsonl, remote_train)

    remote_val = ""
    if val_jsonl is not None and val_jsonl.is_file():
        remote_val = f"/content/datasets/{val_jsonl.name}"
        print(f"[colab_pilot] Uploading {val_jsonl.name} -> {remote_val}...", flush=True)
        upload_file_reliable(session, val_jsonl, remote_val)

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
    }
    print(f"[colab_pilot] Starting remote Unsloth BF16 LoRA SFT `{run_name}`...", flush=True)
    metrics = colab_exec_file(session, REMOTE_SCRIPTS_DIR / "colab_train_sft.py", env=env, timeout=0.0)

    # Pull adapter.zip + train_metrics.json to local checkpoints/<run_name>/ immediately!
    local_run_dir = checkpoints_dir / run_name
    local_run_dir.mkdir(parents=True, exist_ok=True)
    if metrics.get("adapter_zip"):
        local_zip = local_run_dir / "adapter.zip"
        print(f"[colab_pilot] Downloading {metrics['adapter_zip']} -> {local_zip}...", flush=True)
        _run_cli(["colab", "download", "-s", session, str(metrics["adapter_zip"]), str(local_zip)], stream=True, check=False)
        metrics["local_adapter_zip"] = str(local_zip)
    (local_run_dir / "train_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics


def eval_served_model(
    *,
    label: str,
    endpoint_file: Path = DEFAULT_ENDPOINT_FILE,
    games: list[str] | None = None,
    ticks: int = 25,
    clock_mode: str = "realtime_20fps",
    seed: int = 42,
    enable_tier0: bool = False,
    s1_output_format: str = "json",
    s2_url: str | None = None,
    s2_model: str | None = None,
    s2_api_key: str | None = None,
    enable_async_s2: bool = False,
    self_coach_system2: bool = True,
    record_video: bool = True,
    baseline_report: Path = DEFAULT_BASELINE_REPORT,
    ledger_file: Path = DEFAULT_LEDGER_FILE,
) -> dict[str, Any]:
    """Evaluate the active served model on sealed `eval_games/`, compute 90% CI, and append to ledger."""
    from scripts.paired_eval import ArmConfig, paired_bootstrap_ci, run_single_eval_episode

    ep = json.loads(endpoint_file.read_text(encoding="utf-8"))
    url = str(ep["vlm_url"])
    model = str(ep["model"])
    key = str(ep["api_key"])
    os.environ["GGA_S1_API_KEY"] = key
    eff_s2_url = s2_url if s2_url is not None else (url if self_coach_system2 else None)
    eff_s2_model = s2_model or model
    eff_s2_key = s2_api_key or key
    os.environ["GGA_S2_API_KEY"] = eff_s2_key

    manifest = json.loads((_REPO_ROOT / "eval_games" / "manifest.json").read_text(encoding="utf-8"))
    gmap = {g["game_id"]: g for g in manifest["games"]}
    wanted = list(games or DEFAULT_SCORED_EVAL_GAMES)

    base_by_gid: dict[str, float] = {}
    if baseline_report is not None and baseline_report.is_file():
        br = json.loads(baseline_report.read_text(encoding="utf-8"))
        for pair in br.get("pairs") or []:
            base_by_gid[str(pair["game_id"])] = float(pair["arm_a"]["norm_score"])
        for row in br.get("per_game") or []:
            if "game_id" in row and "cand_norm" in row:
                base_by_gid[str(row["game_id"])] = float(row["cand_norm"])

    arm = ArmConfig(
        name=label,
        s1_url=url,
        s1_model=model,
        s1_api_key=key,
        s2_url=eff_s2_url,
        s2_model=eff_s2_model,
        s2_api_key=eff_s2_key,
        image_mode="single_image",
        enable_visual_overlays=True,
        s1_output_format=s1_output_format,
        enable_tier0_plant=enable_tier0,
        enable_async_s2=enable_async_s2,
        self_coach_system2=self_coach_system2,
    )

    per_game: list[dict[str, Any]] = []
    base_scores: list[float] = []
    cand_scores: list[float] = []
    for idx, gid in enumerate(wanted, start=1):
        gmeta = gmap[gid]
        print(f"[colab_pilot eval {idx}/{len(wanted)}] `{gid}` ({gmeta['genre']})...", flush=True)
        res = run_single_eval_episode(
            gmeta,
            arm,
            eval_dir=_REPO_ROOT / "eval_games",
            ticks=ticks,
            clock_mode=clock_mode,
            seed=seed,
            record_video=record_video,
        )
        b_sc = base_by_gid.get(gid, 0.0)
        c_sc = float(res["norm_score"])
        base_scores.append(b_sc)
        cand_scores.append(c_sc)
        per_game.append(
            {
                "game_id": gid,
                "genre": gmeta["genre"],
                "base_norm": b_sc,
                "cand_norm": c_sc,
                "raw_score": res["raw_score"],
                "mean_latency_ms": res["mean_latency_ms"],
                "error": res["error"],
                "replay_id": res["replay_id"],
            }
        )
        print(
            f"   -> {gid:<26} | base={b_sc:6.3f} | {label}={c_sc:6.3f} (raw={res['raw_score']:.1f}) | lat={res['mean_latency_ms']:.0f}ms",
            flush=True,
        )

    boot = paired_bootstrap_ci(base_scores, cand_scores, confidence=0.90, n_resamples=10_000, seed=seed)
    record = {
        "timestamp": time.time(),
        "label": label,
        "model": model,
        "gpu_name": ep.get("gpu_name"),
        "clock_mode": clock_mode,
        "ticks": ticks,
        "enable_tier0": enable_tier0,
        "bootstrap": boot.__dict__,
        "per_game": per_game,
    }
    ledger_file.parent.mkdir(parents=True, exist_ok=True)
    with ledger_file.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record) + "\n")

    print(
        f"\n=== [{label}] vs Base (90% Paired CI) ===\n"
        f"Base={boot.mean_a:.4f} | {label}={boot.mean_b:.4f} | Delta={boot.mean_delta:+.4f} "
        f"CI=[{boot.ci_low:+.4f}, {boot.ci_high:+.4f}] | W/T/L={boot.wins_b}/{boot.ties}/{boot.losses_b} | PROMOTE={boot.promote_b}",
        flush=True,
    )
    return record


def probe_saved_endpoint(endpoint_file: Path = DEFAULT_ENDPOINT_FILE) -> dict[str, Any]:
    if not endpoint_file.is_file():
        return {"configured": False}
    ep = json.loads(endpoint_file.read_text(encoding="utf-8"))
    url = str(ep.get("vlm_url") or "")
    key = str(ep.get("api_key") or "EMPTY")
    t0 = time.perf_counter()
    try:
        r = httpx.get(f"{url}/models", headers={"Authorization": f"Bearer {key}"}, timeout=6.0)
        ok = r.status_code == 200
        models = [m.get("id") for m in r.json().get("data", [])] if ok else []
        return {
            "configured": True,
            "alive": ok,
            "status_code": r.status_code,
            "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            "vlm_url": url,
            "model": ep.get("model"),
            "models_reported": models,
            "session": ep.get("session"),
            "gpu_name": ep.get("gpu_name"),
        }
    except Exception as exc:
        return {"configured": True, "alive": False, "vlm_url": url, "error": str(exc)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Autonomous Colab GPU Pilot (zero copy-paste).")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status", help="Show Colab compute units, active sessions, and endpoint health.")

    p_up = sub.add_parser("up", help="Provision/reuse a Colab GPU session and bootstrap repo/vLLM/cloudflared.")
    p_up.add_argument("--session", default="gga_gpu")
    p_up.add_argument("--gpu", default="G4,A100,L4", help="Comma-separated GPU fallback order (e.g. A100,L4).")
    p_up.add_argument("--fresh", action="store_true")
    p_up.add_argument("--min-balance", type=float, default=50.0)

    p_serve = sub.add_parser("serve", help="Start/switch vLLM + Cloudflare HTTPS tunnel and save endpoint JSON.")
    p_serve.add_argument("--session", default="gga_gpu")
    p_serve.add_argument("--model", default="mPLUG/GUI-Owl-1.5-4B-Instruct")
    p_serve.add_argument("--port", type=int, default=18080)
    p_serve.add_argument("--max-model-len", type=int, default=4096)
    p_serve.add_argument("--mem-util", default="")

    p_stop = sub.add_parser("stop-vllm", help="Stop vLLM/cloudflared and free GPU VRAM (keeps VM alive).")
    p_stop.add_argument("--session", default="gga_gpu")

    p_train = sub.add_parser("train", help="Upload JSONL, run Unsloth BF16 LoRA SFT + 16-bit merge, download adapter.")
    p_train.add_argument("--session", default="gga_gpu")
    p_train.add_argument("--train-jsonl", required=True)
    p_train.add_argument("--val-jsonl", default=None)
    p_train.add_argument("--base-model", default="mPLUG/GUI-Owl-1.5-4B-Instruct")
    p_train.add_argument("--run-name", required=True)
    p_train.add_argument("--lr", type=float, default=3e-5)
    p_train.add_argument("--epochs", type=int, default=2)
    p_train.add_argument("--lora-rank", type=int, default=16)
    p_train.add_argument("--lora-dropout", type=float, default=0.05)
    p_train.add_argument("--vision-layers", action="store_true")
    p_train.add_argument("--no-responses-only", action="store_true")
    p_train.add_argument("--min-balance", type=float, default=50.0)

    p_eval = sub.add_parser("eval", help="Evaluate active served endpoint on sealed eval_games/ + 90% CI.")
    p_eval.add_argument("--label", required=True)
    p_eval.add_argument("--games", nargs="*", default=None)
    p_eval.add_argument("--ticks", type=int, default=25)
    p_eval.add_argument("--clock-mode", default="realtime_20fps")
    p_eval.add_argument("--seed", type=int, default=42)
    p_eval.add_argument("--tier0", action="store_true")
    p_eval.add_argument("--no-video", action="store_true")
    p_eval.add_argument("--baseline-report", default=str(DEFAULT_BASELINE_REPORT))
    p_eval.add_argument("--save-report", default=None, help="Optional JSON path to save full eval record (e.g. as new baseline).")

    p_cycle = sub.add_parser("cycle", help="Full unattended loop: train -> serve merged_16bit -> sealed eval + 90% CI.")
    p_cycle.add_argument("--session", default="gga_gpu")
    p_cycle.add_argument("--train-jsonl", required=True)
    p_cycle.add_argument("--val-jsonl", default=None)
    p_cycle.add_argument("--base-model", default="mPLUG/GUI-Owl-1.5-4B-Instruct")
    p_cycle.add_argument("--run-name", required=True)
    p_cycle.add_argument("--lr", type=float, default=3e-5)
    p_cycle.add_argument("--epochs", type=int, default=2)
    p_cycle.add_argument("--lora-rank", type=int, default=16)
    p_cycle.add_argument("--vision-layers", action="store_true")
    p_cycle.add_argument("--ticks", type=int, default=25)
    p_cycle.add_argument("--tier0", action="store_true")
    p_cycle.add_argument("--baseline-report", default=str(DEFAULT_BASELINE_REPORT))
    p_cycle.add_argument("--save-report", default=None)
    p_cycle.add_argument("--min-balance", type=float, default=50.0)

    p_down = sub.add_parser("down", help="Stop vLLM and release the Colab VM (`colab stop`).")
    p_down.add_argument("--session", default="gga_gpu")
    p_down.add_argument("--all", action="store_true", help="Stop ALL active Colab sessions on the account.")

    args = parser.parse_args(argv)

    if args.cmd == "status":
        out = {
            "usage": get_usage(),
            "sessions": list_sessions_text(),
            "active_endpoint": probe_saved_endpoint(),
        }
        print(json.dumps(out, indent=2))
        return 0

    if args.cmd == "up":
        gpus = [g.strip().upper() for g in args.gpu.split(",") if g.strip()]
        info = provision_and_bootstrap(
            session=args.session, gpu_order=gpus, fresh=args.fresh, min_balance_cu=args.min_balance
        )
        print(json.dumps(info, indent=2))
        return 0

    if args.cmd == "serve":
        serve_model(
            session=args.session,
            model=args.model,
            port=args.port,
            max_model_len=args.max_model_len,
            mem_util=args.mem_util,
        )
        return 0

    if args.cmd == "stop-vllm":
        res = stop_remote_vllm(session=args.session)
        print(json.dumps(res, indent=2))
        return 0

    if args.cmd == "train":
        metrics = train_sft_remote(
            session=args.session,
            train_jsonl=Path(args.train_jsonl),
            val_jsonl=Path(args.val_jsonl) if args.val_jsonl else None,
            base_model=args.base_model,
            run_name=args.run_name,
            lr=args.lr,
            epochs=args.epochs,
            lora_rank=args.lora_rank,
            lora_dropout=args.lora_dropout,
            finetune_vision=args.vision_layers,
            responses_only=not args.no_responses_only,
            min_balance_cu=args.min_balance,
        )
        print(json.dumps(metrics, indent=2))
        return 0

    if args.cmd == "eval":
        rec = eval_served_model(
            label=args.label,
            games=args.games,
            ticks=args.ticks,
            clock_mode=args.clock_mode,
            seed=args.seed,
            enable_tier0=args.tier0,
            record_video=not args.no_video,
            baseline_report=Path(args.baseline_report),
        )
        if args.save_report:
            sp = Path(args.save_report)
            sp.parent.mkdir(parents=True, exist_ok=True)
            sp.write_text(json.dumps(rec, indent=2), encoding="utf-8")
            print(f"[colab_pilot] Eval report saved -> {sp}", flush=True)
        return 0

    if args.cmd == "cycle":
        metrics = train_sft_remote(
            session=args.session,
            train_jsonl=Path(args.train_jsonl),
            val_jsonl=Path(args.val_jsonl) if args.val_jsonl else None,
            base_model=args.base_model,
            run_name=args.run_name,
            lr=args.lr,
            epochs=args.epochs,
            lora_rank=args.lora_rank,
            finetune_vision=args.vision_layers,
            min_balance_cu=args.min_balance,
        )
        serve_model(session=args.session, model=str(metrics["merged_dir"]))
        rec = eval_served_model(
            label=args.run_name,
            ticks=args.ticks,
            enable_tier0=args.tier0,
            baseline_report=Path(args.baseline_report),
        )
        if args.save_report:
            sp = Path(args.save_report)
            sp.parent.mkdir(parents=True, exist_ok=True)
            sp.write_text(json.dumps(rec, indent=2), encoding="utf-8")
            print(f"[colab_pilot] Eval report saved -> {sp}", flush=True)
        return 0

    if args.cmd == "down":
        if args.all:
            _run_cli(["colab", "stop", "--all"], stream=True, check=False)
        else:
            if session_exists(args.session):
                try:
                    stop_remote_vllm(session=args.session)
                except Exception:
                    pass
            _run_cli(["colab", "stop", "-s", args.session], stream=True, check=False)
        print("Updated Colab usage:", json.dumps(get_usage(), indent=2))
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
