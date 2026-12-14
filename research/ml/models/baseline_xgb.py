"""Baseline XGBoost para detección de ATO (Fase F2)."""

from __future__ import annotations

from typing import Any

import pandas as pd
import xgboost as xgb
from numpy.typing import ArrayLike

from research.ml.metrics import curves, evaluate

DEFAULT_PARAMS: dict[str, Any] = {
    "n_estimators": 300,
    "max_depth": 6,
    "learning_rate": 0.1,
    "subsample": 0.9,
    "colsample_bytree": 0.9,
    "eval_metric": "aucpr",
    "tree_method": "hist",
    "n_jobs": -1,
    "random_state": 42,
}


def train_xgb(
    x_train: pd.DataFrame,
    y_train: pd.Series,
    *,
    sample_weight: ArrayLike | None = None,
    **overrides: Any,
) -> xgb.XGBClassifier:
    model = xgb.XGBClassifier(**{**DEFAULT_PARAMS, **overrides})
    model.fit(x_train, y_train, sample_weight=sample_weight)
    return model


def tune_xgb(
    x_train: pd.DataFrame,
    y_train: pd.Series,
    *,
    n_trials: int = 30,
    seed: int = 42,
    scale_pos_weight: float | None = None,
    use_smote: bool = False,
) -> tuple[dict[str, Any], float]:
    """Búsqueda de hiperparámetros con Optuna, optimizando AUPRC en un holdout TEMPORAL del train.

    Devuelve (mejores_params_listos_para_XGBClassifier, mejor_auprc_validación). Si no se pasa
    `scale_pos_weight`, se calcula del desbalance del sub-train; pásalo en 1.0 cuando el train
    ya venga rebalanceado (SMOTE), para no compensar dos veces.

    **`x_train` debe venir SIN balancear.** Con `use_smote=True` el balanceo se aplica aquí,
    después de separar el holdout: sintetizar antes deja interpolaciones del sub-train dentro
    de la validación y el AUPRC de validación se dispara a 1.0 sin significar nada.
    """
    import optuna
    from sklearn.metrics import average_precision_score

    from research.ml.data.preprocess import balance_smote, temporal_split

    x_tr, x_val, y_tr, y_val = temporal_split(x_train, y_train, test_size=0.2)
    if use_smote:
        x_tr, y_tr = balance_smote(x_tr, y_tr, random_state=seed)
    pos = int(y_tr.sum())
    spw = scale_pos_weight if scale_pos_weight is not None else (
        ((len(y_tr) - pos) / pos) if pos else 1.0
    )

    def objective(trial: optuna.Trial) -> float:
        params = {
            **DEFAULT_PARAMS,
            "n_estimators": trial.suggest_int("n_estimators", 200, 700, step=50),
            "max_depth": trial.suggest_int("max_depth", 3, 9),
            "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.3, log=True),
            "subsample": trial.suggest_float("subsample", 0.6, 1.0),
            "colsample_bytree": trial.suggest_float("colsample_bytree", 0.6, 1.0),
            "min_child_weight": trial.suggest_int("min_child_weight", 1, 12),
            "gamma": trial.suggest_float("gamma", 0.0, 5.0),
            "reg_lambda": trial.suggest_float("reg_lambda", 0.5, 6.0),
            "reg_alpha": trial.suggest_float("reg_alpha", 0.0, 2.0),
            "scale_pos_weight": spw,
        }
        model = xgb.XGBClassifier(**params)
        model.fit(x_tr, y_tr)
        return float(average_precision_score(y_val, model.predict_proba(x_val)[:, 1]))

    optuna.logging.set_verbosity(optuna.logging.WARNING)
    study = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=seed))
    study.optimize(objective, n_trials=n_trials)
    best = {**DEFAULT_PARAMS, **study.best_params, "scale_pos_weight": spw}
    return best, float(study.best_value)


def evaluate_xgb(
    model: xgb.XGBClassifier, x_test: pd.DataFrame, y_test: pd.Series, *, with_curves: bool = False
) -> dict[str, Any]:
    y_score = model.predict_proba(x_test)[:, 1]
    out: dict[str, Any] = dict(evaluate(y_test, y_score))
    if with_curves:
        out.update(curves(y_test, y_score))
    return out
