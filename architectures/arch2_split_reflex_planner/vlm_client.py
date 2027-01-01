"""OpenAI-compatible Vision-Language Model HTTP client for Arch 2 (System 1 & System 2).

Works cleanly with any OpenAI-compatible `/v1/chat/completions` vision endpoint:
- Local `llama.cpp` (`llama-server --port 8080 -m ... --mmproj ...`)
- Local or Kaggle `vLLM` / `SGLang` (`--served-model-name Qwen/Qwen3.5-4B`)
- Local `Ollama` (`http://127.0.0.1:11434/v1`)
- Remote OpenAI-compatible APIs (Adaption Labs, Vultr, etc.)

Design guarantees:
- Matches `training/adaption/export.py` image & coordinate contracts 1:1:
  - `image_mode="motion_strip"` sends `[I_{t-1} | I_t]` composite JPEG (fast single-image)
  - `image_mode="multi_image"` sends sequential `[I_{t-1}, I_t]` image blocks
  - Pointer coordinates are predicted in viewport-invariant `[0..1000]` normalized space
    and denormalized to exact integer pixels for the active game's viewport.
- System 1 (`OpenAIVLMSystem1Backend`) never crashes or stalls gameplay: strict timeouts,
  action sanitization against official GGA v1.3 limits, and graceful fallback.
- System 2 (`OpenAIVLMSystem2Backend`) parses structured Blackboard `B_t` updates safely
  while preserving existing valid fields on partial/malformed output.
"""

from __future__ import annotations

import base64
import io
import json
import math
import os
import re
import threading
import time
from dataclasses import dataclass, field
from typing import Any

import httpx
import numpy as np
from PIL import Image

from architectures.arch2_split_reflex_planner.blackboard import BlackboardSnapshot
from architectures.arch2_split_reflex_planner.system1_reflex import (
    ReflexPrediction,
    System1BackendProtocol,
)
from architectures.arch2_split_reflex_planner.system2_planner import (
    System2BackendProtocol,
)
from gga_core.official import MAX_KEYS, TICK_INTERVAL_MS, ToolSpec
from gga_core.protocol_helpers import (
    denormalize_action_sequence_coords,
    encode_rgb_to_image_bytes,
    make_motion_strip_jpeg,
    make_sequence_step,
)
from gga_core.visual_prompts import (
    render_coordinate_ruler_overlay,
    render_labeled_contact_sheet,
    render_motion_trails_overlay,
    render_retry_crosshair,
)

_JSON_FENCE_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL | re.IGNORECASE)
_THINK_BLOCK_RE = re.compile(r"<think>(.*?)</think>", re.DOTALL | re.IGNORECASE)
_VALID_BUTTONS = frozenset({"left", "middle", "right"})

SYSTEM1_VLM_SYSTEM_PROMPT = (
    "You are an expert Generalist Gaming Agent playing a live browser game under Kaggle GGA API v1.3.\n"
    "Output ONLY a compact valid JSON object (NO markdown, NO extra text):\n"
    '{"thought":"<MAX 12 WORDS: state + visible target [x,y] + action>","target_xy":[500,500],"steps":[...]}\n'
    "Strict Rules:\n"
    "- KEEP `thought` ULTRA-SHORT (<=12 words, grounded strictly in what is visible on THIS screen). Never invent enemies or objects not on screen.\n"
    "- SCORE 0 DOES NOT MEAN MENU! If a character, ship, car, grid, map, or HUD hearts/lives/timer are visible without a blocking centered Start/Play button, the game is ALREADY LIVE — NEVER spam Space/Enter to 'start' an active game; move, aim, click tiles, or shoot to score!\n"
    "- EPISODE CONTINUITY: The episode never ends early; keep scoring or restart immediately on GAME OVER until remaining_s == 0.\n"
    "- TRUST THE SCREENSHOT over any stale Coach goal. Use the printed 100..900 border ruler grid directly as your [0..1000] coordinates (0=left/top, 1000=right/bottom). If a red PREV crosshair is drawn, nudge away from that missed spot.\n"
    "- NEVER click Restart/Reset/Menu/Mute HUD buttons or press R/Escape unless GAME OVER / RETRY is explicitly shown.\n"
    "- Output 2 to 4 steps per turn (200 ms each). Omit buttons/x/y on pure keyboard steps; include both x and y whenever buttons is non-empty.\n"
    "- To CLICK a button or tile, ALWAYS follow the pressed step with a release step: [{\"buttons\":[\"left\"],\"x\":X,\"y\":Y,\"duration_ms\":100},{\"x\":X,\"y\":Y,\"duration_ms\":100}].\n"
    "Format templates:\n"
    '  - Move/jump: [{"keys":["ArrowRight"],"duration_ms":200},{"keys":["ArrowRight","Space"],"duration_ms":200}]\n'
    '  - Move+aim+fire: [{"keys":["d"],"buttons":["left"],"x":620,"y":380,"duration_ms":200},{"keys":["d"],"buttons":["left"],"x":620,"y":380,"duration_ms":200}]\n'
    '  - Click UI/tile: [{"buttons":["left"],"x":500,"y":600,"duration_ms":100},{"x":500,"y":600,"duration_ms":100}]\n'
)

SYSTEM1_DSL_SYSTEM_PROMPT = (
    "You are a fast Generalist Gaming Agent under Kaggle GGA API v1.3.\n"
    "Reply with ONE terse action line ONLY (no markdown, no explanation), optional `# <=8 words` note:\n"
    "  click X Y                    (left click at [0..1000] coords)\n"
    "  rclick X Y                   (right click at [0..1000] coords)\n"
    "  drag X1 Y1 X2 Y2             (drag in [0..1000] coords)\n"
    "  seq MS KEYS[; MS KEYS...]    (e.g. `seq 200 ArrowRight; 200 ArrowRight+Space`)\n"
    "  seq MS KEYS click X Y        (move+aim+fire, e.g. `seq 200 d+Space click 720 310; 200 d click 720 310`)\n"
    "Rules: Use the 100..900 border ruler directly for [0..1000] coords. SCORE 0 != MENU. "
    "Episode runs until remaining_s == 0 (restart on GAME OVER). Never press R/Escape during active play.\n"
)

