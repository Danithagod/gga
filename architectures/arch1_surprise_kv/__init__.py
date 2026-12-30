"""Architecture 1: Surprise-Gated Streaming KV-Cache with Structured Belief Compression."""

from architectures.arch1_surprise_kv.agent import SurpriseKVAgent
from architectures.arch1_surprise_kv.config import Arch1Config
from architectures.arch1_surprise_kv.kv_cache import BeliefBlock, ThreeBandKVCache
from architectures.arch1_surprise_kv.surprise import (
    EMADynamicsPredictor,
    LinearDynamicsPredictor,
    PooledPatchVisionEncoder,
    SurpriseDecision,
    SurpriseGate,
    compute_cosine_surprise,
)

__all__ = [
    "Arch1Config",
    "BeliefBlock",
    "ThreeBandKVCache",
    "PooledPatchVisionEncoder",
    "EMADynamicsPredictor",
    "LinearDynamicsPredictor",
    "SurpriseDecision",
    "SurpriseGate",
    "compute_cosine_surprise",
    "SurpriseKVAgent",
]
