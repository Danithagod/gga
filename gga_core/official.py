"""Bootstrap & re-exports for the official Kaggle GGA harness (`generalist-gaming-agent/gga`).

CRITICAL: Kaggle's `gga_gateway.py` and `gga_inference_server.py` require `import gga`
to resolve exclusively to the official competition harness. All custom suite code
therefore lives under `gga_core/` and imports official types from here.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]


def find_official_gga_root() -> Path:
    """Locate the official GGA harness root (`games.json` + `gga/protocol.py`)."""
    env_root = os.environ.get("GGA_ROOT")
    if env_root:
        candidate = Path(env_root).resolve()
        if (candidate / "gga" / "protocol.py").is_file():
            return candidate
        raise FileNotFoundError(
            f"GGA_ROOT={env_root} does not contain gga/protocol.py."
        )

    local_bundle = _REPO_ROOT / "generalist-gaming-agent"
    if (local_bundle / "gga" / "protocol.py").is_file():
        return local_bundle

    # Fallback: Kaggle rerun mount (`/kaggle/input/<slug>/gga/protocol.py`)
    kaggle_input = Path("/kaggle/input")
    if kaggle_input.is_dir():
        matches = sorted(
            p.parent.parent for p in kaggle_input.glob("*/gga/protocol.py")
        )
        if len(matches) == 1:
            return matches[0]

    raise FileNotFoundError(
        "Could not locate official GGA harness (`generalist-gaming-agent/gga/protocol.py`). "
        "Place the competition bundle at `generalist-gaming-agent/` or set `GGA_ROOT`."
    )


def ensure_official_gga_on_path() -> Path:
    """Ensure the official GGA harness root is at the front of `sys.path`."""
    root = find_official_gga_root()
    root_str = str(root)
    if root_str in sys.path:
        sys.path.remove(root_str)
    sys.path.insert(0, root_str)
    return root


OFFICIAL_GGA_ROOT: Path = ensure_official_gga_on_path()

from gga import lockstep, protocol, scoring, spec  # noqa: E402
from gga.protocol import (  # noqa: E402
    API_VERSION,
    BUTTONS,
    DROPPED,
    HISTORY_FRAMES,
    MAX_HOLD_MS,
    MAX_KEYS,
    MAX_STEPS,
    NAMED_KEYS,
    NOTICES,
    Action,
    Agent,
    EpisodeEnded,
    Observation,
    ToolSpec,
    check_action,
    fallback_action,
    normalize_key,
    rules,
    tools,
    valid_key,
    validate,
)
from gga.scoring import aggregate as aggregate_scores  # noqa: E402
from gga.scoring import floor_of, normalize as normalize_score  # noqa: E402
from gga.spec import GameSpec, load_games  # noqa: E402

FPS: int = lockstep.FPS  # 20
CADENCE_FRAMES: int = lockstep.CADENCE  # 4
TICK_INTERVAL_MS: int = 1000 * CADENCE_FRAMES // FPS  # 200
DECISION_RATE_HZ: float = FPS / CADENCE_FRAMES  # 5.0
DECISION_LIMIT_S: float = 90.0
STARTUP_CAP_S: float = 900.0
DEFAULT_EPISODE_S: float = 600.0
TOTAL_GATEWAY_TIMEOUT_S: float = 8 * 3600.0
PER_GAME_SLACK_S: float = 240.0
WATCHDOG_S: float = MAX_HOLD_MS / 1000.0
NUM_COMPETITION_GAMES: int = 32
SAMPLE_GAME_IDS: tuple[str, ...] = (
    "asteroid_capitalist",
    "blarglike",
    "cavebots",
    "off_line",
)

__all__ = [
    "OFFICIAL_GGA_ROOT",
    "find_official_gga_root",
    "ensure_official_gga_on_path",
    "protocol",
    "lockstep",
    "scoring",
    "spec",
    "API_VERSION",
    "BUTTONS",
    "DROPPED",
    "HISTORY_FRAMES",
    "MAX_HOLD_MS",
    "MAX_KEYS",
    "MAX_STEPS",
    "NAMED_KEYS",
    "NOTICES",
    "Action",
    "Agent",
    "EpisodeEnded",
    "Observation",
    "ToolSpec",
    "check_action",
    "fallback_action",
    "normalize_key",
    "rules",
    "tools",
    "valid_key",
    "validate",
    "aggregate_scores",
    "floor_of",
    "normalize_score",
    "GameSpec",
    "load_games",
    "FPS",
    "CADENCE_FRAMES",
    "TICK_INTERVAL_MS",
    "DECISION_RATE_HZ",
    "DECISION_LIMIT_S",
    "STARTUP_CAP_S",
    "DEFAULT_EPISODE_S",
    "TOTAL_GATEWAY_TIMEOUT_S",
    "PER_GAME_SLACK_S",
    "WATCHDOG_S",
    "NUM_COMPETITION_GAMES",
    "SAMPLE_GAME_IDS",
]