SYSTEM2_VLM_SYSTEM_PROMPT = (
    "You are System 2 (concise strategic game coach & Tier-0 controller author) for a Generalist Gaming Agent. "
    "Inspect the labeled multi-frame contact sheet ([1]..[4] NOW), Game Description, and Controls, then output ONLY "
    "a compact JSON object updating Shared Blackboard B_t (keep every text field short, <15 words each):\n"
    "{\n"
    '  "goal": "<immediate active objective for what is CURRENTLY on screen>",\n'
    '  "subgoal_hierarchy": ["immediate_step", "next_step", "scoring_loop"],\n'
    '  "target_spec": "<exact visual enemy, collectible, tile, or Start button>",\n'
    '  "key_map": {"move_left": "<key>", "move_right": "<key>", "move_up": "<key>", "move_down": "<key>", "action": "<key_or_left_click>"},\n'
    '  "reflect_notes": "<short tactical tip using exact controls from brief>",\n'
    '  "mode": "actor"\n'
    "}\n"
    "OPTIONAL TIER-0 4-MODE EXECUTION LADDER (only set when clearly helpful; default mode='actor'):\n"
    "- mode='actor': default visual reflex actor (use on menus, complex grids, or uncertain scenes).\n"
    "- mode='controller': fast 20 Hz closed-loop Python controller for arcade/dodge/shoot/paddle/runner games. "
    "Include `controller_code` defining `extract_state(s)` and `decide(state, s)` (optional `should_wake(state, s)`). "
    "Safe read-only `s` API (`[0..1000]` coords): `s.me()`, `s.blobs()`, `s.find(color)`, `s.moving()`, `s.buttons()`, `s.hud_changed()`, `s.tick`, `math.*`, `PARAMS`. "
    "Return `[{'keys':[...],'buttons':[...],'x':500,'y':500,'duration_ms':200}]`. NO imports, NO `_`-prefixed attrs.\n"
    "- mode='vicor': Python `should_trigger(s)->bool` detector + 1-line `visual_guide` that wakes fast S1 VLM on events.\n"
    "- mode='turns': turn-based deliberation for puzzles/cards/roguelikes.\n"
    "CRITICAL RULES:\n"
    "- SCORE 0 DOES NOT MEAN MENU! Only say the game is on a title/menu screen if a literal centered Title/Start/Play/Deploy overlay blocks the playfield.\n"
    "- EPISODE CONTINUITY: Episode never ends early; keep scoring or restart immediately on GAME OVER until remaining_s == 0.\n"
    "- If the playable character, ship, car, tile grid, platforms, or HUD hearts/timer are visible, the game is ALREADY LIVE — NEVER tell System 1 to 'start the game' or press Space/Enter/R to start; instruct concrete movement, aiming, or clicking to score!\n"
    "- NEVER tell System 1 to press Restart/R/Escape unless GAME OVER is visible.\n"
    "Output ONLY valid JSON with no markdown fences."
)


@dataclass(frozen=True)
class VLMHTTPConfig:
    """Connection & encoding settings for an OpenAI-compatible VLM server."""

    base_url: str
    model: str
    api_key: str | None = None
    api_key_env: str | None = None
    timeout_s: float = 3.0
    max_tokens: int = 384
    temperature: float = 0.0
    image_mode: str = "single_image"  # "single_image" (Decoupled Grounding) | "multi_image" | "motion_strip"
    jpeg_quality: int = 85
    max_image_dim: int = 640
    enable_visual_overlays: bool = True
    output_format: str = "json"  # "json" | "dsl"
    reasoning_effort: str = "off"  # "off" | "low" | "medium" | "high" | "xhigh"
    strict_json_mode: bool = False  # False avoids vLLM #78399 llguidance+MTP bitmask bug
    enable_thinking: bool = False
    extra_body: dict[str, Any] = field(default_factory=dict)

    def resolved_api_key(self) -> str:
        if self.api_key:
            return self.api_key
        if self.api_key_env:
            val = os.environ.get(self.api_key_env)
            if val:
                return val
            if os.name == "nt":
                try:
                    import winreg

                    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as rk:
                        reg_val, _ = winreg.QueryValueEx(rk, self.api_key_env)
                        if isinstance(reg_val, str) and reg_val:
                            return reg_val
                except Exception:
                    pass
        return "EMPTY"

    def completions_url(self) -> str:
        base = self.base_url.rstrip("/")
        if base.endswith("/chat/completions"):
            return base
        if base.endswith("/v1"):
            return f"{base}/chat/completions"
        return f"{base}/v1/chat/completions"


def _resize_rgb_if_needed(rgb: np.ndarray, max_dim: int) -> np.ndarray:
    if max_dim <= 0:
        return rgb
    h, w = rgb.shape[:2]
    longest = max(h, w)
    if longest <= max_dim:
        return rgb
    scale = max_dim / float(longest)
    new_w = max(16, int(round(w * scale)))
    new_h = max(16, int(round(h * scale)))
    im = Image.fromarray(rgb.astype(np.uint8, copy=False), mode="RGB").resize(
        (new_w, new_h), Image.Resampling.BILINEAR
    )
    return np.asarray(im, dtype=np.uint8)


def _jpeg_data_url(jpeg_bytes: bytes) -> str:
    return "data:image/jpeg;base64," + base64.b64encode(jpeg_bytes).decode("ascii")


def encode_frames_for_vlm(
    prev_frame_rgb: np.ndarray | None,
    curr_frame_rgb: np.ndarray,
    *,
    image_mode: str = "single_image",
    max_image_dim: int = 640,
    jpeg_quality: int = 85,
    enable_visual_overlays: bool = False,
    last_click_norm1000: tuple[float, float] | list[float] | None = None,
) -> list[dict[str, Any]]:
    """Build OpenAI vision `content` image blocks (Decoupled Grounding + visual overlays)."""
    curr_small = _resize_rgb_if_needed(curr_frame_rgb, max_image_dim)
    prev_small = _resize_rgb_if_needed(prev_frame_rgb, max_image_dim) if prev_frame_rgb is not None else None

    if prev_small is None or image_mode == "single_image":
        annotated = curr_small
        if enable_visual_overlays:
            if prev_small is not None and prev_small.shape == curr_small.shape:
                annotated = render_motion_trails_overlay([prev_small, curr_small])
            annotated = render_coordinate_ruler_overlay(annotated, grid_alpha=0.30, show_labels=True)
            if last_click_norm1000 is not None:
                annotated = render_retry_crosshair(annotated, last_click_norm1000)
        curr_jpg = encode_rgb_to_image_bytes(annotated, quality=jpeg_quality)
        return [{"type": "image_url", "image_url": {"url": _jpeg_data_url(curr_jpg)}}]

    if enable_visual_overlays:
        curr_small = render_coordinate_ruler_overlay(curr_small, grid_alpha=0.30, show_labels=True)
        if last_click_norm1000 is not None:
            curr_small = render_retry_crosshair(curr_small, last_click_norm1000)

    curr_jpg = encode_rgb_to_image_bytes(curr_small, quality=jpeg_quality)
    prev_jpg = encode_rgb_to_image_bytes(prev_small, quality=jpeg_quality)

    if image_mode == "multi_image":
        return [
            {"type": "image_url", "image_url": {"url": _jpeg_data_url(prev_jpg)}},
            {"type": "image_url", "image_url": {"url": _jpeg_data_url(curr_jpg)}},
        ]

    strip_jpg = make_motion_strip_jpeg([prev_jpg, curr_jpg], quality=jpeg_quality)
    return [{"type": "image_url", "image_url": {"url": _jpeg_data_url(strip_jpg)}}]


