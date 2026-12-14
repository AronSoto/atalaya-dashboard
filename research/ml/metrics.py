"""Métricas de evaluación para detección de fraude (Fase F2).

Métrica primaria: AUPRC (average precision), apropiada para desbalance severo.
"""

from __future__ import annotations

from typing import Any

import numpy as np
from numpy.typing import ArrayLike
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)

# Puntos por curva servidos a la UI: suficiente para dibujarla, sin inflar el JSON.
CURVE_POINTS = 200


def recall_at_fpr(y_true: ArrayLike, y_score: ArrayLike, max_fpr: float = 0.01) -> float:
    """Máximo recall (TPR) manteniendo FPR <= max_fpr.

    Operacionalmente clave: cuántos fraudes atrapas sin molestar a usuarios legítimos.
    """
    y_true = np.asarray(y_true)
    if len(np.unique(y_true)) < 2:
        return float("nan")
    fpr, tpr, _ = roc_curve(y_true, y_score)
    mask = fpr <= max_fpr
    return float(tpr[mask].max()) if mask.any() else 0.0


def evaluate(y_true: ArrayLike, y_score: ArrayLike, threshold: float = 0.5) -> dict[str, float]:
    """Panel de métricas. `y_score` son probabilidades / score continuo en [0, 1]."""
    y_true = np.asarray(y_true)
    y_score = np.asarray(y_score, dtype=float)
    y_pred = (y_score >= threshold).astype(int)
    both = len(np.unique(y_true)) == 2

    return {
        "auprc": float(average_precision_score(y_true, y_score)) if both else float("nan"),
        "auc_roc": float(roc_auc_score(y_true, y_score)) if both else float("nan"),
        "f1": float(f1_score(y_true, y_pred, zero_division=0)),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "recall_at_fpr_1pct": recall_at_fpr(y_true, y_score, 0.01),
    }


def _thin(xs: np.ndarray, ys: np.ndarray, points: int = CURVE_POINTS) -> list[dict[str, float]]:
    """Submuestrea la curva a `points` puntos equiespaciados, conservando los extremos."""
    if len(xs) <= points:
        idx = np.arange(len(xs))
    else:
        idx = np.unique(np.linspace(0, len(xs) - 1, points).astype(int))
    return [{"x": round(float(xs[i]), 5), "y": round(float(ys[i]), 5)} for i in idx]


def curves(y_true: ArrayLike, y_score: ArrayLike, threshold: float = 0.5) -> dict[str, Any]:
    """Curvas PR y ROC (submuestreadas) + matriz de confusión al umbral dado.

    Se mantiene aparte de `evaluate()` porque devuelve estructuras, no escalares: MLflow
    y el resumen del experimento de drift solo aceptan métricas numéricas.
    """
    y_true = np.asarray(y_true)
    y_score = np.asarray(y_score, dtype=float)
    if len(np.unique(y_true)) < 2:
        return {"pr_curve": [], "roc_curve": [], "confusion": None}

    precision, recall, _ = precision_recall_curve(y_true, y_score)
    fpr, tpr, _ = roc_curve(y_true, y_score)
    tn, fp, fn, tp = confusion_matrix(
        y_true, (y_score >= threshold).astype(int), labels=[0, 1]
    ).ravel()

    return {
        # x = recall, y = precision
        "pr_curve": _thin(recall, precision),
        # x = FPR, y = TPR
        "roc_curve": _thin(fpr, tpr),
        "confusion": {
            "threshold": threshold,
            "tn": int(tn),
            "fp": int(fp),
            "fn": int(fn),
            "tp": int(tp),
        },
    }
