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
_VALID_BUTTONS = frozenset({"left", "middle", "right"})

SYSTEM1_VLM_SYSTEM_PROMPT = (
    "You are System 1 (fast 5 Hz visual reflex controller) for a Generalist Gaming Agent "
    "under Kaggle GGA API v1.3. Output ONLY a compact JSON object — no prose, no markdown:\n"
    "{\n"
    '  "target_xy": [x_0_1000, y_0_1000],\n'
    '  "steps": [\n'
    '    {"keys": ["ArrowRight"], "buttons": [], "x": 500, "y": 500, "duration_ms": 200}\n'
    "  ]\n"
    "}\n"
    "Rules:\n"
    "- Coordinates x, y, and target_xy MUST be integers in [0, 1000] (0=left/top, 1000=right/bottom).\n"
    "- Omit x and y unless clicking/moving the pointer; if present, include BOTH x and y.\n"
    "- buttons items must be from ['left', 'middle', 'right']. Max 8 keys per step.\n"
    "- duration_ms is an integer in [0, 2000] (typically 200 ms per step).\n"
    "- Return `steps: []` ONLY when keeping the current in-flight program (`skip`) is optimal.\n"
)

SYSTEM2_VLM_SYSTEM_PROMPT = (
    "You are System 2 (asynchronous strategic planner) for a Generalist Gaming Agent. "
    "Inspect the game screenshot, brief, controls, and last action outcome, then output ONLY "
    "a compact JSON object updating the Shared Blackboard B_t:\n"
    "{\n"
    '  "goal": "<concise current objective>",\n'
    '  "subgoal_hierarchy": ["step_1", "step_2", "step_3"],\n'
    '  "target_spec": "<visual target for System 1 to ground>",\n'
    '  "key_map": {"move_left": "ArrowLeft", "move_right": "ArrowRight", '
    '"move_up": "ArrowUp", "move_down": "ArrowDown", "action": "Space"},\n'
    '  "reflect_notes": "<short tactical feedback or refusal recovery note>"\n'
    "}\n"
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
    max_tokens: int = 256
    temperature: float = 0.0
    image_mode: str = "motion_strip"  # "motion_strip" | "multi_image"
    jpeg_quality: int = 80
    max_image_dim: int = 768
    strict_json_mode: bool = True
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
    image_mode: str = "motion_strip",
    max_image_dim: int = 768,
    jpeg_quality: int = 80,
) -> list[dict[str, Any]]:
    """Build OpenAI vision `content` image blocks matching our training export format."""
    curr_small = _resize_rgb_if_needed(curr_frame_rgb, max_image_dim)
    curr_jpg = encode_rgb_to_image_bytes(curr_small, quality=jpeg_quality)

    if prev_frame_rgb is None:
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
    """Robustly parse a JSON object from raw VLM text (handles fences & surrounding text)."""
    text = (raw_text or "").strip()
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
        keys_in = item.get("keys") or []
        keys = [str(k) for k in keys_in if isinstance(k, str) and k][:MAX_KEYS]

        btns_in = item.get("buttons") or []
        buttons = [
            str(b).lower()
            for b in btns_in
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
        if self.config.strict_json_mode:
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
            if resp.status_code == 400 and self.config.strict_json_mode and "response_format" in payload:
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
            parsed = extract_json_object(text)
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
    ) -> ReflexPrediction:
        vw, vh = viewport
        mode_hint = (
            "Side-by-side motion strip [LEFT=previous frame I_{t-1} | RIGHT=current frame I_t]. "
            "Ground all coordinates inside the RIGHT (current) half in [0..1000]."
            if (prev_frame_rgb is not None and self.config.image_mode == "motion_strip")
            else "Sequential frames (previous then current)."
        )
        user_text = (
            f"Viewport: {vw}x{vh} (predict coords in [0..1000] normalized space)\n"
            f"Image Layout: {mode_hint}\n"
            f"Blackboard Goal: {blackboard.goal}\n"
            f"Subgoals: {list(blackboard.subgoal_hierarchy)}\n"
            f"Target Spec: {blackboard.target_spec}\n"
            f"Key Map: {json.dumps(blackboard.key_map_dict())}\n"
            f"Coach Notes: {blackboard.reflect_notes}\n"
            f"Inflight Prefix (already queued for first d ticks): {json.dumps(list(inflight_prefix))}\n"
            f"Predict up to {horizon_steps} official steps (200 ms cadence) as JSON."
        )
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
            if not steps:
                steps = (make_sequence_step(duration_ms=TICK_INTERVAL_MS),)
            return ReflexPrediction(
                target_xy=target_xy,
                steps=steps,
                confidence=float(data.get("confidence", 0.85))
                if isinstance(data.get("confidence"), (int, float))
                else 0.85,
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
        user_text = (
            f"Frame: {frame_num}\n"
            f"Game Description: {info.get('description', '')}\n"
            f"Controls: {info.get('controls', '')}\n"
            f"Viewport: {info.get('width', '?')}x{info.get('height', '?')} | "
            f"Remaining: {info.get('remaining_s', '?')}s\n"
            f"Last Action Result: {json.dumps(last_action)}\n"
            f"Current Blackboard: goal={current_blackboard.goal!r}, "
            f"target_spec={current_blackboard.target_spec!r}, "
            f"key_map={json.dumps(current_blackboard.key_map_dict())}\n"
            "Return updated Shared Blackboard JSON."
        )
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
