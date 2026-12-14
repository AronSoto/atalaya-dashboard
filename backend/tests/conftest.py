"""Fixtures compartidas de pytest."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from app.main import app
from fastapi.testclient import TestClient

DEMO_CREDENTIALS = {"username": "analyst", "password": "atalaya-demo"}


def authenticate(client: TestClient) -> str:
    """Token del usuario demo. Con `AUTH_REQUIRED=true` todo lo demás lo necesita."""
    resp = client.post("/auth/login", json=DEMO_CREDENTIALS)
    assert resp.status_code == 200, resp.text
    return str(resp.json()["access_token"])


@pytest.fixture
def anon_client() -> Iterator[TestClient]:
    """Cliente SIN credenciales: para comprobar que el guard rechaza."""
    # context manager: ejecuta lifespan
    with TestClient(app) as c:
        yield c


@pytest.fixture
def client(anon_client: TestClient) -> TestClient:
    """Cliente autenticado, que es como opera la consola."""
    anon_client.headers["Authorization"] = f"Bearer {authenticate(anon_client)}"
    return anon_client
