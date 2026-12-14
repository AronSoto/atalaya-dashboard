"""Reentrenamiento champion-challenger sobre el feedback etiquetado."""

from __future__ import annotations

import logging
import os
import pathlib
import shutil
from datetime import UTC, datetime

import joblib
import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score
from xgboost import XGBClassifier

from app.adaptive.feedback_store import FeedbackStore
from app.config import get_settings
from app.schemas.adaptive import RetrainResult
from app.schemas.scoring import LoginEvent
from app.services.features import FEATURE_ORDER, event_to_features
from app.services.scoring_service import Scorer

logger = logging.getLogger(__name__)

HOLDOUT_FRACTION = 0.3
RUNTIME_EXPERIMENT = "runtime-retraining"


def run_retrain(
    store: FeedbackStore,
    champion: Scorer,
    alerted_at: datetime | None = None,
    *,
    artifact_path: pathlib.Path | None = None,
    track: bool = True,
) -> RetrainResult:
    """Entrena un challenger con el feedback; lo promueve solo si supera al campeón (gate `>`)."""
    settings = get_settings()
    records = store.read_all()
    alerted = alerted_at or datetime.now(UTC)
    result = RetrainResult(
        status="not_enough_data",
        n_feedback=len(records),
        champion_version=champion.version,
        alerted_at=alerted,
        # sin alerta de ADWIN (ciclo manual), ta es el inicio del ciclo y Tad mide solo cómputo
        alert_source="adwin" if alerted_at is not None else "cycle_start",
        drift_event_id=f"drift-{alerted:%Y%m%dT%H%M%SZ}",
    )
    if len(records) < settings.retrain_min_samples:
        return result

    events = [LoginEvent(**r["event"]) for r in records]
    labels = np.array([r["label"] for r in records], dtype=float)
    # split temporal, sin barajar
    split = int(len(records) * (1 - HOLDOUT_FRACTION))
    if len(set(labels[:split])) < 2 or len(set(labels[split:])) < 2:
        return result

    # El retador debe usar EXACTAMENTE el vector del campeón: si el campeón lleva
    # codificación por frecuencia y el retador no, la comparación de AUC no es válida.
    cols = list(getattr(champion, "feature_cols", FEATURE_ORDER))
    freq_maps = getattr(champion, "freq_maps", None)
    matrix = np.array(
        [[event_to_features(e, freq_maps)[c] for c in cols] for e in events], dtype=float
    )
    # min_child_weight=0: feedback pequeño
    challenger = XGBClassifier(
        n_estimators=50, max_depth=3, min_child_weight=0, eval_metric="logloss"
    )
    challenger.fit(matrix[:split], labels[:split])

    champion_scores = [champion.score(e).risk_score for e in events[split:]]
    challenger_scores = challenger.predict_proba(matrix[split:])[:, 1]
    result.champion_auc = round(float(roc_auc_score(labels[split:], champion_scores)), 4)
    result.challenger_auc = round(float(roc_auc_score(labels[split:], challenger_scores)), 4)
    # Solo informativo, sobre el mismo holdout: el gate sigue decidiendo por AUC.
    result.champion_auprc = round(
        float(average_precision_score(labels[split:], champion_scores)), 4
    )
    result.challenger_auprc = round(
        float(average_precision_score(labels[split:], challenger_scores)), 4
    )

    # gate estricto (plan v4)
    if result.challenger_auc <= result.champion_auc:
        result.status = "rejected"
        logger.info(
            "Challenger rejected: AUC %.4f <= champion %.4f",
            result.challenger_auc,
            result.champion_auc,
        )
        if track:
            _log_to_mlflow(result)
        return result

    promoted_at = datetime.now(UTC)
    version = f"xgboost-feedback-{len(records)}ev-{promoted_at:%Y%m%d%H%M%S}"
    path = artifact_path or settings.scorer_artifact_path
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        # respaldo para rollback manual
        shutil.copy2(path, path.with_name(f"{path.stem}.prev{path.suffix}"))
    joblib.dump(
        {
            "model": challenger,
            "feature_cols": cols,
            "version": version,
            "freq_maps": freq_maps,
        },
        path,
    )
    result.status = "promoted"
    result.promoted = True
    result.new_version = version
    result.promoted_at = promoted_at
    if result.alerted_at is not None:
        result.adaptation_minutes = round(
            (promoted_at - result.alerted_at).total_seconds() / 60.0, 4
        )
    logger.info(
        "Challenger promoted as %s (AUC %.4f > champion %.4f)",
        version,
        result.challenger_auc,
        result.champion_auc,
    )
    if track:
        _log_to_mlflow(result, artifact=path)
    return result


def _log_to_mlflow(result: RetrainResult, artifact: pathlib.Path | None = None) -> None:
    """Registra el ciclo champion-challenger en MLflow (historial de versiones del modelo, D2).

    Se llama tanto en promoción como en rechazo: el numerador y el denominador del TPM
    tienen que ser auditables, no solo los éxitos.
    """
    settings = get_settings()
    if not settings.mlflow_tracking_uri:
        return
    try:
        # MLflow escribe un banner con emojis en stdout al cerrar la corrida; en consolas
        # cp1252 (Windows) eso lanza UnicodeEncodeError y la corrida queda sin terminar.
        os.environ.setdefault("MLFLOW_SUPPRESS_PRINTING_URL_TO_STDOUT", "true")
        # sin servidor, los 7 reintentos colgaban /feedback ~5 min
        os.environ.setdefault("MLFLOW_HTTP_REQUEST_MAX_RETRIES", "0")
        os.environ.setdefault("MLFLOW_HTTP_REQUEST_TIMEOUT", "5")
        os.environ.setdefault("GIT_PYTHON_REFRESH", "quiet")
        import mlflow

        mlflow.set_tracking_uri(settings.mlflow_tracking_uri)
        mlflow.set_experiment(RUNTIME_EXPERIMENT)
        with mlflow.start_run(run_name=result.new_version or result.drift_event_id):
            mlflow.log_params(
                {
                    "drift_event_id": result.drift_event_id,
                    "champion_version": result.champion_version,
                    "new_version": result.new_version,
                    "status": result.status,
                    "alerted_at": result.alerted_at,
                    "alert_source": result.alert_source,
                    "promoted_at": result.promoted_at,
                }
            )
            metrics = {
                "champion_auc": result.champion_auc or 0.0,
                "challenger_auc": result.challenger_auc or 0.0,
                "n_feedback": float(result.n_feedback),
                "promoted": float(result.promoted),
            }
            if result.champion_auprc is not None and result.challenger_auprc is not None:
                metrics["champion_auprc"] = result.champion_auprc
                metrics["challenger_auprc"] = result.challenger_auprc
            if result.adaptation_minutes is not None:
                metrics["adaptation_minutes"] = result.adaptation_minutes
            mlflow.log_metrics(metrics)
            if artifact is not None and artifact.exists():
                mlflow.log_artifact(str(artifact), artifact_path="model")
    except Exception:  # noqa: BLE001 — el registro no debe tumbar la promoción
        logger.warning("MLflow logging failed", exc_info=True)
