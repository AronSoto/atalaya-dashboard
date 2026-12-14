"""Endpoint de scoring de riesgo ATO."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.core.security import require_auth
from app.schemas.scoring import ExplainResponse, LoginEvent, ScoreResponse
from app.services.scoring_service import Scorer, get_scorer

router = APIRouter(tags=["scoring"], dependencies=[Depends(require_auth)])


@router.post("/score", response_model=ScoreResponse)
def score_event(
    event: LoginEvent,
    scorer: Scorer = Depends(get_scorer),
) -> ScoreResponse:
    """Evalúa un evento de login y devuelve riesgo + decisión (allow/step_up/block)."""
    return scorer.score(event)


@router.post("/score/explain", response_model=ExplainResponse)
def explain_event(
    event: LoginEvent,
    scorer: Scorer = Depends(get_scorer),
) -> ExplainResponse:
    """Explica el riesgo: contribución de cada feature (SHAP nativo de XGBoost)."""
    return scorer.explain(event)
