"""Architecture 3: Latent Recurrent World-State & Option-Critic Module."""

from architectures.arch3_latent_world_option_critic.agent import LatentOptionCriticAgent
from architectures.arch3_latent_world_option_critic.config import Arch3Config
from architectures.arch3_latent_world_option_critic.heads import (
    AuxiliaryHeadOutputs,
    Option,
    OptionCriticHeads,
)
from architectures.arch3_latent_world_option_critic.state_bank import (
    BAND_SLICES,
    LatentStateBank,
)

__all__ = [
    "Arch3Config",
    "BAND_SLICES",
    "LatentStateBank",
    "Option",
    "AuxiliaryHeadOutputs",
    "OptionCriticHeads",
    "LatentOptionCriticAgent",
]
