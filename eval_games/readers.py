"""External non-intrusive score readers for untouched human MIT eval games.

Mirrors the official Kaggle evaluation kit's `gga/state.py` (`Reader`, `Hook`,
`instrument`, `OBSERVER_JS`, `READ_JS`, `validate`) without modifying a single
byte of `generalist-gaming-agent/` or of any held-out game bundle on disk.

Supports two zero-modification evaluation strategies:
1. `DomEvalReader` — read-only JS expression / CSS selector reader evaluated by
   Playwright after frames settle (ideal for human MIT HTML5 games with a DOM
   HUD or global state object). Stored declaratively in `eval_games/readers.json`.
2. `HookEvalReader` — wraps official `gga.state.Reader` (`Hook` + SHA-256 pins +
   in-memory serve-time instrumentation + `OBSERVER_JS`), identical to Kaggle's
   trusted gateway scoring for canvas-only / WebGL / WASM games.
"""

from __future__ import annotations

import json
import math
import os
import threading
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Union

import gga_core.official as _gga_official  # noqa: F401  (ensures generalist-gaming-agent is on sys.path)
from gga.scoring import floor_of, normalize
from gga.state import OBSERVER_JS, READ_JS, Hook, Reader, instrument, validate

DEFAULT_READERS_JSON = Path(__file__).resolve().parent / "readers.json"


@dataclass(frozen=True)
class DomEvalReader:
    """Zero-patch read-only JS/DOM score reader for untouched human eval games."""

    game_id: str
    value_js: str
    state_js: str = "() => 'playing'"
    aggregation: str = "max"  # "max" | "min"
    direction: str = "maximize"  # "maximize" | "minimize"
    floor: float | None = None
    reference: float | None = None
    note: str = ""

    def __post_init__(self) -> None:
        if self.aggregation not in ("max", "min"):
            raise ValueError(f"aggregation must be 'max' or 'min', got {self.aggregation!r}")
        if self.direction not in ("maximize", "minimize"):
            raise ValueError(f"direction must be 'maximize' or 'minimize', got {self.direction!r}")

    @classmethod
    def from_css_selector(
        cls,
        game_id: str,
        selector: str,
        *,
        game_over_selector: str | None = None,
        direction: str = "maximize",
        floor: float | None = None,
        reference: float | None = None,
        note: str = "",
    ) -> DomEvalReader:
        """Create a DOM reader extracting the first numeric value inside `selector`."""
        sel_json = json.dumps(selector)
        value_js = (
            "() => {"
            f" const el = document.querySelector({sel_json});"
            " if (!el) return null;"
            " const m = String(el.textContent || '').replace(/,/g, '').match(/-?\\d+(?:\\.\\d+)?/);"
            " return m ? Number(m[0]) : null;"
            "}"
        )
        if game_over_selector:
            go_json = json.dumps(game_over_selector)
            state_js = (
                "() => {"
                f" const go = document.querySelector({go_json});"
                " if (go && getComputedStyle(go).display !== 'none' && getComputedStyle(go).visibility !== 'hidden')"
                "   return 'terminal';"
                " return 'playing';"
                "}"
            )
        else:
            state_js = "() => 'playing'"
        return cls(
            game_id=game_id,
            value_js=value_js,
            state_js=state_js,
            aggregation="min" if direction == "minimize" else "max",
            direction=direction,
            floor=floor,
            reference=reference,
            note=note or f"DOM selector {selector}",
        )

    @classmethod
    def from_global_expr(
        cls,
        game_id: str,
        js_expr: str,
        *,
        state_expr: str = "'playing'",
        direction: str = "maximize",
        floor: float | None = None,
        reference: float | None = None,
        note: str = "",
    ) -> DomEvalReader:
        """Create a read-only JS expression reader (e.g. `window.gameState?.score`)."""
        return cls(
            game_id=game_id,
            value_js=f"() => {{ try {{ const v = ({js_expr}); return Number.isFinite(Number(v)) ? Number(v) : null; }} catch (_) {{ return null; }} }}",
            state_js=f"() => {{ try {{ return String(({state_expr}) || 'playing'); }} catch (_) {{ return 'unavailable'; }} }}",
            aggregation="min" if direction == "minimize" else "max",
            direction=direction,
            floor=floor,
            reference=reference,
            note=note or f"JS expr {js_expr}",
        )

    def to_dict(self) -> dict[str, Any]:
        return {"kind": "dom", **asdict(self)}

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> DomEvalReader:
        known = {k: v for k, v in raw.items() if k in cls.__dataclass_fields__}
        return cls(**known)


@dataclass(frozen=True)
class HookEvalReader:
    """Official Kaggle-style serve-time instrumented reader wrapping `gga.state.Reader`."""

    reader: Reader
    direction: str = "maximize"
    floor: float | None = None
    reference: float | None = None

    @property
    def game_id(self) -> str:
        return self.reader.game

    @property
    def aggregation(self) -> str:
        return self.reader.aggregation

    def build_patched_files(self, bundle_root: Path) -> dict[str, bytes]:
        return instrument(self.reader, bundle_root)


EvalReader = Union[DomEvalReader, HookEvalReader]

