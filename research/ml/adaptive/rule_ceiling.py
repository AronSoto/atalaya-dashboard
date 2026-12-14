"""Techo de aprendizaje de cada régimen: ¿el TR depende de la adaptación o del generador?

El indicador TR (D4) es *relativo*: exige volver al 95 % del AUPRC previo al drift. Si la
regla posterior al drift es intrínsecamente menos aprendible que la anterior, ese objetivo
resulta inalcanzable por construcción y el TR deja de medir la capacidad de adaptación.

Este diagnóstico entrena un modelo ORACLE sobre datos puros de cada régimen —con hasta el
doble de muestras de las que ve la capa adaptativa— y compara su AUPRC con el objetivo. Si
el oracle tampoco llega, el límite es del generador de drift, no del sistema.

Uso:
    python -m research.ml.adaptive.rule_ceiling
    python -m research.ml.adaptive.rule_ceiling --rule-shift sign_flip
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.preprocessing import StandardScaler  # noqa: E402

from research.ml.adaptive.experiment import (  # noqa: E402
    RECOVERY_THRESHOLD,
    make_concept_drift_labels,
)
from research.ml.data.features import build_feature_matrix  # noqa: E402
from research.ml.data.synthetic import make_synthetic_rba  # noqa: E402
from research.ml.metrics import evaluate  # noqa: E402
from research.ml.models.baseline_xgb import train_xgb  # noqa: E402

SEEDS = (42, 7, 2026)
TRAIN_SIZES = (6_000, 9_000, 12_000)


def _windows_auprc(model, xs: pd.DataFrame, y: pd.Series, lo: int, hi: int, window: int):
    scores = []
    for start in range(lo, hi, window):
        end = min(start + window, hi)
        scores.append(evaluate(y.iloc[start:end], model.predict_proba(xs.iloc[start:end])[:, 1]))
    return np.array([s["auprc"] for s in scores], dtype=float)


def run(
    seeds: tuple[int, ...] = SEEDS,
    *,
    n_rows: int = 30_000,
    window: int = 1_000,
    init_frac: float = 0.2,
    threshold: float = RECOVERY_THRESHOLD,
    rule_shift: str = "independent",
) -> list[dict]:
    drift_point = n_rows // 2
    init_end = int(n_rows * init_frac)
    rows: list[dict] = []

    for seed in seeds:
        df = make_synthetic_rba(n_rows=n_rows, seed=seed)
        x, _ = build_feature_matrix(df)
        x = x.reset_index(drop=True).astype(float)
        y = make_concept_drift_labels(
            x, drift_point, seed=seed, rule_shift=rule_shift
        ).reset_index(drop=True)

        scaler = StandardScaler().fit(x.iloc[:init_end])
        xs = pd.DataFrame(scaler.transform(x), columns=x.columns)

        model_a = train_xgb(xs.iloc[:init_end], y.iloc[:init_end])
        pre = float(np.nanmean(_windows_auprc(model_a, xs, y, init_end, drift_point, window)))

        for train_n in TRAIN_SIZES:
            hi = drift_point + train_n
            if hi >= n_rows:
                continue
            model_b = train_xgb(xs.iloc[drift_point:hi], y.iloc[drift_point:hi])
            post = _windows_auprc(model_b, xs, y, hi, n_rows, window)
            rows.append(
                {
                    "seed": seed,
                    "rule_shift": rule_shift,
                    "train_n": train_n,
                    "pre_drift_auprc": round(pre, 4),
                    "target": round(threshold * pre, 4),
                    "oracle_mean": round(float(np.nanmean(post)), 4),
                    "oracle_max": round(float(np.nanmax(post)), 4),
                    "reachable": bool(np.nanmax(post) >= threshold * pre),
                }
            )
    return rows


def write_evidence(rows: list[dict], out: pathlib.Path, *, date: str, command: str) -> None:
    """CSV + markdown fechados. Sin esto los números había que transcribirlos a mano (F8)."""
    out.parent.mkdir(parents=True, exist_ok=True)
    columns = list(rows[0])
    csv_name = out.with_suffix(".csv").name
    with out.with_suffix(".csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)

    def es(value: float) -> str:
        return f"{value:.4f}".replace(".", ",")

    shifts = sorted({r["rule_shift"] for r in rows})
    lines = [
        "# Techo de aprendizaje por régimen de drift (D4)",
        "",
        f"**Fecha de medición:** {date}",
        "**Dimensión:** D4 · Recuperación ante drift",
        "**Corrección:** F8 de `research/docs/bitacora-correcciones-2026-08-17.md` "
        "(antes solo imprimía a stdout)",
        "**Comando:**",
        "",
        "```bash",
        command,
        "```",
        "",
        "El objetivo del `TR` es **relativo**: exige volver al 95 % del AUPRC previo al drift. "
        "Este diagnóstico entrena un modelo **oracle** sobre datos puros del régimen posterior "
        "—con hasta el doble de muestras de las que ve la capa adaptativa— y compara su AUPRC con "
        "ese objetivo. Si el oracle tampoco llega, era inalcanzable **por construcción del "
        "generador** y el `TR` deja de medir capacidad de adaptación.",
        "",
        "---",
        "",
        "## 1. Resultados",
        "",
        "| Generador | Semilla | Train del oracle | AUPRC pre-drift | Objetivo (95 %) "
        "| Oracle medio | **Oracle máx.** | ¿Alcanzable? |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| `{r['rule_shift']}` | {r['seed']} | {r['train_n']:,}".replace(",", " ")
            + f" | {es(r['pre_drift_auprc'])} | **{es(r['target'])}** | {es(r['oracle_mean'])} "
            f"| **{es(r['oracle_max'])}** | {'sí' if r['reachable'] else '**NO**'} |"
        )

    lines += ["", "## 2. Resumen por generador", ""]
    lines += ["| Generador | Filas alcanzables |", "|---|---|"]
    for shift in shifts:
        subset = [r for r in rows if r["rule_shift"] == shift]
        ok = sum(1 for r in subset if r["reachable"])
        lines.append(f"| `{shift}` | {ok} de {len(subset)} |")
    lines += [
        "",
        f"Datos crudos: [`{csv_name}`]({csv_name}).",
        "",
    ]
    out.with_suffix(".md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Techo de aprendizaje por régimen (D4).")
    parser.add_argument("--seeds", default=",".join(str(s) for s in SEEDS))
    parser.add_argument("--n-rows", type=int, default=30_000)
    parser.add_argument("--recovery-threshold", type=float, default=RECOVERY_THRESHOLD)
    parser.add_argument("--rule-shift", choices=("independent", "sign_flip"), default="independent")
    parser.add_argument(
        "--out",
        default=None,
        help="ruta base (sin extensión) para el CSV y el markdown fechados",
    )
    args = parser.parse_args()

    rows = run(
        tuple(int(s) for s in args.seeds.split(",")),
        n_rows=args.n_rows,
        threshold=args.recovery_threshold,
        rule_shift=args.rule_shift,
    )
    print(f"{'seed':>6} {'train_n':>8} {'pre':>8} {'objetivo':>9} {'oracle_max':>11}  alcanzable")
    for r in rows:
        print(
            f"{r['seed']:>6} {r['train_n']:>8} {r['pre_drift_auprc']:>8.4f} "
            f"{r['target']:>9.4f} {r['oracle_max']:>11.4f}  {'sí' if r['reachable'] else 'NO'}"
        )

    if args.out:
        date = dt.date.today().isoformat()
        command = (
            f"python -m research.ml.adaptive.rule_ceiling --seeds {args.seeds} "
            f"--rule-shift {args.rule_shift} --out {args.out}"
        )
        write_evidence(rows, pathlib.Path(args.out), date=date, command=command)
        print(f"[out] evidencia -> {args.out}.csv / {args.out}.md")


if __name__ == "__main__":
    main()
