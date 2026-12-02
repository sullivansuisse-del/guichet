import time
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

SCHEMA_VERSION = 1


class Event(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: int = SCHEMA_VERSION
    temps_sim: int = Field(ge=0)
    run_id: int = Field(default=0, ge=0)
    config: str = ""
    ts_reel: float = Field(default_factory=time.time, gt=0)


class Retrait(Event):
    agent: str = Field(min_length=1)
    agence: str = Field(min_length=1)
    montant: float = Field(gt=0)


class Rumeur(Event):
    emetteur: str = Field(min_length=1)
    destinataire: str = Field(min_length=1)
    texte: str = Field(min_length=1)


class Communique(Event):
    emetteur: str = Field(min_length=1)
    texte: str = Field(min_length=1)


class EtatCaisse(Event):
    reserves: float = Field(ge=0)
    retraits_cumules: float = Field(ge=0)


class DecisionLLM(Event):
    agent: str = Field(min_length=1)
    croyance_chute: float = Field(ge=0, le=1)
    anticipation_autres: float = Field(ge=0, le=1)
    action: Literal["retirer", "garder"]
    justification: str = Field(min_length=1, max_length=500)
