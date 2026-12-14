"""Preprocesamiento del dataset de ATO: split temporal, imputación, escalado y balanceo (F1).

Reglas anti-fuga (data leakage) — críticas para una evaluación honesta:
- El split es **temporal** (no aleatorio): el test es el tramo más reciente del stream.
- La **imputación** de faltantes usa estadísticos calculados **solo** con train.
- El escalado (StandardScaler) se ajusta **solo** con train.
- **SMOTE se aplica solo al train**, nunca al test.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
from imblearn.over_sampling import SMOTE
from sklearn.preprocessing import StandardScaler


@dataclass
class Dataset:
    """Conjuntos listos para entrenar/evaluar un baseline.

    `x_train`/`y_train` vienen balanceados si se pidió SMOTE. `x_train_raw`/`y_train_raw`
    conservan el train **sin sintetizar**: es lo que debe recibir una búsqueda de
    hiperparámetros, porque sintetizar antes de separar el holdout de validación mete
    interpolaciones del train dentro de la validación y la vuelve inútil.
    """

    x_train: pd.DataFrame
    x_test: pd.DataFrame
    y_train: pd.Series
    y_test: pd.Series
    scaler: StandardScaler
    x_train_raw: pd.DataFrame
    y_train_raw: pd.Series
    smote: bool = False


def temporal_split(
    x: pd.DataFrame, y: pd.Series, test_size: float = 0.2
) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    """Divide por orden temporal: el último ``test_size`` del stream es test (sin barajar)."""
    if not 0 < test_size < 1:
        raise ValueError("test_size debe estar en (0, 1)")
    cut = int(len(x) * (1 - test_size))
    return (
        x.iloc[:cut].copy(),
        x.iloc[cut:].copy(),
        y.iloc[:cut].copy(),
        y.iloc[cut:].copy(),
    )


def impute_median(
    x_train: pd.DataFrame, x_test: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series]:
    """Rellena faltantes con la mediana; se calcula SOLO con train (anti-fuga)."""
    medians = x_train.median(numeric_only=True)
    return x_train.fillna(medians), x_test.fillna(medians), medians


def scale(
    x_train: pd.DataFrame, x_test: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame, StandardScaler]:
    """Estandariza columnas; el scaler se ajusta SOLO con train."""
    scaler = StandardScaler()
    x_tr = pd.DataFrame(scaler.fit_transform(x_train), columns=x_train.columns, index=x_train.index)
    x_te = pd.DataFrame(scaler.transform(x_test), columns=x_test.columns, index=x_test.index)
    return x_tr, x_te, scaler


def balance_smote(
    x_train: pd.DataFrame, y_train: pd.Series, *, random_state: int = 42
) -> tuple[pd.DataFrame, pd.Series]:
    """Aplica SMOTE SOLO al train para mitigar el desbalance severo de clases."""
    # SMOTE necesita suficientes positivos (k_neighbors=5 por defecto).
    if int(y_train.sum()) < 6:
        return x_train, y_train
    x_res, y_res = SMOTE(random_state=random_state).fit_resample(x_train, y_train)
    return pd.DataFrame(x_res, columns=x_train.columns), pd.Series(y_res, name=y_train.name)


def prepare_dataset(
    x: pd.DataFrame, y: pd.Series, *, test_size: float = 0.2, use_smote: bool = True
) -> Dataset:
    """Pipeline: split temporal -> imputación y escalado (fit en train) -> SMOTE (solo train)."""
    x_tr, x_te, y_tr, y_te = temporal_split(x, y, test_size=test_size)
    x_tr, x_te, _ = impute_median(x_tr, x_te)
    x_tr, x_te, scaler = scale(x_tr, x_te)
    x_bal, y_bal = balance_smote(x_tr, y_tr) if use_smote else (x_tr, y_tr)
    return Dataset(
        x_train=x_bal,
        x_test=x_te,
        y_train=y_bal,
        y_test=y_te,
        scaler=scaler,
        x_train_raw=x_tr,
        y_train_raw=y_tr,
        smote=use_smote,
    )