def parse_terse_dsl(
    raw_text: str,
    *,
    viewport: tuple[int, int],
    horizon_steps: int,
) -> tuple[tuple[dict[str, Any], ...], tuple[float, float] | None, str]:
    """Parse terse 1-line System 1 DSL (`click X Y`, `drag X1 Y1 X2 Y2`, `seq 200 d+Space; ...`)."""
    cleaned = _THINK_BLOCK_RE.sub("", raw_text or "").strip()
    if not cleaned:
        raise ValueError("Empty DSL response")
    # Strip optional code fences
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```[a-zA-Z0-9_-]*\s*|\s*```$", "", cleaned).strip()
    first_line = next((ln.strip() for ln in cleaned.splitlines() if ln.strip()), "")
    if first_line.startswith("{"):
        parsed = extract_json_object(cleaned)
        steps = sanitize_predicted_steps(
            parsed.get("steps") or parsed.get("action_sequence") or [],
            viewport=viewport,
            horizon_steps=horizon_steps,
            coords_are_norm1000=True,
        )
        raw_xy = parsed.get("target_xy")
        txy = None
        if isinstance(raw_xy, (list, tuple)) and len(raw_xy) >= 2:
            tx, ty = float(raw_xy[0]), float(raw_xy[1])
            if tx > 1.0 or ty > 1.0:
                tx, ty = tx / 1000.0, ty / 1000.0
            txy = (float(np.clip(tx, 0.0, 1.0)), float(np.clip(ty, 0.0, 1.0)))
        return steps, txy, str(parsed.get("thought") or "")[:240]

    thought = ""
    if "#" in first_line:
        cmd_part, thought = first_line.split("#", 1)
        cmd_part = cmd_part.strip()
        thought = thought.strip()[:240]
    else:
        cmd_part = first_line

    raw_steps: list[dict[str, Any]] = []
    target_xy: tuple[float, float] | None = None
    low = cmd_part.lower()

    if low in ("skip", "noop", "wait"):
        raw_steps.append({"keys": [], "buttons": [], "duration_ms": TICK_INTERVAL_MS})
    elif low.startswith(("click ", "rclick ", "lclick ")):
        toks = cmd_part.split()
        if len(toks) >= 3:
            btn = "right" if toks[0].lower() == "rclick" else "left"
            x, y = float(toks[1]), float(toks[2])
            target_xy = (float(np.clip(x / 1000.0, 0.0, 1.0)), float(np.clip(y / 1000.0, 0.0, 1.0)))
            raw_steps.append({"buttons": [btn], "x": x, "y": y, "duration_ms": 100})
            raw_steps.append({"x": x, "y": y, "duration_ms": 100})
    elif low.startswith("drag "):
        toks = cmd_part.split()
        if len(toks) >= 5:
            x1, y1, x2, y2 = float(toks[1]), float(toks[2]), float(toks[3]), float(toks[4])
            target_xy = (float(np.clip(x2 / 1000.0, 0.0, 1.0)), float(np.clip(y2 / 1000.0, 0.0, 1.0)))
            raw_steps.append({"buttons": ["left"], "x": x1, "y": y1, "duration_ms": 150})
            raw_steps.append({"buttons": ["left"], "x": x2, "y": y2, "duration_ms": 200})
            raw_steps.append({"x": x2, "y": y2, "duration_ms": 100})
    elif low.startswith(("seq ", "key ")):
        body = cmd_part.split(None, 1)[1] if " " in cmd_part else ""
        for seg in body.split(";"):
            toks = seg.strip().split()
            if not toks:
                continue
            dur = TICK_INTERVAL_MS
            idx = 0
            if toks[0].isdigit():
                dur = int(toks[0])
                idx = 1
            keys: list[str] = []
            buttons: list[str] = []
            x_val: float | None = None
            y_val: float | None = None
            while idx < len(toks):
                tk = toks[idx]
                if tk.lower() in ("click", "lclick", "rclick") and idx + 2 < len(toks):
                    buttons = ["right" if tk.lower() == "rclick" else "left"]
                    x_val, y_val = float(toks[idx + 1]), float(toks[idx + 2])
                    target_xy = (float(np.clip(x_val / 1000.0, 0.0, 1.0)), float(np.clip(y_val / 1000.0, 0.0, 1.0)))
                    idx += 3
                elif tk.lower() in ("wait", "noop", "none", "-"):
                    idx += 1
                else:
                    keys.extend([k for k in tk.split("+") if k])
                    idx += 1
            st_dict: dict[str, Any] = {"keys": keys, "buttons": buttons, "duration_ms": dur}
            if x_val is not None and y_val is not None:
                st_dict["x"] = x_val
                st_dict["y"] = y_val
            raw_steps.append(st_dict)

    if not raw_steps:
        raise ValueError(f"Could not parse terse DSL reply: {cmd_part[:120]!r}")

    sanitized = sanitize_predicted_steps(
        raw_steps,
        viewport=viewport,
        horizon_steps=horizon_steps,
        coords_are_norm1000=True,
    )
    return sanitized, target_xy, thought or cmd_part[:120]


def extract_json_object(raw_text: str) -> dict[str, Any]:
    """Robustly parse a JSON object from raw VLM text (handles <think>, fences & surrounding text)."""
    text = _THINK_BLOCK_RE.sub("", raw_text or "").strip()
    if not text:
        raise ValueError("Empty VLM response")
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    m = _JSON_FENCE_RE.search(text)
    if m:
        parsed = json.loads(m.group(1))
        if isinstance(parsed, dict):
            return parsed

    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        parsed = json.loads(text[start : end + 1])
        if isinstance(parsed, dict):
            return parsed
    raise ValueError(f"Could not extract JSON object from VLM reply: {text[:160]!r}")


