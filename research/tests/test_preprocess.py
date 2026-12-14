"""Pruebas del pipeline de datos: las reglas anti-fuga que sostienen la validez de D3.

Cada test fija una regla que ya se rompió alguna vez en este repositorio; si vuelve a
romperse, el número que va a la tesis deja de significar lo que dice significar.
"""

from __future__ import annotations

import pathlib
import sys
from typing import Any

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pytest  # noqa: E402

from research.ml import export_model  # noqa: E402
from research.ml.data.features import (  # noqa: E402
    FEATURE_COLS,
    add_frequency_features,
    build_features_frame,
    frequency_maps,
    matrix_columns,
)
from research.ml.data.load import LABEL  # noqa: E402
from research.ml.data.preprocess import (  # noqa: E402
    balance_smote,
    impute_median,
    prepare_dataset,
    scale,
    temporal_split,
)
from research.ml.data.synthetic import make_synthetic_rba  # noqa: E402
from research.ml.metrics import curves, evaluate  # noqa: E402


@pytest.fixture
def xy() -> tuple[pd.DataFrame, pd.Series]:
    rng = np.random.default_rng(42)
    n = 400
    x = pd.DataFrame(
        {
            "rtt_ms": rng.gamma(2.0, 50.0, size=n),
            "login_hour": rng.integers(0, 24, size=n).astype(float),
        }
    )
    y = pd.Series((rng.random(n) < 0.15).astype(int), name="y")
    return x, y


def test_temporal_split_keeps_order_and_size(xy: tuple[pd.DataFrame, pd.Series]) -> None:
    x, y = xy
    x_tr, x_te, y_tr, y_te = temporal_split(x, y, test_size=0.25)

    assert len(x_tr) == 300 and len(x_te) == 100
    # el test es el tramo MÁS RECIENTE, sin barajar
    assert x_te.index[0] == 300
    assert list(x_tr.index) == list(range(300))


def test_temporal_split_rejects_invalid_size(xy: tuple[pd.DataFrame, pd.Series]) -> None:
    x, y = xy
    with pytest.raises(ValueError):
        temporal_split(x, y, test_size=1.5)


def test_scale_fits_only_on_train(xy: tuple[pd.DataFrame, pd.Series]) -> None:
    x, _ = xy
    x_tr, x_te = x.iloc[:300], x.iloc[300:]
    scaled_tr, scaled_te, scaler = scale(x_tr, x_te)

    # media 0 / desviación 1 en TRAIN; el test hereda esos estadísticos, no los suyos
    assert scaled_tr["rtt_ms"].mean() == pytest.approx(0.0, abs=1e-9)
    assert scaled_tr["rtt_ms"].std(ddof=0) == pytest.approx(1.0, abs=1e-9)
    assert scaler.mean_[0] == pytest.approx(float(x_tr["rtt_ms"].mean()))
    expected = (x_te["rtt_ms"] - x_tr["rtt_ms"].mean()) / x_tr["rtt_ms"].std(ddof=0)
    assert scaled_te["rtt_ms"].to_numpy() == pytest.approx(expected.to_numpy())


def test_impute_median_uses_train_statistic_only() -> None:
    # El test trae valores enormes: si la mediana se calculara sobre todo, se contaminaría.
    x_tr = pd.DataFrame({"rtt_ms": [10.0, 20.0, 30.0, np.nan]})
    x_te = pd.DataFrame({"rtt_ms": [np.nan, 9000.0]})

    filled_tr, filled_te, medians = impute_median(x_tr, x_te)

    assert medians["rtt_ms"] == pytest.approx(20.0)
    assert filled_tr["rtt_ms"].iloc[3] == pytest.approx(20.0)
    assert filled_te["rtt_ms"].iloc[0] == pytest.approx(20.0)
    assert not filled_tr.isna().any().any()


def test_balance_smote_only_touches_train(xy: tuple[pd.DataFrame, pd.Series]) -> None:
    x, y = xy
    x_res, y_res = balance_smote(x, y)

    assert int(y_res.sum()) == int((y_res == 0).sum())  # queda balanceado
    assert len(x_res) > len(x)  # solo se sintetiza, nada se descarta
    assert list(x_res.columns) == list(x.columns)


def test_balance_smote_noop_without_enough_positives() -> None:
    x = pd.DataFrame({"a": [1.0, 2.0, 3.0, 4.0, 5.0]})
    y = pd.Series([0, 0, 0, 0, 1])
    x_res, y_res = balance_smote(x, y)

    assert len(x_res) == len(x) and y_res.equals(y)


