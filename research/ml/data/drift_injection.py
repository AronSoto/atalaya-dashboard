"""Inyección de concept drift sintético sobre el stream de eventos (Fase F1).

Simula la mutación de tácticas de fraude para poder evaluar la capa adaptativa
del sistema. Implementa la taxonomía clásica (Lu et al., 2019, "Learning under
concept drift"):

- abrupt    : cambio súbito en un punto del tiempo.
- gradual   : transición progresiva a lo largo de una ventana.
- recurrent : el esquema cambia de forma periódica (estacional).

Dos naturalezas de cambio:
- covariate shift : cambia P(X)   (se desplaza la distribución de features).
- concept shift   : cambia P(y|X) (se redefine la relación features -> etiqueta).

Las funciones asumen que la entrada viene ORDENADA temporalmente y operan sobre
copias (no mutan los argumentos).
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import pandas as pd

VALID_MODES = ("abrupt", "gradual", "recurrent")


def _intensity(n_rows: int, drift_point: int, mode: str, window: int, period: int) -> np.ndarray:
    """Factor de intensidad por fila en [0, 1] según el tipo de drift."""
    idx = np.arange(n_rows)
    if mode == "abrupt":
        return (idx >= drift_point).astype(float)
    if mode == "gradual":
        factor = np.zeros(n_rows, dtype=float)
        end = min(drift_point + window, n_rows)
        if end > drift_point:
            factor[drift_point:end] = np.linspace(0.0, 1.0, end - drift_point)
        factor[end:] = 1.0
        return factor
    if mode == "recurrent":
        phase = ((idx - drift_point) // max(period, 1)) % 2
        return ((idx >= drift_point) & (phase == 0)).astype(float)
    raise ValueError(f"mode inválido: {mode!r} (use uno de {VALID_MODES})")


def inject_covariate_shift(
    x: pd.DataFrame,
    *,
    columns: list[str],
    drift_point: int,
    magnitude: float = 2.0,
    mode: str = "abrupt",
    window: int = 1000,
    period: int = 5000,
    seed: int = 42,
) -> pd.DataFrame:
    """Desplaza la distribución de ``columns`` tras ``drift_point`` (covariate shift).

    El desplazamiento aplicado es ``magnitude * std(columna)`` modulado por la
    intensidad del tipo de drift, más un pequeño ruido gaussiano.
    """
    rng = np.random.default_rng(seed)
    out = x.reset_index(drop=True).copy()
    n = len(out)
    factor = _intensity(n, drift_point, mode, window, period)

    for col in columns:
        if col not in out.columns:
            continue
        std = float(out[col].std() or 1.0)
        noise = rng.normal(0.0, 0.1 * std, size=n)
        out[col] = out[col] + factor * (magnitude * std + noise)

    return out


def inject_concept_shift(
    x: pd.DataFrame,
    y: pd.Series,
    *,
    drift_point: int,
    new_rule: Callable[[pd.DataFrame], np.ndarray],
    mode: str = "abrupt",
    window: int = 1000,
    period: int = 5000,
    seed: int = 42,
) -> pd.Series:
    """Redefine la etiqueta tras ``drift_point`` según ``new_rule`` (concept shift).

    Simula *real drift*: patrones antes benignos pasan a ser fraude (las tácticas mutan).

    Args:
        new_rule: callable que recibe X y devuelve etiquetas 0/1 (la nueva P(y|X)).
        mode: "abrupt" (salto), "gradual" (probabilidad creciente de adoptar la regla nueva)
            o "recurrent" (la regla nueva alterna con la anterior cada ``period`` eventos).
    """
    out = y.reset_index(drop=True).astype("int8").copy()
    xx = x.reset_index(drop=True)
    n = len(out)
    new_labels = pd.Series(np.asarray(new_rule(xx)), index=xx.index).astype("int8")

    factor = _intensity(n, drift_point, mode, window, period)
    # gradual: transición estocástica, cada evento adopta la regla nueva con prob. creciente
    gradual = np.random.default_rng(seed).random(n) < factor
    mask = gradual if mode == "gradual" else factor > 0

    out[mask] = new_labels[mask]
    return out


def switch_points(n_rows: int, drift_point: int, mode: str, period: int = 5000) -> list[int]:
    """Eventos en los que el régimen cambia (para contar los drifts inducidos, Di)."""
    if mode in ("abrupt", "gradual"):
        return [drift_point] if drift_point < n_rows else []
    if mode == "recurrent":
        return list(range(drift_point, n_rows, max(period, 1)))
    raise ValueError(f"mode inválido: {mode!r} (use uno de {VALID_MODES})")
