"""Pruebas del endpoint de explicabilidad (SHAP) /score/explain."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

SUSPICIOUS = {
    "user_id": "u2",
    "ip_country": "RU",
    "account_home_country": "PE",
    "is_new_device": True,
    "failed_attempts_prior": 5,
    "mfa_used": False,
    "login_hour": 3,
}


def test_explain_contract(client: TestClient) -> None:
    resp = client.post("/score/explain", json=SUSPICIOUS)
    assert resp.status_code == 200
    body = resp.json()
    assert 0.0 <= body["risk_score"] <= 1.0
    assert body["decision"] in {"allow", "step_up", "block"}
    assert body["explainer"] in {"tree_shap", "model", "heuristic"}
    assert isinstance(body["contributions"], list)
    for c in body["contributions"]:
        assert {"feature", "value", "contribution"} <= set(c)


def test_explain_has_feature_contributions_with_model(client: TestClient) -> None:
    """Si el modelo está servido, SHAP devuelve una contribución por feature del artefacto.

    El número no se fija: el artefacto puede llevar 6 features base u 8 con la codificación
    por frecuencia. Lo que sí se exige es que coincida exactamente con `feature_cols`.
    """
    body = client.post("/score/explain", json=SUSPICIOUS).json()
    if body["explainer"] != "tree_shap":
        pytest.skip(
            "sin artefacto local se sirve la heurística; la rama del modelo "
            "la cubre tests/test_model_scorer.py con un artefacto fixture"
        )
    scorer = client.app.state.scorer  # type: ignore[attr-defined]
    assert {c["feature"] for c in body["contributions"]} == set(scorer.feature_cols)
    assert body["base_value"] is not None
