"""Entrena y evalúa los baselines de detección de ATO, registrando en MLflow (Fase F2).

Uso (desde la raíz del repo):
    python -m research.ml.train --models xgb
    python research/ml/train.py --models xgb,ae,lstm
    python research/ml/train.py --csv research/data/raw/rba/rba-dataset.csv --nrows 200000

Si no encuentra el CSV del RBA, usa datos sintéticos para correr end-to-end.
Requiere: pip install -r backend/requirements-ml.txt  (ae/lstm además requieren torch).
"""

from __future__ import annotations

import argparse
import json
import math
import os
import pathlib
import sys
from typing import Any

# Permite ejecutar el script directamente (añade la raíz del repo a sys.path).
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

import mlflow  # noqa: E402
import pandas as pd  # noqa: E402

from research.ml.data.features import (  # noqa: E402
    FREQ_COLS,
    build_features_frame,
    frame_to_matrix,
    frequency_maps,
)
from research.ml.data.load import load_rba  # noqa: E402
from research.ml.data.preprocess import Dataset, prepare_dataset  # noqa: E402
from research.ml.data.synthetic import make_synthetic_rba  # noqa: E402

TEST_SIZE = 0.2

EXPERIMENT = "ato-detection"

# MLflow deprecó el file store y exige opt-in; lo habilitamos para dev local.
# (El servidor http de Docker usa su propio backend y no pasa por aquí.)
os.environ.setdefault("MLFLOW_ALLOW_FILE_STORE", "true")


def load_dataframe(csv: str | None, nrows: int | None) -> pd.DataFrame:
    if csv and pathlib.Path(csv).exists():
        print(f"[data] Cargando RBA desde {csv}")
        return load_rba(csv, nrows=nrows)
    print("[data] CSV del RBA no encontrado -> generando datos sintéticos.")
    return make_synthetic_rba(n_rows=nrows or 20_000)


def _scalars(metrics: dict[str, Any]) -> dict[str, float]:
    """Solo las métricas numéricas: MLflow no acepta curvas ni matrices."""
    return {k: v for k, v in metrics.items() if isinstance(v, int | float)}


def _brief(metrics: dict[str, Any]) -> str:
    return " ".join(f"{k}={v:.4f}" for k, v in _scalars(metrics).items())


def run_xgb(
    data: Dataset, trials: int = 30, config: dict[str, Any] | None = None
) -> dict[str, Any]:
    from research.ml.models.baseline_xgb import evaluate_xgb, train_xgb, tune_xgb

    with mlflow.start_run(run_name="xgboost"):
        if trials > 0:
            # tuneo sobre el train SIN sintetizar; SMOTE se aplica dentro, tras el holdout
            best, best_val = tune_xgb(
                data.x_train_raw, data.y_train_raw, n_trials=trials, use_smote=data.smote
            )
            print(f"[xgboost] tuneo Optuna: mejor AUPRC(val)={best_val:.4f}", flush=True)
            model = train_xgb(data.x_train, data.y_train, **best)
            mlflow.log_params({k: v for k, v in best.items() if k != "eval_metric"})
        else:
            model = train_xgb(data.x_train, data.y_train)
        metrics = evaluate_xgb(model, data.x_test, data.y_test, with_curves=True)
        mlflow.log_param("model", "xgboost")
        mlflow.log_params(config or {})
        mlflow.log_metrics(_scalars(metrics))
    print(f"[xgboost] {_brief(metrics)}", flush=True)
    return metrics


def run_autoencoder(data: Dataset, config: dict[str, Any] | None = None) -> dict[str, Any]:
    from research.ml.models.autoencoder import evaluate_autoencoder, train_autoencoder

    with mlflow.start_run(run_name="autoencoder"):
        model = train_autoencoder(data.x_train, data.y_train)
        metrics = evaluate_autoencoder(model, data.x_test, data.y_test, with_curves=True)
        mlflow.log_param("model", "autoencoder")
        mlflow.log_params(config or {})
        mlflow.log_metrics(_scalars(metrics))
    print(f"[autoencoder] {_brief(metrics)}", flush=True)
    return metrics


