"""Porcentaje de explicaciones SHAP coherentes (dimensión D6).

La matriz declara como indicador de D6, junto al ISA, el «% de explicaciones SHAP
consideradas coherentes». La coherencia se verifica sobre la identidad de TreeSHAP:

    sigmoid(base_value + Σ φ_j) == risk_score

Si se cumple, la explicación que ve el administrador **suma exactamente** el puntaje que el
sistema usó para decidir: no es una aproximación ni una narrativa aparte. La prueba unitaria
`backend/tests/test_model_scorer.py` ya la comprueba en un caso; aquí se mide masivamente
sobre eventos reales del RBA, que es lo que exige el indicador.

Uso:
    python -m research.ml.shap_coherence --csv research/data/raw/rba/rba-dataset.csv
    python -m research.ml.shap_coherence --n-events 5000 --tolerance 1e-3
"""

from __future__ import annotations

import argparse
import datetime as dt
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

import joblib  # noqa: E402
import numpy as np  # noqa: E402

from research.ml.data.features import (  # noqa: E402
    SERVED_FREQ_COLS,
    build_features_frame,
    frame_to_matrix,
    frequency_maps,
)
from research.ml.data.load import load_rba  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[2]
ARTIFACT = REPO / "backend" / "app" / "artifacts" / "scorer.joblib"


def sigmoid(z: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-z))


def run(
    csv: str,
    *,
    n_events: int = 1_000,
    nrows: int = 300_000,
    tolerance: float = 1e-3,
    seed: int = 42,
) -> dict:
    import xgboost as xgb

    bundle = joblib.load(ARTIFACT)
    model, cols = bundle["model"], list(bundle["feature_cols"])

    df = load_rba(csv, nrows=nrows)
    feats = build_features_frame(df)
    cut = int(len(feats) * 0.8)
    maps = frequency_maps(feats.iloc[:cut], SERVED_FREQ_COLS)
    x, _ = frame_to_matrix(feats, impute=False, freq_maps=maps)
    x = x.reindex(columns=cols)

    # Muestra del tramo NO visto en entrenamiento, que es donde vive la explicación real.
    test = x.iloc[cut:]
    take = min(n_events, len(test))
    idx = np.random.default_rng(seed).choice(len(test), size=take, replace=False)
    sample = test.iloc[np.sort(idx)]

    risk = model.predict_proba(sample)[:, 1]
    booster = model.get_booster()
    contribs = booster.predict(
        xgb.DMatrix(sample.to_numpy(dtype=float), feature_names=cols), pred_contribs=True
    )
    reconstructed = sigmoid(contribs.sum(axis=1))

    diff = np.abs(reconstructed - risk)
    coherent = diff < tolerance

    return {
        "n_events": int(take),
        "tolerance": tolerance,
        "n_coherent": int(coherent.sum()),
        "pct_coherent": float(100.0 * coherent.mean()),
        "max_abs_diff": float(diff.max()),
        "mean_abs_diff": float(diff.mean()),
        "model_version": bundle["version"],
        "n_features": len(cols),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="% de explicaciones SHAP coherentes (D6).")
    parser.add_argument("--csv", default=str(REPO / "research/data/raw/rba/rba-dataset.csv"))
    parser.add_argument("--nrows", type=int, default=300_000)
    parser.add_argument("--n-events", type=int, default=1_000)
    parser.add_argument("--tolerance", type=float, default=1e-3)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out-dir", default="research/docs/experiments")
    args = parser.parse_args()

    res = run(
        args.csv,
        n_events=args.n_events,
        nrows=args.nrows,
        tolerance=args.tolerance,
        seed=args.seed,
    )

    stamp = dt.date.today().isoformat()
    out_dir = pathlib.Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    md = out_dir / f"{stamp}-shap-coherencia.md"
    md.write_text(
        "\n".join(
            [
                "# Porcentaje de explicaciones SHAP coherentes (D6)",
                "",
                f"**Fecha de medición:** {stamp}  ",
                f"**Modelo:** `{res['model_version']}` ({res['n_features']} features)  ",
                f"**Comando:** `python -m research.ml.shap_coherence --n-events {args.n_events}"
                f" --tolerance {args.tolerance} --seed {args.seed}`",
                "",
                "Se verifica la identidad de TreeSHAP sobre eventos del tramo de **test** —el que",
                "el modelo no vio al entrenar—, que es donde la explicación tiene valor real:",
                "",
                "```",
                "sigmoid(base_value + Σ φ_j) == risk_score",
                "```",
                "",
                "Si se cumple, la explicación que ve el administrador suma exactamente el puntaje",
                "con el que el sistema decidió permitir, verificar o bloquear. No es una",
                "aproximación posterior ni una narrativa construida aparte.",
                "",
                "| Magnitud | Valor |",
                "|---|---|",
                f"| Eventos evaluados | {res['n_events']:,} |".replace(",", " "),
                f"| Tolerancia | {res['tolerance']:g} |",
                f"| Coherentes | {res['n_coherent']:,} |".replace(",", " "),
                f"| **% coherentes** | **{res['pct_coherent']:.2f} %** |",
                f"| Diferencia absoluta media | {res['mean_abs_diff']:.2e} |",
                f"| Diferencia absoluta máxima | {res['max_abs_diff']:.2e} |",
                "",
                "La diferencia residual es error de coma flotante, no de método: TreeSHAP es",
                "exacto para modelos de árboles, a diferencia de KernelSHAP, que es una",
                "aproximación por muestreo. Es la razón por la que el modelo servido es tabular",
                "(ver `2026-08-15-fuga-lstm-y-optuna.md` §3).",
                "",
            ]
        ),
        encoding="utf-8",
    )

    print(
        f"[shap] {res['pct_coherent']:.2f}% coherentes "
        f"({res['n_coherent']}/{res['n_events']}, tol={res['tolerance']:g}, "
        f"max_abs_diff={res['max_abs_diff']:.2e})"
    )
    print(f"[out] {md}")


if __name__ == "__main__":
    main()
