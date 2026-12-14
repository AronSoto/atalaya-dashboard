"""Pruebas del login (JWT) y del guard de endpoints."""

from __future__ import annotations

import pytest
from app.config import get_settings
from fastapi.testclient import TestClient

EVENT = {"user_id": "u1", "ip_country": "PE"}


def test_login_success(anon_client: TestClient) -> None:
    resp = anon_client.post("/auth/login", json={"username": "analyst", "password": "atalaya-demo"})
    assert resp.status_code == 200
    assert "access_token" in resp.json()


def test_login_invalid(anon_client: TestClient) -> None:
    resp = anon_client.post("/auth/login", json={"username": "x", "password": "y"})
    assert resp.status_code == 401


def test_guard_is_enabled_by_default() -> None:
    """La trazabilidad para auditoría que sostiene la tesis exige el guard encendido."""
    get_settings.cache_clear()
    assert get_settings().auth_required is True


def test_guard_rejects_without_token(anon_client: TestClient) -> None:
    assert anon_client.post("/score", json=EVENT).status_code == 401
    assert anon_client.post("/score/explain", json=EVENT).status_code == 401
    assert anon_client.get("/metrics/models").status_code == 401
    assert anon_client.get("/metrics/drift").status_code == 401
    assert anon_client.get("/metrics/risk-index").status_code == 401
    assert anon_client.post("/feedback", json={"event": EVENT, "is_fraud": True}).status_code == 401
    assert anon_client.get("/adaptive/status").status_code == 401
    # siguen públicos
    assert anon_client.get("/health").status_code == 200
    assert (
        anon_client.post("/auth/login", json={"username": "x", "password": "y"}).status_code == 401
    )


def test_guard_rejects_invalid_token(anon_client: TestClient) -> None:
    resp = anon_client.post("/score", json=EVENT, headers={"Authorization": "Bearer not-a-jwt"})
    assert resp.status_code == 401


def test_guard_accepts_valid_token(client: TestClient) -> None:
    assert client.post("/score", json=EVENT).status_code == 200
    assert client.get("/metrics/models").status_code == 200


@pytest.fixture
def auth_disabled(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AUTH_REQUIRED", "false")
    get_settings.cache_clear()


def test_guard_can_be_disabled_for_local_debugging(
    auth_disabled: None, anon_client: TestClient
) -> None:
    assert anon_client.post("/score", json=EVENT).status_code == 200
    get_settings.cache_clear()
