"""16-Slot Recurrent Latent World-State Bank (2-Layer Gated Cross-Attention / GRU).

Maintains h_t in R^{16 x d} partitioned into four 4-slot bands:
- Slots 1-4  (0:4):    Phase representation
- Slots 5-8  (4:8):    Progress & hazard representation
- Slots 9-12 (8:12):   Option-Critic router representation
- Slots 13-16 (12:16): Persistent goal memory (soft-prompt embeddings P_t)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

from architectures.arch3_latent_world_option_critic.config import Arch3Config
from gga_core.official import Action

BAND_SLICES: dict[str, slice] = {
    "phase": slice(0, 4),
    "progress_hazard": slice(4, 8),
    "option_router": slice(8, 12),
    "goal_memory": slice(12, 16),
}

_OFFICIAL_TOOLS: tuple[str, ...] = (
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


def _sigmoid(x: np.ndarray) -> np.ndarray:
    clipped = np.clip(x, -30.0, 30.0)
    return 1.0 / (1.0 + np.exp(-clipped))


def _softmax(x: np.ndarray, axis: int = -1) -> np.ndarray:
    shifted = x - np.max(x, axis=axis, keepdims=True)
    exp = np.exp(shifted)
    return exp / np.maximum(exp.sum(axis=axis, keepdims=True), 1e-12)


def _layer_norm(x: np.ndarray, eps: float = 1e-5) -> np.ndarray:
    mean = x.mean(axis=-1, keepdims=True)
    var = x.var(axis=-1, keepdims=True)
    return (x - mean) / np.sqrt(var + eps)


def encode_prev_action(
    action: Action | None,
    viewport: tuple[int, int] = (1600, 1000),
    action_dim: int = 32,
) -> np.ndarray:
    """Embed official GGA v1.3 `Action(tool, params, meta)` into E_a(a_{t-1}) in R^{action_dim}."""
    vec = np.zeros(action_dim, dtype=np.float32)
    if action is None:
        return vec
    if action.tool in _OFFICIAL_TOOLS:
        idx = _OFFICIAL_TOOLS.index(action.tool)
        if idx < min(11, action_dim):
            vec[idx] = 1.0
    params = action.params or {}
    w, h = max(viewport[0] - 1, 1), max(viewport[1] - 1, 1)
    if action_dim >= 15:
        vec[11] = float(params["x"]) / w if "x" in params else 0.5
        vec[12] = float(params["y"]) / h if "y" in params else 0.5
        steps = params.get("steps")
        vec[13] = min(len(steps) / 10.0, 2.0) if isinstance(steps, list) else 0.2
        vec[14] = min(float(params.get("duration_ms", params.get("hold_ms", 100))) / 1000.0, 2.0)
    key_hint = params.get("key")
    if not key_hint and isinstance(params.get("keys"), list) and params["keys"]:
        key_hint = params["keys"][0]
    if key_hint and action_dim > 15:
        bucket = 15 + (hash(str(key_hint)) % (action_dim - 15))
        vec[bucket] = 1.0
    return vec


@dataclass
class _GatedCrossAttnGRULayer:
    """One layer of Gated Cross-Attention + GRU over the 16 latent slots."""

    wq: np.ndarray
    wk: np.ndarray
    wv: np.ndarray
    wo: np.ndarray
    w_z: np.ndarray
    u_z: np.ndarray
    w_r: np.ndarray
    u_r: np.ndarray
    w_h: np.ndarray
    u_h: np.ndarray

    @classmethod
    def initialize(cls, dim: int, rng: np.random.Generator) -> _GatedCrossAttnGRULayer:
        scale = np.float32(1.0 / np.sqrt(dim))

        def mat() -> np.ndarray:
            return rng.normal(0.0, scale, size=(dim, dim)).astype(np.float32)

        return cls(
            wq=mat(),
            wk=mat(),
            wv=mat(),
            wo=mat(),
            w_z=mat(),
            u_z=mat(),
            w_r=mat(),
            u_r=mat(),
            w_h=mat(),
            u_h=mat(),
        )

    def parameter_count(self) -> int:
        return sum(
            arr.size
            for arr in (
                self.wq,
                self.wk,
                self.wv,
                self.wo,
                self.w_z,
                self.u_z,
                self.w_r,
                self.u_r,
                self.w_h,
                self.u_h,
            )
        )

    def forward(self, slots: np.ndarray, context_tokens: np.ndarray) -> np.ndarray:
        d = slots.shape[-1]
        q = slots @ self.wq
        k = context_tokens @ self.wk
        v = context_tokens @ self.wv
        attn_logits = (q @ k.T) / np.sqrt(float(d))
        attn_weights = _softmax(attn_logits, axis=-1)
        attended = (attn_weights @ v) @ self.wo

        z_gate = _sigmoid(attended @ self.w_z + slots @ self.u_z)
        r_gate = _sigmoid(attended @ self.w_r + slots @ self.u_r)
        candidate = np.tanh(attended @ self.w_h + (r_gate * slots) @ self.u_h)
        next_slots = (1.0 - z_gate) * slots + z_gate * candidate
        return _layer_norm(next_slots).astype(np.float32)


class LatentStateBank:
    """Trainable (<25M) 16-slot recurrent latent state bank h_t in R^{16 x d}."""

    def __init__(self, config: Arch3Config | None = None, seed: int = 7) -> None:
        self.config = config or Arch3Config()
        rng = np.random.default_rng(seed)
        d = self.config.slot_dim
        v_scale = np.float32(1.0 / np.sqrt(self.config.vision_dim))
        a_scale = np.float32(1.0 / np.sqrt(self.config.action_embed_dim))

        self.init_slots = rng.normal(0.0, 0.05, size=(self.config.num_slots, d)).astype(
            np.float32
        )
        self.vision_proj = rng.normal(
            0.0, v_scale, size=(self.config.vision_dim, d)
        ).astype(np.float32)
        self.action_proj = rng.normal(
            0.0, a_scale, size=(self.config.action_embed_dim, d)
        ).astype(np.float32)
        self.layers = [
            _GatedCrossAttnGRULayer.initialize(d, rng)
            for _ in range(self.config.num_layers)
        ]
        self._state: np.ndarray = self.init_slots.copy()

    def reset(self) -> np.ndarray:
        self._state = self.init_slots.copy()
        return self._state.copy()

    @property
    def state(self) -> np.ndarray:
        return self._state

    def parameter_count(self) -> int:
        base = self.init_slots.size + self.vision_proj.size + self.action_proj.size
        return base + sum(layer.parameter_count() for layer in self.layers)

    def update(
        self,
        vision_features: np.ndarray,
        prev_action: Action | None = None,
        viewport: tuple[int, int] = (1600, 1000),
    ) -> np.ndarray:
        """Compute h_t = StateUpdate_psi(h_{t-1}, z_t, E_a(a_{t-1})) in R^{16 x d}."""
        z = np.asarray(vision_features, dtype=np.float32)
        if z.ndim == 1:
            z = z[None, :]
        v_tokens = z @ self.vision_proj
        a_vec = encode_prev_action(
            prev_action,
            viewport=viewport,
            action_dim=self.config.action_embed_dim,
        )
        a_token = (a_vec @ self.action_proj)[None, :]
        context = np.concatenate([v_tokens, a_token], axis=0)

        h = self._state
        for layer in self.layers:
            h = layer.forward(h, context)
        self._state = h
        return h.copy()

    @staticmethod
    def band_means(h_t: np.ndarray) -> dict[str, np.ndarray]:
        return {name: h_t[sl].mean(axis=0) for name, sl in BAND_SLICES.items()}

    @staticmethod
    def goal_memory_slots(h_t: np.ndarray) -> np.ndarray:
        return h_t[BAND_SLICES["goal_memory"]].copy()


def build_torch_state_bank(config: Arch3Config) -> Any:
    """Optional PyTorch `nn.Module` constructor for GPU distillation training."""
    try:
        import torch
        import torch.nn as nn
    except ImportError as exc:
        raise RuntimeError(
            "PyTorch is not installed. Run `pip install -e .[ml]` for GPU training."
        ) from exc

    class TorchLatentWorldStateModule(nn.Module):
        def __init__(self, cfg: Arch3Config) -> None:
            super().__init__()
            self.cfg = cfg
            self.init_slots = nn.Parameter(
                torch.randn(1, cfg.num_slots, cfg.slot_dim) * 0.02
            )
            self.vision_proj = nn.Linear(cfg.vision_dim, cfg.slot_dim)
            self.action_proj = nn.Linear(cfg.action_embed_dim, cfg.slot_dim)
            self.attns = nn.ModuleList(
                [
                    nn.MultiheadAttention(cfg.slot_dim, num_heads=4, batch_first=True)
                    for _ in range(cfg.num_layers)
                ]
            )
            self.grus = nn.ModuleList(
                [nn.GRUCell(cfg.slot_dim, cfg.slot_dim) for _ in range(cfg.num_layers)]
            )
            self.norms = nn.ModuleList(
                [nn.LayerNorm(cfg.slot_dim) for _ in range(cfg.num_layers)]
            )
            self.phase_head = nn.Linear(cfg.slot_dim, 5)
            self.progress_head = nn.Linear(cfg.slot_dim, 4)
            self.option_head = nn.Linear(cfg.slot_dim, 5)
            self.soft_prompt_proj = nn.Linear(cfg.slot_dim, cfg.llm_embed_dim)

        def forward(self, h_prev: Any, vision_tokens: Any, action_embed: Any) -> dict[str, Any]:
            bsz = vision_tokens.shape[0]
            h = self.init_slots.expand(bsz, -1, -1) if h_prev is None else h_prev
            ctx = torch.cat(
                [self.vision_proj(vision_tokens), self.action_proj(action_embed).unsqueeze(1)],
                dim=1,
            )
            for attn, gru, norm in zip(self.attns, self.grus, self.norms, strict=True):
                upd, _ = attn(h, ctx, ctx)
                h_flat = gru(
                    upd.reshape(-1, self.cfg.slot_dim),
                    h.reshape(-1, self.cfg.slot_dim),
                )
                h = norm(h_flat.reshape(bsz, self.cfg.num_slots, self.cfg.slot_dim))
            return {
                "h_t": h,
                "phase_logits": self.phase_head(h[:, 0:4, :].mean(dim=1)),
                "progress_raw": self.progress_head(h[:, 4:8, :].mean(dim=1)),
                "option_logits": self.option_head(h[:, 8:12, :].mean(dim=1)),
                "soft_prompts": self.soft_prompt_proj(h[:, 12:16, :]),
            }

    module = TorchLatentWorldStateModule(config)
    total_params = sum(p.numel() for p in module.parameters() if p.requires_grad)
    if total_params >= config.max_trainable_params:
        raise ValueError(
            f"TorchLatentWorldStateModule has {total_params:,} trainable params "
            f"(limit: {config.max_trainable_params:,})."
        )
    return module
