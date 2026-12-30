"""Embedding-space predictive surprise module for Architecture 1 (official GGA v1.3).

Computes:
    z_t     = E_v(I_t)
    z_hat_t = f_phi(z_{t-1}, a_{t-1})
    s_t     = 1 - (z_t^T z_hat_t) / (||z_t||_2 ||z_hat_t||_2) in [0, 2]
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

import numpy as np

from gga_core.official import Action

_OFFICIAL_TOOL_ORDER: tuple[str, ...] = (
    "skip",
    "click",
    "move",
    "drag",
    "scroll",
    "press_key",
    "hold_keys",
    "key_down",
    "key_up",
    "wait",
    "sequence",
)


class VisionEncoderProtocol(Protocol):
    """Frozen vision encoder E_v returning a 1D pooled frame embedding z_t in R^d."""

    @property
    def embedding_dim(self) -> int: ...

    def encode(self, frame_rgb: np.ndarray) -> np.ndarray: ...


class PooledPatchVisionEncoder:
    """Fast deterministic CPU pooled-patch encoder for offline tests & baselines.

    Swap this adapter for the frozen ViT / SigLIP tower of `google/gemma-4-E4B-it`
    or `openbmb/MiniCPM-o-4_5` on GPU.
    """

    def __init__(self, embedding_dim: int = 128, grid_h: int = 4, grid_w: int = 8) -> None:
        self._dim = embedding_dim
        self.grid_h = grid_h
        self.grid_w = grid_w
        raw_dim = grid_h * grid_w * 3
        rng = np.random.default_rng(1337)
        proj = rng.normal(0.0, 1.0 / np.sqrt(raw_dim), size=(raw_dim, embedding_dim))
        self._proj = proj.astype(np.float32)

    @property
    def embedding_dim(self) -> int:
        return self._dim

    def encode(self, frame_rgb: np.ndarray) -> np.ndarray:
        h, w, _ = frame_rgb.shape
        y_edges = np.linspace(0, h, self.grid_h + 1, dtype=int)
        x_edges = np.linspace(0, w, self.grid_w + 1, dtype=int)
        patches = np.empty((self.grid_h, self.grid_w, 3), dtype=np.float32)
        for gy in range(self.grid_h):
            y0, y1 = y_edges[gy], max(y_edges[gy] + 1, y_edges[gy + 1])
            for gx in range(self.grid_w):
                x0, x1 = x_edges[gx], max(x_edges[gx] + 1, x_edges[gx + 1])
                patches[gy, gx] = frame_rgb[y0:y1, x0:x1].mean(axis=(0, 1)) / 255.0
        vec = patches.reshape(-1) @ self._proj
        norm = float(np.linalg.norm(vec))
        return (vec / norm) if norm > 1e-8 else np.zeros(self._dim, dtype=np.float32)


def encode_action_vector(
    action: Action | None,
    viewport: tuple[int, int] = (1600, 1000),
    action_dim: int = 16,
) -> np.ndarray:
    """Compact fixed-width encoding of an official GGA v1.3 `Action(tool, params, meta)`."""
    vec = np.zeros(action_dim, dtype=np.float32)
    if action is None:
        return vec
    if action.tool in _OFFICIAL_TOOL_ORDER:
        idx = _OFFICIAL_TOOL_ORDER.index(action.tool)
        if idx < min(11, action_dim):
            vec[idx] = 1.0
    params = action.params or {}
    w, h = max(viewport[0] - 1, 1), max(viewport[1] - 1, 1)
    if action_dim >= 14:
        vec[11] = float(params["x"]) / w if "x" in params else 0.5
        vec[12] = float(params["y"]) / h if "y" in params else 0.5
        steps = params.get("steps")
        vec[13] = min(len(steps) / 10.0, 2.0) if isinstance(steps, list) else 0.2
    key_hint = params.get("key")
    if not key_hint and isinstance(params.get("keys"), list) and params["keys"]:
        key_hint = params["keys"][0]
    if key_hint and action_dim > 14:
        bucket = 14 + (hash(str(key_hint)) % (action_dim - 14))
        vec[bucket] = 1.0
    return vec


def compute_cosine_surprise(z_t: np.ndarray, z_hat_t: np.ndarray) -> float:
    """Compute s_t = 1 - cos(z_t, z_hat_t) in [0.0, 2.0]."""
    z = np.asarray(z_t, dtype=np.float64)
    z_hat = np.asarray(z_hat_t, dtype=np.float64)
    denom = float(np.linalg.norm(z) * np.linalg.norm(z_hat))
    if denom <= 1e-12:
        return 1.0
    cos_sim = float(np.clip(np.dot(z, z_hat) / denom, -1.0, 1.0))
    return float(1.0 - cos_sim)


class EMADynamicsPredictor:
    """Zero-parameter EMA motion baseline predicting next frame embedding z_hat_t."""

    def __init__(self, alpha: float = 0.35) -> None:
        self.alpha = alpha
        self._ema: np.ndarray | None = None
        self._velocity: np.ndarray | None = None

    def reset(self) -> None:
        self._ema = None
        self._velocity = None

    def predict(
        self,
        z_prev: np.ndarray,
        action_prev: Action | None = None,
        viewport: tuple[int, int] = (1600, 1000),
    ) -> np.ndarray:
        del action_prev, viewport
        if self._ema is None:
            return z_prev.copy()
        if self._velocity is None:
            return self._ema.copy()
        return self._ema + self._velocity

    def update(
        self,
        z_prev: np.ndarray,
        action_prev: Action | None,
        z_curr: np.ndarray,
        viewport: tuple[int, int] = (1600, 1000),
    ) -> None:
        del action_prev, viewport
        delta = z_curr - z_prev
        if self._ema is None:
            self._ema = z_curr.copy()
            self._velocity = delta.copy()
        else:
            self._ema = (1.0 - self.alpha) * self._ema + self.alpha * z_curr
            assert self._velocity is not None
            self._velocity = (1.0 - self.alpha) * self._velocity + self.alpha * delta


class LinearDynamicsPredictor:
    """Lightweight online linear dynamics predictor z_hat_t = z_{t-1} + W [z_{t-1}; a_{t-1}]."""

    def __init__(
        self,
        embedding_dim: int,
        action_dim: int = 16,
        learning_rate: float = 0.05,
        l2_decay: float = 1e-4,
    ) -> None:
        self.embedding_dim = embedding_dim
        self.action_dim = action_dim
        self.learning_rate = learning_rate
        self.l2_decay = l2_decay
        self.weights = np.zeros((embedding_dim, embedding_dim + action_dim), dtype=np.float32)

    def reset(self) -> None:
        pass

    def reset_weights(self) -> None:
        self.weights.fill(0.0)

    def _features(
        self,
        z_prev: np.ndarray,
        action_prev: Action | None,
        viewport: tuple[int, int],
    ) -> np.ndarray:
        a_vec = encode_action_vector(action_prev, viewport=viewport, action_dim=self.action_dim)
        return np.concatenate([z_prev.astype(np.float32), a_vec], axis=0)

    def predict(
        self,
        z_prev: np.ndarray,
        action_prev: Action | None = None,
        viewport: tuple[int, int] = (1600, 1000),
    ) -> np.ndarray:
        feat = self._features(z_prev, action_prev, viewport)
        return z_prev + (self.weights @ feat)

    def update(
        self,
        z_prev: np.ndarray,
        action_prev: Action | None,
        z_curr: np.ndarray,
        viewport: tuple[int, int] = (1600, 1000),
    ) -> None:
        feat = self._features(z_prev, action_prev, viewport)
        pred_delta = self.weights @ feat
        true_delta = z_curr - z_prev
        err = pred_delta - true_delta
        feat_norm_sq = float(np.dot(feat, feat)) + 1.0
        step = self.learning_rate / feat_norm_sq
        self.weights -= step * np.outer(err, feat) + self.l2_decay * self.weights


@dataclass(frozen=True)
class SurpriseDecision:
    """Output of evaluating cosine surprise s_t against threshold tau."""

    surprise: float
    should_recalibrate: bool
    reason: str


class SurpriseGate:
    """Tracks z_{t-1}, predicts z_hat_t, and gates Fast Mode vs. Recalibration Mode."""

    def __init__(
        self,
        predictor: LinearDynamicsPredictor | EMADynamicsPredictor,
        threshold: float = 0.18,
        min_cooldown_ticks: int = 2,
    ) -> None:
        self.predictor = predictor
        self.threshold = threshold
        self.min_cooldown_ticks = min_cooldown_ticks
        self._last_z: np.ndarray | None = None
        self._last_recal_turn: int = -10_000
        self.history: list[float] = []

    def reset(self) -> None:
        self._last_z = None
        self._last_recal_turn = -10_000
        self.history.clear()
        self.predictor.reset()

    def step(
        self,
        turn: int,
        z_t: np.ndarray,
        prev_action: Action | None = None,
        viewport: tuple[int, int] = (1600, 1000),
        force_recalibrate: bool = False,
    ) -> SurpriseDecision:
        if self._last_z is None:
            self._last_z = z_t.copy()
            self._last_recal_turn = turn
            self.history.append(1.0)
            return SurpriseDecision(
                surprise=1.0,
                should_recalibrate=True,
                reason="initial_frame_calibration",
            )

        z_hat = self.predictor.predict(self._last_z, prev_action, viewport=viewport)
        surprise = compute_cosine_surprise(z_t, z_hat)
        self.history.append(surprise)
        self.predictor.update(self._last_z, prev_action, z_t, viewport=viewport)
        self._last_z = z_t.copy()

        if force_recalibrate:
            self._last_recal_turn = turn
            return SurpriseDecision(
                surprise=surprise,
                should_recalibrate=True,
                reason="forced_event_recalibration",
            )

        cooldown_ok = (turn - self._last_recal_turn) >= self.min_cooldown_ticks
        if surprise > self.threshold and cooldown_ok:
            self._last_recal_turn = turn
            return SurpriseDecision(
                surprise=surprise,
                should_recalibrate=True,
                reason=f"surprise_spike({surprise:.3f}>{self.threshold:.3f})",
            )
        return SurpriseDecision(
            surprise=surprise,
            should_recalibrate=False,
            reason="fast_mode",
        )
