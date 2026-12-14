"""Carga y limpieza del RBA dataset (capa login / ATO).

Dataset: Wiefling et al. (2022), "Pump Up Password Security!".
  - GitHub: https://github.com/das-group/rba-dataset
  - Zenodo: https://zenodo.org/records/6782156

Etiquetas (conteos en ``research/docs/experiments/2026-11-17-observaciones-jurado.md`` §1):

- ``is_attack_ip``: la IP figura en un conjunto de atacantes conocidos. Es la etiqueta
  SUSTITUTA con la que se entrenan y evalúan D3 y el modelo servido (``--target is_attack_ip``):
  sus métricas miden ese fenómeno, no apropiaciones confirmadas.
- ``is_account_takeover``: ATO confirmado por el equipo de incidentes del servicio. Es
  ultra-escaso (11 en el primer millón de accesos, ninguno en el test del modelo servido):
  validar la detección de ATO confirmado exige otras etiquetas.

IMPORTANTE — fuga de información (data leakage): ninguna de las dos debe entrar como feature.

``LABEL`` es el nombre por defecto de la columna objetivo (lo usan los generadores sintéticos
de D1 y D4); no indica con qué etiqueta se entrena el modelo servido.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

# Mapeo de columnas originales del CSV -> snake_case.
# (Verifica contra el header real de tu CSV; puede traer una columna índice inicial.)
COLUMN_RENAME: dict[str, str] = {
    "Login Timestamp": "login_timestamp",
    "User ID": "user_id",
    "Round-Trip Time [ms]": "rtt_ms",
    "IP Address": "ip_address",
    "Country": "country",
    "Region": "region",
    "City": "city",
    "ASN": "asn",
    "User Agent String": "user_agent",
    "Browser Name and Version": "browser",
    "OS Name and Version": "os",
    "Device Type": "device_type",
    "Login Successful": "login_successful",
    "Is Attack IP": "is_attack_ip",
    "Is Account Takeover": "is_account_takeover",
}

LABEL = "is_account_takeover"
BOOL_COLUMNS = ("login_successful", "is_attack_ip", "is_account_takeover")


def load_rba(csv_path: str | Path, nrows: int | None = None) -> pd.DataFrame:
    """Carga el RBA dataset desde CSV y normaliza nombres de columnas y tipos.

    Args:
        csv_path: ruta al CSV (p. ej. ``research/data/raw/rba/rba-dataset.csv``).
        nrows: si se indica, lee solo las primeras N filas. Útil para EDA rápido,
            ya que el dataset completo supera los 33 millones de filas.

    Returns:
        DataFrame con columnas en snake_case, ``login_timestamp`` como datetime UTC
        y las columnas booleanas tipadas como ``boolean`` (nullable).
    """
    csv_path = Path(csv_path)
    if not csv_path.exists():
        raise FileNotFoundError(
            f"No se encontró el CSV del RBA en {csv_path}. "
            "Descárgalo según research/data/README.md."
        )

    df = pd.read_csv(csv_path, nrows=nrows)
    df = df.rename(columns=COLUMN_RENAME)

    if "login_timestamp" in df.columns:
        df["login_timestamp"] = pd.to_datetime(df["login_timestamp"], errors="coerce", utc=True)

    for col in BOOL_COLUMNS:
        if col in df.columns:
            df[col] = df[col].astype("boolean")

    return df


def class_balance(df: pd.DataFrame, label: str = LABEL) -> pd.Series:
    """Distribución de la clase objetivo (el fraude es severamente minoritario)."""
    return df[label].value_counts(dropna=False)
