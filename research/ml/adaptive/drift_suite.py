"""Batería multi-escenario de drift. Calcula TDD y Tdet (dimensión D1).

Con un solo drift inducido, la *tasa* de detección no es informativa (vale 0 % o 100 %).
Esta batería induce el drift en seis escenarios —la taxonomía de Lu et al. (2019): abrupto,
gradual y recurrente, cruzada con las dos naturalezas del cambio, concept y covariate— por
cada semilla, de modo que `Di` sea suficientemente grande para que TDD signifique algo.

Indicadores (matriz de consistencia, D1):

    TDD  = (Dd / Di) × 100      Dd = cambios detectados, Di = cambios inducidos
    Tdet = Ea − Ed             Ea = evento de la alerta, Ed = evento del cambio

El modelo NO se reentrena durante la batería: D1 mide la capacidad de *detectar*, aislada
de la capacidad de *adaptarse* (que es D2/D4). El detector es el mismo ADWIN que corre en
producción (`research/ml/adaptive/drift_monitor.py`), y se reinicia tras cada alerta para
poder detectar los cambios siguientes en el escenario recurrente.

Uso:
    python -m research.ml.adaptive.drift_suite
    python -m research.ml.adaptive.drift_suite --seeds 42,7,2026 --n-rows 30000
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import pathlib
import sys
from collections.abc import Callable

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.preprocessing import StandardScaler  # noqa: E402

from research.ml.adaptive.drift_monitor import DriftMonitor  # noqa: E402
from research.ml.data.drift_injection import (  # noqa: E402
    inject_concept_shift,
    inject_covariate_shift,
    switch_points,
)
from research.ml.data.features import build_feature_matrix  # noqa: E402
from research.ml.data.load import LABEL  # noqa: E402
from research.ml.data.synthetic import make_synthetic_rba  # noqa: E402
from research.ml.models.baseline_xgb import train_xgb  # noqa: E402

# (nombre, modo temporal, naturaleza del cambio)
SCENARIOS: list[tuple[str, str, str]] = [
    ("abrupt_concept", "abrupt", "concept"),
    ("gradual_concept", "gradual", "concept"),
    ("recurrent_concept", "recurrent", "concept"),
    ("abrupt_covariate", "abrupt", "covariate"),
    ("gradual_covariate", "gradual", "covariate"),
    ("recurrent_covariate", "recurrent", "covariate"),
]
SEEDS = [42, 7, 2026]

# Solo columnas continuas: desplazar una binaria la vuelve un valor sin sentido.
SHIFT_COLS = ["rtt_ms", "login_hour"]

Rule = Callable[[pd.DataFrame], np.ndarray]


def _rule(calib: pd.DataFrame, *, seed: int, pos_rate: float = 0.04, scale: float = 2.5) -> Rule:
    """Regla lineal-logística P(y|X), calibrada al ``pos_rate`` sobre el tramo pre-drift.

    Misma familia que `experiment.make_concept_drift_labels`: la etiqueta depende de una
    combinación lineal de las features, y cambiar los pesos equivale a cambiar la táctica.
    """
    weights = np.random.default_rng(seed).normal(size=calib.shape[1])
    cut = float(np.quantile(calib.to_numpy(dtype=float) @ weights, 1 - pos_rate))

    def rule(frame: pd.DataFrame) -> np.ndarray:
        logit = frame.to_numpy(dtype=float) @ weights
        p = 1.0 / (1.0 + np.exp(-scale * (logit - cut)))
        draw = np.random.default_rng(seed + 7).random(len(p))
        return (draw < p).astype("int8")

    return rule


def build_stream(
    mode: str,
    nature: str,
    *,
    seed: int,
    n_rows: int,
    drift_point: int,
    window: int,
    period: int,
) -> tuple[pd.DataFrame, pd.Series]:
    """Stream de eventos con el drift ya inducido, escalado con estadísticos pre-drift."""
    df = make_synthetic_rba(n_rows=n_rows, seed=seed)
    x, _ = build_feature_matrix(df)
    x = x.reset_index(drop=True).astype(float)

    if nature == "covariate":
        x = inject_covariate_shift(
            x,
            columns=SHIFT_COLS,
            drift_point=drift_point,
            mode=mode,
            window=window,
            period=period,
            seed=seed,
        )

    # Escalado ajustado SOLO al tramo pre-drift: así el desplazamiento sigue siendo visible.
    scaler = StandardScaler().fit(x.iloc[:drift_point])
    xs = pd.DataFrame(scaler.transform(x), columns=x.columns)

    rule_a = _rule(xs.iloc[:drift_point], seed=seed)
    y = pd.Series(rule_a(xs), name=LABEL)

    if nature == "concept":
        rule_b = _rule(xs.iloc[:drift_point], seed=seed + 1_000)
        y = inject_concept_shift(
            xs,
            y,
            drift_point=drift_point,
            new_rule=rule_b,
            mode=mode,
            window=window,
            period=period,
            seed=seed,
        )
    return xs, y


def detect(
    xs: pd.DataFrame, y: pd.Series, *, init_end: int, window: int, delta: float
) -> list[int]:
    """Evaluación prequential con modelo estático; devuelve los eventos donde ADWIN alertó."""
    model = train_xgb(xs.iloc[:init_end], y.iloc[:init_end])
    monitor = DriftMonitor(delta=delta)
    detections: list[int] = []

    for start in range(init_end, len(xs), window):
        end = min(start + window, len(xs))
        score = model.predict_proba(xs.iloc[start:end])[:, 1]
        errors = ((score >= 0.5).astype(int) != y.iloc[start:end].to_numpy()).astype(int)
        for offset, err in enumerate(errors):
            if monitor.update(int(err)):
                detections.append(start + offset)
                monitor.reset()
    return detections


def match_detections(switches: list[int], detections: list[int], n_rows: int) -> list[dict]:
    """Empareja cada cambio inducido con la primera alerta posterior, antes del cambio siguiente."""
    rows = []
    for i, ed in enumerate(switches):
        upper = switches[i + 1] if i + 1 < len(switches) else n_rows
        ea = next((d for d in detections if ed <= d < upper), None)
        rows.append({"ed": ed, "ea": ea, "tdet": (ea - ed) if ea is not None else None})
    return rows


def run_suite(
    scenarios: list[tuple[str, str, str]] = SCENARIOS,
    seeds: list[int] = SEEDS,
    *,
    n_rows: int = 30_000,
    window: int = 1_000,
    init_frac: float = 0.2,
    period: int = 5_000,
    delta: float = 0.002,
) -> list[dict]:
    """Por cada (escenario, semilla): induce el drift, corre ADWIN y registra Ed, Ea y Tdet."""
    drift_point = n_rows // 2
    init_end = int(n_rows * init_frac)
    rows: list[dict] = []

    total = len(scenarios) * len(seeds)
    for i, (name, mode, nature) in enumerate(scenarios):
        for j, seed in enumerate(seeds):
            print(f"[{i * len(seeds) + j + 1}/{total}] {name} · seed={seed}", flush=True)
            xs, y = build_stream(
                mode,
                nature,
                seed=seed,
                n_rows=n_rows,
                drift_point=drift_point,
                window=window,
                period=period,
            )
            detections = detect(xs, y, init_end=init_end, window=window, delta=delta)
            switches = switch_points(n_rows, drift_point, mode, period=period)
            for k, m in enumerate(match_detections(switches, detections, n_rows)):
                rows.append(
                    {
                        "scenario": name,
                        "mode": mode,
                        "nature": nature,
                        "seed": seed,
                        "switch_index": k,
                        "ed": m["ed"],
                        "ea": m["ea"],
                        "tdet": m["tdet"],
                        "detected": m["ea"] is not None,
                    }
                )
    return rows


def _tdd(rows: list[dict]) -> float:
    return 100.0 * sum(r["detected"] for r in rows) / len(rows) if rows else float("nan")


def _tdet_stats(rows: list[dict]) -> tuple[float, float]:
    vals = [r["tdet"] for r in rows if r["tdet"] is not None]
    if not vals:
        return float("nan"), float("nan")
    return float(np.mean(vals)), float(np.std(vals, ddof=1)) if len(vals) > 1 else 0.0


def _fmt(v: float) -> str:
    return "—" if np.isnan(v) else f"{v:,.0f}".replace(",", " ")


def _markdown(rows: list[dict], seeds: list[int], stamp: str, n_rows: int) -> str:
    mean, sd = _tdet_stats(rows)
    lines = [
        "# Batería multi-escenario de drift — TDD y Tdet (D1)",
        "",
        f"**Fecha de medición:** {stamp}  ",
        f"**Semillas:** {', '.join(str(s) for s in seeds)}  ",
        f"**Eventos por corrida:** {n_rows:,}".replace(",", " ") + "  ",
        "**Comando:** `python -m research.ml.adaptive.drift_suite`",
        "",
        "El modelo se entrena una sola vez sobre el 20 % inicial y no se reentrena: D1 mide",
        "detección, no adaptación. ADWIN se reinicia tras cada alerta para poder detectar los",
        "cambios siguientes del escenario recurrente.",
        "",
        "## Indicadores globales",
        "",
        f"- **TDD = {_tdd(rows):.1f} %** "
        f"({sum(r['detected'] for r in rows)} detectados / {len(rows)} inducidos)",
        f"- **Tdet = {_fmt(mean)} ± {_fmt(sd)} eventos** (media ± desviación de los detectados)",
        "",
        "## Escenario × semilla",
        "",
        "| Escenario | Semilla | Cambios inducidos (Di) | Detectados (Dd) | TDD | Tdet (eventos) |",
        "|---|---|---|---|---|---|",
    ]

    for name, _, _ in SCENARIOS:
        for seed in seeds:
            sub = [r for r in rows if r["scenario"] == name and r["seed"] == seed]
            if not sub:
                continue
            dd = sum(r["detected"] for r in sub)
            tdets = [str(r["tdet"]) for r in sub if r["tdet"] is not None]
            lines.append(
                f"| {name} | {seed} | {len(sub)} | {dd} | {_tdd(sub):.0f} % | "
                f"{' · '.join(tdets) if tdets else 'no detectado'} |"
            )

    lines += [
        "",
        "## TDD y Tdet por escenario",
        "",
        "| Escenario | Di | Dd | TDD | Tdet medio | Desv. |",
        "|---|---|---|---|---|---|",
    ]
    for name, _, _ in SCENARIOS:
        sub = [r for r in rows if r["scenario"] == name]
        if not sub:
            continue
        m, s = _tdet_stats(sub)
        lines.append(
            f"| {name} | {len(sub)} | {sum(r['detected'] for r in sub)} | "
            f"{_tdd(sub):.1f} % | {_fmt(m)} | {_fmt(s)} |"
        )

    lines += ["", "Datos crudos: `drift_suite_raw.csv` (una fila por cambio inducido).", ""]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Batería multi-escenario de drift (D1).")
    parser.add_argument("--seeds", default=",".join(str(s) for s in SEEDS))
    parser.add_argument("--n-rows", type=int, default=30_000)
    parser.add_argument("--window", type=int, default=1_000)
    parser.add_argument("--period", type=int, default=5_000)
    parser.add_argument("--delta", type=float, default=0.002, help="sensibilidad de ADWIN")
    parser.add_argument("--out-dir", default="research/docs/experiments")
    args = parser.parse_args()

    seeds = [int(s) for s in args.seeds.split(",")]
    rows = run_suite(
        seeds=seeds,
        n_rows=args.n_rows,
        window=args.window,
        period=args.period,
        delta=args.delta,
    )

    out_dir = pathlib.Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = dt.date.today().isoformat()

    csv_path = out_dir / "drift_suite_raw.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    md_path = out_dir / f"{stamp}-drift-suite.md"
    md_path.write_text(_markdown(rows, seeds, stamp, args.n_rows), encoding="utf-8")

    mean, sd = _tdet_stats(rows)
    print(f"[TDD] {_tdd(rows):.1f} %   [Tdet] {mean:.0f} ± {sd:.0f} eventos")
    print(f"[out] {md_path}\n[out] {csv_path}")


if __name__ == "__main__":
    main()
