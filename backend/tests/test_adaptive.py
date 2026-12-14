"""Pruebas del loop adaptativo: feedback → drift (ADWIN) → champion-challenger."""

from __future__ import annotations

import pathlib
import time
from collections.abc import Iterator
from typing import Any

import pytest
from app.adaptive import scenario
from app.adaptive.feedback_store import FeedbackStore
from app.adaptive.retrain_history import RetrainHistory
from app.adaptive.retrainer import _log_to_mlflow
from app.adaptive.service import AdaptiveLoop
from app.config import get_settings
from app.main import app
from app.schemas.adaptive import RetrainResult
from app.schemas.scoring import LoginEvent
from app.services.scoring_service import load_scorer
from fastapi.testclient import TestClient

from tests.conftest import authenticate

LEGIT = {
    "user_id": "u-legit",
    "ip_country": "PE",
    "account_home_country": "PE",
    "mfa_used": True,
    "login_hour": 14,
    "rtt_ms": 60.0,
}
# la heurística no ve el RTT: nueva táctica invisible para el campeón
FRAUD = {
    "user_id": "u-fraud",
    "ip_country": "PE",
    "account_home_country": "PE",
    "mfa_used": True,
    "login_hour": 14,
    "rtt_ms": 2800.0,
}
# época estable y luego la campaña que el campeón heurístico no ve
SCENARIO = {
    "description": "sintético",
    "before": "antes",
    "after": "después",
    "events": [{"phase": "antes", "label": 0, "event": LEGIT} for _ in range(60)]
    + [
        {"phase": "despues", "label": i % 2, "event": FRAUD if i % 2 else LEGIT} for i in range(160)
    ],
}


