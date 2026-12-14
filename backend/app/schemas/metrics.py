"""Schemas de los endpoints de métricas (resultados de experimentos servidos a la UI)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class CurvePoint(BaseModel):
    x: float
    y: float


class ConfusionMatrix(BaseModel):
    """Matriz de confusión al umbral de decisión (por defecto 0.5)."""

    threshold: float
    tn: int
    fp: int
    fn: int
    tp: int


class ModelMetricsEntry(BaseModel):
    model: str
    auprc: float
    auc_roc: float
    f1: float
    precision: float
    recall: float
    recall_at_fpr_1pct: float | None = None
    # x = recall, y = precision
    pr_curve: list[CurvePoint] = Field(default_factory=list)
    # x = FPR, y = TPR
    roc_curve: list[CurvePoint] = Field(default_factory=list)
    confusion: ConfusionMatrix | None = None


class ModelMetricsResponse(BaseModel):
    """Métricas de los baselines F2 (generadas por research/ml/train.py)."""

    target: str | None = None
    models: list[ModelMetricsEntry] = Field(default_factory=list)


class BandStats(BaseModel):
    """Qué contiene una banda de decisión, medido en la mitad de evaluación del test."""

    n: int
    attacks: int
    share: float
    precision: float
    recall: float
    fpr: float


class RiskThresholds(BaseModel):
    step_up: float
    block: float
    fpr_target: dict[str, float] = Field(default_factory=dict)
    fpr_validation: dict[str, float] = Field(default_factory=dict)


class CalibrationBin(BaseModel):
    mean_score: float
    attack_rate: float
    n: int


class FeatureImportance(BaseModel):
    feature: str
    mean_abs_shap: float


class RiskIndexResponse(BaseModel):
    """Qué significa el índice de riesgo (generado por research/ml/evaluate_served.py)."""

    generated: str | None = None
    model_version: str | None = None
    target: str | None = None
    prevalence_test: float | None = None
    train_attack_rate: float | None = None
    thresholds: RiskThresholds | None = None
    # False si /health sirve otros umbrales: entonces estas bandas no describen la consola
    thresholds_match: bool = False
    bands: dict[str, BandStats] = Field(default_factory=dict)
    calibration: list[CalibrationBin] = Field(default_factory=list)
    importance: list[FeatureImportance] = Field(default_factory=list)
    base_value: float | None = None
    base_risk: float | None = None


class DriftTimelinePoint(BaseModel):
    event: int
    static_auprc: float
    adaptive_auprc: float
    static_f1: float
    adaptive_f1: float
    post_drift: bool
    drift_detected: bool
    retrain: bool


class DriftTimelineResponse(BaseModel):
    """Experimento F4 estático vs adaptativo (generado por research/ml/adaptive/experiment.py)."""

    timeline: list[DriftTimelinePoint] = Field(default_factory=list)
    retrains: list[int] = Field(default_factory=list)
    detections: list[int] = Field(default_factory=list)
    drift_point: int | None = None
    n: int | None = None
    pre_drift_auprc: float | None = None
    post_drift_static_auprc: float | None = None
    post_drift_adaptive_auprc: float | None = None
    post_retrain_adaptive_auprc: float | None = None
    max_post_drift_auprc: float | None = None
    recovery_threshold: float | None = None
    recovery_target_auprc: float | None = None
    tr_events: int | None = None
    n_retrains: int | None = None
    config: dict[str, Any] | None = None
