#schema
from __future__ import annotations

from pydantic import BaseModel, Field, ConfigDict
from typing import Literal


class TransactionInput(BaseModel):
    # Refuse tout champ inattendu (fail fast)
    model_config = ConfigDict(extra="forbid")

    amt: float
    lat: float
    long: float
    merch_lat: float
    merch_long: float
    city_pop: float

    merchant: str
    category: str
    gender: Literal["M", "F"]
    city: str
    state: str
    job: str


class PredictionOutput(BaseModel):
    label: str
    proba_fraud: float = Field(..., ge=0.0, le=1.0)
    threshold: float
    scenario: str
