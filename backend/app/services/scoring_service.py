"""Scorer de riesgo ATO.

Si existe el artefacto del modelo entrenado (`app/artifacts/scorer.joblib`, generado por
`research/ml/export_model.py`), se sirve el modelo XGBoost. Si no existe (o faltan las
dependencias de ML), se cae con elegancia a una heurística explicable. La API siempre responde.
"""

from __future__ import annotations

import contextlib
import logging
import pathlib
from typing import Protocol

from fastapi import Request

from app.config import get_settings
from app.schemas.scoring import (
    Decision,
    ExplainResponse,
    FeatureContribution,
    LoginEvent,
    ScoreResponse,
)
from app.services.features import (
    FEATURE_ORDER,
    FREQ_SOURCES,
    MISSING,
    FreqMaps,
    category_key,
    event_to_features,
    has_country_mismatch,
    is_night_hour,
)
from app.services.metrics_service import category_context

logger = logging.getLogger(__name__)


def _category(feature: str, event: LoginEvent) -> dict[str, object]:
    """País o ASN detrás de `*_freq`, con su cuota y tasa de ataque en train."""
    col = feature.removesuffix("_freq")
    attr = FREQ_SOURCES.get(col) if feature.endswith("_freq") else None
    if attr is None:
        return {}
    key = category_key(col, getattr(event, attr, None))
    if key == MISSING:
        return {}
    return {"raw": key, "context": category_context(col, key)}


class Scorer(Protocol):
    """Contrato común de los scorers."""

    version: str
    kind: str
    # Vector con el que fue entrenado: el retador debe reproducirlo exactamente.
    feature_cols: list[str]
    freq_maps: FreqMaps | None

    def score(self, event: LoginEvent) -> ScoreResponse: ...

    def explain(self, event: LoginEvent) -> ExplainResponse: ...


def _decision(score: float) -> Decision:
    settings = get_settings()
    if score >= settings.threshold_block:
        return Decision.block
    if score >= settings.threshold_step_up:
        return Decision.step_up
    return Decision.allow


def _reasons(event: LoginEvent) -> list[str]:
    """Señales explicables (independientes del scorer que produzca el riesgo)."""
    reasons: list[str] = []
    if event.is_new_device:
        reasons.append("Dispositivo nuevo")
    if has_country_mismatch(event):
        reasons.append(
            f"País de IP ({event.ip_country}) distinto al habitual "
            f"({event.account_home_country})"
        )
    if event.failed_attempts_prior > 0:
        reasons.append(f"{event.failed_attempts_prior} intentos fallidos previos")
    if event.login_hour is not None and is_night_hour(event.login_hour):
        reasons.append("Hora inusual de acceso")
    if event.mfa_used:
        reasons.append("MFA verificado (reduce riesgo)")
    if not reasons:
        reasons.append("Sin señales de riesgo relevantes")
    return reasons


class HeuristicScorer:
    """Reglas simples y deterministas (fallback explicable)."""

    version = "heuristic-0.1.0"
    kind = "heuristic"
    feature_cols = FEATURE_ORDER
    freq_maps: FreqMaps | None = None

    @staticmethod
    def _signals(event: LoginEvent) -> list[FeatureContribution]:
        """Única fuente de las reglas y sus pesos: score y explain derivan de aquí."""
        night = event.login_hour is not None and is_night_hour(event.login_hour)
        mismatch = has_country_mismatch(event)
        return [
            FeatureContribution(
                feature="is_new_device",
                value=1.0 if event.is_new_device else 0.0,
                contribution=0.30 if event.is_new_device else 0.0,
            ),
            FeatureContribution(
                feature="country_mismatch",
                value=1.0 if mismatch else 0.0,
                contribution=0.25 if mismatch else 0.0,
            ),
            FeatureContribution(
                feature="failed_attempts_prior",
                value=float(event.failed_attempts_prior),
                contribution=round(min(event.failed_attempts_prior, 5) / 5 * 0.20, 4),
            ),
            FeatureContribution(
                feature="is_night",
                value=1.0 if night else 0.0,
                contribution=0.10 if night else 0.0,
            ),
            FeatureContribution(
                feature="mfa_used",
                value=1.0 if event.mfa_used else 0.0,
                contribution=-0.20 if event.mfa_used else 0.0,
            ),
        ]

    def score(self, event: LoginEvent) -> ScoreResponse:
        raw = sum(signal.contribution for signal in self._signals(event))
        score = max(0.0, min(1.0, raw))
        return ScoreResponse(
            user_id=event.user_id,
            risk_score=round(score, 4),
            decision=_decision(score),
            reasons=_reasons(event),
            model_version=self.version,
        )

    def explain(self, event: LoginEvent) -> ExplainResponse:
        """Las contribuciones son exactamente las reglas que produjeron el score."""
        base = self.score(event)
        contributions = sorted(
            self._signals(event), key=lambda fc: abs(fc.contribution), reverse=True
        )
        return ExplainResponse(
            **base.model_dump(),
            base_value=0.0,
            contributions=contributions,
            explainer="heuristic",
        )


