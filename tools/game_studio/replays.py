"""Annotated gameplay replay video recorder (MP4/WebM) & disk store for GGA Game Studio.

Records live Watch AI sessions and batch benchmark evaluations into compact,
browser-playable H.264 `.mp4` videos (with automatic `.webm` fallback if
`libx264` is absent) with a diagnostic HUD burned directly onto every frame:

- Top HUD bar: model name, tick progress, score (+gain highlight), phase,
  latency, VLM status / fallback warning, and exact action pill (`keys` / `click`).
- Viewport overlays: cyan `target_xy` aim reticle, amber click crosshair, and
  subtle ground-truth `player_xy` / `goal_xy` markers when available.
- Bottom caption strip: the AI's exact `thought` (or VLM error) and active
  Coach Blackboard `goal`.

Companion `<replay_id>.json` stores summary metadata and a per-tick timeline
(`time_s`, `action`, `score`, `thought`, `target_xy`, `ms`) so GGA Game Studio
can scrub the `<video>` element straight to any failure tick in one click.
"""

from __future__ import annotations

import glob
import io
import json
import os
import re
import shutil
import subprocess
import time
import uuid
from functools import lru_cache
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

_SAFE_SEG_RE = re.compile(r"^[A-Za-z0-9._-]+$")
_DEFAULT_MAX_REPLAYS_PER_GAME = 20

# HUD layout geometry (even heights so total H is always even for yuv420p)
_TOP_BAR_H = 44
_BOT_BAR_H = 64


def _safe_segment(value: str, label: str = "id") -> str:
    text = str(value or "").strip()
    if not text or text in (".", "..") or not _SAFE_SEG_RE.match(text):
        raise ValueError(f"Invalid {label}: {value!r}")
    return text


@lru_cache(maxsize=1)
def find_ffmpeg() -> str | None:
    """Locate full system `ffmpeg`, `imageio_ffmpeg` bundled H.264 binary, or Playwright fallback."""
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg  # type: ignore[import-not-found]

        bundled = imageio_ffmpeg.get_ffmpeg_exe()
        if bundled and os.path.isfile(bundled):
            return bundled
    except Exception:
        pass
    patterns = [
        os.path.expanduser("~/AppData/Local/ms-playwright/**/ffmpeg*.exe"),
        os.path.expanduser("~/.cache/ms-playwright/**/ffmpeg"),
        os.path.expanduser("~/Library/Caches/ms-playwright/**/ffmpeg"),
    ]
    for pat in patterns:
        for cand in sorted(glob.glob(pat, recursive=True), reverse=True):
            if os.path.isfile(cand):
                return cand
    return None


@lru_cache(maxsize=2)
def select_video_codec(ffmpeg_bin: str) -> tuple[str, list[str], str, str]:
    """Return `(extension, encoder_args, media_type, codec_name)` supported by `ffmpeg_bin`."""
    try:
        out = subprocess.check_output(
            [ffmpeg_bin, "-hide_banner", "-encoders"],
            stderr=subprocess.STDOUT,
            text=True,
            timeout=5.0,
        )
    except Exception:
        out = ""

    if "libx264" in out:
        return (
            ".mp4",
            ["-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", "-movflags", "+faststart"],
            "video/mp4",
            "libx264",
        )
    if "libvpx" in out:
        return (
            ".webm",
            ["-c:v", "libvpx", "-b:v", "1200k", "-deadline", "realtime", "-cpu-used", "5", "-pix_fmt", "yuv420p"],
            "video/webm",
            "libvpx",
        )
    return (
        ".mp4",
        ["-c:v", "mpeg4", "-q:v", "5", "-pix_fmt", "yuv420p", "-movflags", "+faststart"],
        "video/mp4",
        "mpeg4",
    )


