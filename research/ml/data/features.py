"""Ingeniería de features de ATO a partir del RBA dataset (punto de partida, F1).

Las features secuenciales/por-usuario más avanzadas (velocidad de login,
*impossible travel*, desviación de perfil temporal) se amplían en F2.

Recordatorio de no-fuga: ``is_attack_ip`` e ``is_account_takeover`` son etiquetas,
NO entran como features.
"""

from __future__ import annotations

from collections.abc import Sequence

import pandas as pd

from research.ml.data.load import LABEL


def add_temporal_features(df: pd.DataFrame) -> pd.DataFrame:
    """Hora del día y franja nocturna a partir del timestamp."""
    out = df.copy()
    out["login_hour"] = out["login_timestamp"].dt.hour
    out["is_night"] = ((out["login_hour"] < 5) | (out["login_hour"] >= 23)).astype("int8")
    return out


def add_user_profile_features(df: pd.DataFrame) -> pd.DataFrame:
    """Desviaciones respecto al comportamiento histórico del usuario.

    - ``country_mismatch``: el país de la IP difiere del país modal del usuario.
    - ``is_new_device``: primera vez que el usuario aparece con ese tipo de dispositivo.

    Nota: en producción esto se calcula de forma incremental (feature store);
    aquí se hace en batch sobre el histórico para entrenar.
    """
    out = df.sort_values("login_timestamp").copy()

    home_country = out.groupby("user_id")["country"].transform(
        lambda s: s.mode().iat[0] if not s.mode().empty else None
    )
    out["country_mismatch"] = (out["country"] != home_country).astype("int8")
    out["is_new_device"] = (~out.duplicated(subset=["user_id", "device_type"])).astype("int8")
    return out


FEATURE_COLS = [
    "rtt_ms",
    "login_successful",
    "login_hour",
    "is_night",
    "country_mismatch",
    "is_new_device",
]

# Alta cardinalidad -> codificación por frecuencia (el one-hot explotaría la dimensión).
FREQ_COLS = ("country", "device_type", "browser", "os", "asn")
# Subconjunto que la API puede reconstruir de un LoginEvent (ip_country e ip_asn). El resto
# —device_type, browser, os— no viaja en el contrato, así que el modelo servido no las usa.
SERVED_FREQ_COLS = ("country", "asn")
# El faltante es su propia categoría: tiene frecuencia propia, no es "nunca visto".
MISSING = "<missing>"


def _categorical(frame: pd.DataFrame, col: str) -> pd.Series:
    """Columna como texto, con el faltante explícito. Si no existe, todo el tramo es faltante."""
    if col not in frame.columns:
        return pd.Series(MISSING, index=frame.index, dtype="string")
    return frame[col].astype("string").fillna(MISSING)


def frequency_maps(frame: pd.DataFrame, columns: Sequence[str] = FREQ_COLS) -> dict[str, pd.Series]:
    """`freq(c) = n_c / N` por columna. Debe ajustarse SOLO con el tramo de train."""
    return {
        col: _categorical(frame, col).value_counts(normalize=True)
        for col in columns
        if col in frame.columns
    }


def maps_to_dict(maps: dict[str, pd.Series]) -> dict[str, dict[str, float]]:
    """Serializa los mapas a tipos planos: la API los carga sin depender de pandas."""
    return {col: {str(k): float(v) for k, v in freqs.items()} for col, freqs in maps.items()}


def add_frequency_features(
    frame: pd.DataFrame, maps: dict[str, pd.Series], *, unseen: float = 0.0
) -> pd.DataFrame:
    """Añade `<col>_freq`. Las categorías ausentes en train valen `unseen` (lo más raro posible).

    Si la columna no existe en `frame` —p. ej. el sintético no trae `asn`— todas las filas
    entran como faltante, no como columna ausente: el vector debe conservar su ancho.
    """
    out = frame.copy()
    for col, freqs in maps.items():
        out[f"{col}_freq"] = _categorical(out, col).map(freqs).astype("float").fillna(unseen)
    return out


def build_features_frame(df: pd.DataFrame) -> pd.DataFrame:
    """DataFrame con todas las columnas + features derivadas (conserva user_id y timestamp).

    Útil para el modelo secuencial (LSTM), que agrupa eventos por usuario.
    """
    return add_user_profile_features(add_temporal_features(df))


def matrix_columns(
    feats: pd.DataFrame, freq_maps: dict[str, pd.Series] | None = None
) -> list[str]:
    """Columnas de la matriz de features, en orden estable (base + frecuencia)."""
    cols = [c for c in FEATURE_COLS if c in feats.columns]
    return cols + [f"{c}_freq" for c in (freq_maps or {})]


def frame_to_matrix(
    feats: pd.DataFrame,
    label: str = LABEL,
    *,
    impute: bool = True,
    freq_maps: dict[str, pd.Series] | None = None,
) -> tuple[pd.DataFrame, pd.Series]:
    """(X, y) desde un frame ya derivado por `build_features_frame`.

    Existe aparte de `build_feature_matrix` para poder ajustar la codificación por
    frecuencia sobre el tramo de train antes de construir la matriz, sin recalcular
    las features de comportamiento.
    """
    if freq_maps:
        feats = add_frequency_features(feats, freq_maps)

    x = feats[matrix_columns(feats, freq_maps)].copy()

    if "login_successful" in x.columns:
        x["login_successful"] = x["login_successful"].astype("float").fillna(0).astype("int8")
    if "rtt_ms" in x.columns and impute:
        x["rtt_ms"] = x["rtt_ms"].fillna(x["rtt_ms"].median())

    y = feats[label].astype("float").fillna(0).astype("int8")
    return x, y


def build_feature_matrix(
    df: pd.DataFrame,
    label: str = LABEL,
    *,
    impute: bool = True,
    freq_maps: dict[str, pd.Series] | None = None,
) -> tuple[pd.DataFrame, pd.Series]:
    """Construye (X, y) para un baseline tabular, preservando el orden temporal.

    No barajar: la validación es *time-series* (el fraude es temporal).
    `label` permite cambiar el objetivo (p. ej. is_attack_ip en el RBA real, donde el
    ATO confirmado es demasiado escaso para aprendizaje supervisado).

    `impute=False` deja los faltantes como NaN: es el camino **sin fuga** cuando después
    viene un corte temporal, porque la mediana debe salir solo del tramo de train
    (`preprocess.impute_median`). Con `impute=True` la mediana se calcula sobre todo el
    frame, lo que solo es aceptable si no habrá partición posterior.
    """
    return frame_to_matrix(
        build_features_frame(df), label, impute=impute, freq_maps=freq_maps
    )
