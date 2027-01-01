"""Remote Colab GPU teardown helper: stops vLLM/cloudflared and clears PyTorch CUDA memory."""

from __future__ import annotations

import gc
import json
import os
import signal
import subprocess
import time

PIDS_PATH = "/content/gga_serve_pids.json"


def _kill_pid(pid: int) -> None:
    try:
        os.kill(pid, signal.SIGTERM)
    except Exception:
        return
    for _ in range(20):
        try:
            os.kill(pid, 0)
            time.sleep(0.2)
        except OSError:
            return
    try:
        os.kill(pid, signal.SIGKILL)
    except Exception:
        pass


def main() -> None:
    stopped: list[int] = []
    if os.path.isfile(PIDS_PATH):
        try:
            prev = json.loads(open(PIDS_PATH, encoding="utf-8").read())
            for k in ("cf_pid", "vllm_pid"):
                if prev.get(k):
                    pid = int(prev[k])
                    _kill_pid(pid)
                    stopped.append(pid)
        except Exception:
            pass
    # Belt-and-suspenders: clean up any stray vllm / cloudflared daemons
    subprocess.call(["pkill", "-f", "vllm serve"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.call(["pkill", "-f", "cloudflared tunnel"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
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
    mem_line = subprocess.check_output(
        ["nvidia-smi", "--query-gpu=name,memory.used,memory.total", "--format=csv,noheader"], text=True
    ).strip()
    print("GGA_JSON:" + json.dumps({"stopped_pids": stopped, "nvidia_smi": mem_line}), flush=True)


if __name__ == "__main__":
    main()
