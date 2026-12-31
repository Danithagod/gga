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

_JSON_FENCE_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL | re.IGNORECASE)
_THINK_BLOCK_RE = re.compile(r"<think>(.*?)</think>", re.DOTALL | re.IGNORECASE)
_VALID_BUTTONS = frozenset({"left", "middle", "right"})

SYSTEM1_VLM_SYSTEM_PROMPT = (
    "You are an expert Generalist Gaming Agent playing a live browser game under Kaggle GGA API v1.3.\n"
    "Output ONLY a compact valid JSON object (NO markdown, NO extra text):\n"
    '{"thought":"<MAX 12 WORDS: state + target [x,y] + action>","target_xy":[500,500],"steps":[...]}\n'
    "Strict Rules:\n"
    "- KEEP `thought` ULTRA-SHORT (<=12 words, telegraphic, e.g. 'Active: move right + shoot drone [340,420]'). Never write long paragraphs.\n"
    "- SCORE 0 DOES NOT MEAN MENU! If a character, ship, car, grid, map, or HUD hearts/lives/timer are visible without a blocking centered Start/Play button, the game is ALREADY LIVE — NEVER spam Space/Enter to 'start' an active game; move, aim, click tiles, or shoot to score!\n"
    "- TRUST THE SCREENSHOT over any stale Coach goal. Your `steps` MUST match your `thought`.\n"
    "- NEVER click Restart/Reset/Menu/Mute HUD buttons or press R/Escape unless GAME OVER / RETRY is explicitly shown.\n"
    "- All coordinates (target_xy, x, y) are integers in [0,1000] (0=left/top, 1000=right/bottom) of the CURRENT frame.\n"
    "- Output 2 to 4 steps per turn (200 ms each). Omit buttons/x/y on pure keyboard steps; include both x and y whenever buttons is non-empty.\n"
    "Examples:\n"
    '  - Platformer run+jump: [{"keys":["ArrowRight"],"duration_ms":200},{"keys":["ArrowRight","Space"],"duration_ms":200},{"keys":["ArrowRight"],"duration_ms":200}]\n'
    '  - Shooter move+aim+fire: [{"keys":["d","Space"],"buttons":["left"],"x":720,"y":310,"duration_ms":200},{"keys":["d","Space"],"buttons":["left"],"x":720,"y":310,"duration_ms":200}]\n'
    '  - Click tile/button: [{"buttons":["left"],"x":500,"y":600,"duration_ms":100},{"duration_ms":100}]\n'
)

