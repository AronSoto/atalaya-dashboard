"""Pruebas del scorer de riesgo ATO (contrato de la API + lógica heurística)."""

from __future__ import annotations

import pathlib

from app.schemas.scoring import LoginEvent
from app.services.scoring_service import HeuristicScorer, load_scorer
from fastapi.testclient import TestClient

LEGIT = {
    "user_id": "u1",
    "ip_country": "PE",
    "account_home_country": "PE",
    "is_new_device": False,
    "failed_attempts_prior": 0,
    "mfa_used": True,
    "login_hour": 14,
}
SUSPICIOUS = {
    "user_id": "u2",
    "ip_country": "RU",
    "account_home_country": "PE",
    "is_new_device": True,
    "failed_attempts_prior": 5,
    "mfa_used": False,
    "login_hour": 3,
}


def test_score_contract(client: TestClient) -> None:
    """El contrato de /score se mantiene con cualquier scorer (modelo o heurística)."""
    resp = client.post("/score", json=LEGIT)
    assert resp.status_code == 200
    body = resp.json()
    assert 0.0 <= body["risk_score"] <= 1.0
    assert body["decision"] in {"allow", "step_up", "block"}
    assert body["reasons"]
    assert body["model_version"]


def test_suspicious_scores_higher(client: TestClient) -> None:
    legit = client.post("/score", json=LEGIT).json()["risk_score"]
    suspicious = client.post("/score", json=SUSPICIOUS).json()["risk_score"]
    assert suspicious > legit


def test_heuristic_thresholds() -> None:
    """La heurística (fallback) clasifica los casos extremos como se espera."""
    scorer = HeuristicScorer()
    assert scorer.score(LoginEvent(**LEGIT)).decision.value == "allow"
    assert scorer.score(LoginEvent(**SUSPICIOUS)).decision.value == "block"


def test_load_scorer_falls_back_without_artifact(tmp_path: pathlib.Path) -> None:
    scorer = load_scorer(tmp_path / "missing.joblib")
    assert isinstance(scorer, HeuristicScorer)


def test_load_scorer_falls_back_on_corrupt_artifact(tmp_path: pathlib.Path) -> None:
    corrupt = tmp_path / "scorer.joblib"
    corrupt.write_bytes(b"definitely not a joblib file")
    scorer = load_scorer(corrupt)
    assert isinstance(scorer, HeuristicScorer)
