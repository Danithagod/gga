"""Four specialized 4-slot auxiliary heads & Option-Critic router for Architecture 3.

1. Slots 1-4  (0:4)   -> Phase classifier: {menu, active, dialogue, game_over, stuck}
2. Slots 5-8  (4:8)   -> Progress & hazard estimator: score_delta {-1, 0, +1}, urgency [0, 1]
3. Slots 9-12 (8:12)  -> Option router pi_Omega: {click_ui, track_collect, evade, explore, invoke_llm_replan}
4. Slots 13-16 (12:16) -> Persistent goal memory soft prompts P_t in R^{4 x d_llm}
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

import numpy as np

from architectures.arch3_latent_world_option_critic.config import Arch3Config
from architectures.arch3_latent_world_option_critic.state_bank import LatentStateBank
from gga_core.protocol_helpers import Phase

PHASE_ORDER: tuple[Phase, ...] = (
    Phase.MENU,
    Phase.ACTIVE,
    Phase.DIALOGUE,
    Phase.GAME_OVER,
    Phase.STUCK,
)


class Option(str, Enum):
    """Discrete high-level options emitted by the Option-Critic router pi_Omega."""

    CLICK_UI = "click_ui"
    TRACK_COLLECT = "track_collect"
    EVADE = "evade"
    EXPLORE = "explore"
    INVOKE_LLM_REPLAN = "invoke_llm_replan"


OPTION_ORDER: tuple[Option, ...] = (
    Option.CLICK_UI,
    Option.TRACK_COLLECT,
    Option.EVADE,
    Option.EXPLORE,
    Option.INVOKE_LLM_REPLAN,
)

SCORE_DELTA_CLASSES: tuple[int, ...] = (-1, 0, 1)


def _softmax(logits: np.ndarray) -> np.ndarray:
    shifted = logits - np.max(logits)
    exp = np.exp(shifted)
    return exp / np.maximum(exp.sum(), 1e-12)


def _sigmoid(x: float) -> float:
    return float(1.0 / (1.0 + np.exp(-float(np.clip(x, -30.0, 30.0)))))


@dataclass(frozen=True)
class AuxiliaryHeadOutputs:
    """Structured predictions decoded from the four 4-slot bands of h_t."""

    phase_probs: dict[Phase, float]
    predicted_phase: Phase
    score_delta_pred: int  # in {-1, 0, +1}
    urgency: float  # in [0.0, 1.0]
    option_probs: dict[Option, float]
    selected_option: Option
    soft_prompts: np.ndarray  # shape (4, llm_embed_dim)


class OptionCriticHeads:
    """Linear auxiliary heads W_1, W_2, W_3 and soft-prompt projector for `inputs_embeds`."""

    def __init__(self, config: Arch3Config | None = None, seed: int = 19) -> None:
        self.config = config or Arch3Config()
        rng = np.random.default_rng(seed)
        d = self.config.slot_dim
        scale = np.float32(1.0 / np.sqrt(d))

        self.w_phase = rng.normal(0.0, scale, size=(d, len(PHASE_ORDER))).astype(np.float32)
        self.b_phase = np.zeros(len(PHASE_ORDER), dtype=np.float32)

        self.w_prog = rng.normal(0.0, scale, size=(d, 4)).astype(np.float32)
        self.b_prog = np.zeros(4, dtype=np.float32)

        self.w_option = rng.normal(0.0, scale, size=(d, len(OPTION_ORDER))).astype(np.float32)
        self.b_option = np.zeros(len(OPTION_ORDER), dtype=np.float32)

        self.w_soft_prompt = rng.normal(
            0.0, scale, size=(d, self.config.llm_embed_dim)
        ).astype(np.float32)
        self.b_soft_prompt = np.zeros(self.config.llm_embed_dim, dtype=np.float32)

    def parameter_count(self) -> int:
        return sum(
            arr.size
            for arr in (
                self.w_phase,
                self.b_phase,
                self.w_prog,
                self.b_prog,
                self.w_option,
                self.b_option,
                self.w_soft_prompt,
                self.b_soft_prompt,
            )
        )

    def forward(self, h_t: np.ndarray) -> AuxiliaryHeadOutputs:
        means = LatentStateBank.band_means(h_t)

        phase_logits = means["phase"] @ self.w_phase + self.b_phase
        phase_p = _softmax(phase_logits)
        phase_probs = {PHASE_ORDER[i]: float(phase_p[i]) for i in range(len(PHASE_ORDER))}
        predicted_phase = PHASE_ORDER[int(np.argmax(phase_p))]

        prog_raw = means["progress_hazard"] @ self.w_prog + self.b_prog
        score_delta_pred = SCORE_DELTA_CLASSES[int(np.argmax(prog_raw[:3]))]
        urgency = _sigmoid(float(prog_raw[3]))

        opt_logits = means["option_router"] @ self.w_option + self.b_option
        opt_p = _softmax(opt_logits)
        option_probs = {OPTION_ORDER[i]: float(opt_p[i]) for i in range(len(OPTION_ORDER))}
        selected_option = OPTION_ORDER[int(np.argmax(opt_p))]

        goal_slots = LatentStateBank.goal_memory_slots(h_t)
        soft_prompts = (goal_slots @ self.w_soft_prompt + self.b_soft_prompt).astype(
            np.float32
        )

        return AuxiliaryHeadOutputs(
            phase_probs=phase_probs,
            predicted_phase=predicted_phase,
            score_delta_pred=score_delta_pred,
            urgency=urgency,
            option_probs=option_probs,
            selected_option=selected_option,
            soft_prompts=soft_prompts,
        )