def test_prepare_dataset_exposes_unbalanced_train(xy: tuple[pd.DataFrame, pd.Series]) -> None:
    """El tuneo de hiperparámetros necesita el train SIN sintetizar (fuga de Optuna)."""
    x, y = xy
    data = prepare_dataset(x, y, use_smote=True)

    assert data.smote is True
    assert len(data.x_train) > len(data.x_train_raw)
    assert len(data.x_train_raw) == len(data.y_train_raw) == 320
    # el test nunca se balancea
    assert len(data.x_test) == 80
    assert float(data.y_test.mean()) < 0.5


class _MlflowOff:
    """Cualquier acceso falla: el test no debe escribir en research/mlruns."""

    def __getattr__(self, name: str) -> object:
        raise RuntimeError("mlflow deshabilitado en tests")


def test_export_model_tunes_on_unsynthesized_train(
    monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path
) -> None:
    """F1: `export_model` sintetizaba antes de tunear y Optuna validaba contra interpolaciones.

    El contrato de `tune_xgb` exige el train crudo —el balanceo va dentro, tras su holdout—,
    así que lo que se comprueba aquí es lo que la función RECIBE, que es donde estaba el fallo.
    """
    n_rows = 4_000
    seen: dict[str, Any] = {}

    def spy(
        x_train: pd.DataFrame, y_train: pd.Series, **kwargs: Any
    ) -> tuple[dict[str, Any], float]:
        seen["y_train"] = y_train
        seen["kwargs"] = kwargs
        return {"n_estimators": 10, "max_depth": 2}, 0.5

    argv = ["export_model", "--balance", "smote", "--trials", "1", "--seed", "42"]
    argv += ["--nrows", str(n_rows), "--target", LABEL]
    argv += ["--out", str(tmp_path / "scorer.joblib")]
    monkeypatch.setattr(export_model, "tune_xgb", spy)
    monkeypatch.setattr(export_model, "mlflow", _MlflowOff())
    monkeypatch.setattr(sys, "argv", argv)

    export_model.main()

    cut = int(n_rows * 0.8)
    feats = build_features_frame(make_synthetic_rba(n_rows=n_rows))
    expected = float(feats[LABEL].astype(int).iloc[:cut].mean())
    y_train = seen["y_train"]

    assert len(y_train) == cut  # el train crudo; sintetizado tendría miles de filas más
    assert float(y_train.mean()) == pytest.approx(expected)
    assert int(y_train.sum()) != int((y_train == 0).sum())  # llega desbalanceado
    assert seen["kwargs"]["use_smote"] is True  # el balanceo se delega


def test_frequency_maps_fitted_on_train_and_unseen_is_zero() -> None:
    train = pd.DataFrame({"country": ["PE", "PE", "PE", "CL"]})
    full = pd.DataFrame({"country": ["PE", "CL", "RU"]})

    maps = frequency_maps(train, ["country"])
    out = add_frequency_features(full, maps)

    assert maps["country"]["PE"] == pytest.approx(0.75)
    assert out["country_freq"].tolist() == pytest.approx([0.75, 0.25, 0.0])


def test_matrix_columns_appends_freq_in_stable_order() -> None:
    feats = pd.DataFrame(
        {**{c: [0.0] for c in FEATURE_COLS}, "country_freq": [0.5], "os_freq": [0.2]}
    )
    cols = matrix_columns(feats, {"country": pd.Series(dtype=float), "os": pd.Series(dtype=float)})

    assert cols[: len(FEATURE_COLS)] == FEATURE_COLS
    assert cols[len(FEATURE_COLS) :] == ["country_freq", "os_freq"]


def test_curves_shape_and_confusion_add_up() -> None:
    rng = np.random.default_rng(7)
    y_true = np.concatenate([np.zeros(900, dtype=int), np.ones(100, dtype=int)])
    y_score = np.concatenate([rng.uniform(0, 0.6, 900), rng.uniform(0.4, 1.0, 100)])

    out = curves(y_true, y_score, threshold=0.5)
    cm = out["confusion"]

    assert cm["tn"] + cm["fp"] + cm["fn"] + cm["tp"] == 1000
    assert cm["tp"] + cm["fn"] == 100
    assert 0 < len(out["pr_curve"]) <= 200
    assert all(0.0 <= p["x"] <= 1.0 and 0.0 <= p["y"] <= 1.0 for p in out["roc_curve"])


def test_curves_degrade_gracefully_with_one_class() -> None:
    out = curves(np.zeros(10, dtype=int), np.linspace(0, 1, 10))

    assert out["pr_curve"] == [] and out["roc_curve"] == [] and out["confusion"] is None


def test_evaluate_returns_only_scalars() -> None:
    """MLflow y el resumen del experimento de drift solo aceptan números."""
    y_true = np.array([0, 0, 1, 1])
    metrics = evaluate(y_true, np.array([0.1, 0.4, 0.6, 0.9]))

    assert set(metrics) == {
        "auprc",
        "auc_roc",
        "f1",
        "precision",
        "recall",
        "recall_at_fpr_1pct",
    }
    assert all(isinstance(v, float) for v in metrics.values())
