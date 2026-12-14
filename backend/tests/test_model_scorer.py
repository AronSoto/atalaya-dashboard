"""Integración del ModelScorer con un artefacto XGBoost real entrenado en fixture.

En CI no existe `app/artifacts/scorer.joblib` (gitignored), así que sin este artefacto
mínimo la rama del modelo jamás se ejercitaría fuera de la máquina local.
"""

from __future__ import annotations

import math
import pathlib

import joblib
import numpy as np
import pytest
from app.schemas.scoring import LoginEvent
from app.services.features import FEATURE_ORDER
from app.services.scoring_service import ModelScorer, load_scorer
from xgboost import XGBClassifier

LEGIT = LoginEvent(
    user_id="u1",
    ip_country="PE",
    account_home_country="PE",
    is_new_device=False,
    mfa_used=True,
    login_hour=14,
    rtt_ms=80.0,
)
SUSPICIOUS = LoginEvent(
    user_id="u2",
    ip_country="RU",
    account_home_country="PE",
    is_new_device=True,
    failed_attempts_prior=5,
    login_hour=3,
    rtt_ms=80.0,
)


@pytest.fixture(scope="module")
def artifact_path(tmp_path_factory: pytest.TempPathFactory) -> pathlib.Path:
    rng = np.random.default_rng(42)
    n = 400
    x = np.column_stack(
        [
            rng.uniform(1.0, 1000.0, n),  # rtt_ms
            np.ones(n),  # login_successful
            rng.integers(0, 24, n),  # login_hour
            rng.integers(0, 2, n),  # is_night
            rng.integers(0, 2, n),  # country_mismatch
            rng.integers(0, 2, n),  # is_new_device
        ]
    ).astype(float)
    # etiqueta aprendible con ruido
    y = ((x[:, 4] + x[:, 5] + rng.uniform(0.0, 0.6, n)) >= 2.0).astype(int)
    model = XGBClassifier(n_estimators=20, max_depth=3, eval_metric="logloss")
    model.fit(x, y)
    path = tmp_path_factory.mktemp("artifacts") / "scorer.joblib"
    joblib.dump(
        {"model": model, "feature_cols": FEATURE_ORDER, "version": "xgboost-test-0.0.1"}, path
    )
    return path


@pytest.fixture(scope="module")
def scorer(artifact_path: pathlib.Path) -> ModelScorer:
    loaded = load_scorer(artifact_path)
    assert isinstance(loaded, ModelScorer)
    return loaded


def test_load_scorer_returns_model_scorer(scorer: ModelScorer) -> None:
    assert scorer.version == "xgboost-test-0.0.1"


def test_score_contract(scorer: ModelScorer) -> None:
    resp = scorer.score(SUSPICIOUS)
    assert 0.0 <= resp.risk_score <= 1.0
    assert resp.decision.value in {"allow", "step_up", "block"}
    assert resp.model_version == "xgboost-test-0.0.1"


def test_suspicious_scores_higher_than_legit(scorer: ModelScorer) -> None:
    """Con RTT idéntico, las señales de comportamiento deben ordenar el riesgo."""
    assert scorer.score(SUSPICIOUS).risk_score > scorer.score(LEGIT).risk_score


def test_explain_uses_tree_shap(scorer: ModelScorer) -> None:
    resp = scorer.explain(SUSPICIOUS)
    assert resp.explainer == "tree_shap"
    assert resp.base_value is not None
    assert len(resp.contributions) == len(FEATURE_ORDER)
    assert {c.feature for c in resp.contributions} == set(FEATURE_ORDER)


def test_shap_reconstructs_risk_score(scorer: ModelScorer) -> None:
    """Identidad SHAP: sigmoid(base + suma de contribuciones) == risk_score."""
    resp = scorer.explain(SUSPICIOUS)
    assert resp.base_value is not None
    margin = resp.base_value + sum(c.contribution for c in resp.contributions)
    reconstructed = 1.0 / (1.0 + math.exp(-margin))
    assert abs(reconstructed - resp.risk_score) < 1e-3


def test_explain_names_the_category_behind_frequency_features(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`country_freq` y `asn_freq` llevan el país y el ASN reales, con su peso en train."""
    from app.schemas.scoring import CategoryContext
    from app.services import scoring_service

    rng = np.random.default_rng(7)
    n = 300
    cols = [*FEATURE_ORDER, "country_freq", "asn_freq"]
    x = np.column_stack([rng.uniform(0.0, 1.0, (n, len(FEATURE_ORDER))), rng.random((n, 2))])
    y = (x[:, -2] > 0.5).astype(int)
    model = XGBClassifier(n_estimators=10, max_depth=2, eval_metric="logloss").fit(x, y)
    maps = {"country": {"US": 0.22, "NO": 0.47}, "asn": {"393398": 0.17}}
    ctx = {("country", "US"): CategoryContext(n=10, share=0.22, attack_rate=0.31)}
    monkeypatch.setattr(scoring_service, "category_context", lambda c, k: ctx.get((c, k)))

    event = LoginEvent(user_id="u3", ip_country="us", ip_asn="AS393398", login_hour=3)
    resp = ModelScorer(model, cols, "xgboost-freq-test", maps).explain(event)
    by_feature = {c.feature: c for c in resp.contributions}

    assert by_feature["country_freq"].raw == "US"
    assert by_feature["country_freq"].context == ctx[("country", "US")]
    assert by_feature["asn_freq"].raw == "393398"
    assert by_feature["asn_freq"].context is None
    assert by_feature["rtt_ms"].raw is None


def test_explain_omits_category_when_asn_is_missing(scorer: ModelScorer) -> None:
    resp = scorer.explain(SUSPICIOUS)
    assert all(c.raw is None and c.context is None for c in resp.contributions)
