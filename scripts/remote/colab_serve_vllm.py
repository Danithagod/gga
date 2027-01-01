"""Remote Colab vLLM + Cloudflare HTTPS tunnel launcher executed via `colab exec -f`."""

from __future__ import annotations

import gc
import json
import os
import re
import secrets
import signal
import subprocess
import time

import httpx


PIDS_PATH = "/content/gga_serve_pids.json"


def _kill_pid(pid: int) -> None:
    try:
        os.kill(pid, signal.SIGTERM)
    except Exception:
        return
    for _ in range(20):
        try:
            os.kill(pid, 0)
            time.sleep(0.25)
        except OSError:
            return
    try:
        os.kill(pid, signal.SIGKILL)
    except Exception:
        pass


def _stop_existing() -> None:
    if os.path.isfile(PIDS_PATH):
        try:
            prev = json.loads(open(PIDS_PATH, encoding="utf-8").read())
            for k in ("cf_pid", "vllm_pid"):
                if prev.get(k):
                    _kill_pid(int(prev[k]))
        except Exception:
            pass
    # Also free any leftover PyTorch tensors in the persistent Jupyter kernel
    try:
        import torch

        for name in ("model", "trainer", "tokenizer"):
            globals().pop(name, None)
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except Exception:
        pass
    time.sleep(1.5)


def main() -> None:
    _stop_existing()

    model = os.environ.get("GGA_SERVE_MODEL", "mPLUG/GUI-Owl-1.5-4B-Instruct").strip()
    port = int(os.environ.get("GGA_SERVE_PORT", "18080"))
    max_len = int(os.environ.get("GGA_MAX_MODEL_LEN", "4096"))
    api_key = os.environ.get("GGA_API_KEY") or ("gga-" + secrets.token_urlsafe(24))
    reserve_s2 = os.environ.get("GGA_RESERVE_S2", "0") in ("1", "true", "True")
    mem_override = os.environ.get("GGA_MEM_UTIL", "").strip()

    vram_mb = int(
        subprocess.check_output(
            ["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"], text=True
        )
        .strip()
        .splitlines()[0]
    )
    gpu_name = (
        subprocess.check_output(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"], text=True)
        .strip()
        .splitlines()[0]
    )
    vram_gb = round(vram_mb / 1024.0, 1)

    if mem_override:
        mem_util = float(mem_override)
    elif vram_gb >= 70:
        if "35B" in model.upper():
            mem_util = 0.80
        else:
            mem_util = 0.24 if reserve_s2 else 0.55
    elif vram_gb >= 35:
        mem_util = 0.78
    else:
        mem_util = 0.78

    cmd = [
        "vllm",
        "serve",
        model,
        "--host",
        "127.0.0.1",
        "--port",
        str(port),
        "--max-model-len",
        str(max_len),
        "--gpu-memory-utilization",
        str(mem_util),
        "--api-key",
        api_key,
        "--limit-mm-per-prompt",
        '{"image": 2}',
    ]
    if "FP8" not in model.upper():
        cmd.extend(["--dtype", "bfloat16"])
    if "Qwen4-" in model:
        cmd.extend(["--moe-backend", "triton"])
    enable_mtp = model.startswith(("Qwen/Qwen3.5-", "Qwen/Qwen4-"))
    if not enable_mtp and os.path.isdir(model):
        idx_file = os.path.join(model, "model.safetensors.index.json")
        if os.path.isfile(idx_file):
            try:
                if "mtp." in open(idx_file, encoding="utf-8", errors="ignore").read():
                    enable_mtp = True
            except Exception:
                pass
    if enable_mtp:
        cmd.extend(
            [
                "--speculative-config",
                json.dumps({"method": "qwen3_next_mtp", "num_speculative_tokens": 2}),
            ]
        )

    print(f"[colab_serve] GPU={gpu_name} ({vram_gb} GB) | Starting: {' '.join(cmd)}", flush=True)
    log_path = f"/content/vllm_{port}.log"
    vllm_log = open(log_path, "w", encoding="utf-8")
    vllm_proc = subprocess.Popen(
        cmd,
        stdin=subprocess.DEVNULL,
        stdout=vllm_log,
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )

    headers = {"Authorization": f"Bearer {api_key}"}
    deadline = time.time() + 600
    t0 = time.time()
    last_hb = 0.0
    while time.time() < deadline:
        if vllm_proc.poll() is not None:
            tail = "\n".join(open(log_path, errors="replace").read().splitlines()[-60:])
            print(f"[colab_serve] vLLM exited early ({vllm_proc.returncode}):\n{tail}", flush=True)
            raise RuntimeError(f"vLLM exited with code {vllm_proc.returncode}")
        try:
            r = httpx.get(f"http://127.0.0.1:{port}/v1/models", headers=headers, timeout=2.0)
            if r.status_code == 200:
                print(f"[colab_serve] vLLM READY in {int(time.time() - t0)}s", flush=True)
                break
        except Exception:
            pass
        if time.time() - last_hb >= 15:
            lines = [ln for ln in open(log_path, errors="replace").read().splitlines() if ln.strip()]
            print(f"  [{int(time.time() - t0):3d}s] {(lines[-1][:130] if lines else 'starting...')}", flush=True)
            last_hb = time.time()
        time.sleep(3)
    else:
        tail = "\n".join(open(log_path, errors="replace").read().splitlines()[-60:])
        print(f"[colab_serve] vLLM timed out:\n{tail}", flush=True)
        raise TimeoutError("Timed out waiting for vLLM")

    cf_log_path = f"/content/cf_{port}.log"
    cf_log = open(cf_log_path, "w", encoding="utf-8")
    cf_proc = subprocess.Popen(
        ["/usr/local/bin/cloudflared", "tunnel", "--no-autoupdate", "--url", f"http://127.0.0.1:{port}"],
        stdin=subprocess.DEVNULL,
        stdout=cf_log,
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    tunnel_root = None
    cf_deadline = time.time() + 30
    while time.time() < cf_deadline:
        txt = open(cf_log_path, errors="replace").read()
        m = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", txt)
        if m:
            tunnel_root = m.group(0)
            break
        time.sleep(0.5)
    if not tunnel_root:
        raise RuntimeError(f"Could not extract tunnel URL from {cf_log_path}")

    public_url = f"{tunnel_root}/v1"
    for _ in range(20):
        try:
            r = httpx.get(f"{public_url}/models", headers=headers, timeout=4.0)
            if r.status_code == 200:
                break
        except Exception:
            pass
        time.sleep(1.5)

    meta = {
        "vlm_url": public_url,
        "model": model,
        "api_key": api_key,
        "port": port,
        "gpu_name": gpu_name,
        "vram_gb": vram_gb,
        "vllm_pid": vllm_proc.pid,
        "cf_pid": cf_proc.pid,
        "boot_s": round(time.time() - t0, 1),
    }
    with open(PIDS_PATH, "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=2)
    print("GGA_JSON:" + json.dumps(meta), flush=True)


if __name__ == "__main__":
    main()
