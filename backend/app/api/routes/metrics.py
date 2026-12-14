"""Endpoints de métricas para el dashboard (resultados de experimentos)."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.core.security import require_auth
from app.schemas.metrics import DriftTimelineResponse, ModelMetricsResponse, RiskIndexResponse
from app.services import metrics_service
from app.services.scoring_service import Scorer, get_scorer

router = APIRouter(prefix="/metrics", tags=["metrics"], dependencies=[Depends(require_auth)])


@router.get("/drift", response_model=DriftTimelineResponse)
def drift_timeline() -> DriftTimelineResponse:
    """Resultado del experimento estático-vs-adaptativo (F4). Vacío si aún no se generó."""
    return metrics_service.drift_timeline()


@router.get("/models", response_model=ModelMetricsResponse)
def model_metrics() -> ModelMetricsResponse:
    """Métricas de calidad de los modelos (F2): AUPRC, AUC-ROC, F1, etc. por modelo."""
    return metrics_service.model_metrics()


@router.get("/risk-index", response_model=RiskIndexResponse)
def risk_index(scorer: Scorer = Depends(get_scorer)) -> RiskIndexResponse:
    """Qué contiene cada banda de decisión, calibración y peso global de cada señal."""
    return metrics_service.risk_index(served_version=scorer.version)
