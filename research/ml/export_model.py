"""Entrena un XGBoost y lo exporta como artefacto para servir en la API (Fase F3).

Guarda {model, feature_cols, version} en `backend/app/artifacts/scorer.joblib` (que la API
carga en /score) y registra parámetros, métricas y el artefacto en MLflow.

Uso (desde la raíz del repo):
    python research/ml/export_model.py
    python research/ml/export_model.py --csv research/data/raw/rba/rba-dataset.csv \
        --target is_attack_ip --nrows 500000
"""

from __future__ import annotations

import argparse
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

import joblib  # noqa: E402
import mlflow  # noqa: E402

from research.ml.data.features import (  # noqa: E402
    SERVED_FREQ_COLS,
    build_features_frame,
    frame_to_matrix,
    frequency_maps,
    maps_to_dict,
)
from research.ml.data.load import load_rba  # noqa: E402
from research.ml.data.preprocess import balance_smote, temporal_split  # noqa: E402
from research.ml.data.synthetic import make_synthetic_rba  # noqa: E402
from research.ml.models.baseline_xgb import evaluate_xgb, train_xgb, tune_xgb  # noqa: E402

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
ARTIFACT = REPO_ROOT / "backend" / "app" / "artifacts" / "scorer.joblib"
EXPERIMENT = "ato-detection"
os.environ.setdefault("MLFLOW_ALLOW_FILE_STORE", "true")


def main() -> None:
    parser = argparse.ArgumentParser(description="Entrena y exporta el modelo a servir en /score.")
    parser.add_argument("--csv", default=None, help="ruta al CSV del RBA")
    parser.add_argument("--nrows", type=int, default=None)
    # is_attack_ip (~10%) es la etiqueta supervisable real; is_account_takeover es ultra-escaso
    # y produce un modelo degenerado que puntúa incoherente -> default a is_attack_ip.
    parser.add_argument("--target", default="is_attack_ip")
    parser.add_argument("--trials", type=int, default=30, help="trials de Optuna (0 = sin tuneo)")
    parser.add_argument("--seed", type=int, default=42, help="semilla de Optuna, SMOTE y XGBoost")
    parser.add_argument(
        "--balance",
        choices=("scale_pos_weight", "smote"),
        default="scale_pos_weight",
        help=(
            "tratamiento del desbalance. scale_pos_weight conserva el RTT ausente como NaN "
            "(lo que envía la API); smote exige imputar, porque no admite faltantes"
        ),
    )
    parser.add_argument(
        "--no-freq-encoding",
        action="store_true",
        help="exporta solo las 6 features base, sin freq(country) ni freq(asn)",
    )
    parser.add_argument(
        "--out",
        default=None,
        help="ruta del artefacto (default: backend/app/artifacts/scorer.joblib). "
        "Úsala para comparar configuraciones sin pisar el modelo servido",
    )
    args = parser.parse_args()
    artifact = pathlib.Path(args.out).resolve() if args.out else ARTIFACT

    if args.csv and pathlib.Path(args.csv).exists():
        print(f"[data] Cargando RBA desde {args.csv}")
        df = load_rba(args.csv, nrows=args.nrows)
    else:
        print("[data] sin CSV -> datos sintéticos")
        df = make_synthetic_rba(n_rows=args.nrows or 30_000)

    use_smote = args.balance == "smote"
    # NaN nativo salvo con SMOTE, que no admite faltantes. La API envía NaN cuando no hay
    # RTT (ver 2026-07-16-rtt-default-shap-finding.md): imputar aquí crea sesgo entrenar↔servir.
    feats = build_features_frame(df)

    # Solo las columnas que la API puede reconstruir de un LoginEvent (ip_country, ip_asn).
    maps = None
    if not args.no_freq_encoding:
        cut = int(len(feats) * 0.8)
        maps = frequency_maps(feats.iloc[:cut], SERVED_FREQ_COLS)
        print(f"[freq] {', '.join(f'{c}={len(m)}' for c, m in maps.items())} categorías en train")

    x, y = frame_to_matrix(feats, args.target, impute=use_smote, freq_maps=maps)
    # Split temporal SIN escalar (XGBoost es invariante a escala -> la API alimenta features RAW).
    x_tr, x_te, y_tr, y_te = temporal_split(x, y, test_size=0.2)
    pos = int(y_tr.sum())
    spw = 1.0 if use_smote or not pos else (len(y_tr) - pos) / pos

    if args.trials > 0:
        print(f"[tune] Optuna ({args.trials} trials) optimizando AUPRC…", flush=True)
        best_params, best_val = tune_xgb(
            x_tr,  # crudo: contrato de tune_xgb
            y_tr,
            n_trials=args.trials,
            seed=args.seed,
            scale_pos_weight=spw,
            use_smote=use_smote,
        )
        print(f"[tune] mejor AUPRC(val)={best_val:.4f}  params={best_params}", flush=True)
    else:
        best_params = {"scale_pos_weight": spw}

    # Balanceo solo del ajuste final.
    x_fit, y_fit = (
        balance_smote(x_tr, y_tr, random_state=args.seed) if use_smote else (x_tr, y_tr)
    )
    model = train_xgb(x_fit, y_fit, **{**best_params, "random_state": args.seed})
    metrics = evaluate_xgb(model, x_te, y_te)
    print(f"[balance] {args.balance}  scale_pos_weight={spw:.2f}  n_train={len(y_fit)}")

    artifact.parent.mkdir(parents=True, exist_ok=True)
    suffix = "base" if maps is None else "freq"
    version = f"xgboost-{args.target}-{args.balance}-{suffix}-1.1.0"
    joblib.dump(
        {
            "model": model,
            # el orden real de la matriz, con las columnas de frecuencia si las hay
            "feature_cols": list(x_tr.columns),
            "version": version,
            "freq_maps": maps_to_dict(maps) if maps else None,
        },
        artifact,
    )

    try:
        uri = os.environ.get("MLFLOW_TRACKING_URI", "")
        if not uri.startswith(("http://", "https://")):
            uri = (REPO_ROOT / "research" / "mlruns").as_uri()
        mlflow.set_tracking_uri(uri)
        mlflow.set_experiment(EXPERIMENT)
        with mlflow.start_run(run_name="export-served-model"):
            mlflow.log_params(
                {
                    "model": "xgboost",
                    "target": args.target,
                    "served": artifact == ARTIFACT,  # --out => corrida de comparación
                    "balance": args.balance,
                    "imputed_rtt": use_smote,
                }
            )
            mlflow.log_metrics(metrics)
            mlflow.log_artifact(str(artifact))
    except Exception as exc:  # noqa: BLE001 — el artefacto ya está guardado; MLflow es opcional
        print(f"[mlflow] aviso: no se pudo registrar ({exc})")

    print(f"[export] artefacto -> {artifact}")
    print(f"[export] version={version}  metricas(test)={metrics}")


if __name__ == "__main__":
    main()
