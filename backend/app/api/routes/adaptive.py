"""Loop adaptativo en runtime: feedback del analista → drift (ADWIN) → champion-challenger."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request

from app.adaptive import scenario
from app.adaptive.service import AdaptiveLoop
from app.config import get_settings
from app.core.security import require_auth
from app.schemas.adaptive import (
    AdaptiveStatus,
    FeedbackRequest,
    FeedbackResponse,
    RetrainResult,
    ScenarioRequest,
    ScenarioResult,
)
from app.services.scoring_service import Scorer, get_scorer, load_scorer

router = APIRouter(tags=["adaptive"], dependencies=[Depends(require_auth)])


def _loop(request: Request) -> AdaptiveLoop:
    return request.app.state.adaptive


def _swap_if_promoted(request: Request, result: RetrainResult | None) -> None:
    if result is not None and result.status == "promoted":
        request.app.state.scorer = load_scorer()


@router.post("/feedback", response_model=FeedbackResponse)
def submit_feedback(
    payload: FeedbackRequest,
    request: Request,
    scorer: Scorer = Depends(get_scorer),
) -> FeedbackResponse:
    """Etiqueta del analista: alimenta el monitor de drift y la cola de reentrenamiento."""
    response = _loop(request).submit_feedback(
        payload.event, payload.is_fraud, scorer, case_id=payload.case_id
    )
    _swap_if_promoted(request, response.retrain)
    return response


@router.post("/adaptive/retrain", response_model=RetrainResult)
def retrain_now(request: Request, scorer: Scorer = Depends(get_scorer)) -> RetrainResult:
    """Dispara el ciclo champion-challenger manualmente."""
    result = _loop(request).retrain_now(scorer)
    _swap_if_promoted(request, result)
    return result


@router.post("/adaptive/scenario", response_model=ScenarioResult)
def run_scenario(
    payload: ScenarioRequest | None = None, scorer: Scorer = Depends(get_scorer)
) -> ScenarioResult:
    """Reproduce accesos de dos épocas del RBA en un loop aislado (no toca el servido).

    El cuerpo, opcional, dice qué accesos reciben etiqueta y con cuánto retraso.
    """
    data = scenario.load_scenario()
    if data is None:
        raise HTTPException(
            status_code=404,
            detail=(
                "Falta app/data/adaptive_scenario.json: "
                "python -m research.ml.adaptive.runtime_scenario"
            ),
        )
    return scenario.run_scenario(scorer, data, payload)


@router.get("/adaptive/status", response_model=AdaptiveStatus)
def adaptive_status(request: Request, scorer: Scorer = Depends(get_scorer)) -> AdaptiveStatus:
    settings = get_settings()
    loop = _loop(request)
    return AdaptiveStatus(
        champion_version=scorer.version,
        scorer_kind=scorer.kind,
        n_feedback=loop.store.count(),
        drift_detected=loop.monitor.drift_detected,
        retrain_min_samples=settings.retrain_min_samples,
        retrain_auto=settings.retrain_auto,
        last_retrain=loop.last_retrain,
        **loop.stats().model_dump(),
    )
