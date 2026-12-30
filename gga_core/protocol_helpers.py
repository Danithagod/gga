"""Official GGA v1.3 vision, coordinate, tool, and JSON-safety helpers.

Bridges internal normalized `[0, 1]` model outputs to exact official pixel-space
`Action(tool, params, meta)` validated by `gga.protocol.validate()`.
"""

from __future__ import annotations

import io
import json
from collections.abc import Sequence
from enum import Enum
from typing import Any

import numpy as np

from gga_core.official import (
    MAX_KEYS,
    MAX_STEPS,
    Action,
    Observation,
    ToolSpec,
    normalize_key,
    validate,
)


class Genre(str, Enum):
    """The 10 target browser-game genres for synthetic training & held-out eval."""

    PLATFORMER = "platformer"
    TOP_DOWN_SHOOTER = "top_down_shooter"
    MATCH_GRID_PUZZLE = "match_grid_puzzle"
    IDLE_CLICKER = "idle_clicker"
    RACING = "racing"
    ROGUELIKE = "roguelike"
    PHYSICS = "physics"
    TOWER_DEFENSE = "tower_defense"
    CARD_TURN_BASED = "card_turn_based"
    DODGING_ARCADE = "dodging_arcade"


class Phase(str, Enum):
    """High-level game phase labels shared by `window.__TRAIN_STATE__`, distillation, and Arch 3."""

    MENU = "menu"
    ACTIVE = "active"
    DIALOGUE = "dialogue"
    GAME_OVER = "game_over"
    STUCK = "stuck"


# ---------------------------------------------------------------------------
# Image Encoding / Decoding (JPEG primary, binary PPM fallback when PIL absent)
# ---------------------------------------------------------------------------


def encode_rgb_to_image_bytes(frame_rgb: np.ndarray, *, quality: int = 85) -> bytes:
    """Encode an `(H, W, 3)` uint8 RGB array to JPEG bytes (or PPM P6 if Pillow absent)."""
    arr = np.asarray(frame_rgb, dtype=np.uint8)
    if arr.ndim != 3 or arr.shape[2] != 3:
        raise ValueError(f"Expected (H, W, 3) RGB uint8 array, got shape {arr.shape}")
    try:
        from PIL import Image

        buf = io.BytesIO()
        Image.fromarray(arr, mode="RGB").save(buf, format="JPEG", quality=quality)
        return buf.getvalue()
    except ImportError:
        h, w, _ = arr.shape
        header = f"P6\n{w} {h}\n255\n".encode("ascii")
        return header + arr.tobytes()


def decode_image_bytes_to_rgb(image_bytes: bytes) -> np.ndarray:
    """Decode official `obs.image` JPEG bytes (or P6 PPM test frames) to `(H, W, 3)` uint8."""
    if not image_bytes:
        return np.zeros((64, 64, 3), dtype=np.uint8)
    if image_bytes.startswith(b"P6\n"):
        lines = image_bytes.split(b"\n", 3)
        w, h = (int(x) for x in lines[1].split())
        pixels = np.frombuffer(lines[3], dtype=np.uint8)
        return pixels.reshape((h, w, 3)).copy()
    try:
        from PIL import Image

        with Image.open(io.BytesIO(image_bytes)) as img:
            return np.asarray(img.convert("RGB"), dtype=np.uint8)
    except ImportError as exc:
        raise RuntimeError(
            "Pillow is required to decode JPEG `obs.image` bytes (`pip install pillow`)."
        ) from exc


# ---------------------------------------------------------------------------
# Variable-Viewport Pixel / Normalized Coordinate Helpers
# ---------------------------------------------------------------------------


def viewport_of(obs: Observation, tools: list[ToolSpec] | None = None) -> tuple[int, int]:
    """Return `(width, height)` for the current game (e.g., 1600x1000, 1600x900, 640x640)."""
    info = obs.info or {}
    if info.get("width") and info.get("height"):
        return int(info["width"]), int(info["height"])
    if tools:
        click = next((t for t in tools if t.name == "click"), None)
        if click is not None:
            props = click.parameters.get("properties", {})
            if "x" in props and "y" in props:
                return int(props["x"]["maximum"]) + 1, int(props["y"]["maximum"]) + 1
    return (1600, 1000)