class ModelScorer:
    """Sirve el modelo ML entrenado (XGBoost) cargado desde el artefacto."""

    kind = "model"

    def __init__(
        self,
        model: object,
        feature_cols: list[str],
        version: str,
        freq_maps: FreqMaps | None = None,
    ) -> None:
        self._model = model
        self.feature_cols = feature_cols
        self.freq_maps = freq_maps
        self.version = version
        # El artefacto hereda n_jobs=-1 del entrenamiento. Sirviendo una fila por request y
        # con varios workers, cada predicción intentaría tomar todos los núcleos.
        with contextlib.suppress(Exception):
            model.set_params(n_jobs=1)  # type: ignore[attr-defined]

    @property
    def _cols(self) -> list[str]:
        return self.feature_cols

    def score(self, event: LoginEvent) -> ScoreResponse:
        feats = event_to_features(event, self.freq_maps)
        row = [[feats[c] for c in self._cols]]
        proba = float(self._model.predict_proba(row)[0][1])  # type: ignore[attr-defined]
        return ScoreResponse(
            user_id=event.user_id,
            risk_score=round(proba, 4),
            decision=_decision(proba),
            reasons=_reasons(event),
            model_version=self.version,
        )

    def explain(self, event: LoginEvent) -> ExplainResponse:
        """Explica el riesgo con SHAP nativo de XGBoost (TreeSHAP, `pred_contribs`).

        No requiere la librería `shap`: el booster de XGBoost calcula las contribuciones por
        feature (en espacio log-odds/margen) y el último término es el valor base.
        """
        base = self.score(event)
        feats = event_to_features(event, self.freq_maps)
        base_value: float | None = None
        contributions: list[FeatureContribution] = []
        explainer = "model"
        try:
            import numpy as np
            import xgboost as xgb

            row = np.array([[feats[c] for c in self._cols]], dtype=float)
            booster = self._model.get_booster()  # type: ignore[attr-defined]
            dmatrix = xgb.DMatrix(row, feature_names=list(self._cols))
            shap = booster.predict(dmatrix, pred_contribs=True)[0]
            base_value = float(shap[-1])
            contributions = sorted(
                (
                    FeatureContribution(
                        feature=c,
                        value=float(feats[c]),
                        contribution=round(float(shap[i]), 4),
                        **_category(c, event),
                    )
                    for i, c in enumerate(self._cols)
                ),
                key=lambda fc: abs(fc.contribution),
                reverse=True,
            )
            explainer = "tree_shap"
        except Exception:  # noqa: BLE001 — si SHAP falla, devolvemos al menos el score
            logger.warning(
                "SHAP computation failed for model %s; returning score without contributions",
                self.version,
                exc_info=True,
            )
        return ExplainResponse(
            **base.model_dump(),
            base_value=base_value,
            contributions=contributions,
            explainer=explainer,
        )


def load_scorer(artifact_path: pathlib.Path | None = None) -> Scorer:
    """Carga el scorer activo. Ante cualquier fallo cae a la heurística: la API siempre responde."""
    path = artifact_path if artifact_path is not None else get_settings().scorer_artifact_path
    if not path.exists():
        logger.warning("Model artifact not found at %s; serving HeuristicScorer", path)
        return HeuristicScorer()
    try:
        import joblib

        bundle = joblib.load(path)
        scorer = ModelScorer(
            bundle["model"],
            bundle["feature_cols"],
            bundle["version"],
            bundle.get("freq_maps"),
        )
    except Exception:  # noqa: BLE001 — ante cualquier fallo de carga, usamos la heurística
        logger.exception("Failed to load model artifact at %s; serving HeuristicScorer", path)
        return HeuristicScorer()
    logger.info("Serving ModelScorer version=%s (artifact: %s)", scorer.version, path)
    return scorer


def get_scorer(request: Request) -> Scorer:
    """Scorer activo de la app (cargado en el lifespan; reemplazable tras un reentrenamiento)."""
    scorer: Scorer | None = getattr(request.app.state, "scorer", None)
    if scorer is None:
        scorer = load_scorer()
        request.app.state.scorer = scorer
    return scorer
