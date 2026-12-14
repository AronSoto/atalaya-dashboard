"""Pruebas del endpoint de salud."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_health(client: TestClient) -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["scorer"] in {"model", "heuristic"}
    assert body["model_version"]
    assert body["thresholds"] == {"step_up": 0.73, "block": 0.83}
    assert isinstance(body["auth_required"], bool)


def test_timing_header(client: TestClient) -> None:
    """El middleware de observabilidad expone la duración en X-Response-Time."""
    resp = client.get("/health")
    assert resp.headers["X-Response-Time"].endswith("ms")
    assert float(resp.headers["X-Response-Time"].removesuffix("ms")) >= 0.0
