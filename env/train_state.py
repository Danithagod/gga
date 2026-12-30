"""Uniform RL hook (`window.__TRAIN_STATE__`) + official Kaggle browser init-script helpers.

`window.__TRAIN_STATE__` is read strictly by Playwright via `page.evaluate()`
on synthetic `train_games/` and is NEVER exposed to the agent policy.
For Pause-the-Clock & Real-Time 20 FPS lockstep, we reuse the official
competition's `LOCKSTEP_JS`, `SEED_JS`, `NO_FULLSCREEN_JS`, and pre-load CSS
directly from `generalist-gaming-agent/gga/`.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from gga.browser import DEFAULT_SEED, NO_FULLSCREEN_JS, _seed_script, _style_script

from gga_core.official import lockstep
from gga_core.protocol_helpers import Phase

OFFICIAL_CANVAS_CSS = "canvas { vertical-align: top !important; }"
OFFICIAL_NO_SCROLL_CSS = "html, body { overflow: hidden !important; }"
OFFICIAL_FULL_VIEWPORT_CSS = "body { margin: 0 !important; }"


class TrainStateValidationError(ValueError):
    """Raised when a training game's `window.__TRAIN_STATE__` fails contract validation."""


@dataclass(frozen=True)
class TrainState:
    """Validated snapshot of `window.__TRAIN_STATE__` for one decision point."""

    score: float
    delta_score: float
    phase: Phase
    game_over: bool
    player_xy: tuple[float, float] | None = None
    goal_xy: tuple[float, float] | None = None
    has_reset: bool = True


def _parse_finite_float(name: str, raw: Any) -> float:
    try:
        val = float(raw)
    except (TypeError, ValueError) as exc:
        raise TrainStateValidationError(
            f"window.__TRAIN_STATE__.{name} must be a finite number, got {raw!r}"
        ) from exc
    if not math.isfinite(val):
        raise TrainStateValidationError(
            f"window.__TRAIN_STATE__.{name} must be finite (not NaN/Inf), got {raw!r}"
        )
    return val


def _parse_optional_xy(
    name: str,
    raw: Any,
    *,
    strict_unit_bounds: bool = True,
) -> tuple[float, float] | None:
    if raw is None:
        return None
    if not isinstance(raw, (list, tuple)) or len(raw) != 2:
        raise TrainStateValidationError(
            f"window.__TRAIN_STATE__.{name} must be a 2-element [x, y] sequence, got {raw!r}"
        )
    x = _parse_finite_float(f"{name}[0]", raw[0])
    y = _parse_finite_float(f"{name}[1]", raw[1])
    if strict_unit_bounds and not (-0.05 <= x <= 1.05 and -0.05 <= y <= 1.05):
        raise TrainStateValidationError(
            f"window.__TRAIN_STATE__.{name} must be normalized in [0, 1] (not pixel coords), got ({x}, {y})"
        )
    return (max(0.0, min(1.0, x)), max(0.0, min(1.0, y)))


def validate_train_state_payload(
    payload: Mapping[str, Any] | None,
    *,
    strict_unit_bounds: bool = True,
) -> TrainState:
    """Validate raw JSON payload returned from Playwright `page.evaluate(TRAIN_STATE_READ_JS)`."""
    if not isinstance(payload, Mapping):
        raise TrainStateValidationError(
            "window.__TRAIN_STATE__ is missing or not an object."
        )
    for required in ("score", "delta_score", "phase", "game_over"):
        if required not in payload:
            raise TrainStateValidationError(
                f"window.__TRAIN_STATE__ missing required field '{required}'."
            )
    try:
        phase = Phase(str(payload["phase"]))
    except ValueError as exc:
        raise TrainStateValidationError(
            f"Invalid window.__TRAIN_STATE__.phase: {payload['phase']!r}"
        ) from exc

    return TrainState(
        score=_parse_finite_float("score", payload["score"]),
        delta_score=_parse_finite_float("delta_score", payload["delta_score"]),
        phase=phase,
        game_over=bool(payload["game_over"]),
        player_xy=_parse_optional_xy(
            "player_xy",
            payload.get("player_xy"),
            strict_unit_bounds=strict_unit_bounds,
        ),
        goal_xy=_parse_optional_xy(
            "goal_xy",
            payload.get("goal_xy"),
            strict_unit_bounds=strict_unit_bounds,
        ),
        has_reset=bool(payload.get("has_reset", True)),
    )


def official_lockstep_init_js() -> str:
    """Official Kaggle `LOCKSTEP_JS` script giving deterministic `globalThis.__ggaLockstep.run(n)`."""
    return lockstep.lockstep_script()


def official_seed_init_js(seed: int = DEFAULT_SEED) -> str:
    """Official Kaggle `SEED_JS` seeding `Math.random` and `crypto.getRandomValues`."""
    return _seed_script(seed)


def official_no_fullscreen_init_js() -> str:
    """Official Kaggle `NO_FULLSCREEN_JS` blocking fullscreen transitions."""
    return NO_FULLSCREEN_JS


def official_style_init_js(*, full_viewport: bool = False) -> str:
    """Official Kaggle pre-load adopted stylesheet matching `gga/browser.py`."""
    css = OFFICIAL_CANVAS_CSS + " " + OFFICIAL_NO_SCROLL_CSS
    if full_viewport:
        css += " " + OFFICIAL_FULL_VIEWPORT_CSS
    return _style_script(css)


TRAIN_STATE_READ_JS = """() => {
  const s = window.__TRAIN_STATE__;
  if (!s || typeof s !== 'object') return null;
  return {
    score: Number(s.score ?? 0),
    delta_score: Number(s.delta_score ?? 0),
    phase: String(s.phase ?? 'menu'),
    game_over: Boolean(s.game_over),
    player_xy: Array.isArray(s.player_xy) ? s.player_xy.slice(0, 2) : null,
    goal_xy: Array.isArray(s.goal_xy) ? s.goal_xy.slice(0, 2) : null,
    has_reset: typeof s.reset === 'function'
  };
}"""

TRAIN_STATE_RESET_JS = """() => {
  if (!window.__TRAIN_STATE__ || typeof window.__TRAIN_STATE__.reset !== 'function') {
    throw new Error('window.__TRAIN_STATE__.reset() is not defined');
  }
  window.__TRAIN_STATE__.reset();
  return true;
}"""

VISIBLE_DEBUG_LEAK_JS = """() => {
  const txt = (document.body && document.body.innerText) ? document.body.innerText : '';
  const hits = [];
  for (const token of ['__TRAIN_STATE__', 'player_xy', 'goal_xy', 'delta_score']) {
    if (txt.includes(token)) hits.push(token);
  }
  return hits;
}"""
