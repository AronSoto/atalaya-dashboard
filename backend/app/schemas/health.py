"""Schema del health check (estado del servicio + scorer servido)."""

from __future__ import annotations

from pydantic import BaseModel


class DecisionThresholds(BaseModel):
    step_up: float
    block: float


class HealthResponse(BaseModel):
    status: str = "ok"
    scorer: str
    model_version: str
    auth_required: bool
    thresholds: DecisionThresholds
