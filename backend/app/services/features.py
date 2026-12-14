"""Transforma un LoginEvent (entrada de la API) en el vector de features del modelo.

El modelo se entrena con `FEATURE_COLS` (ver research/ml). Aquí derivamos esos mismos
valores RAW desde el evento de login (XGBoost es invariante a escala, así que no se escala).

Este módulo es el **puente entrenamiento↔inferencia**: cualquier desalineación con
`research.ml.data.features` produce un modelo que puntúa sobre otro vector del que aprendió.
"""

from __future__ import annotations

from app.schemas.scoring import LoginEvent

# Mismo orden y nombres que research.ml.data.features.FEATURE_COLS
FEATURE_ORDER = [
    "rtt_ms",
    "login_successful",
    "login_hour",
    "is_night",
    "country_mismatch",
    "is_new_device",
]

# Codificación por frecuencia: columna del dataset -> campo del evento.
# Espeja research.ml.data.features.SERVED_FREQ_COLS.
FREQ_SOURCES = {"country": "ip_country", "asn": "ip_asn"}
# Debe coincidir con research.ml.data.features.MISSING
MISSING = "<missing>"

FreqMaps = dict[str, dict[str, float]]

NIGHT_END_HOUR = 5
NIGHT_START_HOUR = 23


def is_night_hour(hour: int) -> bool:
    """Franja nocturna del plan (23:00–04:59). Única definición: modelo, heurística y razones."""
    return hour < NIGHT_END_HOUR or hour >= NIGHT_START_HOUR


def has_country_mismatch(event: LoginEvent) -> bool:
    """País de la IP distinto al habitual del usuario (case-insensitive). Única definición."""
    return bool(
        event.account_home_country
        and event.ip_country.upper() != event.account_home_country.upper()
    )


def event_to_features(event: LoginEvent, freq_maps: FreqMaps | None = None) -> dict[str, float]:
    """Deriva las features del modelo a partir del evento de login.

    `freq_maps` son las frecuencias `n_c / N` calculadas sobre el train y guardadas junto al
    artefacto. Una categoría que el modelo nunca vio vale 0.0, la frecuencia mínima posible.
    """
    hour = event.login_hour if event.login_hour is not None else 12

    feats = {
        # missing nativo de XGBoost
        "rtt_ms": float(event.rtt_ms) if event.rtt_ms is not None else float("nan"),
        # éxito real aún desconocido
        "login_successful": 1.0,
        "login_hour": float(hour),
        "is_night": 1.0 if is_night_hour(hour) else 0.0,
        "country_mismatch": 1.0 if has_country_mismatch(event) else 0.0,
        "is_new_device": 1.0 if event.is_new_device else 0.0,
    }

    for col, attr in FREQ_SOURCES.items():
        if not freq_maps or col not in freq_maps:
            continue
        key = category_key(col, getattr(event, attr, None))
        feats[f"{col}_freq"] = float(freq_maps[col].get(key, 0.0))

    return feats


def category_key(col: str, value: object) -> str:
    """Clave del mapa para el valor del evento (el RBA guarda el ASN sin prefijo)."""
    if value is None:
        return MISSING
    text = str(value).strip()
    if col == "asn":
        return text.removeprefix("AS").removeprefix("as").lstrip("0") or "0"
    if col == "country":
        return text.upper()
    return text