def sanitize_predicted_steps(
    raw_steps: Any,
    *,
    viewport: tuple[int, int],
    horizon_steps: int,
    coords_are_norm1000: bool = True,
) -> tuple[dict[str, Any], ...]:
    """Validate and denormalize VLM-predicted steps into guaranteed-legal GGA v1.3 steps."""
    if not isinstance(raw_steps, list) or not raw_steps:
        return ()

    vw, vh = max(1, int(viewport[0])), max(1, int(viewport[1]))
    cleaned_raw: list[dict[str, Any]] = []
    for item in raw_steps[: max(1, horizon_steps)]:
        if not isinstance(item, dict):
            continue
        keys_in = item.get("keys")
        if not keys_in and item.get("key"):
            keys_in = [item["key"]]
        if isinstance(keys_in, str):
            keys_in = [keys_in]
        keys = [str(k) for k in (keys_in or []) if isinstance(k, str) and k][:MAX_KEYS]

        btns_in = item.get("buttons")
        if not btns_in and item.get("button"):
            btns_in = [item["button"]]
        if isinstance(btns_in, str):
            btns_in = [btns_in]
        buttons = [
            str(b).lower()
            for b in (btns_in or [])
            if isinstance(b, str) and str(b).lower() in _VALID_BUTTONS
        ]

        dur_raw = item.get("duration_ms", TICK_INTERVAL_MS)
        try:
            dur_ms = int(round(float(dur_raw)))
        except (TypeError, ValueError):
            dur_ms = TICK_INTERVAL_MS
        dur_ms = max(0, min(10_000, dur_ms))

        x_val = item.get("x")
        y_val = item.get("y")
        x_num: int | None = None
        y_num: int | None = None
        if x_val is not None and y_val is not None:
            try:
                xf, yf = float(x_val), float(y_val)
                if math.isfinite(xf) and math.isfinite(yf):
                    if coords_are_norm1000:
                        x_num = max(0, min(1000, int(round(xf))))
                        y_num = max(0, min(1000, int(round(yf))))
                    else:
                        x_num = max(0, min(vw - 1, int(round(xf))))
                        y_num = max(0, min(vh - 1, int(round(yf))))
            except (TypeError, ValueError):
                x_num = y_num = None

        # Official protocol requires x and y whenever buttons are non-empty
        if buttons and (x_num is None or y_num is None):
            if coords_are_norm1000:
                x_num, y_num = 500, 500
            else:
                x_num, y_num = vw // 2, vh // 2

        step: dict[str, Any] = {
            "keys": keys,
            "buttons": buttons,
            "duration_ms": dur_ms,
        }
        if x_num is not None and y_num is not None:
            step["x"] = x_num
            step["y"] = y_num

        scroll = item.get("scroll")
        if (
            isinstance(scroll, (list, tuple))
            and len(scroll) == 2
            and not ({"Control", "Meta"} & set(keys))
        ):
            try:
                sx, sy = int(round(float(scroll[0]))), int(round(float(scroll[1])))
                step["scroll"] = [max(-2000, min(2000, sx)), max(-2000, min(2000, sy))]
            except (TypeError, ValueError):
                pass

        cleaned_raw.append(step)

    if not cleaned_raw:
        return ()

    # Auto-release guard for pure stationary clicks: under official GGA v1.3, `sequence` holds the
    # final step's buttons until replaced. If a VLM emits a stationary button-only click with no
    # trailing release step (NOT a drag where x/y moves, and NOT move+fire with keys held), append
    # a 100 ms release step so DOM `mouseup`/`click` events reliably fire!
    last_st = cleaned_raw[-1]
    if last_st.get("buttons") and all(not s.get("keys") for s in cleaned_raw):
        coords_set = {
            (s.get("x"), s.get("y"))
            for s in cleaned_raw
            if s.get("x") is not None and s.get("y") is not None
        }
        if len(coords_set) == 1:
            rx, ry = next(iter(coords_set))
            if len(cleaned_raw) >= max(2, horizon_steps):
                cleaned_raw = cleaned_raw[: max(1, horizon_steps - 1)]
            cleaned_raw.append({"keys": [], "buttons": [], "x": rx, "y": ry, "duration_ms": 100})

    if coords_are_norm1000:
        denorm = denormalize_action_sequence_coords(cleaned_raw, (vw, vh))
    else:
        denorm = cleaned_raw

    return tuple(
        make_sequence_step(
            keys=s.get("keys") or (),
            buttons=s.get("buttons") or (),
            x=s.get("x"),
            y=s.get("y"),
            duration_ms=int(s.get("duration_ms", TICK_INTERVAL_MS)),
        )
        for s in denorm
    )


