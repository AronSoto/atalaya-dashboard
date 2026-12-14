"""Orquestación del loop adaptativo: estado, reglas de disparo y serialización."""

from __future__ import annotations

import pathlib
import threading
from datetime import UTC, datetime

from app.adaptive.drift_monitor import DriftMonitor
from app.adaptive.feedback_store import FeedbackStore
from app.adaptive.retrain_history import RetrainHistory
from app.adaptive.retrainer import run_retrain
from app.config import get_settings
from app.schemas.adaptive import FeedbackResponse, RetrainResult, RetrainStats
from app.schemas.scoring import LoginEvent
from app.services.scoring_service import Scorer


class AdaptiveLoop:
    """Una instancia por app (`app.state.adaptive`); el lock serializa feedback y reentrenos."""

    def __init__(
        self,
        store: FeedbackStore,
        history: RetrainHistory,
        *,
        artifact_path: pathlib.Path | None = None,
        track: bool = True,
        auto: bool | None = None,
    ) -> None:
        self.store = store
        self.history = history
        self.monitor = DriftMonitor()
        self.last_retrain: RetrainResult | None = history.last()
        self._alerted_at: datetime | None = None
        self._lock = threading.Lock()
        # el escenario aislado escribe en otra ruta, sin MLflow, y reentrena siempre
        self._artifact_path = artifact_path
        self._track = track
        self._auto = auto
        self._n_at_last_cycle = 0

    def stats(self) -> RetrainStats:
        return self.history.stats()

    def submit_feedback(
        self,
        event: LoginEvent,
        is_fraud: bool,
        champion: Scorer,
        case_id: str | None = None,
    ) -> FeedbackResponse:
        settings = get_settings()
        risk = champion.score(event).risk_score
        label = 1.0 if is_fraud else 0.0
        error = abs(risk - label)
        with self._lock:
            if case_id is not None:
                previous = self.store.case_label(case_id)
                if previous is not None:
                    # El caso ya entró a ADWIN y al contador de etiquetas: no se cuenta otra
                    # vez. Si la etiqueta cambió, se corrige para que el retador use la vigente.
                    if previous != label:
                        self.store.relabel(case_id, label)
                    return FeedbackResponse(
                        n_feedback=self.store.count(),
                        prediction_error=round(error, 4),
                        drift_detected=self.monitor.drift_detected,
                        case_status="repeated" if previous == label else "corrected",
                    )
            n = self.store.append(event.model_dump(mode="json"), label, risk, case_id)
            if self.monitor.update(error) and self._alerted_at is None:
                self._alerted_at = datetime.now(UTC)  # ta del indicador Tad
            retrain: RetrainResult | None = None
            auto = settings.retrain_auto if self._auto is None else self._auto
            # tras un rechazo el drift sigue activo: sin esto reentrenaba con cada etiqueta
            due = n - self._n_at_last_cycle >= settings.retrain_min_samples
            if auto and self.monitor.drift_detected and due:
                retrain = self._retrain(champion)
            return FeedbackResponse(
                n_feedback=n,
                prediction_error=round(error, 4),
                drift_detected=self.monitor.drift_detected,
                retrain=retrain,
                case_status=None if case_id is None else "new",
            )

    def retrain_now(self, champion: Scorer) -> RetrainResult:
        with self._lock:
            return self._retrain(champion)

    def _retrain(self, champion: Scorer) -> RetrainResult:
        result = run_retrain(
            self.store,
            champion,
            alerted_at=self._alerted_at,
            artifact_path=self._artifact_path,
            track=self._track,
        )
        self._n_at_last_cycle = self.store.count()
        self.last_retrain = result
        self.history.append(result)
        if result.status == "promoted":
            self.monitor.reset()
            self._alerted_at = None
        return result
