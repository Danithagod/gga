"""Tier-0 `<5 ms` CPU visual perception primitives (`CtlTracker`) for 20 Hz Python controllers.

Implements Track 13 (`See, Symbolize, Act` + `observe_marks.py`) in pure NumPy/Pillow
with zero OpenCV runtime dependency:
- `s.blobs(...)` / `s.find(color)`: HUD-masked connected-component blob extractor in
  normalized `[0..1000]` coordinates with nearest-neighbor frame-to-frame velocity `(vx, vy)`.
- `s.me()`: Action-response ego discovery & tracking (identifies which foreground blob
  responded to the commanded directional key during opening moves, then tracks smoothly).
- `s.moving(min_speed)`: Moving entities with 1-tick linear extrapolation `(pred_x, pred_y)`.
- `s.buttons()`: High-contrast rectangular menu/overlay button candidates.
- `s.hud_changed()`: Zero-OCR score/HUD heartbeat (purely pixel-derived, 100% GGA-legal).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
from PIL import Image

from gga_core.visual_prompts import compute_changed_pixel_fraction

_NAMED_COLORS: dict[str, tuple[tuple[int, int, int], tuple[int, int, int]]] = {
    "red": ((165, 0, 0), (255, 95, 95)),
    "green": ((0, 155, 0), (110, 255, 115)),
    "blue": ((0, 60, 165), (110, 165, 255)),
    "cyan": ((0, 165, 175), (130, 255, 255)),
    "yellow": ((180, 165, 0), (255, 255, 115)),
    "gold": ((180, 145, 0), (255, 225, 95)),
    "orange": ((195, 90, 0), (255, 175, 85)),
    "purple": ((125, 0, 150), (245, 125, 255)),
    "magenta": ((175, 0, 140), (255, 120, 240)),
    "white": ((215, 215, 215), (255, 255, 255)),
}

_KEY_DIRS: dict[str, tuple[float, float]] = {
    "ArrowRight": (1.0, 0.0),
    "d": (1.0, 0.0),
    "D": (1.0, 0.0),
    "ArrowLeft": (-1.0, 0.0),
    "a": (-1.0, 0.0),
    "A": (-1.0, 0.0),
    "ArrowDown": (0.0, 1.0),
    "s": (0.0, 1.0),
    "S": (0.0, 1.0),
    "ArrowUp": (0.0, -1.0),
    "w": (0.0, -1.0),
    "W": (0.0, -1.0),
}


@dataclass(frozen=True)
class Blob:
    """One detected foreground visual object in `[0..1000]` normalized coordinates."""

    x: float
    y: float
    w: float
    h: float
    area: int
    rgb: tuple[int, int, int]
    vx: float = 0.0
    vy: float = 0.0

    @property
    def speed(self) -> float:
        return float(np.hypot(self.vx, self.vy))

    @property
    def pred_x(self) -> float:
        return float(np.clip(self.x + self.vx, 0.0, 1000.0))

    @property
    def pred_y(self) -> float:
        return float(np.clip(self.y + self.vy, 0.0, 1000.0))

    def to_dict(self) -> dict[str, Any]:
        return {
            "x": round(self.x, 1),
            "y": round(self.y, 1),
            "w": round(self.w, 1),
            "h": round(self.h, 1),
            "area": self.area,
            "rgb": list(self.rgb),
            "vx": round(self.vx, 1),
            "vy": round(self.vy, 1),
            "pred_x": round(self.pred_x, 1),
            "pred_y": round(self.pred_y, 1),
        }


def _connected_blobs_from_mask(
    mask: np.ndarray,
    rgb_small: np.ndarray,
    *,
    min_cells: int = 2,
    max_blobs: int = 24,
) -> list[Blob]:
    """Fast pure-Python BFS on a small (`~120x80`) boolean foreground mask (`<2 ms`)."""
    gh, gw = mask.shape
    ys_all, xs_all = np.where(mask)
    if len(xs_all) == 0:
        return []
    # Skip if mask covers almost the entire screen (background inversion)
    if len(xs_all) > int(0.65 * gh * gw):
        return []

    visited = np.zeros((gh, gw), dtype=np.bool_)
    raw_blobs: list[Blob] = []
    # Cap seed scans for worst-case <3 ms runtime
    for start_y, start_x in zip(ys_all.tolist(), xs_all.tolist()):
        if visited[start_y, start_x]:
            continue
        stack = [(start_y, start_x)]
        visited[start_y, start_x] = True
        min_x = max_x = start_x
        min_y = max_y = start_y
        sum_x = 0
        sum_y = 0
        r_sum = g_sum = b_sum = 0
        cnt = 0
        while stack:
            cy, cx = stack.pop()
            cnt += 1
            sum_x += cx
            sum_y += cy
            px = rgb_small[cy, cx]
            r_sum += int(px[0])
            g_sum += int(px[1])
            b_sum += int(px[2])
            if cx < min_x:
                min_x = cx
            if cx > max_x:
                max_x = cx
            if cy < min_y:
                min_y = cy
            if cy > max_y:
                max_y = cy
            for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                if 0 <= ny < gh and 0 <= nx < gw and mask[ny, nx] and not visited[ny, nx]:
                    visited[ny, nx] = True
                    stack.append((ny, nx))
        if cnt < min_cells:
            continue
        cx_n = ((sum_x / cnt) + 0.5) * (1000.0 / gw)
        cy_n = ((sum_y / cnt) + 0.5) * (1000.0 / gh)
        bw_n = (max_x - min_x + 1) * (1000.0 / gw)
        bh_n = (max_y - min_y + 1) * (1000.0 / gh)
        raw_blobs.append(
            Blob(
                x=float(cx_n),
                y=float(cy_n),
                w=float(bw_n),
                h=float(bh_n),
                area=cnt,
                rgb=(r_sum // cnt, g_sum // cnt, b_sum // cnt),
            )
        )
        if len(raw_blobs) >= max_blobs * 2:
            break

    raw_blobs.sort(key=lambda b: -b.area)
    return raw_blobs[:max_blobs]


class CtlTracker:
    """Persistent `<5 ms` CPU visual perception helper exposed as `s` to Tier-0 controllers."""

    def __init__(self, *, grid_w: int = 120, grid_h: int = 75, hud_top_frac: float = 0.08, hud_bot_frac: float = 0.06) -> None:
        self.grid_w = max(40, int(grid_w))
        self.grid_h = max(30, int(grid_h))
        self.hud_top_frac = float(hud_top_frac)
        self.hud_bot_frac = float(hud_bot_frac)

        self.width: int = 1600
        self.height: int = 1000
        self.tick: int = 0
        self.elapsed_s: float = 0.0
        self.remaining_s: float = 600.0

        self._prev_rgb: np.ndarray | None = None
        self._curr_rgb: np.ndarray | None = None
        self._prev_small: np.ndarray | None = None
        self._curr_small: np.ndarray | None = None
        self._prev_blobs: list[Blob] = []
        self._curr_blobs: list[Blob] = []
        self._ego_blob: Blob | None = None
        self._ego_rgb_signature: tuple[int, int, int] | None = None
        self._hud_changed_flag: bool = False
        self._playfield_changed: float = 0.0

    def reset(self) -> None:
        self.tick = 0
        self.elapsed_s = 0.0
        self.remaining_s = 600.0
        self._prev_rgb = None
        self._curr_rgb = None
        self._prev_small = None
        self._curr_small = None
        self._prev_blobs = []
        self._curr_blobs = []
        self._ego_blob = None
        self._ego_rgb_signature = None
        self._hud_changed_flag = False
        self._playfield_changed = 0.0

    def update(
        self,
        frame_rgb: np.ndarray,
        *,
        viewport: tuple[int, int],
        elapsed_s: float = 0.0,
        remaining_s: float = 600.0,
        last_keys: list[str] | tuple[str, ...] = (),
    ) -> None:
        """Process one new frame in `<5 ms` CPU (HUD diff + blob tracking + ego discovery)."""
        arr = np.asarray(frame_rgb, dtype=np.uint8)
        self.width, self.height = int(viewport[0]), int(viewport[1])
        self.tick += 1
        self.elapsed_s = float(elapsed_s)
        self.remaining_s = float(remaining_s)

        small = np.asarray(
            Image.fromarray(arr, mode="RGB").resize((self.grid_w, self.grid_h), Image.Resampling.BILINEAR),
            dtype=np.uint8,
        )

        # Zero-OCR HUD heartbeat & playfield motion delta
        h = arr.shape[0]
        top_cut = max(4, int(round(h * self.hud_top_frac)))
        bot_cut = max(top_cut + 8, int(round(h * (1.0 - self.hud_bot_frac))))
        if self._curr_rgb is not None and self._curr_rgb.shape == arr.shape:
            hud_top_diff = compute_changed_pixel_fraction(self._curr_rgb[:top_cut], arr[:top_cut], stride=4)
            hud_bot_diff = compute_changed_pixel_fraction(self._curr_rgb[bot_cut:], arr[bot_cut:], stride=4) if bot_cut < h else 0.0
            self._hud_changed_flag = (hud_top_diff >= 0.0025) or (hud_bot_diff >= 0.0025)
            self._playfield_changed = compute_changed_pixel_fraction(
                self._curr_rgb[top_cut:bot_cut], arr[top_cut:bot_cut], stride=6
            )
        else:
            self._hud_changed_flag = False
            self._playfield_changed = 1.0

        # Estimate dominant background RGB via median of downsampled playfield
        gt0 = max(1, int(round(self.grid_h * self.hud_top_frac)))
        gt1 = max(gt0 + 4, int(round(self.grid_h * (1.0 - self.hud_bot_frac))))
        play_small = small[gt0:gt1, :, :]
        bg_rgb = np.median(play_small.reshape(-1, 3), axis=0).astype(np.float32)

        # Foreground mask: pixels deviating cleanly from median playfield background (HUD masked out)
        dist = np.abs(small.astype(np.float32) - bg_rgb).mean(axis=-1)
        fg_mask = dist > 28.0
        fg_mask[:gt0, :] = False
        fg_mask[gt1:, :] = False

        detected = _connected_blobs_from_mask(fg_mask, small, min_cells=2, max_blobs=24)

        # Nearest-neighbor velocity matching against previous frame's blobs
        matched: list[Blob] = []
        used_prev: set[int] = set()
        for b in detected:
            best_idx = -1
            best_cost = 180.0
            for idx, pb in enumerate(self._curr_blobs):
                if idx in used_prev:
                    continue
                d_pos = float(np.hypot(b.x - pb.x, b.y - pb.y))
                d_col = sum(abs(b.rgb[c] - pb.rgb[c]) for c in range(3)) / 3.0
                cost = d_pos + 0.35 * d_col
                if cost < best_cost:
                    best_cost = cost
                    best_idx = idx
            if best_idx >= 0:
                used_prev.add(best_idx)
                pb = self._curr_blobs[best_idx]
                matched.append(
                    Blob(
                        x=b.x, y=b.y, w=b.w, h=b.h, area=b.area, rgb=b.rgb,
                        vx=b.x - pb.x, vy=b.y - pb.y,
                    )
                )
            else:
                matched.append(b)

        self._prev_rgb = self._curr_rgb
        self._curr_rgb = arr
        self._prev_small = self._curr_small
        self._curr_small = small
        self._prev_blobs = self._curr_blobs
        self._curr_blobs = matched

        # Update action-response ego tracker (`s.me()`)
        self._update_ego(last_keys)

    def _update_ego(self, last_keys: list[str] | tuple[str, ...]) -> None:
        cmd_dx = 0.0
        cmd_dy = 0.0
        for k in last_keys:
            if k in _KEY_DIRS:
                dx, dy = _KEY_DIRS[k]
                cmd_dx += dx
                cmd_dy += dy

        # Action-response discovery when ego isn't locked yet (or verify alignment)
        if (cmd_dx != 0.0 or cmd_dy != 0.0) and self._curr_blobs:
            best_blob: Blob | None = None
            best_dot = 4.0  # require real motion along commanded direction
            for b in self._curr_blobs:
                dot = b.vx * cmd_dx + b.vy * cmd_dy
                if dot > best_dot:
                    best_dot = dot
                    best_blob = b
            if best_blob is not None:
                self._ego_blob = best_blob
                self._ego_rgb_signature = best_blob.rgb
                return

        # Track existing ego signature across frames
        if self._ego_blob is not None and self._curr_blobs:
            best_b: Blob | None = None
            best_score = 220.0
            for b in self._curr_blobs:
                d_pos = float(np.hypot(b.x - self._ego_blob.pred_x, b.y - self._ego_blob.pred_y))
                d_col = (
                    sum(abs(b.rgb[c] - self._ego_rgb_signature[c]) for c in range(3)) / 3.0
                    if self._ego_rgb_signature
                    else 0.0
                )
                score = d_pos + 0.5 * d_col
                if score < best_score:
                    best_score = score
                    best_b = b
            if best_b is not None:
                self._ego_blob = best_b

    # ── Safe Read-Only Controller API (`s.*`) ─────────────────────────────

    def me(self) -> dict[str, Any] | None:
        """Return tracked player ego dict `{x, y, vx, vy, ...}` in `[0..1000]`, or `None`."""
        return self._ego_blob.to_dict() if self._ego_blob is not None else None

    def blobs(self, *, min_area: int = 2, max_blobs: int = 20) -> list[dict[str, Any]]:
        """Return detected foreground playfield blobs in `[0..1000]` coords."""
        return [b.to_dict() for b in self._curr_blobs if b.area >= min_area][:max_blobs]

    def find(self, color: str | tuple[tuple[int, int, int], tuple[int, int, int]], *, min_area: int = 2) -> list[dict[str, Any]]:
        """Find playfield blobs matching a named color (`'red'`, `'gold'`, `'cyan'`, ...) or `(lo_rgb, hi_rgb)`."""
        if self._curr_small is None:
            return []
        if isinstance(color, str):
            bounds = _NAMED_COLORS.get(color.strip().lower())
            if bounds is None:
                return []
            lo, hi = bounds
        else:
            lo, hi = color
        arr = self._curr_small
        mask = (
            (arr[:, :, 0] >= lo[0]) & (arr[:, :, 0] <= hi[0])
            & (arr[:, :, 1] >= lo[1]) & (arr[:, :, 1] <= hi[1])
            & (arr[:, :, 2] >= lo[2]) & (arr[:, :, 2] <= hi[2])
        )
        gt0 = max(1, int(round(self.grid_h * self.hud_top_frac)))
        gt1 = max(gt0 + 4, int(round(self.grid_h * (1.0 - self.hud_bot_frac))))
        mask[:gt0, :] = False
        mask[gt1:, :] = False
        found = _connected_blobs_from_mask(mask, arr, min_cells=min_area, max_blobs=16)
        return [b.to_dict() for b in found]

    def moving(self, min_speed: float = 6.0) -> list[dict[str, Any]]:
        """Return currently moving playfield blobs with velocity and predicted next-tick coords."""
        return [b.to_dict() for b in self._curr_blobs if b.speed >= min_speed]

    def buttons(self) -> list[dict[str, Any]]:
        """Return prominent wide rectangular UI/button candidates (e.g. centered Start/Retry banners)."""
        return [
            b.to_dict()
            for b in self._curr_blobs
            if b.w >= 90.0 and 24.0 <= b.h <= 180.0 and (b.w / max(b.h, 1.0)) >= 1.5
        ]

    def hud_changed(self) -> bool:
        """True when top/bottom HUD band pixels changed on the current frame (zero-OCR score heartbeat)."""
        return self._hud_changed_flag

    def playfield_changed_frac(self) -> float:
        """Fraction `[0..1]` of interior playfield pixels that changed since previous frame."""
        return self._playfield_changed

    def playfield_thumbnails(self) -> tuple[np.ndarray | None, np.ndarray | None]:
        """Return `(prev_small, curr_small)` downsampled playfield thumbnails for APC flash tracking."""
        gt0 = max(1, int(round(self.grid_h * self.hud_top_frac)))
        gt1 = max(gt0 + 4, int(round(self.grid_h * (1.0 - self.hud_bot_frac))))
        prev_t = self._prev_small[gt0:gt1, :, :] if self._prev_small is not None else None
        curr_t = self._curr_small[gt0:gt1, :, :] if self._curr_small is not None else None
        return prev_t, curr_t


class SafeTrackerProxy:
    """Strict read-only proxy passed to sandboxed controller code (no private attributes)."""

    __slots__ = ("_t",)

    def __init__(self, tracker: CtlTracker) -> None:
        object.__setattr__(self, "_t", tracker)

    @property
    def width(self) -> int:
        return self._t.width

    @property
    def height(self) -> int:
        return self._t.height

    @property
    def tick(self) -> int:
        return self._t.tick

    @property
    def elapsed_s(self) -> float:
        return self._t.elapsed_s

    @property
    def remaining_s(self) -> float:
        return self._t.remaining_s

    def me(self) -> dict[str, Any] | None:
        return self._t.me()

    def blobs(self, min_area: int = 2, max_blobs: int = 20) -> list[dict[str, Any]]:
        return self._t.blobs(min_area=min_area, max_blobs=max_blobs)

    def find(self, color: Any, min_area: int = 2) -> list[dict[str, Any]]:
        return self._t.find(color, min_area=min_area)

    def moving(self, min_speed: float = 6.0) -> list[dict[str, Any]]:
        return self._t.moving(min_speed=min_speed)

    def buttons(self) -> list[dict[str, Any]]:
        return self._t.buttons()

    def hud_changed(self) -> bool:
        return self._t.hud_changed()

    def playfield_changed_frac(self) -> float:
        return self._t.playfield_changed_frac()