@lru_cache(maxsize=16)
def _load_font(size: int, *, mono: bool = False, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates: list[str]
    if mono:
        candidates = (
            ["consolab.ttf", "consola.ttf", "DejaVuSansMono-Bold.ttf", "DejaVuSansMono.ttf"]
            if bold
            else ["consola.ttf", "DejaVuSansMono.ttf", "lucon.ttf"]
        )
    else:
        candidates = (
            ["segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"]
            if bold
            else ["segoeui.ttf", "arial.ttf", "DejaVuSans.ttf", "LiberationSans-Regular.ttf"]
        )
    win_fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    linux_dirs = [Path("/usr/share/fonts/truetype/dejavu"), Path("/usr/share/fonts/truetype/liberation")]
    for name in candidates:
        for base in [None, win_fonts, *linux_dirs]:
            path = name if base is None else str(base / name)
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def _truncate_px(draw: ImageDraw.ImageDraw, text: str, font: Any, max_px: int) -> str:
    clean = " ".join(str(text or "").split())
    if not clean:
        return ""
    if draw.textlength(clean, font=font) <= max_px:
        return clean
    lo, hi = 0, len(clean)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if draw.textlength(clean[:mid] + "…", font=font) <= max_px:
            lo = mid
        else:
            hi = mid - 1
    return (clean[:lo].rstrip() + "…") if lo > 0 else "…"


def _wrap_two_lines(draw: ImageDraw.ImageDraw, text: str, font: Any, max_px: int) -> list[str]:
    clean = " ".join(str(text or "").split())
    if not clean:
        return []
    if draw.textlength(clean, font=font) <= max_px:
        return [clean]
    words = clean.split(" ")
    line1 = ""
    idx = 0
    for idx, word in enumerate(words):
        cand = f"{line1} {word}".strip()
        if draw.textlength(cand, font=font) <= max_px:
            line1 = cand
        else:
            if not line1:
                line1 = _truncate_px(draw, word, font, max_px)
                idx += 1
            break
    else:
        return [line1]
    rest = " ".join(words[idx:])
    line2 = _truncate_px(draw, rest, font, max_px)
    return [line1, line2] if line2 else [line1]


def format_action_label(action_summary: dict[str, Any] | None) -> str:
    """Turn a Watch AI / eval action summary dict into a short HUD label."""
    if not action_summary:
        return "init"
    keys = [str(k) for k in (action_summary.get("keys") or []) if k]
    buttons = [str(b) for b in (action_summary.get("buttons") or []) if b]
    parts: list[str] = []
    if keys:
        parts.append("+".join(keys))
    if buttons:
        x = action_summary.get("x")
        y = action_summary.get("y")
        pos = f" ({int(round(float(x)))},{int(round(float(y)))})" if (x is not None and y is not None) else ""
        parts.append(f"{'+'.join(buttons)} click{pos}")
    if parts:
        return " · ".join(parts)
    return str(action_summary.get("tool") or "noop")


def render_annotated_frame(
    raw_image: bytes,
    *,
    viewport: tuple[int, int] = (1600, 1000),
    max_width: int = 1152,
    tick: int = 0,
    max_ticks: int = 30,
    score: float = 0.0,
    delta_score: float = 0.0,
    phase: str = "active",
    game_over: bool = False,
    model: str = "Arch 2",
    clock_mode: str = "pause_the_clock",
    action_summary: dict[str, Any] | None = None,
    target_xy: tuple[float, float] | list[float] | None = None,
    player_xy: tuple[float, float] | list[float] | None = None,
    goal_xy: tuple[float, float] | list[float] | None = None,
    thought: str = "",
    blackboard_goal: str = "",
    decision_ms: float = 0.0,
    vlm_requests_ok: int = 0,
    vlm_fallbacks: int = 0,
    vlm_last_error: str | None = None,
) -> Image.Image:
    """Render one annotated RGB diagnostic frame (guaranteed even dimensions for H.264)."""
    src = Image.open(io.BytesIO(raw_image)).convert("RGB")
    sw, sh = src.size
    if sw > max_width:
        scale = max_width / float(sw)
        gw = max(320, int(round(sw * scale)))
        gh = max(200, int(round(sh * scale)))
    else:
        gw, gh = max(320, sw), max(200, sh)
    # Enforce even dimensions (required by yuv420p)
    gw = gw - (gw % 2)
    gh = gh - (gh % 2)
    if (gw, gh) != (sw, sh):
        game_img = src.resize((gw, gh), Image.Resampling.BILINEAR)
    else:
        game_img = src

    total_w = gw
    total_h = _TOP_BAR_H + gh + _BOT_BAR_H
    canvas = Image.new("RGB", (total_w, total_h), (20, 22, 27))
    canvas.paste(game_img, (0, _TOP_BAR_H))
    draw = ImageDraw.Draw(canvas)

    # Subtle dividers between bars and game viewport
    draw.line([(0, _TOP_BAR_H - 1), (total_w, _TOP_BAR_H - 1)], fill=(48, 54, 65), width=1)
    draw.line([(0, _TOP_BAR_H + gh), (total_w, _TOP_BAR_H + gh)], fill=(48, 54, 65), width=1)

    # ── Viewport Overlays (Reticle + Click + Telemetry Pins) ──────────────
    vw = max(1, int(viewport[0]))
    vh = max(1, int(viewport[1]))

    def _to_canvas_norm(nx: float, ny: float) -> tuple[int, int]:
        px = int(round(max(0.0, min(1.0, float(nx))) * (gw - 1)))
        py = _TOP_BAR_H + int(round(max(0.0, min(1.0, float(ny))) * (gh - 1)))
        return px, py

    font_tag = _load_font(12, mono=True, bold=True)

    # Ground-truth player / goal markers (subtle, labeled GT so they never confuse AI aim)
    if player_xy and len(player_xy) >= 2:
        px, py = _to_canvas_norm(player_xy[0], player_xy[1])
        draw.ellipse([(px - 7, py - 7), (px + 7, py + 7)], outline=(52, 211, 153), width=2)
    if goal_xy and len(goal_xy) >= 2:
        gx, gy = _to_canvas_norm(goal_xy[0], goal_xy[1])
        draw.rectangle([(gx - 6, gy - 6), (gx + 6, gy + 6)], outline=(251, 191, 36), width=2)

    # AI target_xy cyan reticle
    if target_xy and len(target_xy) >= 2:
        tx, ty = _to_canvas_norm(target_xy[0], target_xy[1])
        draw.line([(tx, _TOP_BAR_H), (tx, _TOP_BAR_H + gh - 1)], fill=(56, 189, 248), width=1)
        draw.line([(0, ty), (gw - 1, ty)], fill=(56, 189, 248), width=1)
        draw.ellipse([(tx - 13, ty - 13), (tx + 13, ty + 13)], outline=(56, 189, 248), width=2)
        draw.ellipse([(tx - 3, ty - 3), (tx + 3, ty + 3)], fill=(56, 189, 248))
        lbl = f"AI ({int(round(float(target_xy[0]) * 1000))},{int(round(float(target_xy[1]) * 1000))})"
        tw = int(draw.textlength(lbl, font=font_tag)) + 10
        bx = tx - tw - 12 if tx > gw - tw - 24 else tx + 14
        by = max(_TOP_BAR_H + 4, min(_TOP_BAR_H + gh - 24, ty - 11))
        draw.rounded_rectangle([(bx, by), (bx + tw, by + 20)], radius=4, fill=(14, 22, 34), outline=(56, 189, 248), width=1)
        draw.text((bx + 5, by + 3), lbl, fill=(186, 230, 253), font=font_tag)

    # Actual mouse click coordinate burst (amber) when a mouse button was pressed
    act = action_summary or {}
    if (act.get("buttons") or []) and act.get("x") is not None and act.get("y") is not None:
        try:
            cx_norm = float(act["x"]) / float(vw)
            cy_norm = float(act["y"]) / float(vh)
            cx, cy = _to_canvas_norm(cx_norm, cy_norm)
            draw.ellipse([(cx - 17, cy - 17), (cx + 17, cy + 17)], outline=(251, 146, 60), width=3)
            draw.line([(cx - 10, cy - 10), (cx + 10, cy + 10)], fill=(251, 146, 60), width=2)
            draw.line([(cx - 10, cy + 10), (cx + 10, cy - 10)], fill=(251, 146, 60), width=2)
        except Exception:
            pass

    # ── Top HUD Bar ───────────────────────────────────────────────────────
    font_bold = _load_font(14, bold=True)
    font_mono = _load_font(13, mono=True, bold=True)
    font_small = _load_font(13)

    short_model = model.split("/")[-1] if "/" in str(model) else str(model)
    dot_color = (248, 113, 113) if vlm_last_error else ((251, 191, 36) if vlm_fallbacks > 0 or "mock" in short_model.lower() else (52, 211, 153))
    draw.ellipse([(12, 16), (22, 26)], fill=dot_color)

    x_cur = 30
    model_txt = _truncate_px(draw, short_model, font_bold, min(220, total_w // 4))
    draw.text((x_cur, 13), model_txt, fill=(241, 245, 249), font=font_bold)
    x_cur += int(draw.textlength(model_txt, font=font_bold)) + 14

    tick_txt = f"T{tick:02d}/{max_ticks}"
    draw.text((x_cur, 14), tick_txt, fill=(148, 163, 184), font=font_mono)
    x_cur += int(draw.textlength(tick_txt, font=font_mono)) + 14

    score_txt = f"SCORE {score:.0f}" + (f" (+{delta_score:.0f})" if delta_score > 0 else "")
    score_col = (52, 211, 153) if delta_score > 0 else (248, 250, 252)
    draw.text((x_cur, 14), score_txt, fill=score_col, font=font_mono)
    x_cur += int(draw.textlength(score_txt, font=font_mono)) + 14

    phase_txt = "GAME OVER" if game_over else str(phase or "active").upper()
    phase_col = (248, 113, 113) if game_over else ((251, 191, 36) if phase_txt == "MENU" else (148, 163, 184))
    draw.text((x_cur, 14), phase_txt, fill=phase_col, font=font_mono)
    x_cur += int(draw.textlength(phase_txt, font=font_mono)) + 14

    meta_parts: list[str] = []
    if decision_ms > 0:
        meta_parts.append(f"{int(round(decision_ms))}ms")
    if vlm_requests_ok > 0:
        meta_parts.append(f"VLM {vlm_requests_ok} ok")
    if vlm_fallbacks > 0:
        meta_parts.append(f"FB×{vlm_fallbacks}")
    if clock_mode == "realtime_20fps":
        meta_parts.append("20FPS")
    meta_txt = " · ".join(meta_parts)

    # Right-aligned Action Pill
    act_lbl = format_action_label(act)
    act_pill_w = min(total_w // 3, int(draw.textlength(act_lbl, font=font_mono)) + 20)
    act_lbl = _truncate_px(draw, act_lbl, font_mono, act_pill_w - 16)
    act_pill_w = int(draw.textlength(act_lbl, font=font_mono)) + 18
    ax0 = total_w - act_pill_w - 12
    is_skip = act_lbl in ("skip", "noop", "init")
    pill_bg = (39, 44, 54) if is_skip else (12, 74, 110)
    pill_border = (71, 85, 105) if is_skip else (56, 189, 248)
    pill_fg = (148, 163, 184) if is_skip else (224, 242, 254)
    draw.rounded_rectangle([(ax0, 9), (total_w - 12, 35)], radius=6, fill=pill_bg, outline=pill_border, width=1)
    draw.text((ax0 + 9, 14), act_lbl, fill=pill_fg, font=font_mono)

    # Fit meta_txt only if space remains before action pill
    avail_meta = ax0 - x_cur - 12
    if meta_txt and avail_meta > 60:
        draw.text((x_cur, 14), _truncate_px(draw, meta_txt, font_small, avail_meta), fill=(148, 163, 184), font=font_small)

    # ── Bottom Caption Bar (Thought + Coach Goal) ─────────────────────────
    by0 = _TOP_BAR_H + gh + 7
    max_text_w = total_w - 24
    if vlm_last_error:
        err_line = _truncate_px(draw, f"VLM ERROR: {vlm_last_error}", font_bold, max_text_w)
        draw.text((12, by0), err_line, fill=(251, 113, 133), font=font_bold)
        if thought:
            t_line = _truncate_px(draw, f"Thought: {thought}", font_small, max_text_w)
            draw.text((12, by0 + 24), t_line, fill=(203, 213, 225), font=font_small)
    else:
        thought_text = thought.strip() or ("Initial frame before tick 1" if tick == 0 else "(no thought returned)")
        lines = _wrap_two_lines(draw, f"Thought: {thought_text}", font_small, max_text_w)
        if lines:
            draw.text((12, by0), lines[0], fill=(241, 245, 249), font=font_small)
        if len(lines) >= 2:
            draw.text((12, by0 + 18), lines[1], fill=(203, 213, 225), font=font_small)
            goal_y = by0 + 38
        else:
            goal_y = by0 + 24
        if blackboard_goal:
            g_line = _truncate_px(draw, f"Coach: {blackboard_goal}", font_tag, max_text_w)
            draw.text((12, goal_y), g_line, fill=(148, 163, 184), font=font_tag)

    return canvas


class ReplayRecorder:
    """Streams annotated gameplay frames into an H.264 MP4 (or WebM) + JSON timeline."""

    def __init__(
        self,
        replays_dir: Path,
        *,
        game_id: str,
        title: str,
        viewport: tuple[int, int],
        model: str,
        clock_mode: str = "pause_the_clock",
        source: str = "watch_ai",
        fps: float = 2.5,
        max_width: int = 1152,
        replay_id: str | None = None,
        max_replays_per_game: int = _DEFAULT_MAX_REPLAYS_PER_GAME,
    ) -> None:
        self.replays_dir = Path(replays_dir)
        self.game_id = _safe_segment(game_id, "game_id")
        self.title = title or self.game_id
        self.viewport = (int(viewport[0]), int(viewport[1]))
        self.model = str(model or "Arch 2")
        self.clock_mode = str(clock_mode or "pause_the_clock")
        self.source = str(source or "watch_ai")
        self.fps = max(0.5, min(30.0, float(fps)))
        self.max_width = max(384, min(1600, int(max_width)))
        self.max_replays_per_game = max(1, int(max_replays_per_game))
        self.replay_id = _safe_segment(
            replay_id or f"rep_{int(time.time())}_{uuid.uuid4().hex[:6]}",
            "replay_id",
        )
        self.created_at = time.time()

        self._ffmpeg = find_ffmpeg()
        self._ext = ".mp4"
        self._media_type = "video/mp4"
        self._codec = "none"
        self._proc: subprocess.Popen[bytes] | None = None
        self._frame_size: tuple[int, int] | None = None
        self._last_rgb: bytes | None = None
        self._frames_written = 0
        self._timeline: list[dict[str, Any]] = []
        self._max_score = 0.0
        self._final_score = 0.0
        self._deaths = 0
        self._prev_game_over = False
        self._vlm_ok = 0
        self._vlm_fallbacks = 0
        self._vlm_ms_samples: list[float] = []
        self._last_error: str | None = None
        self._closed = False
        self._video_path: Path | None = None
        self._meta_path: Path | None = None

    @property
    def available(self) -> bool:
        return self._ffmpeg is not None

    def _start_ffmpeg(self, width: int, height: int) -> bool:
        if not self._ffmpeg:
            return False
        ext, codec_args, media_type, codec_name = select_video_codec(self._ffmpeg)
        self._ext = ext
        self._media_type = media_type
        self._codec = codec_name
        game_dir = self.replays_dir / self.game_id
        game_dir.mkdir(parents=True, exist_ok=True)
        self._video_path = game_dir / f"{self.replay_id}{ext}"
        self._meta_path = game_dir / f"{self.replay_id}.json"

        cmd = [
            self._ffmpeg,
            "-y",
            "-loglevel", "error",
            "-f", "rawvideo",
            "-pix_fmt", "rgb24",
            "-s", f"{width}x{height}",
            "-r", f"{self.fps:.2f}",
            "-i", "pipe:0",
            *codec_args,
            str(self._video_path),
        ]
        try:
            self._proc = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
            )
            self._frame_size = (width, height)
            return True
        except Exception as exc:
            self._last_error = f"ffmpeg start failed: {exc}"
            self._proc = None
            return False

    def add_frame(
        self,
        raw_image: bytes,
        *,
        tick: int,
        max_ticks: int,
        score: float = 0.0,
        delta_score: float = 0.0,
        phase: str = "active",
        game_over: bool = False,
        action_summary: dict[str, Any] | None = None,
        target_xy: tuple[float, float] | list[float] | None = None,
        player_xy: tuple[float, float] | list[float] | None = None,
        goal_xy: tuple[float, float] | list[float] | None = None,
        thought: str = "",
        blackboard_goal: str = "",
        decision_ms: float = 0.0,
        vlm_requests_ok: int = 0,
        vlm_fallbacks: int = 0,
        vlm_last_error: str | None = None,
    ) -> None:
        """Render and append one annotated gameplay frame to the recording."""
        if self._closed or not raw_image or not self._ffmpeg:
            return
        try:
            img = render_annotated_frame(
                raw_image,
                viewport=self.viewport,
                max_width=self.max_width,
                tick=tick,
                max_ticks=max_ticks,
                score=score,
                delta_score=delta_score,
                phase=phase,
                game_over=game_over,
                model=self.model,
                clock_mode=self.clock_mode,
                action_summary=action_summary,
                target_xy=target_xy,
                player_xy=player_xy,
                goal_xy=goal_xy,
                thought=thought,
                blackboard_goal=blackboard_goal,
                decision_ms=decision_ms,
                vlm_requests_ok=vlm_requests_ok,
                vlm_fallbacks=vlm_fallbacks,
                vlm_last_error=vlm_last_error,
            )
            if self._proc is None:
                if not self._start_ffmpeg(img.width, img.height):
                    return
            elif self._frame_size and (img.width, img.height) != self._frame_size:
                img = img.resize(self._frame_size, Image.Resampling.BILINEAR)

            rgb = img.tobytes()
            if self._proc and self._proc.stdin:
                self._proc.stdin.write(rgb)
                self._last_rgb = rgb
                time_s = round(self._frames_written / self.fps, 2)
                self._frames_written += 1

                self._final_score = float(score)
                self._max_score = max(self._max_score, self._final_score)
                if game_over and not self._prev_game_over:
                    self._deaths += 1
                self._prev_game_over = bool(game_over)
                self._vlm_ok = max(self._vlm_ok, int(vlm_requests_ok))
                self._vlm_fallbacks = max(self._vlm_fallbacks, int(vlm_fallbacks))
                if decision_ms > 0:
                    self._vlm_ms_samples.append(float(decision_ms))

                self._timeline.append(
                    {
                        "tick": int(tick),
                        "time_s": time_s,
                        "score": round(float(score), 2),
                        "delta_score": round(float(delta_score), 2),
                        "phase": str(phase or "active"),
                        "game_over": bool(game_over),
                        "action": format_action_label(action_summary),
                        "target_xy": [round(float(target_xy[0]), 3), round(float(target_xy[1]), 3)]
                        if (target_xy and len(target_xy) >= 2)
                        else None,
                        "thought": str(thought or "").strip()[:320],
                        "goal": str(blackboard_goal or "").strip()[:200],
                        "ms": round(float(decision_ms), 1),
                        "fallback": bool(vlm_fallbacks > 0 and vlm_last_error),
                        "error": str(vlm_last_error)[:200] if vlm_last_error else None,
                    }
                )
        except Exception as exc:
            self._last_error = f"{type(exc).__name__}: {exc}"

    def finish(self, *, status: str = "completed") -> dict[str, Any] | None:
        """Finalize video encoding, write metadata JSON, prune old replays, and return metadata."""
        if self._closed:
            return None
        self._closed = True
        proc = self._proc
        self._proc = None
        if proc is None or self._video_path is None or self._meta_path is None or self._frames_written == 0:
            if proc is not None:
                try:
                    proc.terminate()
                except Exception:
                    pass
            return None

        try:
            # Hold the final frame briefly (~0.8s) so end-state/game-over stays readable
            if proc.stdin:
                if self._last_rgb:
                    for _ in range(2):
                        proc.stdin.write(self._last_rgb)
                        self._frames_written += 1
                proc.stdin.close()
            _, stderr_bytes = proc.communicate(timeout=30.0)
            if proc.returncode != 0 or not self._video_path.is_file() or self._video_path.stat().st_size == 0:
                err_txt = (stderr_bytes or b"").decode("utf-8", errors="replace").strip()
                self._last_error = f"ffmpeg exit {proc.returncode}: {err_txt[:240]}"
                self._video_path.unlink(missing_ok=True)
                return None

            mean_ms = round(sum(self._vlm_ms_samples) / len(self._vlm_ms_samples), 1) if self._vlm_ms_samples else 0.0
            meta: dict[str, Any] = {
                "replay_id": self.replay_id,
                "game_id": self.game_id,
                "title": self.title,
                "model": self.model,
                "clock_mode": self.clock_mode,
                "source": self.source,
                "status": status,
                "created_at": self.created_at,
                "ticks": max((int(t["tick"]) for t in self._timeline), default=0),
                "frames": self._frames_written,
                "fps": self.fps,
                "duration_s": round(self._frames_written / self.fps, 2),
                "viewport": list(self.viewport),
                "video_width": self._frame_size[0] if self._frame_size else 0,
                "video_height": self._frame_size[1] if self._frame_size else 0,
                "video_ext": self._ext,
                "media_type": self._media_type,
                "codec": self._codec,
                "video_size_bytes": self._video_path.stat().st_size,
                "video_url": f"/api/replays/{self.game_id}/{self.replay_id}/video",
                "max_score": round(self._max_score, 2),
                "final_score": round(self._final_score, 2),
                "deaths": self._deaths,
                "vlm_requests_ok": self._vlm_ok,
                "vlm_fallbacks": self._vlm_fallbacks,
                "mean_decision_ms": mean_ms,
                "timeline": self._timeline,
            }
            tmp_meta = self._meta_path.with_suffix(".json.tmp")
            tmp_meta.write_text(json.dumps(meta, indent=2), encoding="utf-8")
            tmp_meta.replace(self._meta_path)
            ReplayStore(self.replays_dir).prune_game(self.game_id, keep=self.max_replays_per_game)
            return meta
        except Exception as exc:
            self._last_error = f"{type(exc).__name__}: {exc}"
            try:
                proc.kill()
            except Exception:
                pass
            if self._video_path:
                self._video_path.unlink(missing_ok=True)
            return None


class ReplayStore:
    """Read/list/prune saved replay videos and tick timelines under `studio_workspace/replays/`."""

    def __init__(self, replays_dir: Path) -> None:
        self.replays_dir = Path(replays_dir)

    def _meta_paths(self, game_id: str | None = None) -> list[Path]:
        if not self.replays_dir.is_dir():
            return []
        if game_id:
            gid = _safe_segment(game_id, "game_id")
            gdir = self.replays_dir / gid
            return list(gdir.glob("*.json")) if gdir.is_dir() else []
        return list(self.replays_dir.glob("*/*.json"))

    def list_replays(self, *, game_id: str | None = None, limit: int = 40) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        for mp in self._meta_paths(game_id):
            try:
                data = json.loads(mp.read_text(encoding="utf-8"))
                if not isinstance(data, dict) or not data.get("replay_id"):
                    continue
                ext = str(data.get("video_ext") or ".mp4")
                vid = mp.with_suffix(ext)
                if not vid.is_file():
                    continue
                summary = {k: v for k, v in data.items() if k != "timeline"}
                summary["timeline_count"] = len(data.get("timeline") or [])
                items.append(summary)
            except Exception:
                continue
        items.sort(key=lambda d: float(d.get("created_at") or 0.0), reverse=True)
        return items[: max(1, int(limit))]

    def counts_by_game(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for mp in self._meta_paths(None):
            gid = mp.parent.name
            counts[gid] = counts.get(gid, 0) + 1
        return counts

    def get_replay(self, game_id: str, replay_id: str) -> dict[str, Any]:
        gid = _safe_segment(game_id, "game_id")
        rid = _safe_segment(replay_id, "replay_id")
        mp = self.replays_dir / gid / f"{rid}.json"
        if not mp.is_file():
            raise KeyError(f"Replay '{gid}/{rid}' not found.")
        return json.loads(mp.read_text(encoding="utf-8"))

    def video_path(self, game_id: str, replay_id: str) -> tuple[Path, str]:
        meta = self.get_replay(game_id, replay_id)
        gid = _safe_segment(game_id, "game_id")
        rid = _safe_segment(replay_id, "replay_id")
        ext = str(meta.get("video_ext") or ".mp4")
        if ext not in (".mp4", ".webm"):
            ext = ".mp4"
        vp = self.replays_dir / gid / f"{rid}{ext}"
        if not vp.is_file():
            raise KeyError(f"Replay video file for '{gid}/{rid}' not found.")
        media_type = str(meta.get("media_type") or ("video/webm" if ext == ".webm" else "video/mp4"))
        return vp, media_type

    def delete_replay(self, game_id: str, replay_id: str) -> bool:
        gid = _safe_segment(game_id, "game_id")
        rid = _safe_segment(replay_id, "replay_id")
        gdir = self.replays_dir / gid
        deleted = False
        for ext in (".json", ".mp4", ".webm"):
            p = gdir / f"{rid}{ext}"
            if p.is_file():
                p.unlink(missing_ok=True)
                deleted = True
        return deleted

    def prune_game(self, game_id: str, *, keep: int = _DEFAULT_MAX_REPLAYS_PER_GAME) -> int:
        items = self.list_replays(game_id=game_id, limit=500)
        removed = 0
        for old in items[max(1, keep) :]:
            if self.delete_replay(game_id, str(old["replay_id"])):
                removed += 1
        return removed