class OpenAICompatibleVLMClient:
    """Thread-safe pooled HTTP client for OpenAI-compatible Vision endpoints."""

    def __init__(
        self,
        config: VLMHTTPConfig,
        *,
        http_client: httpx.Client | None = None,
    ) -> None:
        self.config = config
        self._owns_client = http_client is None
        self._client = http_client or httpx.Client(
            timeout=httpx.Timeout(config.timeout_s, connect=min(config.timeout_s, 3.0)),
            limits=httpx.Limits(max_keepalive_connections=4, max_connections=8),
        )
        self._lock = threading.Lock()
        self.requests_total: int = 0
        self.requests_ok: int = 0
        self.requests_failed: int = 0
        self.last_error: str | None = None
        self._latencies_ms: list[float] = []

    def chat_text(
        self,
        *,
        system_prompt: str,
        user_text: str,
        image_blocks: list[dict[str, Any]],
        max_tokens: int | None = None,
        json_mode: bool = False,
    ) -> tuple[str, str]:
        """POST a multimodal chat completion request and return `(text, reasoning)`."""
        content: list[dict[str, Any]] = [{"type": "text", "text": user_text}, *image_blocks]
        effort = str(self.config.reasoning_effort or "off").strip().lower()
        thinking_on = bool(self.config.enable_thinking or effort not in ("", "off", "none"))
        payload: dict[str, Any] = {
            "model": self.config.model,
            "temperature": self.config.temperature,
            "max_tokens": max_tokens or self.config.max_tokens,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": content},
            ],
        }
        if json_mode and self.config.strict_json_mode and not thinking_on:
            payload["response_format"] = {"type": "json_object"}
        if self.config.extra_body:
            payload.update(self.config.extra_body)
        if effort and effort != "off" and "reasoning_effort" not in payload:
            payload["reasoning_effort"] = effort

        headers = {
            "Authorization": f"Bearer {self.config.resolved_api_key()}",
            "Content-Type": "application/json",
        }
        url = self.config.completions_url()
        t0 = time.perf_counter()
        try:
            resp = self._client.post(url, json=payload, headers=headers)
            # Gracefully retry without optional vendor fields if backend rejects them with 400
            if resp.status_code == 400 and any(
                k in payload for k in ("response_format", "reasoning_effort", "chat_template_kwargs")
            ):
                payload_retry = {
                    k: v
                    for k, v in payload.items()
                    if k not in ("response_format", "reasoning_effort", "chat_template_kwargs")
                }
                resp = self._client.post(url, json=payload_retry, headers=headers)
            # Polite single retry on transient 429 rate-limit burst
            if resp.status_code == 429:
                retry_s = min(8.0, float(resp.headers.get("retry-after") or 3.5))
                time.sleep(max(1.0, retry_s))
                resp = self._client.post(url, json=payload, headers=headers)
                if resp.status_code == 400 and any(
                    k in payload for k in ("response_format", "reasoning_effort", "chat_template_kwargs")
                ):
                    payload_retry = {
                        k: v
                        for k, v in payload.items()
                        if k not in ("response_format", "reasoning_effort", "chat_template_kwargs")
                    }
                    resp = self._client.post(url, json=payload_retry, headers=headers)
            resp.raise_for_status()
            data = resp.json()
            choices = data.get("choices") or []
            if not choices:
                raise ValueError("VLM response contained no choices")
            msg = choices[0].get("message") or {}
            raw_content = msg.get("content")
            if isinstance(raw_content, list):
                text = "\n".join(
                    str(part.get("text", ""))
                    for part in raw_content
                    if isinstance(part, dict) and part.get("type") == "text"
                )
            else:
                text = str(raw_content or "")
            reasoning_parts: list[str] = []
            # Support BOTH Qwen4 (`reasoning`) and Qwen3.5/DeepSeek (`reasoning_content`)
            for r_key in ("reasoning", "reasoning_content"):
                rv = msg.get(r_key)
                if isinstance(rv, str) and rv.strip():
                    reasoning_parts.append(rv.strip())
            for m in _THINK_BLOCK_RE.finditer(text):
                if m.group(1).strip():
                    reasoning_parts.append(m.group(1).strip())
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            with self._lock:
                self.requests_total += 1
                self.requests_ok += 1
                self._latencies_ms.append(elapsed_ms)
                if len(self._latencies_ms) > 500:
                    self._latencies_ms = self._latencies_ms[-500:]
            return text, " ".join(reasoning_parts)
        except Exception as exc:
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            with self._lock:
                self.requests_total += 1
                self.requests_failed += 1
                self.last_error = f"{type(exc).__name__}: {exc}"
                self._latencies_ms.append(elapsed_ms)
                if len(self._latencies_ms) > 500:
                    self._latencies_ms = self._latencies_ms[-500:]
            raise

    def chat_json(
        self,
        *,
        system_prompt: str,
        user_text: str,
        image_blocks: list[dict[str, Any]],
        max_tokens: int | None = None,
    ) -> dict[str, Any]:
        """POST a multimodal chat completion request and parse the returned JSON object."""
        text, reasoning = self.chat_text(
            system_prompt=system_prompt,
            user_text=user_text,
            image_blocks=image_blocks,
            max_tokens=max_tokens,
            json_mode=True,
        )
        try:
            parsed = extract_json_object(text)
        except Exception as exc:
            with self._lock:
                self.requests_ok = max(0, self.requests_ok - 1)
                self.requests_failed += 1
                self.last_error = f"{type(exc).__name__}: {exc}"
            raise
        if reasoning:
            parsed["_reasoning"] = reasoning
        return parsed

    def stats(self) -> dict[str, Any]:
        with self._lock:
            lats = sorted(self._latencies_ms)
            mean_ms = sum(lats) / len(lats) if lats else 0.0
            p95_ms = lats[min(len(lats) - 1, int(0.95 * len(lats)))] if lats else 0.0
            return {
                "base_url": self.config.base_url,
                "model": self.config.model,
                "image_mode": self.config.image_mode,
                "requests_total": self.requests_total,
                "requests_ok": self.requests_ok,
                "requests_failed": self.requests_failed,
                "mean_latency_ms": round(mean_ms, 2),
                "p95_latency_ms": round(p95_ms, 2),
                "last_error": self.last_error,
            }

    def close(self) -> None:
        if self._owns_client:
            try:
                self._client.close()
            except Exception:
                pass


def build_system1_system_prompt(output_format: str = "json") -> str:
    """Single source of truth for System 1 system prompt (shared 1:1 by live inference & SFT export)."""
    return SYSTEM1_DSL_SYSTEM_PROMPT if str(output_format or "json").lower() == "dsl" else SYSTEM1_VLM_SYSTEM_PROMPT


