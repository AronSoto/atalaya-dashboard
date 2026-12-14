"""Pruebas del puente LoginEvent -> features del modelo."""

from __future__ import annotations

import math

from app.schemas.scoring import LoginEvent
from app.services.features import FEATURE_ORDER, event_to_features


def test_missing_rtt_maps_to_nan() -> None:
    """RTT ausente debe ir como NaN (missing nativo de XGBoost), nunca un valor inventado."""
    feats = event_to_features(LoginEvent(user_id="u", ip_country="PE"))
    assert math.isnan(feats["rtt_ms"])


def test_feature_mapping_suspicious_event() -> None:
    event = LoginEvent(
        user_id="u",
        ip_country="ru",
        account_home_country="PE",
        is_new_device=True,
        login_hour=3,
        rtt_ms=250.5,
    )
    feats = event_to_features(event)
    assert set(feats) == set(FEATURE_ORDER)
    assert feats["rtt_ms"] == 250.5
    assert feats["login_hour"] == 3.0
    assert feats["is_night"] == 1.0
    assert feats["country_mismatch"] == 1.0  # case-insensitive (ru vs PE)
    assert feats["is_new_device"] == 1.0


def test_night_boundaries() -> None:
    def night(hour: int) -> float:
        return event_to_features(LoginEvent(user_id="u", ip_country="PE", login_hour=hour))[
            "is_night"
        ]

    assert night(4) == 1.0
    assert night(5) == 0.0
    assert night(22) == 0.0
    assert night(23) == 1.0


def test_missing_hour_defaults_to_noon() -> None:
    feats = event_to_features(LoginEvent(user_id="u", ip_country="PE"))
    assert feats["login_hour"] == 12.0
    assert feats["is_night"] == 0.0


# El RBA guarda el ASN como número pelado; el país en mayúsculas.
FREQ_MAPS = {
    "country": {"PE": 0.7, "CL": 0.2, "<missing>": 0.01},
    "asn": {"6147": 0.4, "12345": 0.05},
}


def test_asn_prefix_is_normalized() -> None:
    """`AS6147` y `6147` son el mismo ASN: sin normalizar, la búsqueda fallaría en silencio."""
    for raw in ("AS6147", "as6147", "6147", " 6147 ", "06147"):
        feats = event_to_features(LoginEvent(user_id="u", ip_country="PE", ip_asn=raw), FREQ_MAPS)
        assert feats["asn_freq"] == 0.4, raw


def test_country_lookup_is_case_insensitive() -> None:
    feats = event_to_features(LoginEvent(user_id="u", ip_country="pe"), FREQ_MAPS)
    assert feats["country_freq"] == 0.7


def test_no_freq_features_without_maps() -> None:
    """Un artefacto sin mapas sirve las 6 features base; no se inventan columnas."""
    feats = event_to_features(LoginEvent(user_id="u", ip_country="PE"))
    assert set(feats) == set(FEATURE_ORDER)


def test_freq_features_from_event() -> None:
    event = LoginEvent(user_id="u", ip_country="PE", ip_asn="6147")
    feats = event_to_features(event, FREQ_MAPS)

    assert set(feats) == set(FEATURE_ORDER) | {"country_freq", "asn_freq"}
    assert feats["country_freq"] == 0.7
    assert feats["asn_freq"] == 0.4


def test_unseen_category_is_zero() -> None:
    """Una categoría que el modelo nunca vio vale 0.0: la frecuencia mínima posible."""
    event = LoginEvent(user_id="u", ip_country="NG", ip_asn="AS99999")
    feats = event_to_features(event, FREQ_MAPS)

    assert feats["country_freq"] == 0.0
    assert feats["asn_freq"] == 0.0


def test_absent_asn_uses_missing_category() -> None:
    """El ASN ausente NO es 'nunca visto': tiene su propia frecuencia, si el train la vio."""
    feats = event_to_features(LoginEvent(user_id="u", ip_country="XX"), FREQ_MAPS)

    assert feats["country_freq"] == 0.0  # XX no está en el mapa
    assert feats["asn_freq"] == 0.0  # el mapa de asn no tiene <missing>

    with_missing = {**FREQ_MAPS, "asn": {**FREQ_MAPS["asn"], "<missing>": 0.03}}
    assert (
        event_to_features(LoginEvent(user_id="u", ip_country="PE"), with_missing)["asn_freq"]
        == 0.03
    )
