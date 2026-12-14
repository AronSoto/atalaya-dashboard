"""Schemas del loop adaptativo (feedback, drift y reentrenamiento)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.scoring import LoginEvent


class FeedbackRequest(BaseModel):
    event: LoginEvent
    is_fraud: bool
    # La consola manda el caso; reenviar el mismo caso (resolver, deshacer y volver a
    # resolver) no cuenta el acceso dos veces. Sin case_id cada envío es un acceso nuevo.
    case_id: str | None = None


class RetrainResult(BaseModel):
    status: Literal["promoted", "rejected", "not_enough_data"]
    n_feedback: int
    champion_version: str
    champion_auc: float | None = None
    challenger_auc: float | None = None
    # Informativo: el gate decide solo por AUC; el AUPRC del mismo holdout queda al lado.
    champion_auprc: float | None = None
    challenger_auprc: float | None = None
    new_version: str | None = None
    promoted: bool = False
    drift_event_id: str | None = None
    alerted_at: datetime | None = None
    # adwin: ta es la alerta de ADWIN · cycle_start: no hubo alerta y ta es el inicio del ciclo
    alert_source: Literal["adwin", "cycle_start"] | None = None
    promoted_at: datetime | None = None
    adaptation_minutes: float | None = None


class RetrainStats(BaseModel):
    """Contadores de D2 reconstruidos del historial persistido."""

    n_retrains_triggered: int = 0
    n_promotions: int = 0
    tpm_pct: float = 0.0
    tad_minutes_avg: float | None = None


class FeedbackResponse(BaseModel):
    n_feedback: int
    prediction_error: float
    drift_detected: bool
    retrain: RetrainResult | None = None
    # Solo con case_id. new: entró al loop · repeated: ya estaba con la misma etiqueta ·
    # corrected: ya estaba y se corrigió su etiqueta (ADWIN no lo vuelve a contar)
    case_status: Literal["new", "repeated", "corrected"] | None = None


class ScenarioPoint(BaseModel):
    """Error medio del campeón vigente en un tramo de eventos del escenario."""

    event: int
    error: float
    phase: str


class ScenarioCycle(BaseModel):
    event: int
    status: Literal["promoted", "rejected", "not_enough_data"]
    champion_auc: float | None = None
    challenger_auc: float | None = None
    champion_auprc: float | None = None
    challenger_auprc: float | None = None
    adaptation_seconds: float | None = None


class ScenarioComparison(BaseModel):
    """Campeón original y modelo adaptado sobre los mismos accesos posteriores a la promoción."""

    n_events: int
    n_attacks: int
    auprc_champion: float
    auprc_adapted: float
    auc_champion: float
    auc_adapted: float


class ScenarioRequest(BaseModel):
    """Cómo llegan las etiquetas al loop. Sin cuerpo, todas y en el acto (escenario publicado)."""

    # fracción de accesos que reciben etiqueta, sorteada con `seed`
    fraction: float = Field(1.0, gt=0, le=1)
    # solo los que el modelo vigente marca para revisión (riesgo ≥ umbral de Verificar MFA)
    reviewed_only: bool = False
    # accesos que pasan entre la puntuación de un acceso y la llegada de su etiqueta
    delay: int = Field(0, ge=0, le=3000)
    seed: int = 42


class ScenarioLabeling(BaseModel):
    """La política aplicada y cuántas etiquetas llegaron al loop."""

    fraction: float
    reviewed_only: bool
    delay: int
    seed: int
    n_labeled: int
    n_labeled_after_change: int
    # seleccionadas cuya llegada caería después del último acceso
    n_missing: int
    # error medio que ve ADWIN (etiquetas recibidas con el campeón original), por época del acceso
    adwin_error_before: float | None = None
    adwin_error_after: float | None = None


class ScenarioResult(BaseModel):
    """Reproducción aislada de dos épocas del RBA por el loop; no toca el modelo servido."""

    description: str
    before: str
    after: str
    n_events: int
    change_at: int
    detections: list[int]
    cycles: list[ScenarioCycle]
    timeline: list[ScenarioPoint]
    error_before: float
    error_after: float
    error_adapted: float | None = None
    after_promotion: ScenarioComparison | None = None
    labeling: ScenarioLabeling | None = None
    champion_version: str
    final_version: str
    seconds: float


class AdaptiveStatus(BaseModel):
    champion_version: str
    scorer_kind: str
    n_feedback: int
    drift_detected: bool
    retrain_min_samples: int
    retrain_auto: bool
    last_retrain: RetrainResult | None = None
    n_retrains_triggered: int = 0
    n_promotions: int = 0
    tpm_pct: float = 0.0
    tad_minutes_avg: float | None = None