def build_system1_user_text(
    *,
    viewport: tuple[int, int],
    elapsed_s: float = 0.0,
    remaining_s: float | None = None,
    description: str = "",
    controls: str = "",
    tool_names: str = "sequence, click, drag, scroll, press_key, skip",
    image_mode: str = "single_image",
    has_prev_frame: bool = False,
    enable_visual_overlays: bool = True,
    blackboard_goal: str | None = None,
    blackboard_subgoals: list[str] | tuple[str, ...] | None = None,
    blackboard_target_spec: str | None = None,
    blackboard_reflect_notes: str | None = None,
    blackboard_key_map: dict[str, str] | None = None,
    suppress_stale_menu: bool = False,
    held: dict[str, Any] | None = None,
    last_action: dict[str, Any] | None = None,
    inflight_prefix: list[dict[str, Any]] | tuple[dict[str, Any], ...] | None = None,
    horizon_steps: int = 5,
    output_format: str = "json",
    stagnant_turns: int = 0,
    last_click_norm1000: tuple[float, float] | list[float] | None = None,
    loop_detected: bool = False,
    is_frozen: bool = False,
    failure_rules: list[str] | None = None,
    vicor_guide: str = "",
) -> str:
    """Shared 1:1 System 1 user-prompt builder used by BOTH live `vlm_client.py` and `export.py`."""
    vw, vh = max(1, int(viewport[0])), max(1, int(viewport[1]))
    overlay_note = (
        " Printed 100..900 border ruler & faint grid align 1:1 with [0..1000] coords; colored trails show moving objects."
        if enable_visual_overlays
        else ""
    )
    if last_click_norm1000 is not None and enable_visual_overlays:
        overlay_note += (
            f" Note: the red PREV marker is ONLY a debug annotation showing your previous click at "
            f"({int(round(last_click_norm1000[0]))},{int(round(last_click_norm1000[1]))}) (NOT an in-game object) — "
            f"if clicking a button/tile, adjust your click coordinates directly onto the button label."
        )
    mode_hint = (
        "Side-by-side motion strip [LEFT=previous | RIGHT=current]. Ground all coordinates on RIGHT half in [0..1000]."
        if (has_prev_frame and image_mode == "motion_strip")
        else (
            "Two full frames attached: Image 1 = previous, Image 2 = CURRENT. Ground on Image 2 in [0..1000]."
            if (has_prev_frame and image_mode == "multi_image")
            else "Single CURRENT frame attached (Decoupled Grounding). Ground all coordinates in [0..1000]."
        )
    ) + overlay_note
    lines = [
        f"Viewport: {vw}x{vh} | Elapsed: {float(elapsed_s):.1f}s"
        + (f" | Remaining: {float(remaining_s):.0f}s" if isinstance(remaining_s, (int, float)) else ""),
        f"Image Layout: {mode_hint}",
    ]
    if description.strip():
        lines.append(f"Game Description: {description.strip()[:550]}")
    if controls.strip():
        lines.append(f"Game Controls: {controls.strip()[:550]}")
    lines.append(f"Available Official Tools: {tool_names}")
    if blackboard_goal is not None:
        if suppress_stale_menu:
            lines.append(
                "Strategic Goal: Game is ALREADY ACTIVE (ignore stale start-screen plan) — use movement/aim/click controls to score!"
            )
        else:
            lines.append(f"Strategic Goal: {blackboard_goal}")
            if blackboard_subgoals:
                lines.append(f"Subgoals: {list(blackboard_subgoals)}")
            if blackboard_target_spec:
                lines.append(f"Visual Target Spec: {blackboard_target_spec}")
            if blackboard_reflect_notes:
                lines.append(f"Coach Notes: {blackboard_reflect_notes}")
        if blackboard_key_map:
            lines.append(f"Suggested Key Map: {json.dumps(blackboard_key_map)}")
    if held:
        held_norm: dict[str, Any] = {
            "keys": list(held.get("keys") or []),
            "buttons": list(held.get("buttons") or []),
        }
        ptr = held.get("pointer")
        if isinstance(ptr, (list, tuple)) and len(ptr) >= 2 and ptr[0] is not None and ptr[1] is not None:
            held_norm["pointer_1000"] = [
                max(0, min(1000, int(round(float(ptr[0]) * 1000.0 / max(vw - 1, 1))))),
                max(0, min(1000, int(round(float(ptr[1]) * 1000.0 / max(vh - 1, 1))))),
            ]
        lines.append(f"Currently Held Inputs: {json.dumps(held_norm)}")
    if last_action:
        la_brief = {k: last_action[k] for k in ("tool", "ok", "error", "notice") if k in last_action}
        if la_brief:
            lines.append(f"Last Action Outcome: {json.dumps(la_brief)}")
    if inflight_prefix:
        norm_prefix: list[dict[str, Any]] = []
        for st_item in inflight_prefix:
            copy_st = {k: v for k, v in st_item.items() if k in ("keys", "buttons", "duration_ms")}
            if st_item.get("x") is not None and st_item.get("y") is not None:
                copy_st["x"] = max(0, min(1000, int(round(float(st_item["x"]) * 1000.0 / max(vw - 1, 1)))))
                copy_st["y"] = max(0, min(1000, int(round(float(st_item["y"]) * 1000.0 / max(vh - 1, 1)))))
            norm_prefix.append(copy_st)
        lines.append(f"Inflight Prefix ([0..1000]): {json.dumps(norm_prefix)}")
    if failure_rules:
        lines.append("Failure Scratchpad (DO NOT REPEAT): " + " | ".join(failure_rules[:4]))
    if loop_detected:
        lines.append(
            "LOOP WARNING: Playfield frames are repeating cyclically! Break out of this oscillation with a new direction or action."
        )
    if is_frozen:
        lines.append(
            "FROZEN SCREEN: <0.02% pixels changed for 12+ turns. Check for a Game Over / Restart / Start prompt or try an untried control."
        )
    elif stagnant_turns >= 2:
        lines.append(
            f"WARNING: Screen pixels UNCHANGED for {stagnant_turns} turns — your last input had ZERO effect! "
            "Check the screenshot carefully: (a) if a Start/Play/Hero/Tower button is visible, click DIRECTLY on the center of its text/icon with a new [x,y] coordinate; "
            "(b) if gameplay is ALREADY active, switch to a DIFFERENT control from Game Controls (movement keys OR clicking an active tile/unit)."
        )
    if vicor_guide:
        lines.append(f"ViCoR Event Triggered — Visual Cue: {vicor_guide[:240]}")
    if str(output_format or "json").lower() == "dsl":
        lines.append("Respond with ONE terse DSL action line (click/rclick/drag/seq) + optional `# <=8 word note`.")
    else:
        lines.append(
            f"Respond with compact JSON: `thought` (<=12 words), `target_xy` ([x,y] in [0..1000]), and 2-{min(4, max(2, horizon_steps))} `steps`."
        )
    return "\n".join(lines)