# Programmatic registry (mirrors official gga/readers/READERS without touching official kit)
EVAL_READERS: dict[str, EvalReader] = {}
_LOCK = threading.RLock()


def _atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + f".{os.getpid()}.{threading.get_ident()}.tmp")
    tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def load_dom_readers_file(path: Path = DEFAULT_READERS_JSON) -> dict[str, DomEvalReader]:
    if not path.is_file():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    rows = raw.get("readers", raw) if isinstance(raw, dict) else {}
    out: dict[str, DomEvalReader] = {}
    if isinstance(rows, dict):
        for gid, cfg in rows.items():
            if not isinstance(cfg, dict):
                continue
            item = {"game_id": gid, **cfg}
            try:
                out[gid] = DomEvalReader.from_dict(item)
            except Exception:
                continue
    return out


def register_eval_reader(
    reader: EvalReader,
    *,
    persist: bool = False,
    readers_json_path: Path = DEFAULT_READERS_JSON,
) -> EvalReader:
    """Register an external eval score reader in memory (and optionally `readers.json`)."""
    with _LOCK:
        EVAL_READERS[reader.game_id] = reader
        if persist and isinstance(reader, DomEvalReader):
            existing = load_dom_readers_file(readers_json_path)
            existing[reader.game_id] = reader
            _atomic_write_json(
                readers_json_path,
                {"readers": {k: v.to_dict() for k, v in sorted(existing.items())}},
            )
    return reader


def get_eval_reader(
    game_id: str,
    *,
    readers_json_path: Path = DEFAULT_READERS_JSON,
) -> EvalReader | None:
    with _LOCK:
        if game_id in EVAL_READERS:
            return EVAL_READERS[game_id]
        disk = load_dom_readers_file(readers_json_path)
        if game_id in disk:
            EVAL_READERS[game_id] = disk[game_id]
            return disk[game_id]
    return None


def list_eval_readers(
    *,
    readers_json_path: Path = DEFAULT_READERS_JSON,
) -> dict[str, EvalReader]:
    with _LOCK:
        merged: dict[str, EvalReader] = dict(load_dom_readers_file(readers_json_path))
        merged.update(EVAL_READERS)
        return merged


def delete_eval_reader(
    game_id: str,
    *,
    readers_json_path: Path = DEFAULT_READERS_JSON,
) -> bool:
    removed = False
    with _LOCK:
        if game_id in EVAL_READERS:
            del EVAL_READERS[game_id]
            removed = True
        disk = load_dom_readers_file(readers_json_path)
        if game_id in disk:
            del disk[game_id]
            _atomic_write_json(
                readers_json_path,
                {"readers": {k: v.to_dict() for k, v in sorted(disk.items())}},
            )
            removed = True
    return removed


def read_eval_score(page: Any, reader: EvalReader) -> dict[str, Any]:
    """Read & validate one non-intrusive score sample from a live Playwright page."""
    if isinstance(reader, HookEvalReader):
        raw = page.evaluate(READ_JS)
        return validate(raw)

    # DomEvalReader: read-only evaluation normalized through official gga.state.validate()
    eval_script = (
        "([valSrc, stateSrc]) => {"
        "  try {"
        "    const valFn = eval('(' + valSrc + ')');"
        "    const stFn = eval('(' + stateSrc + ')');"
        "    const value = valFn();"
        "    const state = stFn();"
        "    if (value === null || value === undefined || !Number.isFinite(Number(value))) {"
        "      return {state: 'unavailable', value: null, reason: 'no finite value'};"
        "    }"
        "    return {state: String(state || 'playing'), value: Number(value)};"
        "  } catch (e) {"
        "    return {state: 'unavailable', value: null, reason: String(e)};"
        "  }"
        "}"
    )
    raw = page.evaluate(eval_script, [reader.value_js, reader.state_js])
    return validate(raw)


def compute_normalized_score(
    raw_value: float | None,
    *,
    scoring: dict[str, Any] | None = None,
    reader: EvalReader | None = None,
) -> float | None:
    """Compute official Kaggle normalized score via `gga.scoring.normalize`."""
    if raw_value is None or not math.isfinite(float(raw_value)):
        return None
    spec: dict[str, Any] = {}
    if scoring:
        spec.update(scoring)
    if reader is not None:
        spec.setdefault("direction", reader.direction)
        if reader.floor is not None:
            spec.setdefault("floor", reader.floor)
        if reader.reference is not None:
            spec.setdefault("reference", reader.reference)
    if "reference" not in spec or spec["reference"] is None:
        return None
    spec.setdefault("direction", "maximize")
    floor = floor_of(spec)
    return round(
        float(
            normalize(
                float(raw_value),
                float(spec["reference"]),
                direction=spec["direction"],
                floor=floor,
            )
        ),
        4,
    )


__all__ = [
    "DEFAULT_READERS_JSON",
    "DomEvalReader",
    "EVAL_READERS",
    "EvalReader",
    "Hook",
    "HookEvalReader",
    "OBSERVER_JS",
    "READ_JS",
    "Reader",
    "compute_normalized_score",
    "delete_eval_reader",
    "get_eval_reader",
    "list_eval_readers",
    "load_dom_readers_file",
    "read_eval_score",
    "register_eval_reader",
]
