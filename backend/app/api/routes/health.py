"""Endpoint de salud: health checks de orquestación + smoke-test de qué scorer sirve la demo."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.config import get_settings
from app.schemas.health import DecisionThresholds, HealthResponse
from app.services.scoring_service import Scorer, get_scorer

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health(scorer: Scorer = Depends(get_scorer)) -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="ok",
        scorer=scorer.kind,
        model_version=scorer.version,
        auth_required=settings.auth_required,
        thresholds=DecisionThresholds(
            step_up=settings.threshold_step_up,
            block=settings.threshold_block,
        ),
    )