class OpenAIVLMSystem1Backend:
    """Real OpenAI-compatible HTTP System 1 Reflex Actor for Arch 2 (`5 Hz` RTC)."""

    accepts_obs_context: bool = True

    def __init__(
        self,
        config: VLMHTTPConfig,
        *,
        client: OpenAICompatibleVLMClient | None = None,
        fallback_backend: System1BackendProtocol | None = None,
    ) -> None:
        self.config = config
        self.client = client or OpenAICompatibleVLMClient(config)
        self.fallback_backend = fallback_backend
        self.fallback_count: int = 0
        self.recorded_examples: list[dict[str, Any]] = []
        self.record_examples: bool = False

    def predict_chunk(
        self,
        prev_frame_rgb: np.ndarray | None,
        curr_frame_rgb: np.ndarray,
        blackboard: BlackboardSnapshot,
        inflight_prefix: tuple[dict[str, Any], ...],
        horizon_steps: int,
        viewport: tuple[int, int],
        tools: list[ToolSpec],
        *,
        obs_info: dict[str, Any] | None = None,
        held: dict[str, Any] | None = None,
        last_action: dict[str, Any] | None = None,
        elapsed_s: float = 0.0,
        stagnant_turns: int = 0,
        last_click_norm1000: tuple[float, float] | list[float] | None = None,
        loop_detected: bool = False,
        is_frozen: bool = False,
        failure_rules: list[str] | None = None,
        vicor_guide: str = "",
    ) -> ReflexPrediction:
        vw, vh = viewport
        info = obs_info or {}
        desc = str(info.get("description") or "").strip()
        controls = str(info.get("controls") or "").strip()
        rem_s = info.get("remaining_s")
        tool_names = ", ".join(t.name for t in tools) if tools else "sequence, click, drag, scroll, press_key, skip"
        use_dsl = str(self.config.output_format or "json").lower() == "dsl"
        user_text = build_system1_user_text(
            viewport=(vw, vh),
            elapsed_s=elapsed_s,
            remaining_s=float(rem_s) if isinstance(rem_s, (int, float)) else None,
            description=desc,
            controls=controls,
            tool_names=tool_names,
            image_mode=self.config.image_mode,
            has_prev_frame=prev_frame_rgb is not None,
            enable_visual_overlays=self.config.enable_visual_overlays,
            blackboard_goal=blackboard.goal if blackboard.version > 0 else None,
            blackboard_subgoals=blackboard.subgoal_hierarchy if blackboard.version > 0 else None,
            blackboard_target_spec=blackboard.target_spec if blackboard.version > 0 else None,
            blackboard_reflect_notes=blackboard.reflect_notes if blackboard.version > 0 else None,
            blackboard_key_map=blackboard.key_map_dict() if blackboard.version > 0 else None,
            suppress_stale_menu=bool(blackboard.version > 0 and stagnant_turns >= 2 and blackboard.is_menu_goal()),
            held=held,
            last_action=last_action,
            inflight_prefix=inflight_prefix,
            horizon_steps=horizon_steps,
            output_format=self.config.output_format,
            stagnant_turns=stagnant_turns,
            last_click_norm1000=last_click_norm1000,
            loop_detected=loop_detected,
            is_frozen=is_frozen,
            failure_rules=failure_rules,
            vicor_guide=vicor_guide,
        )
        image_blocks = encode_frames_for_vlm(
            prev_frame_rgb,
            curr_frame_rgb,
            image_mode=self.config.image_mode,
            max_image_dim=self.config.max_image_dim,
            jpeg_quality=self.config.jpeg_quality,
            enable_visual_overlays=self.config.enable_visual_overlays,
            last_click_norm1000=last_click_norm1000,
        )
        try:
            if use_dsl:
                raw_reply, reasoning = self.client.chat_text(
                    system_prompt=SYSTEM1_DSL_SYSTEM_PROMPT,
                    user_text=user_text,
                    image_blocks=image_blocks,
                    max_tokens=min(self.config.max_tokens, 96),
                    json_mode=False,
                )
                steps, target_xy, thought = parse_terse_dsl(
                    raw_reply,
                    viewport=viewport,
                    horizon_steps=horizon_steps,
                )
                if not thought and reasoning:
                    thought = reasoning[:240]
                if not steps:
                    steps = (make_sequence_step(duration_ms=TICK_INTERVAL_MS),)
                return ReflexPrediction(
                    target_xy=target_xy,
                    steps=steps,
                    confidence=0.85,
                    thought=thought,
                )
            data = self.client.chat_json(
                system_prompt=SYSTEM1_VLM_SYSTEM_PROMPT,
                user_text=user_text,
                image_blocks=image_blocks,
            )
            steps = sanitize_predicted_steps(
                data.get("steps") or data.get("action_sequence") or [],
                viewport=viewport,
                horizon_steps=horizon_steps,
                coords_are_norm1000=True,
            )
            target_xy: tuple[float, float] | None = None
            raw_xy = data.get("target_xy")
            if isinstance(raw_xy, dict) and "x" in raw_xy and "y" in raw_xy:
                raw_xy = [raw_xy["x"], raw_xy["y"]]
            if isinstance(raw_xy, (list, tuple)) and len(raw_xy) >= 2:
                try:
                    tx, ty = float(raw_xy[0]), float(raw_xy[1])
                    if math.isfinite(tx) and math.isfinite(ty):
                        # Accept either [0..1] or [0..1000] cleanly
                        if tx > 1.0 or ty > 1.0:
                            tx, ty = tx / 1000.0, ty / 1000.0
                        target_xy = (
                            float(np.clip(tx, 0.0, 1.0)),
                            float(np.clip(ty, 0.0, 1.0)),
                        )
                except (TypeError, ValueError):
                    target_xy = None
            thought = str(data.get("thought") or data.get("_reasoning") or "").strip()[:360]
            if not steps:
                steps = (make_sequence_step(duration_ms=TICK_INTERVAL_MS),)
            return ReflexPrediction(
                target_xy=target_xy,
                steps=steps,
                confidence=float(data.get("confidence", 0.85))
                if isinstance(data.get("confidence"), (int, float))
                else 0.85,
                thought=thought,
            )
        except Exception:
            self.fallback_count += 1
            if self.fallback_backend is not None:
                return self.fallback_backend.predict_chunk(
                    prev_frame_rgb=prev_frame_rgb,
                    curr_frame_rgb=curr_frame_rgb,
                    blackboard=blackboard,
                    inflight_prefix=inflight_prefix,
                    horizon_steps=horizon_steps,
                    viewport=viewport,
                    tools=tools,
                )
            return ReflexPrediction(
                target_xy=None,
                steps=(make_sequence_step(duration_ms=TICK_INTERVAL_MS),),
                confidence=0.0,
            )

    def stats(self) -> dict[str, Any]:
        return {**self.client.stats(), "fallback_count": self.fallback_count}

    def close(self) -> None:
        self.client.close()