def run_lstm(
    feats: pd.DataFrame,
    target: str,
    *,
    use_smote: bool = True,
    freq_maps: dict[str, pd.Series] | None = None,
    test_size: float = TEST_SIZE,
    config: dict[str, Any] | None = None,
) -> dict[str, float]:
    """Baseline secuencial con el MISMO protocolo que XGBoost y Autoencoder.

    Corte temporal sobre el stream, imputación y escalado ajustados solo con train, y el
    mismo tratamiento del desbalance. Antes escalaba sobre el frame completo y partía por
    orden de usuario, así que no era comparable con los otros dos.
    """
    from research.ml.data.features import add_frequency_features, matrix_columns
    from research.ml.data.preprocess import balance_smote, impute_median, scale
    from research.ml.models.lstm import build_sequences, evaluate_lstm, train_lstm

    feats = feats.sort_values("login_timestamp").reset_index(drop=True)
    if freq_maps:
        feats = add_frequency_features(feats, freq_maps)
    cols = matrix_columns(feats, freq_maps)
    feats["login_successful"] = feats["login_successful"].astype("float").fillna(0)

    cut = int(len(feats) * (1 - test_size))
    x_tr, x_te = feats.loc[: cut - 1, cols], feats.loc[cut:, cols]
    x_tr, x_te, _ = impute_median(x_tr, x_te)
    x_tr, x_te, _ = scale(x_tr, x_te)
    feats[cols] = pd.concat([x_tr, x_te])

    x_seq, y, pos = build_sequences(feats, cols, target)
    is_test = pos >= cut
    x_train, y_train = x_seq[~is_test], y[~is_test]
    x_test, y_test = x_seq[is_test], y[is_test]

    if use_smote:
        # SMOTE opera en 2D: se aplana la ventana, se resamplea y se recompone.
        n, seq_len, n_feat = x_train.shape
        flat = pd.DataFrame(x_train.reshape(n, seq_len * n_feat))
        flat, y_res = balance_smote(flat, pd.Series(y_train))
        x_train = flat.to_numpy(dtype="float32").reshape(-1, seq_len, n_feat)
        y_train = y_res.to_numpy()

    with mlflow.start_run(run_name="lstm"):
        model = train_lstm(x_train, y_train)
        metrics = evaluate_lstm(model, x_test, y_test, with_curves=True)
        mlflow.log_params(
            {
                "model": "lstm",
                "seq_len": 10,
                "smote": use_smote,
                "test_size": test_size,
                "n_features": len(cols),
                **(config or {}),
            }
        )
        mlflow.log_metrics(_scalars(metrics))
    print(f"[lstm] {_brief(metrics)}", flush=True)
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(description="Entrena baselines de detección de ATO.")
    parser.add_argument("--models", default="xgb", help="lista separada por comas: xgb,ae,lstm")
    parser.add_argument("--csv", default=None, help="ruta al CSV del RBA")
    parser.add_argument("--nrows", type=int, default=None)
    parser.add_argument("--no-smote", action="store_true")
    parser.add_argument(
        "--freq-encoding",
        action="store_true",
        help="añade freq(c)=n_c/N para país, dispositivo, navegador, SO y ASN (ajustada en train)",
    )
    parser.add_argument(
        "--freq-cols",
        default=None,
        help=f"subconjunto a codificar, separado por comas (default: {','.join(FREQ_COLS)})",
    )
    parser.add_argument(
        "--target",
        default="is_account_takeover",
        help="columna objetivo: is_account_takeover | is_attack_ip",
    )
    parser.add_argument("--out", default=None, help="ruta para volcar las métricas en JSON")
    parser.add_argument(
        "--trials", type=int, default=30, help="trials de Optuna para XGBoost (0=off)"
    )
    args = parser.parse_args()

    # Tracking URI: respeta un servidor http (p. ej. el de Docker en :5000);
    # si no, usa un file store local del repo (evita un default sqlite roto con rutas con espacios).
    uri = os.environ.get("MLFLOW_TRACKING_URI", "")
    if not uri.startswith(("http://", "https://")):
        uri = (pathlib.Path(__file__).resolve().parents[2] / "research" / "mlruns").as_uri()
    mlflow.set_tracking_uri(uri)
    mlflow.set_experiment(EXPERIMENT)

    df = load_dataframe(args.csv, args.nrows)
    feats = build_features_frame(df)

    # La frecuencia se ajusta SOLO con el tramo de train (mismo corte que temporal_split).
    maps = None
    if args.freq_encoding:
        cols = tuple(c.strip() for c in args.freq_cols.split(",")) if args.freq_cols else FREQ_COLS
        cut = int(len(feats) * (1 - TEST_SIZE))
        maps = frequency_maps(feats.iloc[:cut], cols)
        print(f"[freq] {', '.join(f'{c}={len(m)}' for c, m in maps.items())} categorías en train")

    # Config de la corrida en TODOS los runs: sin `freq_cols` registrado, dos corridas con
    # distinto vector de features eran indistinguibles en MLflow (es lo que dejó 0,4868 y
    # 0,4846 sin poder explicarse — F7).
    run_config: dict[str, Any] = {
        "target": args.target,
        "nrows": args.nrows if args.nrows is not None else "todas",
        "trials": args.trials,
        "smote": not args.no_smote,
        "freq_cols": ",".join(maps) if maps else "ninguna",
    }

    # impute=False: la mediana se calcula dentro de prepare_dataset, solo con train
    x, y = frame_to_matrix(feats, args.target, impute=False, freq_maps=maps)
    data = prepare_dataset(x, y, test_size=TEST_SIZE, use_smote=not args.no_smote)
    print(
        f"[data] train={len(data.x_train)} test={len(data.x_test)} "
        f"features={list(data.x_train.columns)} "
        f"pos_rate_test={float(data.y_test.mean()):.4f}"
    )

    models = {m.strip() for m in args.models.split(",")}
    results: dict[str, dict[str, float]] = {}
    if "xgb" in models:
        results["XGBoost"] = run_xgb(data, trials=args.trials, config=run_config)
    if "ae" in models:
        results["Autoencoder"] = run_autoencoder(data, config=run_config)
    if "lstm" in models:
        results["LSTM"] = run_lstm(
            feats, args.target, use_smote=not args.no_smote, freq_maps=maps, config=run_config
        )

    if args.out:
        records = [
            {
                "model": name,
                **{
                    k: (None if isinstance(v, float) and math.isnan(v) else v) for k, v in m.items()
                },
            }
            for name, m in results.items()
        ]
        pathlib.Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        pathlib.Path(args.out).write_text(
            json.dumps({"target": args.target, "models": records}, indent=2), encoding="utf-8"
        )
        print(f"[out] métricas -> {args.out}")


if __name__ == "__main__":
    main()
