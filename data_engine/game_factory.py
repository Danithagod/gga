"""150-game HTML5 factory planner and static contract validator (`train_games/`)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from gga_core.dataset import assert_not_eval_game
from gga_core.protocol_helpers import Genre

_EXTERNAL_REF_RE = re.compile(
    r"""(?:src|href)\s*=\s*["']https?://""",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class GameFactoryPlanItem:
    """One scheduled game slot in the 120-150 game HTML5 training factory."""

    game_id: str
    genre: Genre
    variant_index: int
    relative_output_path: str


@dataclass(frozen=True)
class HTMLValidationResult:
    """Static validation outcome for a generated single-file HTML5 game."""

    passed: bool
    errors: tuple[str, ...]


def build_genre_factory_plan(
    total_games: int = 150,
    output_root: str = "train_games",
) -> list[GameFactoryPlanItem]:
    """Distribute `total_games` evenly across all 10 GGA genres."""
    assert_not_eval_game(game_path=output_root)
    genres = list(Genre)
    items: list[GameFactoryPlanItem] = []
    per_genre_counts: dict[Genre, int] = {g: 0 for g in genres}
    for idx in range(total_games):
        genre = genres[idx % len(genres)]
        per_genre_counts[genre] += 1
        variant = per_genre_counts[genre]
        game_id = f"{genre.value}_{variant:03d}"
        rel_path = str(Path(output_root) / genre.value / f"{game_id}.html")
        items.append(
            GameFactoryPlanItem(
                game_id=game_id,
                genre=genre,
                variant_index=variant,
                relative_output_path=rel_path,
            )
        )
    return items


def validate_generated_game_html(html_text: str) -> HTMLValidationResult:
    """Verify a generated HTML5 file satisfies single-file offline & RL hook contracts."""
    errors: list[str] = []
    lower = html_text.lower()
    if "<canvas" not in lower:
        errors.append("Missing <canvas> element.")
    if "window.__train_state__" not in lower:
        errors.append("Missing required window.__TRAIN_STATE__ RL hook.")
    for required_key in ("score", "delta_score", "phase", "game_over", "reset"):
        if required_key not in html_text:
            errors.append(
                f"window.__TRAIN_STATE__ appears to be missing '{required_key}'."
            )
    if _EXTERNAL_REF_RE.search(html_text):
        errors.append(
            "Detected external http(s) src/href reference; training games must be 100% offline single-file HTML5."
        )
    return HTMLValidationResult(passed=not errors, errors=tuple(errors))
