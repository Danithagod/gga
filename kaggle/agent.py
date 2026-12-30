"""Drop-in official Kaggle GGA submission file (`class Agent`).

Directly compatible with BOTH:
1. Official local runner (`generalist-gaming-agent/`):
       python -m gga.runner --game off_line --agent ../kaggle/agent.py --minutes 1
2. Kaggle evaluation container (`GGAInferenceServer`):
       Copy or mount to `/kaggle/working/agent.py` (with `gga_core/` & `architectures/`
       available on `sys.path`).

Select the active architecture via environment variable:
    GGA_ARCH=arch2   # default (arch1 | arch2 | arch3)
"""

from __future__ import annotations

import atexit
import os
import sys
from pathlib import Path

# Ensure suite root (`d:\projects\GGA` or Kaggle mounted code directory) is importable
# WITHOUT shadowing the official `gga` harness package.
_THIS_FILE = Path(__file__).resolve()
for _candidate in (_THIS_FILE.parent.parent, _THIS_FILE.parent):
    if (_candidate / "gga_core").is_dir():
        _c_str = str(_candidate)
        if _c_str not in sys.path:
            sys.path.append(_c_str)
        break

from gga_core.base import SafeOfficialAgent  # noqa: E402
from gga_core.official import Action, Observation, ToolSpec  # noqa: E402
from gga_core.registry import build_agent  # noqa: E402


class Agent:
    """Official persistent Kaggle GGA submission `Agent` playing all 32 games sequentially."""

    def __init__(self, arch_key: str | None = None) -> None:
        os.environ.setdefault("HF_HUB_OFFLINE", "1")
        os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

        self.arch_key = (arch_key or os.environ.get("GGA_ARCH") or "arch2").strip().lower()
        self._policy = build_agent(self.arch_key)
        self._safe = SafeOfficialAgent(self._policy, strict_validate=True)
        atexit.register(self.close)

    def step(self, obs: Observation, tools: list[ToolSpec]) -> Action:
        return self._safe.step(obs, tools)

    def close(self) -> None:
        self._safe.close()

    def summary(self) -> dict[str, object]:
        return {"arch_key": self.arch_key, **self._safe.summary()}
