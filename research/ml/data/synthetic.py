"""Generador de datos sintéticos tipo RBA para correr el pipeline sin el CSV real (F2).

Las señales de fraude son PROBABILÍSTICAS (p. ej. solo ~65% de los ATO usan país atípico)
y los usuarios legítimos a veces "viajan", creando un solapamiento realista entre clases.
Esto evita métricas perfectas artificiales. Sirve además como base para inyectar drift.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from research.ml.data.load import LABEL

_COUNTRIES = ["PE", "CL", "AR", "BR", "US", "ES", "RU", "NG", "CN"]
_DEVICES = ["desktop", "mobile", "tablet"]
_ATYPICAL = np.array(["RU", "NG", "CN"])


def make_synthetic_rba(
    n_rows: int = 20_000,
    n_users: int = 2_000,
    fraud_rate: float = 0.02,
    seed: int = 42,
) -> pd.DataFrame:
    """Genera un DataFrame con el esquema (parcial) del RBA y la etiqueta de ATO."""
    rng = np.random.default_rng(seed)

    user_id = rng.integers(0, n_users, size=n_rows)
    home_by_user = np.array(_COUNTRIES)[rng.integers(0, 4, size=n_users)]  # PE/CL/AR/BR
    country = home_by_user[user_id].astype(object)

    base = np.datetime64("2025-01-01T00:00:00")
    offsets = np.sort(rng.integers(0, 60 * 60 * 24 * 180, size=n_rows))
    login_timestamp = base + offsets.astype("timedelta64[s]")
    hour = ((offsets // 3600) % 24).astype(int)

    is_fraud = rng.random(n_rows) < fraud_rate
    fraud_idx = np.flatnonzero(is_fraud)

    # Ruido legítimo: ~8% de logins benignos ocurren desde otro país (viaje/VPN).
    travel = (~is_fraud) & (rng.random(n_rows) < 0.08)
    country[travel] = rng.choice(_COUNTRIES, size=int(travel.sum()))

    # Señales de fraude PARCIALES (no deterministas) -> solapamiento.
    atyp = fraud_idx[rng.random(fraud_idx.size) < 0.65]
    country[atyp] = rng.choice(_ATYPICAL, size=atyp.size)
    night = fraud_idx[rng.random(fraud_idx.size) < 0.70]
    hour[night] = rng.integers(0, 5, size=night.size)

    is_new_device = rng.random(n_rows) < 0.12
    new_dev = fraud_idx[rng.random(fraud_idx.size) < 0.65]
    is_new_device[new_dev] = True
    device_type = np.where(is_new_device, rng.choice(_DEVICES, size=n_rows), _DEVICES[0])

    rtt_ms = rng.gamma(2.0, 50.0, size=n_rows) + is_fraud * rng.gamma(1.0, 40.0, size=n_rows)
    login_successful = rng.random(n_rows) > (0.05 + 0.25 * is_fraud)

    return pd.DataFrame(
        {
            "login_timestamp": pd.to_datetime(login_timestamp, utc=True),
            "user_id": user_id,
            "country": country,
            "device_type": device_type,
            "rtt_ms": rtt_ms,
            "login_successful": login_successful,
            LABEL: is_fraud,
        }
    )
