"""Remote Colab VM bootstrap script executed via `colab exec -s <name> -f scripts/remote/colab_bootstrap.py`."""

from __future__ import annotations

import json
import os
import subprocess
import sys


def _run(cmd: list[str]) -> str:
    return subprocess.check_output(cmd, text=True).strip()


def main() -> None:
    gpu_line = _run(
        ["nvidia-smi", "--query-gpu=name,memory.total,compute_cap,driver_version", "--format=csv,noheader"]
    ).splitlines()[0]
    parts = [p.strip() for p in gpu_line.split(",")]
    gpu_name = parts[0] if len(parts) > 0 else "unknown"
    vram_mb = int(
        _run(["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"]).splitlines()[0].strip()
    )
    vram_gb = round(vram_mb / 1024.0, 1)
    compute_cap = parts[2] if len(parts) > 2 else "0.0"

    repo_dir = "/content/gga"
    if not os.path.isdir(repo_dir):
        subprocess.check_call(["git", "clone", "https://github.com/Danithagod/gga.git", repo_dir])
    else:
        subprocess.check_call(["git", "-C", repo_dir, "fetch", "origin"])
        subprocess.check_call(["git", "-C", repo_dir, "reset", "--hard", "origin/main"])

    # Fast idempotent package install via uv
    if subprocess.call(["which", "uv"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) != 0:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "uv"])

    need_pkgs: list[str] = []
    for mod, pkg in (
        ("vllm", "vllm"),
        ("httpx", "httpx"),
        ("PIL", "pillow"),
        ("yaml", "pyyaml"),
        ("pydantic", "pydantic"),
        ("huggingface_hub", "huggingface_hub"),
    ):
        try:
            __import__(mod)
        except Exception:
            need_pkgs.append(pkg)
    if need_pkgs:
        subprocess.check_call(["uv", "pip", "install", "--system", "-q", *need_pkgs])

    cf_bin = "/usr/local/bin/cloudflared"
    if not os.path.isfile(cf_bin):
        subprocess.check_call(
            [
                "curl",
                "-fsSL",
                "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64",
                "-o",
                cf_bin,
            ]
        )
        os.chmod(cf_bin, 0o755)

    info = {
        "gpu_name": gpu_name,
        "vram_gb": vram_gb,
        "compute_cap": compute_cap,
        "repo_dir": repo_dir,
        "installed_now": need_pkgs,
    }
    with open("/content/gga_gpu_info.json", "w", encoding="utf-8") as fh:
        json.dump(info, fh, indent=2)
    print("GGA_JSON:" + json.dumps(info), flush=True)


if __name__ == "__main__":
    main()