@pytest.fixture
def adaptive_env(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> pathlib.Path:
    monkeypatch.setenv("SCORER_ARTIFACT_PATH", str(tmp_path / "scorer.joblib"))
    monkeypatch.setenv("FEEDBACK_PATH", str(tmp_path / "feedback.jsonl"))
    monkeypatch.setenv("RETRAIN_HISTORY_PATH", str(tmp_path / "retrain_history.jsonl"))
    monkeypatch.setenv("RETRAIN_MIN_SAMPLES", "40")
    get_settings.cache_clear()
    return tmp_path


@pytest.fixture
def adaptive_client(adaptive_env: pathlib.Path) -> Iterator[TestClient]:
    with TestClient(app) as c:
        c.headers["Authorization"] = f"Bearer {authenticate(c)}"
        yield c
    get_settings.cache_clear()


def _result(status: Any, **extra: Any) -> RetrainResult:
    return RetrainResult(
        status=status,
        n_feedback=60,
        champion_version="xgboost-test-1.0.0",
        **extra,
    )


def _feedback(client: TestClient, event: dict[str, Any], is_fraud: bool) -> dict[str, Any]:
    resp = client.post("/feedback", json={"event": event, "is_fraud": is_fraud})
    assert resp.status_code == 200
    return resp.json()


def test_feedback_records_and_reports_error(adaptive_client: TestClient) -> None:
    body = _feedback(adaptive_client, LEGIT, is_fraud=False)
    assert body["n_feedback"] == 1
    assert body["prediction_error"] < 0.5
    assert body["drift_detected"] is False
    assert body["retrain"] is None


def test_case_feedback_is_counted_once(
    adaptive_client: TestClient, adaptive_env: pathlib.Path
) -> None:
    """Resolver, deshacer y volver a resolver un caso no lo cuenta dos veces (2026-11-17)."""
    case = {"event": FRAUD, "case_id": "case-1"}
    first = adaptive_client.post("/feedback", json={**case, "is_fraud": True}).json()
    again = adaptive_client.post("/feedback", json={**case, "is_fraud": True}).json()
    fixed = adaptive_client.post("/feedback", json={**case, "is_fraud": False}).json()
    other = _feedback(adaptive_client, LEGIT, is_fraud=False)

    assert [first["case_status"], again["case_status"], fixed["case_status"]] == [
        "new",
        "repeated",
        "corrected",
    ]
    assert first["n_feedback"] == again["n_feedback"] == fixed["n_feedback"] == 1
    # sin case_id, cada envío sigue siendo un acceso nuevo
    assert other["case_status"] is None and other["n_feedback"] == 2
    # ADWIN vio el caso una sola vez, y el registro guarda la etiqueta corregida
    assert app.state.adaptive.monitor.n_updates == 2
    records = FeedbackStore(adaptive_env / "feedback.jsonl").read_all()
    assert [r.get("case_id") for r in records] == ["case-1", None]
    assert records[0]["label"] == 0.0


def test_manual_retrain_requires_enough_data(adaptive_client: TestClient) -> None:
    resp = adaptive_client.post("/adaptive/retrain")
    assert resp.status_code == 200
    assert resp.json()["status"] == "not_enough_data"


def test_status_reports_initial_state(adaptive_client: TestClient) -> None:
    body = adaptive_client.get("/adaptive/status").json()
    assert body["n_feedback"] == 0
    assert body["drift_detected"] is False
    assert body["scorer_kind"] == "heuristic"
    assert body["last_retrain"] is None


def test_drift_triggers_champion_challenger_promotion(adaptive_client: TestClient) -> None:
    """Ciclo completo: campaña nueva → ADWIN → reentrenamiento → promoción → modelo servido."""
    # operación estable: el campeón acierta
    for _ in range(40):
        _feedback(adaptive_client, LEGIT, is_fraud=False)

    # campaña de ataque: ráfaga de fraudes que el campeón no ve (error 1.0 sostenido)
    drift_detected = False
    for _ in range(60):
        body = _feedback(adaptive_client, FRAUD, is_fraud=True)
        if body["drift_detected"]:
            drift_detected = True
            break
    assert drift_detected, "ADWIN nunca detectó la ráfaga de errores"

    # tras la detección, el feedback mixto habilita el champion-challenger
    promoted: dict[str, Any] | None = None
    for _ in range(60):
        for event, is_fraud in ((LEGIT, False), (FRAUD, True)):
            body = _feedback(adaptive_client, event, is_fraud)
            retrain = body["retrain"]
            if retrain and retrain["status"] == "promoted":
                promoted = retrain
                break
        if promoted:
            break

    assert promoted is not None, "el drift nunca disparó una promoción"
    assert promoted["challenger_auc"] > promoted["champion_auc"]
    assert promoted["new_version"].startswith("xgboost-feedback-")

    # el challenger promovido queda servido sin reiniciar
    health = adaptive_client.get("/health").json()
    assert health["scorer"] == "model"
    assert health["model_version"] == promoted["new_version"]

    # y aprendió la táctica que el campeón no veía
    fraud_risk = adaptive_client.post("/score", json=FRAUD).json()["risk_score"]
    legit_risk = adaptive_client.post("/score", json=LEGIT).json()["risk_score"]
    assert fraud_risk > legit_risk

    status = adaptive_client.get("/adaptive/status").json()
    assert status["last_retrain"]["status"] == "promoted"
    assert status["champion_version"] == promoted["new_version"]

    # D2: la promoción quedó contabilizada y cronometrada (Tad)
    assert status["n_promotions"] >= 1
    assert status["n_retrains_triggered"] >= status["n_promotions"]
    assert status["tpm_pct"] > 0
    assert promoted["promoted"] is True
    assert promoted["adaptation_minutes"] is not None
    assert status["tad_minutes_avg"] is not None


def test_history_computes_tpm_over_promotions_and_rejections(
    adaptive_env: pathlib.Path,
) -> None:
    """TPM = (Mp / Rd) × 100: una promoción y un rechazo dan 50 %."""
    history = RetrainHistory(adaptive_env / "retrain_history.jsonl")
    history.append(_result("promoted", promoted=True, adaptation_minutes=0.5))
    history.append(_result("rejected"))

    stats = history.stats()
    assert stats.n_retrains_triggered == 2
    assert stats.n_promotions == 1
    assert stats.tpm_pct == 50.0
    assert stats.tad_minutes_avg == 0.5


def test_history_ignores_attempts_without_challenger(adaptive_env: pathlib.Path) -> None:
    """Un intento sin datos suficientes no entrena retador: no entra en Rd."""
    history = RetrainHistory(adaptive_env / "retrain_history.jsonl")
    history.append(_result("not_enough_data"))

    stats = history.stats()
    assert stats.n_retrains_triggered == 0
    assert stats.tpm_pct == 0.0
    assert stats.tad_minutes_avg is None


def test_counters_survive_restart(adaptive_env: pathlib.Path) -> None:
    """Los contadores se reconstruyen del JSONL al arrancar el proceso."""
    history = RetrainHistory(adaptive_env / "retrain_history.jsonl")
    history.append(_result("promoted", promoted=True, adaptation_minutes=1.0))
    history.append(_result("rejected"))

    with TestClient(app) as client:
        client.headers["Authorization"] = f"Bearer {authenticate(client)}"
        body = client.get("/adaptive/status").json()

    assert body["n_retrains_triggered"] == 2
    assert body["n_promotions"] == 1
    assert body["tpm_pct"] == 50.0
    assert body["tad_minutes_avg"] == 1.0
    assert body["last_retrain"]["status"] == "rejected"
    get_settings.cache_clear()


def test_unreachable_mlflow_does_not_block_retrain(
    adaptive_env: pathlib.Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Sin servidor, los reintentos de MLflow colgaban el ciclo ~5 min dentro de /feedback."""
    monkeypatch.setenv("MLFLOW_TRACKING_URI", "http://127.0.0.1:9")
    get_settings.cache_clear()
    start = time.perf_counter()
    _log_to_mlflow(_result("rejected"))
    assert time.perf_counter() - start < 15
    get_settings.cache_clear()


def test_rejected_cycle_waits_for_new_labels(
    adaptive_env: pathlib.Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Tras un rechazo el drift sigue activo: el siguiente ciclo espera 40 etiquetas nuevas."""
    attempts: list[int] = []

    def fake_retrain(store: FeedbackStore, *args: Any, **kwargs: Any) -> RetrainResult:
        attempts.append(store.count())
        return _result("rejected", champion_auc=0.9, challenger_auc=0.8)

    monkeypatch.setattr("app.adaptive.service.run_retrain", fake_retrain)
    loop = AdaptiveLoop(
        FeedbackStore(adaptive_env / "feedback.jsonl"),
        RetrainHistory(adaptive_env / "retrain_history.jsonl"),
    )
    loop.monitor.drift_detected = True
    champion = load_scorer()
    for _ in range(100):
        loop.submit_feedback(LoginEvent(**LEGIT), False, champion)
    assert attempts == [40, 80]


def test_scenario_adapts_without_touching_the_served_model(
    adaptive_client: TestClient, adaptive_env: pathlib.Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """El escenario detecta, reentrena y promueve en un directorio temporal."""
    monkeypatch.setattr(scenario, "load_scenario", lambda: SCENARIO)
    resp = adaptive_client.post("/adaptive/scenario")
    assert resp.status_code == 200
    body = resp.json()
    assert body["n_events"] == 220
    assert body["change_at"] == 60
    assert body["detections"] and body["detections"][0] >= 60
    promoted = [c for c in body["cycles"] if c["status"] == "promoted"]
    assert promoted and promoted[0]["challenger_auc"] > promoted[0]["champion_auc"]
    assert body["final_version"].startswith("xgboost-feedback-")
    assert body["error_before"] < body["error_after"]
    assert body["error_adapted"] < body["error_after"]
    assert body["timeline"][-1]["event"] == 220

    # producción intacta: ni artefacto, ni feedback, ni historial
    assert not (adaptive_env / "scorer.joblib").exists()
    assert adaptive_client.get("/health").json()["scorer"] == "heuristic"
    status = adaptive_client.get("/adaptive/status").json()
    assert status["n_feedback"] == 0
    assert status["n_retrains_triggered"] == 0


def test_scenario_without_data_says_how_to_generate_it(
    adaptive_client: TestClient, adaptive_env: pathlib.Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert scenario.load_scenario(adaptive_env / "no-existe.json") is None
    monkeypatch.setattr(scenario, "load_scenario", lambda: None)
    resp = adaptive_client.post("/adaptive/scenario")
    assert resp.status_code == 404
    assert "runtime_scenario" in resp.json()["detail"]