class OpenAIVLMSystem2Backend:
    """Real OpenAI-compatible HTTP Async System 2 Strategic Coach for Arch 2."""

    accepts_contact_sheet: bool = True

    def __init__(
        self,
        config: VLMHTTPConfig,
        *,
        client: OpenAICompatibleVLMClient | None = None,
        fallback_backend: System2BackendProtocol | None = None,
    ) -> None:
        self.config = config
        self.client = client or OpenAICompatibleVLMClient(config)
        self.fallback_backend = fallback_backend
        self.fallback_count: int = 0
        self.recorded_examples: list[dict[str, Any]] = []
        self.record_examples: bool = False

    def plan_update(
        self,
        info: dict[str, Any],
        frame_rgb: np.ndarray,
        frame_num: int,
        last_action: dict[str, Any],
        current_blackboard: BlackboardSnapshot,
        *,
        contact_frames: list[tuple[np.ndarray, str]] | None = None,
    ) -> dict[str, Any]:
        stagnant = int(info.get("_stagnant_turns") or 0)
        failure_rules = info.get("_failure_rules") or []
        parts = [
            f"Frame: {frame_num}",
            f"Game Description: {info.get('description', '')}",
            f"Controls: {info.get('controls', '')}",
            f"Viewport: {info.get('width', '?')}x{info.get('height', '?')} | Remaining: {info.get('remaining_s', '?')}s",
            f"Last Action Result: {json.dumps(last_action)}",
        ]
        if contact_frames and len(contact_frames) >= 2:
            parts.append(
                f"Attached Image: {len(contact_frames)}-frame white-gutter chronological contact sheet ending at NOW."
            )
        if current_blackboard.version > 0:
            parts.append(
                f"Previous Blackboard: goal={current_blackboard.goal!r}, "
                f"target_spec={current_blackboard.target_spec!r}, "
                f"key_map={json.dumps(current_blackboard.key_map_dict())}"
            )
        if failure_rules:
            parts.append("Failure Scratchpad: " + " | ".join(str(r) for r in failure_rules[:6]))
        apc_kpi = str(info.get("_apc_kpi_line") or "").strip()
        if apc_kpi:
            parts.append(apc_kpi)
        if stagnant >= 2:
            parts.append(
                f"STAGNATION WARNING: Screen pixels have been UNCHANGED for {stagnant} turns! "
                "The previous plan had ZERO effect. Abandon any 'start game / menu' assumption — "
                "set an active gameplay goal using concrete movement or click controls from Controls."
            )
        parts.append("Return compact updated Shared Blackboard JSON.")
        user_text = "\n".join(parts)
        if contact_frames and len(contact_frames) >= 2:
            sheet_rgb = render_labeled_contact_sheet(
                contact_frames,
                gutter_px=12,
                tile_width=min(480, max(240, self.config.max_image_dim)),
            )
            sheet_jpg = encode_rgb_to_image_bytes(sheet_rgb, quality=self.config.jpeg_quality)
            image_blocks = [{"type": "image_url", "image_url": {"url": _jpeg_data_url(sheet_jpg)}}]
        else:
            image_blocks = encode_frames_for_vlm(
                None,
                frame_rgb,
                image_mode="single_image",
                max_image_dim=self.config.max_image_dim,
                jpeg_quality=self.config.jpeg_quality,
                enable_visual_overlays=False,
            )
        try:
            data = self.client.chat_json(
                system_prompt=SYSTEM2_VLM_SYSTEM_PROMPT,
                user_text=user_text,
                image_blocks=image_blocks,
            )
            patch: dict[str, Any] = {}
            if isinstance(data.get("goal"), str) and data["goal"].strip():
                patch["goal"] = data["goal"].strip()[:240]
            if isinstance(data.get("target_spec"), str) and data["target_spec"].strip():
                patch["target_spec"] = data["target_spec"].strip()[:200]
            if isinstance(data.get("reflect_notes"), str) and data["reflect_notes"].strip():
                patch["reflect_notes"] = data["reflect_notes"].strip()[:300]
            subs = data.get("subgoal_hierarchy")
            if isinstance(subs, list):
                cleaned_subs = tuple(
                    str(s.get("label") if isinstance(s, dict) else s).strip()[:100]
                    for s in subs[:6]
                    if str(s.get("label") if isinstance(s, dict) else s).strip()
                )
                if cleaned_subs:
                    patch["subgoal_hierarchy"] = cleaned_subs
            km = data.get("key_map")
            if isinstance(km, dict):
                cleaned_km = {
                    str(k).strip(): str(v).strip()
                    for k, v in km.items()
                    if isinstance(k, str) and isinstance(v, str) and k.strip() and v.strip()
                }
                if cleaned_km:
                    patch["key_map"] = cleaned_km
            raw_mode = data.get("mode")
            if isinstance(raw_mode, str) and raw_mode.strip().lower() in ("actor", "controller", "vicor", "turns"):
                patch["control_mode"] = raw_mode.strip().lower()
            raw_code = data.get("controller_code")
            if isinstance(raw_code, str) and raw_code.strip():
                patch["controller_code"] = raw_code.strip()
            raw_params = data.get("controller_params")
            if isinstance(raw_params, dict):
                cleaned_p: dict[str, float] = {}
                for pk, pv in raw_params.items():
                    if isinstance(pk, str) and isinstance(pv, (int, float)) and math.isfinite(float(pv)):
                        cleaned_p[pk.strip()[:48]] = float(pv)
                if cleaned_p:
                    patch["controller_params"] = cleaned_p
            raw_vg = data.get("visual_guide")
            if isinstance(raw_vg, str) and raw_vg.strip():
                patch["visual_guide"] = raw_vg.strip()[:240]
            if self.record_examples and patch and image_blocks:
                img_u = image_blocks[0].get("image_url", {}).get("url")
                if isinstance(img_u, str) and img_u:
                    clean_s2 = {k: v for k, v in data.items() if k != "_reasoning"}
                    self.recorded_examples.append(
                        {
                            "system_prompt": SYSTEM2_VLM_SYSTEM_PROMPT,
                            "user_text": user_text,
                            "image_url": img_u,
                            "completion": json.dumps(clean_s2, ensure_ascii=False),
                        }
                    )
            return patch
        except Exception:
            self.fallback_count += 1
            if self.fallback_backend is not None:
                return self.fallback_backend.plan_update(
                    info=info,
                    frame_rgb=frame_rgb,
                    frame_num=frame_num,
                    last_action=last_action,
                    current_blackboard=current_blackboard,
                )
            return {}

    def stats(self) -> dict[str, Any]:
        return {**self.client.stats(), "fallback_count": self.fallback_count}

    def close(self) -> None:
        self.client.close()
