"""Schemas del scoring de riesgo ATO."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, Field


class Decision(StrEnum):
    allow = "allow"
    step_up = "step_up"
    block = "block"


class LoginEvent(BaseModel):
    """Evento de login a evaluar para riesgo de apropiación de cuenta (ATO).

    Los campos siguen el diccionario de datos del plan (§4.2).
    """

    user_id: str = Field(..., description="ID de usuario (idealmente hasheado)")
    timestamp: datetime | None = None
    ip_country: str = Field(..., description="País derivado de la IP (ISO-2)")
    ip_asn: str | None = Field(None, description="ASN/ISP de la IP")
    account_home_country: str | None = Field(None, description="País habitual del usuario")
    is_new_device: bool = False
    failed_attempts_prior: int = Field(0, ge=0)
    mfa_used: bool = False
    rtt_ms: float | None = Field(None, ge=0)
    login_hour: int | None = Field(None, ge=0, le=23)


class ScoreResponse(BaseModel):
    user_id: str
    risk_score: float = Field(..., ge=0, le=1)
    decision: Decision
    reasons: list[str]
    model_version: str


class CategoryContext(BaseModel):
    """Peso de una categoría en el train del modelo servido (`risk_index.json`)."""

    n: int
    share: float = Field(..., description="Fracción de los accesos de train")
    attack_rate: float = Field(..., description="Fracción de esos accesos desde IPs atacantes")


class FeatureContribution(BaseModel):
    """Contribución de una feature al riesgo (valor SHAP, en espacio log-odds/margen)."""

    feature: str
    value: float
    contribution: float
    raw: str | None = Field(
        None, description="Categoría detrás de una feature codificada (país ISO-2 o ASN)"
    )
    context: CategoryContext | None = None


class ExplainResponse(ScoreResponse):
    """`ScoreResponse` + explicación de por qué (contribuciones por feature)."""

    base_value: float | None = Field(
        None, description="Valor base del explainer (log-odds medio del modelo)."
    )
    contributions: list[FeatureContribution] = Field(default_factory=list)
    explainer: str = Field(..., description="tree_shap | model | heuristic")
