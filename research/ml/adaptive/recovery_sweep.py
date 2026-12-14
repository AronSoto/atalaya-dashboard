"""Barrido de palancas de reentrenamiento para el indicador TR (dimensión D4).

Mide, para cada configuración y cada semilla, si el sistema adaptativo alcanza el
criterio de la matriz de consistencia (AUPRC ≥ 95 % del nivel pre-drift) y en cuántos
eventos. Las palancas evaluadas son las cuatro del plan de trabajo:

1. reentrenamiento acumulativo (``cumulative`` / ``full``) frente a solo la ventana (``fresh``);
2. tamaño de ``retrain_window``;
3. varios reentrenamientos tras un mismo drift (``n_retrains_per_drift``);
4. ponderación de las muestras post-drift (``weighted`` + ``post_drift_weight``).

Uso:
    python -m research.ml.adaptive.recovery_sweep
    python -m research.ml.adaptive.recovery_sweep --seeds 42,7,2026 --n-rows 30000
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))

from research.ml.adaptive.experiment import (  # noqa: E402
    RECOVERY_THRESHOLD,
    RULE_SHIFT,
    RULE_SHIFTS,
    run_experiment,
)

DEFAULT_SEEDS = (42, 7, 2026)

# (etiqueta, palanca evaluada, kwargs de run_experiment)
GRID: list[tuple[str, str, dict]] = [
    ("baseline", "—", {"retrain_strategy": "fresh", "retrain_window": 6000}),
    ("acumulativo-post-drift", "1", {"retrain_strategy": "cumulative", "retrain_window": 6000}),
    ("histórico completo", "1", {"retrain_strategy": "full", "retrain_window": 6000}),
    ("ventana 2000", "2", {"retrain_strategy": "fresh", "retrain_window": 2000}),
    ("ventana 5000", "2", {"retrain_strategy": "fresh", "retrain_window": 5000}),
    ("ventana 10000", "2", {"retrain_strategy": "fresh", "retrain_window": 10000}),
    (
        "4 reentrenos (fresh, w2000)",
        "3",
        {"retrain_strategy": "fresh", "retrain_window": 2000, "n_retrains_per_drift": 4},
    ),
    (
        "4 reentrenos (acumulativo, w2000)",
        "3",
        {"retrain_strategy": "cumulative", "retrain_window": 2000, "n_retrains_per_drift": 4},
    ),
    (
        "ponderado ×5",
        "4",
        {"retrain_strategy": "weighted", "retrain_window": 6000, "post_drift_weight": 5.0},
    ),
    (
        "ponderado ×20",
        "4",
        {"retrain_strategy": "weighted", "retrain_window": 6000, "post_drift_weight": 20.0},
    ),
    (
        "ponderado ×20 + 4 reentrenos",
        "3+4",
        {
            "retrain_strategy": "weighted",
            "retrain_window": 2000,
            "post_drift_weight": 20.0,
            "n_retrains_per_drift": 4,
        },
    ),
]

FIELDS = [
    "config",
    "palanca",
    "seed",
    "retrain_strategy",
    "retrain_window",
    "n_retrains_per_drift",
    "post_drift_weight",
    "pre_drift_auprc",
    "recovery_target_auprc",
    "max_post_drift_auprc",
    "post_retrain_adaptive_auprc",
    "post_drift_static_auprc",
    "tr_events",
    "n_retrains",
]


def run_grid(
    seeds: tuple[int, ...], n_rows: int, threshold: float, rule_shift: str
) -> list[dict]:
    rows: list[dict] = []
    total = len(GRID) * len(seeds)
    for i, (label, lever, kwargs) in enumerate(GRID):
        for j, seed in enumerate(seeds):
            print(f"[{i * len(seeds) + j + 1}/{total}] {label} · seed={seed}", flush=True)
            res = run_experiment(
                n_rows=n_rows,
                seed=seed,
                recovery_threshold=threshold,
                rule_shift=rule_shift,
                **kwargs,
            )
            cfg = res["config"]
            rows.append(
                {
                    "config": label,
                    "palanca": lever,
                    "seed": seed,
                    "retrain_strategy": cfg["retrain_strategy"],
                    "retrain_window": cfg["retrain_window"],
                    "n_retrains_per_drift": cfg["n_retrains_per_drift"],
                    "post_drift_weight": cfg["post_drift_weight"],
                    "pre_drift_auprc": round(res["pre_drift_auprc"], 4),
                    "recovery_target_auprc": round(res["recovery_target_auprc"], 4),
                    "max_post_drift_auprc": round(res["max_post_drift_auprc"], 4),
                    "post_retrain_adaptive_auprc": round(res["post_retrain_adaptive_auprc"], 4),
                    "post_drift_static_auprc": round(res["post_drift_static_auprc"], 4),
                    "tr_events": res["tr_events"],
                    "n_retrains": res["n_retrains"],
                }
            )
    return rows


def _markdown(
    rows: list[dict], seeds: tuple[int, ...], threshold: float, stamp: str, rule_shift: str
) -> str:
    by_config: dict[str, list[dict]] = {}
    for r in rows:
        by_config.setdefault(r["config"], []).append(r)

    flag = f" --rule-shift {rule_shift}"  # siempre explícito: el default puede cambiar
    lines = [
        f"# Palancas de reentrenamiento y recuperación al {threshold:.0%} (D4)",
        "",
        f"**Fecha de medición:** {stamp}  ",
        f"**Semillas:** {', '.join(str(s) for s in seeds)}  ",
        f"**Generador de la regla post-drift:** `{rule_shift}`  ",
        f"**Comando:** `python -m research.ml.adaptive.recovery_sweep{flag}`",
        "",
        "`TR` es el indicador de la matriz: eventos entre el drift y el primer punto con",
        f"`AUPRC ≥ {threshold:.0%}` del nivel pre-drift. «no» = el objetivo nunca se alcanza.",
        "",
        "## Resumen por configuración",
        "",
        "| Configuración | Palanca | Semillas con TR finito | "
        "AUPRC máx. post-drift (por semilla) |",
        "|---|---|---|---|",
    ]
    for label, group in by_config.items():
        hits = sum(1 for r in group if r["tr_events"] is not None)
        maxes = " · ".join(f"{r['seed']}: {r['max_post_drift_auprc']:.3f}" for r in group)
        lines.append(f"| {label} | {group[0]['palanca']} | **{hits}/{len(group)}** | {maxes} |")

    lines += [
        "",
        "## Detalle",
        "",
        "| Configuración | Semilla | AUPRC pre | Objetivo 95 % | AUPRC máx. post | "
        "TR (eventos) | Reentrenos |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        tr = r["tr_events"] if r["tr_events"] is not None else "no"
        lines.append(
            f"| {r['config']} | {r['seed']} | {r['pre_drift_auprc']:.4f} | "
            f"{r['recovery_target_auprc']:.4f} | {r['max_post_drift_auprc']:.4f} | "
            f"{tr} | {r['n_retrains']} |"
        )
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Barrido de palancas de recuperación (D4).")
    parser.add_argument("--seeds", default=",".join(str(s) for s in DEFAULT_SEEDS))
    parser.add_argument("--n-rows", type=int, default=30_000)
    parser.add_argument("--recovery-threshold", type=float, default=RECOVERY_THRESHOLD)
    parser.add_argument("--rule-shift", choices=RULE_SHIFTS, default=RULE_SHIFT)
    parser.add_argument("--out-dir", default="research/docs/experiments")
    args = parser.parse_args()

    seeds = tuple(int(s) for s in args.seeds.split(","))
    rows = run_grid(seeds, args.n_rows, args.recovery_threshold, args.rule_shift)

    stamp = dt.date.today().isoformat()
    out_dir = pathlib.Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    suffix = "" if args.rule_shift == "independent" else f"-{args.rule_shift}"

    csv_path = out_dir / f"recovery_sweep{suffix}_raw.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    md_path = out_dir / f"{stamp}-recuperacion-95{suffix}.md"
    md_path.write_text(
        _markdown(rows, seeds, args.recovery_threshold, stamp, args.rule_shift), encoding="utf-8"
    )
    print(f"[out] {md_path}\n[out] {csv_path}")


if __name__ == "__main__":
    main()