def norm_to_pixel(
    x_norm: float,
    y_norm: float,
    width: int,
    height: int,
) -> tuple[int, int]:
    """Convert normalized `[0.0, 1.0]` coordinates into valid official integer pixels."""
    x = int(round(float(np.clip(x_norm, 0.0, 1.0)) * max(width - 1, 0)))
    y = int(round(float(np.clip(y_norm, 0.0, 1.0)) * max(height - 1, 0)))
    return (max(0, min(width - 1, x)), max(0, min(height - 1, y)))


def pixel_to_norm(x: int, y: int, width: int, height: int) -> tuple[float, float]:
    """Convert official integer pixel coordinates to normalized `[0.0, 1.0]`."""
    xn = float(x) / max(width - 1, 1)
    yn = float(y) / max(height - 1, 1)
    return (float(np.clip(xn, 0.0, 1.0)), float(np.clip(yn, 0.0, 1.0)))


def pixel_to_norm1000(x: int, y: int, width: int, height: int) -> tuple[int, int]:
    """Convert official integer pixels to resolution-invariant `[0, 1000]` grid integers."""
    xn, yn = pixel_to_norm(x, y, width, height)
    return (int(round(xn * 1000.0)), int(round(yn * 1000.0)))


def norm1000_to_pixel(x_1000: int | float, y_1000: int | float, width: int, height: int) -> tuple[int, int]:
    """Project resolution-invariant `[0, 1000]` coordinates onto a game's exact viewport."""
    return norm_to_pixel(float(x_1000) / 1000.0, float(y_1000) / 1000.0, width, height)


def normalize_action_sequence_coords(
    steps: Sequence[dict[str, Any]],
    viewport: tuple[int, int],
) -> list[dict[str, Any]]:
    """Convert raw pixel `(x, y)` inside official `sequence` steps to `[0, 1000]` grid coords."""
    vw, vh = viewport
    out: list[dict[str, Any]] = []
    for step in steps:
        copy = dict(step)
        if "x" in copy and "y" in copy and copy["x"] is not None and copy["y"] is not None:
            nx, ny = pixel_to_norm1000(int(copy["x"]), int(copy["y"]), vw, vh)
            copy["x"] = nx
            copy["y"] = ny
        out.append(copy)
    return out


def denormalize_action_sequence_coords(
    steps: Sequence[dict[str, Any]],
    viewport: tuple[int, int],
) -> list[dict[str, Any]]:
    """Convert `[0, 1000]` model-predicted coords inside `sequence` steps into viewport pixels."""
    vw, vh = viewport
    out: list[dict[str, Any]] = []
    for step in steps:
        copy = dict(step)
        if "x" in copy and "y" in copy and copy["x"] is not None and copy["y"] is not None:
            px, py = norm1000_to_pixel(copy["x"], copy["y"], vw, vh)
            copy["x"] = px
            copy["y"] = py
        out.append(copy)
    return out


def make_motion_strip_jpeg(
    frames_bytes: Sequence[bytes],
    *,
    max_frames: int = 2,
    tile_width: int = 512,
    quality: int = 85,
) -> bytes:
    """Stitch recent frames side-by-side (`[I_{t-1} | I_t]`) into one motion-aware JPEG.

    Preserves single-image schema compatibility (Adaption AutoScientist + fast S1
    single-pass encoding) while giving VLMs explicit velocity & motion direction.
    """
    selected = [fb for fb in frames_bytes[-max(1, max_frames) :] if fb]
    if not selected:
        return encode_rgb_to_image_bytes(np.zeros((64, 64, 3), dtype=np.uint8), quality=quality)
    if len(selected) == 1:
        arr = decode_image_bytes_to_rgb(selected[0])
        return encode_rgb_to_image_bytes(arr, quality=quality)
    try:
        from PIL import Image

        pil_imgs: list[Image.Image] = []
        for fb in selected:
            im = Image.open(io.BytesIO(fb)).convert("RGB")
            if tile_width > 0 and im.width > tile_width:
                scale = tile_width / float(im.width)
                im = im.resize((tile_width, max(1, int(round(im.height * scale)))), Image.Resampling.BILINEAR)
            pil_imgs.append(im)
        max_h = max(im.height for im in pil_imgs)
        divider = 2
        total_w = sum(im.width for im in pil_imgs) + divider * (len(pil_imgs) - 1)
        canvas = Image.new("RGB", (total_w, max_h), color=(48, 56, 70))
        x = 0
        for im in pil_imgs:
            canvas.paste(im, (x, 0))
            x += im.width + divider
        buf = io.BytesIO()
        canvas.save(buf, format="JPEG", quality=quality)
        return buf.getvalue()
    except ImportError:
        arrs = [decode_image_bytes_to_rgb(fb) for fb in selected]
        h = min(a.shape[0] for a in arrs)
        cropped = [a[:h, :, :] for a in arrs]
        stitched = np.concatenate(cropped, axis=1)
        return encode_rgb_to_image_bytes(stitched, quality=quality)


