"""Pruebas del endpoint de métricas del dashboard."""

from __future__ import annotations

import json
import pathlib

from app.schemas.metrics import DriftTimelineResponse, ModelMetricsResponse
from app.services.metrics_service import load_metrics, risk_index
from fastapi.testclient import TestClient


def test_drift_metrics_contract(client: TestClient) -> None:
    resp = client.get("/metrics/drift")
    assert resp.status_code == 200
    body = resp.json()
    assert "timeline" in body
    assert isinstance(body["timeline"], list)


def test_model_metrics_contract(client: TestClient) -> None:
    """Contrato que consume ModelQuality en el frontend (no romper)."""
    resp = client.get("/metrics/models")
    assert resp.status_code == 200
    body = resp.json()
    assert "target" in body
    assert isinstance(body["models"], list)
    for entry in body["models"]:
        assert {"model", "auprc", "auc_roc", "f1", "precision", "recall"} <= set(entry)
        assert 0.0 <= entry["auprc"] <= 1.0
        assert 0.0 <= entry["auc_roc"] <= 1.0


def test_load_metrics_serves_empty_on_missing_file(tmp_path: pathlib.Path) -> None:
    resp = load_metrics(tmp_path / "missing.json", ModelMetricsResponse)
    assert resp.models == []


def test_load_metrics_serves_empty_on_corrupt_file(tmp_path: pathlib.Path) -> None:
    corrupt = tmp_path / "drift_timeline.json"
    corrupt.write_text("{not valid json", encoding="utf-8")
    resp = load_metrics(corrupt, DriftTimelineResponse)
    assert resp.timeline == []
    assert resp.drift_point is None


def test_risk_index_contract(client: TestClient) -> None:
    """Lo consume la ficha para decir qué contiene cada banda (no romper)."""
    resp = client.get("/metrics/risk-index")
    assert resp.status_code == 200
    body = resp.json()
    assert {"thresholds", "thresholds_match", "bands", "calibration", "importance"} <= set(body)
    assert "categories" not in body
    for band in body["bands"].values():
        assert 0.0 <= band["share"] <= 1.0
        assert 0.0 <= band["precision"] <= 1.0


def _write_index(path: pathlib.Path, step_up: float, block: float) -> pathlib.Path:
    path.write_text(
        json.dumps({"thresholds": {"step_up": step_up, "block": block}, "bands": {}}),
        encoding="utf-8",
    )
    return path


def test_risk_index_flags_thresholds_that_are_not_served(tmp_path: pathlib.Path) -> None:
    assert risk_index(_write_index(tmp_path / "served.json", 0.73, 0.83)).thresholds_match
    assert not risk_index(_write_index(tmp_path / "legacy.json", 0.4, 0.7)).thresholds_match
    assert not risk_index(tmp_path / "missing.json").thresholds_match


def test_risk_index_flags_a_promoted_model(tmp_path: pathlib.Path) -> None:
    """Tras una promoción del loop, las bandas medidas describen a otro modelo."""
    path = tmp_path / "index.json"
    path.write_text(
        json.dumps({"model_version": "oficial-1", "thresholds": {"step_up": 0.73, "block": 0.83}}),
        encoding="utf-8",
    )
    assert risk_index(path, served_version="oficial-1").thresholds_match
    assert not risk_index(path, served_version="xgboost-feedback-42ev").thresholds_match
