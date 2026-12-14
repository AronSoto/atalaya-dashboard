"""Carga y valida los JSON de experimentos que la UI consume vía /metrics/*."""

from __future__ import annotations

import json
import logging
import pathlib
from functools import lru_cache
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

from app.config import get_settings
from app.schemas.metrics import DriftTimelineResponse, ModelMetricsResponse, RiskIndexResponse
from app.schemas.scoring import CategoryContext

logger = logging.getLogger(__name__)

# generados por research/ml (--out app/data/*.json)
_DATA_DIR = pathlib.Path(__file__).resolve().parents[1] / "data"
DRIFT_DATA = _DATA_DIR / "drift_timeline.json"
MODELS_DATA = _DATA_DIR / "model_metrics.json"
RISK_INDEX_DATA = _DATA_DIR / "risk_index.json"

ResponseT = TypeVar("ResponseT", bound=BaseModel)


def load_metrics(path: pathlib.Path, response_type: type[ResponseT]) -> ResponseT:
    """Lee y valida un JSON de experimento; ante archivo ausente/corrupto responde vacío."""
    if not path.exists():
        return response_type()
    try:
        data: Any = json.loads(path.read_text(encoding="utf-8"))
        return response_type.model_validate(data)
    except (OSError, json.JSONDecodeError, ValidationError):
        logger.exception("Invalid metrics file at %s; serving empty response", path)
        return response_type()


def drift_timeline() -> DriftTimelineResponse:
    return load_metrics(DRIFT_DATA, DriftTimelineResponse)


def model_metrics() -> ModelMetricsResponse:
    return load_metrics(MODELS_DATA, ModelMetricsResponse)


def risk_index(
    path: pathlib.Path = RISK_INDEX_DATA, served_version: str | None = None
) -> RiskIndexResponse:
    """Bandas, calibración y señales; marca si describen los umbrales y el modelo que se sirven."""
    data = load_metrics(path, RiskIndexResponse)
    settings = get_settings()
    data.thresholds_match = (
        data.thresholds is not None
        and abs(data.thresholds.step_up - settings.threshold_step_up) < 1e-9
        and abs(data.thresholds.block - settings.threshold_block) < 1e-9
        # tras una promoción del loop, las bandas medidas son de otro modelo
        and (served_version is None or data.model_version == served_version)
    )
    return data


@lru_cache
def _categories(path: pathlib.Path = RISK_INDEX_DATA) -> dict[str, dict[str, dict[str, Any]]]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        logger.exception("Invalid risk index at %s; explanations go without context", path)
        return {}
    categories: dict[str, dict[str, dict[str, Any]]] = data.get("categories") or {}
    return categories


def category_context(col: str, key: str) -> CategoryContext | None:
    """Cuota y tasa de ataque de un país o ASN en train; None si tuvo menos de 50 accesos."""
    entry = _categories().get(col, {}).get(key)
    return CategoryContext.model_validate(entry) if entry else None
