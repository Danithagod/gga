"""O(1) 3-Band Bounded KV-Cache manager for Architecture 1 (official GGA v1.3).

Maintains three strictly bounded contiguous KV segments across 10-minute episodes:
- Band A (Pinned Sinks + Brief): L_A <= 256 tokens, never evicted.
- Band B (Structured State Block): L_B <= 128 tokens, overwritten in-place on recalibration.
- Band C (Rolling Visual Window): Last W in {2, 3, 4} frames; older frames evicted immediately.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any


def _approx_token_count(text: str) -> int:
    words = text.split()
    return max(1, int(len(words) * 1.3)) if words else 0


def _truncate_to_token_budget(text: str, max_tokens: int) -> str:
    max_words = max(1, int(max_tokens / 1.3))
    words = text.split()
    if len(words) <= max_words:
        return text
    return " ".join(words[:max_words])


@dataclass
class BeliefBlock:
    """Structured state compressed into Band B: [GOAL | HIERARCHY | ACCOMPLISHED | RULES]."""

    goal: str = "Explore game state and identify objective"
    hierarchy: list[str] = field(default_factory=lambda: ["start_game", "score_points"])
    accomplished: list[str] = field(default_factory=list)
    rules: list[str] = field(default_factory=list)

    def render(self, max_tokens: int = 128) -> str:
        raw = (
            f"[GOAL] {self.goal} | "
            f"[HIERARCHY] {' > '.join(self.hierarchy)} | "
            f"[ACCOMPLISHED] {', '.join(self.accomplished[-4:]) or 'none'} | "
            f"[RULES] {'; '.join(self.rules[-4:]) or 'observing'}"
        )
        return _truncate_to_token_budget(raw, max_tokens=max_tokens)


@dataclass
class VisualFrameKVSlot:
    """Metadata and optional backend KV tensor payload for one frame in Band C."""

    frame: int
    token_count: int
    kv_handle: Any = None


class ThreeBandKVCache:
    """Enforces O(1) bounded memory across Band A, Band B, and Band C."""

    def __init__(
        self,
        *,
        band_a_max_tokens: int = 256,
        band_b_max_tokens: int = 128,
        band_c_window_frames: int = 3,
        visual_tokens_per_frame: int = 140,
    ) -> None:
        if not (2 <= band_c_window_frames <= 4):
            raise ValueError(
                f"band_c_window_frames must lie in {{2, 3, 4}}, got {band_c_window_frames}"
            )
        self.band_a_max_tokens = band_a_max_tokens
        self.band_b_max_tokens = band_b_max_tokens
        self.band_c_window_frames = band_c_window_frames
        self.visual_tokens_per_frame = visual_tokens_per_frame

        self._band_a_text: str = ""
        self._band_a_tokens: int = 0
        self._band_a_kv: Any = None

        self._belief = BeliefBlock()
        self._band_b_text: str = self._belief.render(band_b_max_tokens)
        self._band_b_tokens: int = min(
            band_b_max_tokens, _approx_token_count(self._band_b_text)
        )
        self._band_b_kv: Any = None
        self.band_b_rewrites: int = 0

        self._band_c: deque[VisualFrameKVSlot] = deque(maxlen=band_c_window_frames)
        self.evicted_visual_frames: int = 0

    def pin_brief_from_info(self, info: Mapping[str, Any], kv_handle: Any = None) -> None:
        """Populate Band A from official `obs.info` (safe when `game_id` is withheld)."""
        game_label = str(info.get("game_id") or info.get("title") or "hidden_game")
        desc = str(info.get("description") or "")
        controls = str(info.get("controls") or "")
        vp = f"{info.get('width', 1600)}x{info.get('height', 1000)}"
        raw = f"[SINK] GAME={game_label} ({vp}) | DESC={desc} | CONTROLS={controls}"
        self._band_a_text = _truncate_to_token_budget(raw, self.band_a_max_tokens)
        self._band_a_tokens = min(
            self.band_a_max_tokens, _approx_token_count(self._band_a_text)
        )
        self._band_a_kv = kv_handle

    def overwrite_belief(self, belief: BeliefBlock, kv_handle: Any = None) -> None:
        """Overwrite Band B in-place during Recalibration Mode (never appends)."""
        self._belief = belief
        self._band_b_text = belief.render(self.band_b_max_tokens)
        self._band_b_tokens = min(
            self.band_b_max_tokens, _approx_token_count(self._band_b_text)
        )
        self._band_b_kv = kv_handle
        self.band_b_rewrites += 1

    def push_visual_frame(
        self,
        frame: int,
        token_count: int | None = None,
        kv_handle: Any = None,
    ) -> VisualFrameKVSlot | None:
        """Append latest frame KV to Band C, immediately evicting oldest frame if full."""
        evicted: VisualFrameKVSlot | None = None
        if len(self._band_c) == self.band_c_window_frames:
            evicted = self._band_c.popleft()
            self.evicted_visual_frames += 1

        tokens = min(
            self.visual_tokens_per_frame,
            token_count if token_count is not None else self.visual_tokens_per_frame,
        )
        self._band_c.append(
            VisualFrameKVSlot(frame=frame, token_count=tokens, kv_handle=kv_handle)
        )
        return evicted

    def reset_episode(self, info: Mapping[str, Any] | None = None) -> None:
        self._band_c.clear()
        self.evicted_visual_frames = 0
        self.band_b_rewrites = 0
        self.pin_brief_from_info(info or {})
        self.overwrite_belief(BeliefBlock())

    @property
    def belief(self) -> BeliefBlock:
        return self._belief

    @property
    def band_a_text(self) -> str:
        return self._band_a_text

    @property
    def band_b_text(self) -> str:
        return self._band_b_text

    @property
    def band_c_frames(self) -> tuple[int, ...]:
        return tuple(slot.frame for slot in self._band_c)

    @property
    def total_tokens(self) -> int:
        band_c_tokens = sum(slot.token_count for slot in self._band_c)
        return self._band_a_tokens + self._band_b_tokens + band_c_tokens

    @property
    def max_token_cap(self) -> int:
        return (
            self.band_a_max_tokens
            + self.band_b_max_tokens
            + self.band_c_window_frames * self.visual_tokens_per_frame
        )

    def stats(self) -> dict[str, Any]:
        return {
            "band_a_tokens": self._band_a_tokens,
            "band_b_tokens": self._band_b_tokens,
            "band_c_frames": len(self._band_c),
            "band_c_frame_ids": list(self.band_c_frames),
            "total_tokens": self.total_tokens,
            "max_token_cap": self.max_token_cap,
            "band_b_rewrites": self.band_b_rewrites,
            "evicted_visual_frames": self.evicted_visual_frames,
        }
