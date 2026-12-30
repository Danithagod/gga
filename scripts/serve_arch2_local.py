"""One-command local CUDA `llama-server` launcher for Arch 2 System 1 (`Qwen3.5-4B-MTP`).

Targets local NVIDIA GPUs (including 8 GB RTX 2070 Turing `sm_75`):
- Uses prebuilt Windows CUDA `llama-server` in `checkpoints/llama_cpp/`.
- Loads `Qwen3.5-4B-Q4_K_M.gguf` + `mmproj-F16.gguf` (~3.5 GB VRAM, `-ngl 99`).
- Enables FlashAttention (`-fa on`), quantized KV cache (`-ctk q8_0 -ctv q8_0`),
  and native Qwen3.5 Multi-Token Prediction (`--spec-type draft-mtp`) for faster
  5 Hz action-chunk generation.
- Exposes an OpenAI-compatible Vision endpoint at `http://127.0.0.1:8080/v1`
  consumed directly by `SplitReflexPlannerAgent.from_vlm_endpoints(...)`.

Usage:
    python scripts/serve_arch2_local.py
    python scripts/serve_arch2_local.py --no-mtp --port 8080
    python scripts/serve_arch2_local.py --print-cloud-commands
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

import httpx

_REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_LLAMA_BIN = _REPO_ROOT / "checkpoints" / "llama_cpp" / "llama-server.exe"
DEFAULT_MODEL_PATH = _REPO_ROOT / "checkpoints" / "qwen3.5-4b" / "Qwen3.5-4B-Q4_K_M.gguf"
DEFAULT_MMPROJ_PATH = _REPO_ROOT / "checkpoints" / "qwen3.5-4b" / "mmproj-F16.gguf"


def build_llama_server_cmd(
    *,
    llama_bin: Path = DEFAULT_LLAMA_BIN,
    model_path: Path = DEFAULT_MODEL_PATH,
    mmproj_path: Path = DEFAULT_MMPROJ_PATH,
    host: str = "127.0.0.1",
    port: int = 8080,
    ctx_size: int = 4096,
    n_gpu_layers: int = 99,
    parallel: int = 1,
    enable_mtp: bool = True,
    reasoning_budget: int = 0,
    image_min_tokens: int = 0,
    alias: str = "Qwen/Qwen3.5-4B",
) -> list[str]:
    cmd = [
        str(llama_bin),
        "--host",
        host,
        "--port",
        str(port),
        "-m",
        str(model_path),
        "--mmproj",
        str(mmproj_path),
        "--alias",
        alias,
        "-ngl",
        str(n_gpu_layers),
        "-c",
        str(ctx_size),
        "-np",
        str(parallel),
        "-fa",
        "on",
        "-ctk",
        "q8_0",
        "-ctv",
        "q8_0",
        "--reasoning-budget",
        str(reasoning_budget),
    ]
    if image_min_tokens and int(image_min_tokens) > 0:
        cmd.extend(["--image-min-tokens", str(int(image_min_tokens))])
    if enable_mtp:
        cmd.extend(["--spec-type", "draft-mtp"])
    return cmd


def wait_for_health(host: str, port: int, timeout_s: float = 90.0) -> bool:
    url = f"http://{host}:{port}/health"
    deadline = time.monotonic() + timeout_s
    with httpx.Client(timeout=2.0) as client:
        while time.monotonic() < deadline:
            try:
                r = client.get(url)
                if r.status_code == 200:
                    data = r.json()
                    if data.get("status") == "ok":
                        return True
            except Exception:
                pass
            time.sleep(0.5)
    return False


def print_cloud_commands() -> None:
    print(
        """
=== Cloud 1x NVIDIA L4 (24 GB VRAM) — System 1 vLLM + Fast Eval ===
vllm serve Qwen/Qwen3.5-4B --host 127.0.0.1 --port 8080 \\
  --dtype bfloat16 --max-model-len 4096 --gpu-memory-utilization 0.45 \\
  --enable-lora --max-lora-rank 32

=== Kaggle Offline RTX Pro 6000 (96 GB VRAM) — Dual-Model Arch 2 ===
# System 1 (5 Hz Reflex Actor, ~10 GB VRAM, zero CoT):
vllm serve Qwen/Qwen3.5-4B --host 127.0.0.1 --port 8080 \\
  --dtype bfloat16 --max-model-len 4096 --gpu-memory-utilization 0.16 \\
  --speculative-config '{"method": "qwen3_next_mtp", "num_speculative_tokens": 2}'

# System 2 (0.33 Hz Async Strategic Coach, ~45 GB VRAM FP8):
vllm serve Qwen/Qwen4-35B-A3B-FP8 --host 127.0.0.1 --port 8081 \\
  --max-model-len 8192 --gpu-memory-utilization 0.58
""".strip()
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Launch local CUDA llama-server for Arch 2 System 1.")
    parser.add_argument("--llama-bin", type=Path, default=DEFAULT_LLAMA_BIN)
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL_PATH)
    parser.add_argument("--mmproj", type=Path, default=DEFAULT_MMPROJ_PATH)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--ctx-size", type=int, default=4096)
    parser.add_argument("--ngl", type=int, default=99)
    parser.add_argument("--reasoning-budget", type=int, default=0, help="Native thinking tokens (0=off, 192/512=short/deep, -1=unlimited).")
    parser.add_argument("--image-min-tokens", type=int, default=0, help="Min visual tokens (0=auto fast ~480 tok, 1024=high-res grounding).")
    parser.add_argument("--no-mtp", action="store_true", help="Disable draft-mtp speculative decoding.")
    parser.add_argument("--print-cloud-commands", action="store_true")
    args = parser.parse_args(argv)

    if args.print_cloud_commands:
        print_cloud_commands()
        return 0

    for label, p in (("llama-server", args.llama_bin), ("model", args.model), ("mmproj", args.mmproj)):
        if not p.is_file():
            print(f"Missing {label}: {p}", file=sys.stderr)
            return 2

    cmd = build_llama_server_cmd(
        llama_bin=args.llama_bin,
        model_path=args.model,
        mmproj_path=args.mmproj,
        host=args.host,
        port=args.port,
        ctx_size=args.ctx_size,
        n_gpu_layers=args.ngl,
        enable_mtp=not args.no_mtp,
        reasoning_budget=args.reasoning_budget,
        image_min_tokens=args.image_min_tokens,
    )
    print("Launching:", " ".join(cmd), flush=True)
    env = dict(os.environ)
    env["PATH"] = str(args.llama_bin.parent) + os.pathsep + env.get("PATH", "")
    proc = subprocess.Popen(cmd, cwd=str(args.llama_bin.parent), env=env)
    try:
        return proc.wait()
    except KeyboardInterrupt:
        proc.terminate()
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
