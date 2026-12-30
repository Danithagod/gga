"""Bridge helpers for running the official Kaggle harness (`generalist-gaming-agent/gga`)."""

from __future__ import annotations

import sys
from pathlib import Path

from gga_core.official import OFFICIAL_GGA_ROOT, GameSpec, load_games


def list_official_sample_games() -> dict[str, GameSpec]:
    """Return the official public sample games loaded from `generalist-gaming-agent/games.json`."""
    return load_games()


def build_official_runner_command(
    *,
    agent_path: str | Path,
    game_id: str | None = None,
    games_split: str | None = None,
    minutes: float | None = 1.0,
    save_frames: bool = False,
) -> list[str]:
    """Build the exact CLI invocation for `python -m gga.runner` inside `generalist-gaming-agent/`."""
    if bool(game_id) == bool(games_split):
        raise ValueError("Provide exactly one of `game_id` or `games_split`.")
    cmd = [sys.executable, "-m", "gga.runner"]
    if game_id:
        cmd.extend(["--game", game_id])
    else:
        assert games_split is not None
        cmd.extend(["--games", games_split])
    cmd.extend(["--agent", str(Path(agent_path).resolve())])
    if minutes is not None:
        cmd.extend(["--minutes", str(minutes)])
    if save_frames:
        cmd.append("--frames")
    return cmd


def official_runner_cwd() -> Path:
    """Working directory expected by `python -m gga.runner`."""
    return OFFICIAL_GGA_ROOT