# ---------------------------------------------------------------------------
# Official GGA v1.3 Action Builders & Validators
# ---------------------------------------------------------------------------


def make_sequence_step(
    *,
    keys: Sequence[str] = (),
    buttons: Sequence[str] = (),
    x: int | None = None,
    y: int | None = None,
    duration_ms: int | None = None,
    duration_frames: int | None = None,
) -> dict[str, Any]:
    """Construct one valid complete-state step for official `Action('sequence', ...)`."""
    if (duration_ms is None) == (duration_frames is None):
        raise ValueError("Provide exactly one of duration_ms or duration_frames.")
    if (x is None) != (y is None):
        raise ValueError("x and y must be provided together or omitted together.")

    step: dict[str, Any] = {}
    if keys:
        deduped = list(dict.fromkeys(normalize_key(k) for k in keys))[:MAX_KEYS]
        step["keys"] = deduped
    if buttons:
        step["buttons"] = list(dict.fromkeys(str(b) for b in buttons))
    if x is not None and y is not None:
        step["x"] = int(x)
        step["y"] = int(y)
    if duration_ms is not None:
        step["duration_ms"] = int(duration_ms)
    else:
        assert duration_frames is not None
        step["duration_frames"] = int(duration_frames)
    return step


def make_release_step() -> dict[str, Any]:
    """Zero-duration empty step releasing all keys/buttons at the end of a `sequence`."""
    return {"keys": [], "buttons": [], "duration_ms": 0}


def make_sequence_action(
    steps: Sequence[dict[str, Any]],
    *,
    append_release: bool = False,
    meta: dict[str, Any] | None = None,
) -> Action:
    """Build an official `Action('sequence', {'steps': [...]})` capped at `MAX_STEPS` (200)."""
    built = list(steps)
    if append_release and len(built) < MAX_STEPS:
        built.append(make_release_step())
    built = built[:MAX_STEPS]
    if not built:
        return Action("skip", {}, meta or {})
    return Action("sequence", {"steps": built}, sanitize_json_dict(meta or {}))


def make_click_norm(
    x_norm: float,
    y_norm: float,
    obs: Observation,
    *,
    button: str = "left",
    meta: dict[str, Any] | None = None,
) -> Action:
    """Build an official `click` action from normalized `[0, 1]` coordinates."""
    w, h = viewport_of(obs)
    px, py = norm_to_pixel(x_norm, y_norm, w, h)
    params: dict[str, Any] = {"x": px, "y": py}
    if button != "left":
        params["button"] = button
    return Action("click", params, sanitize_json_dict(meta or {}))


def make_press_key(
    key: str,
    *,
    hold_ms: int = 100,
    meta: dict[str, Any] | None = None,
) -> Action:
    return Action(
        "press_key",
        {"key": normalize_key(key), "hold_ms": int(hold_ms)},
        sanitize_json_dict(meta or {}),
    )


def sanitize_json_dict(data: dict[str, Any]) -> dict[str, Any]:
    """Ensure string keys and plain JSON values required by Hearth's gRPC relay."""
    clean = {str(k): _plain_json(v) for k, v in data.items()}
    return json.loads(json.dumps(clean))


def _plain_json(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, dict):
        return {str(k): _plain_json(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain_json(v) for v in value]
    return str(value)


def validate_official_action(
    action: Action,
    obs: Observation,
    tools: list[ToolSpec] | None = None,
) -> Action:
    """Validate `action` against the REAL official `gga.protocol.validate()` + JSON relay check."""
    w, h = viewport_of(obs, tools)
    checked_params = validate(action.tool, action.params, w, h)
    clean_meta = sanitize_json_dict(action.meta or {})
    # Round-trip JSON check matching `gga_inference_server._action_reply`
    json.dumps({"tool": str(action.tool), "params": checked_params, "meta": clean_meta})
    return Action(tool=str(action.tool), params=checked_params, meta=clean_meta)