SYSTEM2_VLM_SYSTEM_PROMPT = (
    "You are System 2 (concise strategic game coach) for a Generalist Gaming Agent. "
    "Inspect the CURRENT screenshot, Game Description, and Controls, then output ONLY a compact JSON object "
    "updating Shared Blackboard B_t (keep every field short, <15 words each):\n"
    "{\n"
    '  "goal": "<immediate active objective for what is CURRENTLY on screen>",\n'
    '  "subgoal_hierarchy": ["immediate_step", "next_step", "scoring_loop"],\n'
    '  "target_spec": "<exact visual enemy, collectible, tile, or Start button>",\n'
    '  "key_map": {"move_left": "<key>", "move_right": "<key>", "move_up": "<key>", "move_down": "<key>", "action": "<key_or_left_click>"},\n'
    '  "reflect_notes": "<short tactical tip using exact controls from brief>"\n'
    "}\n"
    "CRITICAL RULES:\n"
    "- SCORE 0 DOES NOT MEAN MENU! Only say the game is on a title/menu screen if a literal centered Title/Start/Play/Deploy overlay blocks the playfield.\n"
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
    image_mode: str = "multi_image"  # "multi_image" | "single_image" | "motion_strip"
    jpeg_quality: int = 82
    max_image_dim: int = 640
    strict_json_mode: bool = True
    enable_thinking: bool = False
    extra_body: dict[str, Any] = field(default_factory=dict)

    def resolved_api_key(self) -> str:
        if self.api_key:
            return self.api_key
        if self.api_key_env:
            val = os.environ.get(self.api_key_env)
            if val:
                return val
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
    image_mode: str = "multi_image",
    max_image_dim: int = 640,
    jpeg_quality: int = 82,
) -> list[dict[str, Any]]:
    """Build OpenAI vision `content` image blocks matching our training export format."""
    curr_small = _resize_rgb_if_needed(curr_frame_rgb, max_image_dim)
    curr_jpg = encode_rgb_to_image_bytes(curr_small, quality=jpeg_quality)

    if prev_frame_rgb is None or image_mode == "single_image":
        return [{"type": "image_url", "image_url": {"url": _jpeg_data_url(curr_jpg)}}]

    prev_small = _resize_rgb_if_needed(prev_frame_rgb, max_image_dim)
    prev_jpg = encode_rgb_to_image_bytes(prev_small, quality=jpeg_quality)

    if image_mode == "multi_image":
        return [
            {"type": "image_url", "image_url": {"url": _jpeg_data_url(prev_jpg)}},
            {"type": "image_url", "image_url": {"url": _jpeg_data_url(curr_jpg)}},
        ]

    strip_jpg = make_motion_strip_jpeg([prev_jpg, curr_jpg], quality=jpeg_quality)
    return [{"type": "image_url", "image_url": {"url": _jpeg_data_url(strip_jpg)}}]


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

    def chat_json(
        self,
        *,
        system_prompt: str,
        user_text: str,
        image_blocks: list[dict[str, Any]],
        max_tokens: int | None = None,
    ) -> dict[str, Any]:
        """POST a multimodal chat completion request and parse the returned JSON object."""
        content: list[dict[str, Any]] = [{"type": "text", "text": user_text}, *image_blocks]
        payload: dict[str, Any] = {
            "model": self.config.model,
            "temperature": self.config.temperature,
            "max_tokens": max_tokens or self.config.max_tokens,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": content},
            ],
        }
        if self.config.strict_json_mode and not self.config.enable_thinking:
            payload["response_format"] = {"type": "json_object"}
        if self.config.extra_body:
            payload.update(self.config.extra_body)

        headers = {
            "Authorization": f"Bearer {self.config.resolved_api_key()}",
            "Content-Type": "application/json",
        }
        url = self.config.completions_url()
        t0 = time.perf_counter()
        try:
            resp = self._client.post(url, json=payload, headers=headers)
            # Some local llama.cpp builds reject response_format json_object; retry once without it
            if resp.status_code == 400 and "response_format" in payload:
                payload_retry = {k: v for k, v in payload.items() if k != "response_format"}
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
            rc = msg.get("reasoning_content")
            if isinstance(rc, str) and rc.strip():
                reasoning_parts.append(rc.strip())
            for m in _THINK_BLOCK_RE.finditer(text):
                if m.group(1).strip():
                    reasoning_parts.append(m.group(1).strip())
            parsed = extract_json_object(text)
            if reasoning_parts and not parsed.get("thought"):
                parsed["_reasoning"] = " ".join(reasoning_parts)
            elif reasoning_parts:
                parsed["_reasoning"] = " ".join(reasoning_parts)
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            with self._lock:
                self.requests_total += 1
                self.requests_ok += 1
                self._latencies_ms.append(elapsed_ms)
                if len(self._latencies_ms) > 500:
                    self._latencies_ms = self._latencies_ms[-500:]
            return parsed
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
    ) -> ReflexPrediction:
        vw, vh = viewport
        info = obs_info or {}
        desc = str(info.get("description") or "").strip()
        controls = str(info.get("controls") or "").strip()
        rem_s = info.get("remaining_s")
        tool_names = ", ".join(t.name for t in tools) if tools else "sequence, click, drag, scroll, press_key, skip"
        mode_hint = (
            "Side-by-side motion strip [LEFT=previous frame I_{t-1} | RIGHT=current frame I_t]. "
            "Ground all coordinates inside the RIGHT (current) half in [0..1000]."
            if (prev_frame_rgb is not None and self.config.image_mode == "motion_strip")
            else (
                "Two full frames attached in order: Image 1 = previous frame, Image 2 = CURRENT frame. "
                "Ground all coordinates on Image 2 (CURRENT frame) in [0..1000]."
                if prev_frame_rgb is not None
                else "Single CURRENT frame attached. Ground all coordinates in [0..1000]."
            )
        )
        lines = [
            f"Viewport: {vw}x{vh} | Elapsed: {elapsed_s:.1f}s"
            + (f" | Remaining: {float(rem_s):.0f}s" if isinstance(rem_s, (int, float)) else ""),
            f"Image Layout: {mode_hint}",
        ]
        if desc:
            lines.append(f"Game Description: {desc[:550]}")
        if controls:
            lines.append(f"Game Controls: {controls[:550]}")
        lines.append(f"Available Official Tools: {tool_names}")
        if blackboard.version > 0:
            suppress_stale_menu = stagnant_turns >= 2 and blackboard.is_menu_goal()
            if suppress_stale_menu:
                lines.append(
                    "Strategic Goal: Game is ALREADY ACTIVE (ignore stale start-screen plan) — use movement/aim/click controls to score!"
                )
            else:
                lines.append(f"Strategic Goal: {blackboard.goal}")
                lines.append(f"Subgoals: {list(blackboard.subgoal_hierarchy)}")
                lines.append(f"Visual Target Spec: {blackboard.target_spec}")
                if blackboard.reflect_notes:
                    lines.append(f"Coach Notes: {blackboard.reflect_notes}")
            lines.append(f"Suggested Key Map: {json.dumps(blackboard.key_map_dict())}")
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
            la_brief = {
                k: last_action[k]
                for k in ("tool", "ok", "error", "notice")
                if k in last_action
            }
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
        if stagnant_turns >= 2:
            lines.append(
                f"WARNING: Screen pixels UNCHANGED for {stagnant_turns} turns! "
                "Your previous action had ZERO effect. STOP pressing Space/Enter/R to 'start' — the game is likely ALREADY ACTIVE. "
                "Switch NOW to a DIFFERENT gameplay input from Game Controls (e.g., ArrowRight/d/w/ArrowUp to move, or left-click an active board tile/unit)."
            )
        lines.append(
            f"Respond with compact JSON: `thought` (<=12 words), `target_xy` ([x,y] in [0..1000]), and 2-{min(4, max(2, horizon_steps))} `steps`."
        )
        user_text = "\n".join(lines)
        image_blocks = encode_frames_for_vlm(
            prev_frame_rgb,
            curr_frame_rgb,
            image_mode=self.config.image_mode,
            max_image_dim=self.config.max_image_dim,
            jpeg_quality=self.config.jpeg_quality,
        )
        try:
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

    def plan_update(
        self,
        info: dict[str, Any],
        frame_rgb: np.ndarray,
        frame_num: int,
        last_action: dict[str, Any],
        current_blackboard: BlackboardSnapshot,
    ) -> dict[str, Any]:
        stagnant = int(info.get("_stagnant_turns") or 0)
        parts = [
            f"Frame: {frame_num}",
            f"Game Description: {info.get('description', '')}",
            f"Controls: {info.get('controls', '')}",
            f"Viewport: {info.get('width', '?')}x{info.get('height', '?')} | Remaining: {info.get('remaining_s', '?')}s",
            f"Last Action Result: {json.dumps(last_action)}",
        ]
        if current_blackboard.version > 0:
            parts.append(
                f"Previous Blackboard: goal={current_blackboard.goal!r}, "
                f"target_spec={current_blackboard.target_spec!r}, "
                f"key_map={json.dumps(current_blackboard.key_map_dict())}"
            )
        if stagnant >= 2:
            parts.append(
                f"STAGNATION WARNING: Screen pixels have been UNCHANGED for {stagnant} turns! "
                "The previous plan had ZERO effect. Abandon any 'start game / menu' assumption — "
                "set an active gameplay goal using concrete movement or click controls from Controls."
            )
        parts.append("Return compact updated Shared Blackboard JSON.")
        user_text = "\n".join(parts)
        image_blocks = encode_frames_for_vlm(
            None,
            frame_rgb,
            image_mode="multi_image",
            max_image_dim=self.config.max_image_dim,
            jpeg_quality=self.config.jpeg_quality,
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
