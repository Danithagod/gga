"""Zero-training visual prompting overlays, contact sheets & <1 ms frame perception helpers.

Implements the highest-ROI visual prompting findings from Track 14 & Track 11:
- **Decoupled Grounding (`Clicking the Past`, arXiv:2612.33907):** System 1 Actor receives
  ONLY the single latest frame (never multi-frame history stacks that collapse click
  accuracy 85% -> 9%). Motion & click-retry cues are encoded directly onto that single frame.
- **Coordinate Ruler + Faint Grid (`Lost in the Grid`, arXiv:2611.34152 & `Grid-Augmented
  Vision`, arXiv:2411.18270):** Draws a subtle 10x10 black grid (`alpha=0.3`) and interior
  `100..900` border tick labels directly on the exact image extents (zero padding offset,
  exact 1:1 `[0..1000]` mapping).
- **Single-Frame Motion Trails (`Motion-as-Prompt`, arXiv:2608.11655):** Pure NumPy/Pillow
  block-motion tracker across `frames[-4:]` rendering concise arrows/trails for moving
  foreground objects with zero extra visual tokens.
- **Visual Servoing Retry Crosshair (`PrecisionCUA`, arXiv:2604.13019):** Draws a crisp red
  crosshair at the previous click `C_{t-1}` when pixels stagnate after a click.
- **White-Gutter Labeled Contact Sheet (`HRScene`, arXiv:2504.18406v2):** Builds a 2x2
  white-gutter composite with explicit `[1] t=-6.0s ... [4] NOW` headers for System 2 Coach.
- **64-bit Playfield dHash & Changed-Pixel Fraction:** `<1 ms` loop and frozen-screen cues.
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Sequence

import numpy as np
from PIL import Image, ImageDraw, ImageFont

_TRAIL_PALETTE: tuple[tuple[int, int, int], ...] = (
    (0, 230, 255),   # cyan
    (255, 210, 0),   # amber
    (80, 255, 140),  # lime
    (255, 95, 190),  # magenta
)


@lru_cache(maxsize=8)
def _overlay_font(size: int = 11) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    win_fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    linux_dirs = [
        Path("/usr/share/fonts/truetype/dejavu"),
        Path("/usr/share/fonts/truetype/liberation"),
    ]
    for name in ("consolab.ttf", "consola.ttf", "DejaVuSansMono-Bold.ttf", "arialbd.ttf"):
        for base in (None, win_fonts, *linux_dirs):
            path = name if base is None else str(base / name)
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def render_coordinate_ruler_overlay(
    rgb: np.ndarray,
    *,
    grid_alpha: float = 0.30,
    divisions: int = 10,
    show_labels: bool = True,
) -> np.ndarray:
    """Overlay a faint `10x10` `[0..1000]` grid (`alpha=0.3`) and interior border ruler ticks.

    Draws strictly inside the original `(H, W)` bounds so normalized `[0..1000]` coordinates
    stay 1:1 aligned with the game's real viewport (zero border padding shift).
    """
    arr = np.asarray(rgb, dtype=np.uint8)
    h, w = arr.shape[:2]
    if h < 32 or w < 32 or divisions < 2:
        return arr.copy()

    alpha = float(np.clip(grid_alpha, 0.05, 0.85))
    out = arr.astype(np.float32)

    # Blend crisp 1-px black lines at exact 100..900 grid positions (fast vectorized NumPy)
    xs = [int(round(i * (w - 1) / divisions)) for i in range(1, divisions)]
    ys = [int(round(i * (h - 1) / divisions)) for i in range(1, divisions)]
    keep = 1.0 - alpha
    for x in xs:
        out[:, x, :] *= keep
    for y in ys:
        out[y, :, :] *= keep

    # Add a ultra-subtle light hairline 1 px beside each dark line at 0.12 alpha so lines
    # stay legible on both pitch-black space arenas AND bright white paper themes.
    bright_keep = 0.88
    bright_add = 255.0 * 0.12
    for x in xs:
        if x + 1 < w:
            out[:, x + 1, :] = out[:, x + 1, :] * bright_keep + bright_add
    for y in ys:
        if y + 1 < h:
            out[y + 1, :, :] = out[y + 1, :, :] * bright_keep + bright_add

    img = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), mode="RGB")
    if not show_labels:
        return np.asarray(img, dtype=np.uint8)

    draw = ImageDraw.Draw(img, "RGBA")
    font = _overlay_font(10 if min(w, h) < 420 else 11)
    step_val = int(round(1000 / divisions))

    # Top horizontal axis ticks: 100, 200, ..., 900
    for idx, x in enumerate(xs, start=1):
        lbl = str(idx * step_val)
        tw = int(draw.textlength(lbl, font=font))
        bx = max(2, min(w - tw - 4, x - tw // 2 - 2))
        draw.rectangle([(bx, 1), (bx + tw + 4, 13)], fill=(10, 12, 16, 175))
        draw.text((bx + 2, 1), lbl, fill=(245, 248, 255, 235), font=font)

    # Left vertical axis ticks: 100, 200, ..., 900
    for idx, y in enumerate(ys, start=1):
        lbl = str(idx * step_val)
        tw = int(draw.textlength(lbl, font=font))
        by = max(15, min(h - 14, y - 6))
        draw.rectangle([(1, by), (tw + 5, by + 12)], fill=(10, 12, 16, 175))
        draw.text((3, by), lbl, fill=(245, 248, 255, 235), font=font)

    return np.asarray(img, dtype=np.uint8)


def _estimate_motion_tracks(
    frames_rgb: Sequence[np.ndarray],
    *,
    grid_n: int = 20,
    min_disp_frac: float = 0.03,
    max_points: int = 12,
) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """Fast `<2 ms` coarse patch-motion vectors `[(prev_norm_xy, curr_norm_xy), ...]`."""
    if len(frames_rgb) < 2:
        return []
    prev = np.asarray(frames_rgb[-2], dtype=np.uint8)
    curr = np.asarray(frames_rgb[-1], dtype=np.uint8)
    if prev.shape != curr.shape or prev.ndim != 3:
        return []
    h, w = curr.shape[:2]
    if h < 40 or w < 40:
        return []

    # Downsample to small luminance grid for fast motion detection
    gh = min(grid_n, max(8, h // 16))
    gw = min(grid_n, max(8, w // 16))
    p_small = np.asarray(
        Image.fromarray(prev, mode="RGB").resize((gw, gh), Image.Resampling.BILINEAR).convert("L"),
        dtype=np.float32,
    )
    c_small = np.asarray(
        Image.fromarray(curr, mode="RGB").resize((gw, gh), Image.Resampling.BILINEAR).convert("L"),
        dtype=np.float32,
    )

    diff = np.abs(c_small - p_small)
    # Ignore full-screen camera cuts / scene transitions (>45% changed cells)
    active_mask = diff > 18.0
    active_frac = float(active_mask.mean())
    if active_frac < 0.004 or active_frac > 0.45:
        return []

    # Find highest-change cells in current frame and match their best-origin neighbor in prev frame
    ys, xs = np.where(active_mask)
    if len(xs) == 0:
        return []
    scores = diff[ys, xs]
    order = np.argsort(-scores)[: max_points * 3]

    radius = max(2, int(round(max(gw, gh) * 0.22)))
    min_cells = max(0.8, min_disp_frac * max(gw, gh))
    vectors: list[tuple[float, tuple[float, float], tuple[float, float]]] = []
    used_curr: list[tuple[int, int]] = []

    for idx in order:
        cy, cx = int(ys[idx]), int(xs[idx])
        # Non-maximum suppression so trails don't pile on one sprite
        if any(abs(cy - uy) <= 1 and abs(cx - ux) <= 1 for uy, ux in used_curr):
            continue
        c_val = c_small[cy, cx]
        y0, y1 = max(0, cy - radius), min(gh, cy + radius + 1)
        x0, x1 = max(0, cx - radius), min(gw, cx + radius + 1)
        patch_p = p_small[y0:y1, x0:x1]
        patch_diff = diff[y0:y1, x0:x1]
        # Candidate origin must have changed in prev (something left that cell) and match brightness
        cand_mask = patch_diff > 14.0
        if not cand_mask.any():
            continue
        cost = np.abs(patch_p - c_val) + np.where(cand_mask, 0.0, 1e6)
        # Avoid zero-displacement self-match
        cost[cy - y0, cx - x0] = 1e6
        best_flat = int(np.argmin(cost))
        best_cost = float(cost.ravel()[best_flat])
        if best_cost > 32.0:
            continue
        by_rel, bx_rel = divmod(best_flat, x1 - x0)
        py, px = y0 + by_rel, x0 + bx_rel
        disp = float(np.hypot(cx - px, cy - py))
        if disp < min_cells:
            continue
        used_curr.append((cy, cx))
        p_norm = ((px + 0.5) / gw, (py + 0.5) / gh)
        c_norm = ((cx + 0.5) / gw, (cy + 0.5) / gh)
        vectors.append((disp * float(scores[idx]), p_norm, c_norm))
        if len(vectors) >= max_points:
            break

    vectors.sort(key=lambda item: -item[0])
    return [(p_xy, c_xy) for _, p_xy, c_xy in vectors[:max_points]]


def render_motion_trails_overlay(
    frames_rgb: Sequence[np.ndarray],
    *,
    min_disp_frac: float = 0.03,
    max_points: int = 12,
) -> np.ndarray:
    """Draw concise moving-object motion arrows onto the latest frame (`Motion-as-Prompt`)."""
    if not frames_rgb:
        raise ValueError("frames_rgb must be non-empty")
    curr = np.asarray(frames_rgb[-1], dtype=np.uint8)
    tracks = _estimate_motion_tracks(
        frames_rgb, min_disp_frac=min_disp_frac, max_points=max_points
    )
    if not tracks:
        return curr.copy()

    h, w = curr.shape[:2]
    img = Image.fromarray(curr, mode="RGB")
    draw = ImageDraw.Draw(img, "RGBA")
    for idx, ((px_n, py_n), (cx_n, cy_n)) in enumerate(tracks):
        col = _TRAIL_PALETTE[idx % len(_TRAIL_PALETTE)]
        x0, y0 = int(round(px_n * (w - 1))), int(round(py_n * (h - 1)))
        x1, y1 = int(round(cx_n * (w - 1))), int(round(cy_n * (h - 1)))
        draw.line([(x0, y0), (x1, y1)], fill=(*col, 210), width=2)
        draw.ellipse([(x0 - 2, y0 - 2), (x0 + 2, y0 + 2)], fill=(*col, 150))
        draw.ellipse([(x1 - 4, y1 - 4), (x1 + 4, y1 + 4)], fill=(*col, 240), outline=(10, 12, 16, 220))
    return np.asarray(img, dtype=np.uint8)


def render_retry_crosshair(
    rgb: np.ndarray,
    last_click_norm1000: tuple[float, float] | list[float],
    *,
    label: str = "",
) -> np.ndarray:
    """Draw a clean, minimal retry ring at `last_click_norm1000` (`PrecisionCUA`)."""
    arr = np.asarray(rgb, dtype=np.uint8)
    h, w = arr.shape[:2]
    if h < 16 or w < 16:
        return arr.copy()
    x_raw, y_raw = float(last_click_norm1000[0]), float(last_click_norm1000[1])
    nx = x_raw / 1000.0 if x_raw > 1.0 or y_raw > 1.0 else x_raw
    ny = y_raw / 1000.0 if x_raw > 1.0 or y_raw > 1.0 else y_raw
    cx = int(round(max(0.0, min(1.0, nx)) * (w - 1)))
    cy = int(round(max(0.0, min(1.0, ny)) * (h - 1)))

    img = Image.fromarray(arr, mode="RGB")
    draw = ImageDraw.Draw(img, "RGBA")
    r = 10
    draw.ellipse([(cx - r, cy - r), (cx + r, cy + r)], outline=(255, 55, 70, 235), width=2)
    draw.line([(cx - r - 4, cy), (cx + r + 4, cy)], fill=(255, 55, 70, 225), width=2)
    draw.line([(cx, cy - r - 4), (cx, cy + r + 4)], fill=(255, 55, 70, 225), width=2)
    if label:
        font = _overlay_font(10)
        tag = f"{label} ({int(round(nx * 1000))},{int(round(ny * 1000))})"
        tw = int(draw.textlength(tag, font=font)) + 6
        bx = cx - tw - 8 if cx > w - tw - 20 else cx + 10
        by = max(14, min(h - 16, cy - 12))
        draw.rectangle([(bx, by), (bx + tw, by + 13)], fill=(140, 18, 28, 215))
        draw.text((bx + 3, by + 1), tag, fill=(255, 240, 242, 250), font=font)
    return np.asarray(img, dtype=np.uint8)


def find_salient_click_snap(
    rgb: np.ndarray,
    nx_1000: float,
    ny_1000: float,
    *,
    radius_1000: int = 85,
    tried_1000: Sequence[tuple[float, float]] = (),
) -> tuple[int, int] | None:
    """Pure-RGB visual servoing snap: find nearest salient high-contrast patch center around a missed click."""
    arr = np.asarray(rgb, dtype=np.uint8)
    h, w = arr.shape[:2]
    if h < 24 or w < 24:
        return None
    cx = int(round(max(0.0, min(1000.0, float(nx_1000))) * (w - 1) / 1000.0))
    cy = int(round(max(0.0, min(1000.0, float(ny_1000))) * (h - 1) / 1000.0))
    rx = max(8, int(round(radius_1000 * w / 1000.0)))
    ry = max(8, int(round(radius_1000 * h / 1000.0)))
    x0, x1 = max(0, cx - rx), min(w, cx + rx)
    y0, y1 = max(0, cy - ry), min(h, cy + ry)
    patch = arr[y0:y1, x0:x1].astype(np.float32)
    if patch.shape[0] < 6 or patch.shape[1] < 6:
        return None
    border = np.concatenate([patch[0, :], patch[-1, :], patch[:, 0], patch[:, -1]], axis=0)
    bg = np.median(border, axis=0)
    dist = np.abs(patch - bg).mean(axis=2)
    sat = patch.max(axis=2) - patch.min(axis=2)
    score = dist + 0.5 * sat
    thresh = max(35.0, float(np.percentile(score, 85)))
    mask = score >= thresh
    if int(mask.sum()) < 25:
        return None
    ys, xs = np.where(mask)
    wgt = score[mask]
    tx = (x0 + float(np.average(xs, weights=wgt))) * 1000.0 / max(w - 1, 1)
    ty = (y0 + float(np.average(ys, weights=wgt))) * 1000.0 / max(h - 1, 1)
    if float(np.hypot(tx - nx_1000, ty - ny_1000)) < 12.0:
        return None
    for ox, oy in tried_1000:
        if float(np.hypot(tx - ox, ty - oy)) < 14.0:
            return None
    return (max(0, min(1000, int(round(tx)))), max(0, min(1000, int(round(ty)))))


def render_labeled_contact_sheet(
    frames_with_labels: Sequence[tuple[np.ndarray, str]],
    *,
    gutter_px: int = 12,
    tile_width: int = 480,
) -> np.ndarray:
    """Build a crisp white-gutter labeled 2x2 (or 1xN) contact sheet for System 2 Coach (`HRScene`)."""
    if not frames_with_labels:
        raise ValueError("frames_with_labels must be non-empty")
    items = list(frames_with_labels[-4:])
    first_rgb = np.asarray(items[0][0], dtype=np.uint8)
    h0, w0 = first_rgb.shape[:2]
    tw = max(160, int(tile_width))
    th = max(120, min(420, int(round(tw * (h0 / max(1, w0))))))
    hdr_h = 22
    g = max(4, int(gutter_px))

    cols = 2 if len(items) >= 2 else 1
    rows = 2 if len(items) >= 3 else 1
    out_w = cols * tw + (cols + 1) * g
    out_h = rows * (th + hdr_h) + (rows + 1) * g

    sheet = Image.new("RGB", (out_w, out_h), (246, 248, 252))
    draw = ImageDraw.Draw(sheet)
    font = _overlay_font(12)

    for idx, (frame_rgb, label) in enumerate(items):
        r, c = divmod(idx, cols)
        x0 = g + c * (tw + g)
        y0 = g + r * (th + hdr_h + g)
        draw.rectangle([(x0, y0), (x0 + tw, y0 + hdr_h)], fill=(18, 22, 30))
        draw.text((x0 + 8, y0 + 4), str(label)[:48], fill=(248, 250, 252), font=font)
        im = Image.fromarray(np.asarray(frame_rgb, dtype=np.uint8), mode="RGB").resize(
            (tw, th), Image.Resampling.BILINEAR
        )
        sheet.paste(im, (x0, y0 + hdr_h))

    return np.asarray(sheet, dtype=np.uint8)


def compute_changed_pixel_fraction(
    prev_rgb: np.ndarray,
    curr_rgb: np.ndarray,
    *,
    pixel_threshold: float = 12.0,
    stride: int = 8,
) -> float:
    """Return fraction `[0..1]` of sampled pixels whose RGB mean diff exceeds `pixel_threshold`."""
    if prev_rgb.shape != curr_rgb.shape or prev_rgb.ndim != 3:
        return 1.0
    p = prev_rgb[::stride, ::stride, :].astype(np.float32)
    c = curr_rgb[::stride, ::stride, :].astype(np.float32)
    return float((np.abs(c - p).mean(axis=-1) > pixel_threshold).mean())


def compute_playfield_dhash(rgb: np.ndarray, *, crop_margin: float = 0.08) -> int:
    """Compute a `<0.5 ms` 64-bit difference hash of the interior playfield (ignoring HUD strips)."""
    arr = np.asarray(rgb, dtype=np.uint8)
    h, w = arr.shape[:2]
    y0 = int(round(h * crop_margin))
    y1 = max(y0 + 8, int(round(h * (1.0 - crop_margin))))
    crop = arr[y0:y1, :, :] if h >= 32 else arr
    small = np.asarray(
        Image.fromarray(crop, mode="RGB").convert("L").resize((9, 8), Image.Resampling.BILINEAR),
        dtype=np.int16,
    )
    diff = small[:, 1:] > small[:, :-1]
    bits = diff.ravel()
    val = 0
    for b in bits:
        val = (val << 1) | int(bool(b))
    return val


def hamming_distance_64(a: int, b: int) -> int:
    return int((a ^ b).bit_count())
