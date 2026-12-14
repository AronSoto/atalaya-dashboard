"""Experimento F4: detección ESTÁTICA vs. ADAPTATIVA bajo concept drift (núcleo de la tesis).

Construye un stream donde la regla P(y|X) cambia a la mitad (concept drift real), y evalúa
de forma *prequential* (por ventanas) dos modelos:

- ESTÁTICO  : se entrena una sola vez sobre los datos iniciales.
- ADAPTATIVO: un monitor de drift (River/ADWIN) sobre el error dispara el reentrenamiento.

Mide el `drift recovery time` y registra la curva de degradación/recuperación en MLflow.

Uso:
    python research/ml/adaptive/experiment.py --n-rows 30000
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))

import mlflow  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.preprocessing import StandardScaler  # noqa: E402

from research.ml.adaptive.drift_monitor import DriftMonitor  # noqa: E402
from research.ml.data.features import build_feature_matrix  # noqa: E402
from research.ml.data.load import LABEL  # noqa: E402
from research.ml.data.synthetic import make_synthetic_rba  # noqa: E402
from research.ml.metrics import evaluate  # noqa: E402
from research.ml.models.baseline_xgb import train_xgb  # noqa: E402

EXPERIMENT = "ato-drift"
# Criterio de la matriz de consistencia (D4): TR = Er − Ed, con AUPRC ≥ 95 % del previo.
RECOVERY_THRESHOLD = 0.95
# Palancas de reentrenamiento evaluadas en 2026-08-15-recuperacion-95.md.
STRATEGIES = ("fresh", "cumulative", "full", "weighted")
RULE_SHIFTS = ("independent", "sign_flip")
# Configuración oficial del experimento F4 (ver 2026-08-15-d4-analisis-recuperacion.md):
# sign_flip equipara la dificultad de ambos regímenes; 5000 fue la ventana más estable.
RULE_SHIFT = "sign_flip"
RETRAIN_WINDOW = 5_000
os.environ.setdefault("MLFLOW_ALLOW_FILE_STORE", "true")


def _training_slice(
    strategy: str,
    xs: pd.DataFrame,
    y: pd.Series,
    *,
    drift_at: int,
    start: int,
    end: int,
    post_drift_weight: float,
) -> tuple[pd.DataFrame, pd.Series, np.ndarray | None]:
    """Datos con los que se entrena el retador, según la palanca elegida.

    - fresh      : solo la ventana reciente (comportamiento original).
    - cumulative : todo lo posterior a la detección del drift.
    - full       : histórico completo + post-drift.
    - weighted   : igual que full, con las muestras post-drift ponderadas.
    """
    if strategy == "fresh":
        return xs.iloc[start:end], y.iloc[start:end], None
    if strategy == "cumulative":
        return xs.iloc[drift_at:end], y.iloc[drift_at:end], None
    if strategy == "full":
        return xs.iloc[:end], y.iloc[:end], None
    if strategy == "weighted":
        weights = np.where(np.arange(end) >= drift_at, post_drift_weight, 1.0)
        return xs.iloc[:end], y.iloc[:end], weights
    raise ValueError(f"retrain_strategy inválida: {strategy!r} (use una de {STRATEGIES})")


def make_concept_drift_labels(
    x: pd.DataFrame,
    drift_point: int,
    pos_rate: float = 0.04,
    scale: float = 2.5,
    seed: int = 42,
    rule_shift: str = "independent",
) -> pd.Series:
    """Etiquetas con concept drift: P(y|X) pasa de la 'regla A' a la 'regla B' en drift_point.

    Antes del drift la etiqueta depende de unos pesos (w_a); después, de otros (w_b).
    La distribución de features no cambia -> es *real concept drift*.

    ``rule_shift`` controla cómo se construye w_b:

    - ``independent``: w_b se sortea aparte. Las dos reglas quedan con dificultad intrínseca
      distinta, así que el TR (relativo al AUPRC previo) depende del sorteo tanto como de la
      adaptación. Es el comportamiento histórico.
    - ``sign_flip``: w_b = w_a con el signo invertido en un subconjunto de features. La regla
      cambia de verdad (un modelo entrenado en A se equivoca en B) pero conserva la magnitud
      de influencia por feature, de modo que ambos regímenes son igual de aprendibles y el TR
      mide la adaptación, no la suerte del sorteo.
    """
    rng = np.random.default_rng(seed)
    xs = StandardScaler().fit_transform(x.to_numpy(dtype=float))
    n, d = xs.shape

    w_a = rng.normal(size=d)
    w_b = rng.normal(size=d)  # se consume siempre: mantiene comparables las semillas
    if rule_shift == "sign_flip":
        flips = rng.random(d) < 0.5
        if not flips.any():
            flips[int(rng.integers(d))] = True
        w_b = w_a * np.where(flips, -1.0, 1.0)
    elif rule_shift != "independent":
        raise ValueError(f"rule_shift inválido: {rule_shift!r} (independent | sign_flip)")

    logit_a = xs @ w_a
    logit_b = xs @ w_b
    p_a = 1.0 / (1.0 + np.exp(-scale * (logit_a - np.quantile(logit_a, 1 - pos_rate))))
    p_b = 1.0 / (1.0 + np.exp(-scale * (logit_b - np.quantile(logit_b, 1 - pos_rate))))

    p = np.where(np.arange(n) < drift_point, p_a, p_b)
    return pd.Series((rng.random(n) < p).astype("int8"), index=x.index, name=LABEL)


def run_experiment(
    n_rows: int = 30_000,
    init_frac: float = 0.2,
    window: int = 1_000,
    retrain_window: int = RETRAIN_WINDOW,
    drift_point: int | None = None,
    seed: int = 42,
    recovery_threshold: float = RECOVERY_THRESHOLD,
    retrain_strategy: str = "fresh",
    n_retrains_per_drift: int = 1,
    post_drift_weight: float = 1.0,
    rule_shift: str = RULE_SHIFT,
) -> dict:
    """Corre la evaluación prequential y devuelve la línea de tiempo + un resumen."""
    df = make_synthetic_rba(n_rows=n_rows, seed=seed)
    x, _ = build_feature_matrix(df)
    x = x.reset_index(drop=True).astype(float)
    n = len(x)
    drift_point = drift_point if drift_point is not None else n // 2
    y = make_concept_drift_labels(
        x, drift_point, seed=seed, rule_shift=rule_shift
    ).reset_index(drop=True)

    init_end = int(n * init_frac)
    scaler = StandardScaler().fit(x.iloc[:init_end])
    xs = pd.DataFrame(scaler.transform(x), columns=x.columns)

    static = train_xgb(xs.iloc[:init_end], y.iloc[:init_end])
    adaptive = train_xgb(xs.iloc[:init_end], y.iloc[:init_end])
    monitor = DriftMonitor()

    timeline: list[dict] = []
    retrains: list[int] = []
    detections: list[int] = []
    collect_from: int | None = None  # inicio de datos frescos tras detectar drift
    drift_at: int = init_end  # evento de la detección vigente
    retrains_in_cycle = 0

    for start in range(init_end, n, window):
        end = min(start + window, n)
        xb, yb = xs.iloc[start:end], y.iloc[start:end]

        s = evaluate(yb, static.predict_proba(xb)[:, 1])
        a_score = adaptive.predict_proba(xb)[:, 1]
        a = evaluate(yb, a_score)

        # ADWIN sobre el error del adaptativo (actualiza con TODOS los eventos).
        errors = ((a_score >= 0.5).astype(int) != yb.to_numpy()).astype(int)
        drift_flag = False
        for e in errors:
            if monitor.update(int(e)):
                drift_flag = True

        # Al detectar drift, empezamos a acumular datos FRESCOS (posteriores a la detección).
        if drift_flag and collect_from is None:
            collect_from = end
            drift_at = end
            retrains_in_cycle = 0
            detections.append(end)

        # Reentrenamos cuando hay suficientes datos frescos -> modelo sobre el régimen NUEVO.
        retrain_flag = False
        if collect_from is not None and end - collect_from >= retrain_window:
            x_fit, y_fit, weights = _training_slice(
                retrain_strategy,
                xs,
                y,
                drift_at=drift_at,
                start=collect_from,
                end=end,
                post_drift_weight=post_drift_weight,
            )
            adaptive = train_xgb(x_fit, y_fit, sample_weight=weights)
            retrains.append(end)
            retrains_in_cycle += 1
            retrain_flag = True
            if retrains_in_cycle >= n_retrains_per_drift:
                monitor.reset()
                collect_from = None
            else:
                collect_from = end

        timeline.append(
            {
                "event": start,
                "static_auprc": s["auprc"],
                "adaptive_auprc": a["auprc"],
                "static_f1": s["f1"],
                "adaptive_f1": a["f1"],
                "post_drift": start >= drift_point,
                "drift_detected": drift_flag,
                "retrain": retrain_flag,
            }
        )

    summary = _summarize(timeline, retrains, detections, drift_point, n, recovery_threshold)
    summary["config"] = {
        "seed": seed,
        "n_rows": n_rows,
        "window": window,
        "retrain_window": retrain_window,
        "retrain_strategy": retrain_strategy,
        "n_retrains_per_drift": n_retrains_per_drift,
        "post_drift_weight": post_drift_weight,
        "rule_shift": rule_shift,
    }
    return summary


def _nan_agg(series: pd.Series, fn: object) -> float:
    """Agrega ignorando NaN; devuelve NaN si no queda ningún valor."""
    values = series.to_numpy(dtype=float)
    values = values[~np.isnan(values)]
    return float(fn(values)) if len(values) else float("nan")  # type: ignore[operator]


def _summarize(
    timeline: list[dict],
    retrains: list[int],
    detections: list[int],
    drift_point: int,
    n: int,
    recovery_threshold: float = RECOVERY_THRESHOLD,
) -> dict:
    tl = pd.DataFrame(timeline)
    pre, post = tl[~tl["post_drift"]], tl[tl["post_drift"]]

    pre_auprc = _nan_agg(pre["adaptive_auprc"], np.mean)
    target = recovery_threshold * pre_auprc

    # Nivel recuperado: AUPRC medio del adaptativo tras el último reentrenamiento.
    after = tl[tl["event"] > retrains[-1]] if retrains else tl.iloc[0:0]

    # TR = Er − Ed: del drift al primer evento (tras el 1er reentreno) que alcanza el objetivo.
    floor_event = retrains[0] if retrains else drift_point
    recovered = post[(post["event"] >= floor_event) & (post["adaptive_auprc"] >= target)]
    recovery_event = int(recovered["event"].iloc[0]) if len(recovered) else None

    return {
        "timeline": timeline,
        "retrains": retrains,
        "detections": detections,
        "drift_point": drift_point,
        "n": n,
        "pre_drift_auprc": pre_auprc,
        "post_drift_static_auprc": _nan_agg(post["static_auprc"], np.mean),
        "post_drift_adaptive_auprc": _nan_agg(post["adaptive_auprc"], np.mean),
        "post_retrain_adaptive_auprc": _nan_agg(after["adaptive_auprc"], np.mean),
        "max_post_drift_auprc": _nan_agg(post["adaptive_auprc"], np.max),
        "recovery_threshold": recovery_threshold,
        "recovery_target_auprc": target,
        "tr_events": ((recovery_event - drift_point) if recovery_event is not None else None),
        "n_retrains": len(retrains),
    }


def _clean_json(obj: object) -> object:
    """Convierte NaN -> None para producir JSON válido (JS no parsea NaN)."""
    if isinstance(obj, float):
        return None if math.isnan(obj) else obj
    if isinstance(obj, dict):
        return {k: _clean_json(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_clean_json(v) for v in obj]
    return obj


def _oracle_ceilings(
    seeds: tuple[int, ...], *, n_rows: int, threshold: float, rule_shift: str
) -> dict[int, dict]:
    """Techo oracle por semilla: lo máximo alcanzable con información perfecta del régimen.

    Se queda con el mejor `oracle_max` entre los tamaños de train que barre `rule_ceiling`,
    porque la pregunta es si el objetivo es alcanzable *en el mejor de los casos*.
    """
    # Import diferido: rule_ceiling importa de este módulo (evita el ciclo).
    from research.ml.adaptive.rule_ceiling import run as rule_ceiling_run

    best: dict[int, dict] = {}
    for row in rule_ceiling_run(seeds, n_rows=n_rows, threshold=threshold, rule_shift=rule_shift):
        current = best.get(row["seed"])
        if current is None or row["oracle_max"] > current["oracle_max"]:
            best[row["seed"]] = row
    return best


def render_generators_doc(
    results: list[dict], ceilings: dict[str, dict[int, dict]], *, date: str, command: str
) -> str:
    """Documento comparativo de F11: los dos generadores y su techo, en una sola tabla."""
    lines = [
        "# Los dos generadores de drift y su techo de aprendizaje (D4)",
        "",
        f"**Fecha de medición:** {date}",
        "**Dimensión:** D4 · Recuperación ante drift",
        "**Corrección:** F11 de `research/docs/bitacora-correcciones-2026-08-17.md`",
        "**Comando:**",
        "",
        "```bash",
        command,
        "```",
        "",
        "El generador de la regla posterior al drift **decide si el objetivo del 95 % es "
        "alcanzable**, así que se declaran los dos y se publica el techo de cada uno. `TR` es "
        "`Er − Ed` (eventos). El techo oracle sale de `rule_ceiling.py`: un modelo entrenado "
        "sobre datos puros del régimen posterior, con hasta el doble de muestras de las que ve "
        "la capa adaptativa. Si el oracle tampoco llega al objetivo, el límite es del generador "
        "y no del sistema.",
        "",
        "---",
        "",
        "## 1. Tabla comparativa",
        "",
        "| Generador | Semilla | AUPRC pre-drift | Objetivo (95 %) | AUPRC máx. post-drift "
        "| Techo oracle | ¿Techo ≥ objetivo? | ¿Recuperó? | TR (eventos) |",
        "|---|---|---|---|---|---|---|---|---|",
    ]

    anomalies: list[str] = []
    for res in results:
        cfg = res["config"]
        shift, seed = cfg["rule_shift"], cfg["seed"]
        ceiling = ceilings.get(shift, {}).get(seed)
        oracle = ceiling["oracle_max"] if ceiling else None
        target = res["recovery_target_auprc"]
        reachable = None if oracle is None else oracle >= target
        tr = res["tr_events"]
        lines.append(
            f"| `{shift}` | {seed} | {_es(res['pre_drift_auprc'])} | **{_es(target)}** | "
            f"{_es(res['max_post_drift_auprc'])} | {_es(oracle)} | "
            f"{'sí' if reachable else 'NO' if reachable is not None else '—'} | "
            f"{'sí' if tr is not None else '**no**'} | "
            f"{'**' + str(tr) + '**' if tr is not None else '—'} |"
        )
        # Techo alcanzable y aun así sin recuperar: límite del sistema, no del generador.
        if reachable and tr is None:
            anomalies.append(
                f"`{shift}` semilla {seed} (techo {_es(oracle)} ≥ objetivo {_es(target)}, "
                f"pero el máximo post-drift se queda en {_es(res['max_post_drift_auprc'])})"
            )

    lines += [
        "",
        "## 2. Cómo se lee",
        "",
        "Las dos últimas columnas responden preguntas distintas y no hay que confundirlas: "
        "**¿Techo ≥ objetivo?** dice si el objetivo era alcanzable *para cualquier modelo*, y "
        "**¿Recuperó?** dice si la capa adaptativa llegó. Cruzándolas salen cuatro casos:",
        "",
        "| Techo ≥ objetivo | Recuperó | Lectura |",
        "|---|---|---|",
        "| sí | sí | El sistema hace su trabajo: hay `TR` y significa lo que dice |",
        "| **NO** | no | **El listón era imposible por construcción del generador**, no un fallo "
        "del sistema |",
        "| sí | **no** | **Límite real de la capa adaptativa**: el objetivo era alcanzable y no "
        "llegó |",
        "| NO | sí | El oracle subestima el techo (se entrena sobre datos puros de un solo "
        "régimen) |",
        "",
        "Por eso el experimento oficial usa `sign_flip`, que **equipara la dificultad** de los "
        "dos regímenes: no se bajó el umbral del 95 %, se corrigió un generador mal calibrado. "
        "El histórico `independent` se publica aquí al lado, con su techo, para que la decisión "
        "sea verificable y no una afirmación.",
        "",
    ]

    if anomalies:
        lines += [
            "### Casos que NO se pueden atribuir al generador",
            "",
            "Estas filas tenían el objetivo al alcance de un modelo con información perfecta y la "
            "capa adaptativa aun así no recuperó. Son limitaciones del sistema y se discuten como "
            "tales en el Capítulo V, sin escudarse en el generador:",
            "",
            *[f"- {item}" for item in anomalies],
            "",
            "El patrón que comparten es un régimen previo ya difícil (AUPRC pre-drift bajo), donde "
            "un único reentrenamiento sobre la ventana reciente no basta para volver al 95 %.",
            "",
        ]

    lines += [
        "## 3. Reproducir",
        "",
        "```bash",
        command,
        "# el techo por separado, si se quiere auditar solo esa mitad:",
        "python -m research.ml.adaptive.rule_ceiling --rule-shift independent",
        "python -m research.ml.adaptive.rule_ceiling --rule-shift sign_flip",
        "```",
        "",
    ]
    return "\n".join(lines)


def _es(value: object, digits: int = 4) -> str:
    """Número con coma decimal, o guion si no hay valor."""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "—"
    if isinstance(value, float):
        return f"{value:.{digits}f}".replace(".", ",")
    return str(value)


def _run_and_log(args: argparse.Namespace, *, rule_shift: str, seed: int, tag: str) -> dict:
    """Una corrida completa: experimento, volcado opcional, MLflow y resumen por consola."""
    res = run_experiment(
        n_rows=args.n_rows,
        window=args.window,
        retrain_window=args.retrain_window,
        seed=seed,
        recovery_threshold=args.recovery_threshold,
        retrain_strategy=args.retrain_strategy,
        n_retrains_per_drift=args.n_retrains_per_drift,
        post_drift_weight=args.post_drift_weight,
        rule_shift=rule_shift,
    )

    if args.out:
        out = pathlib.Path(args.out)
        if tag:  # varias corridas no pueden escribir el mismo archivo
            out = out.with_name(f"{out.stem}-{tag}{out.suffix}")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(_clean_json(res), indent=2), encoding="utf-8")
        print(f"[out] resultado -> {out}")

    run_name = f"static-vs-adaptive-{tag}" if tag else "static-vs-adaptive"
    with mlflow.start_run(run_name=run_name):
        mlflow.log_params(
            {
                "n_rows": args.n_rows,
                "window": args.window,
                "retrain_window": args.retrain_window,
                "drift_point": res["drift_point"],
                "recovery_threshold": args.recovery_threshold,
                **res["config"],
            }
        )
        for row in res["timeline"]:
            if math.isfinite(row["static_auprc"]):
                mlflow.log_metric("static_auprc", row["static_auprc"], step=row["event"])
            if math.isfinite(row["adaptive_auprc"]):
                mlflow.log_metric("adaptive_auprc", row["adaptive_auprc"], step=row["event"])
        mlflow.log_metrics(
            {
                "pre_drift_auprc": res["pre_drift_auprc"],
                "post_drift_static_auprc": res["post_drift_static_auprc"],
                "post_drift_adaptive_auprc": res["post_drift_adaptive_auprc"],
                "post_retrain_adaptive_auprc": res["post_retrain_adaptive_auprc"],
                "max_post_drift_auprc": res["max_post_drift_auprc"],
                "n_retrains": res["n_retrains"],
            }
        )
        if res["tr_events"] is not None:
            mlflow.log_metric("tr_events", res["tr_events"])

    print(
        f"[drift_point] {res['drift_point']}  detecciones={res['detections']}  "
        f"retrains={res['retrains']}"
    )
    print(f"[pre-drift  AUPRC] adaptativo={res['pre_drift_auprc']:.3f}")
    print(
        f"[post-drift AUPRC] estático={res['post_drift_static_auprc']:.3f}  "
        f"adaptativo(prom)={res['post_drift_adaptive_auprc']:.3f}  "
        f"adaptativo(tras reentreno)={res['post_retrain_adaptive_auprc']:.3f}  "
        f"adaptativo(máx)={res['max_post_drift_auprc']:.3f}"
    )
    tr = res["tr_events"]
    print(
        f"[TR] umbral={res['recovery_threshold']:.2f} "
        f"(AUPRC objetivo={res['recovery_target_auprc']:.3f})  "
        f"TR={tr if tr is not None else 'NO RECUPERADO'} eventos  | "
        f"reentrenamientos={res['n_retrains']}"
    )
    return res


def _run_both(args: argparse.Namespace) -> None:
    """F11: los dos generadores en la misma invocación, con su techo y un único documento."""
    seeds = tuple(int(s) for s in args.seeds.split(",")) if args.seeds else (args.seed,)
    results: list[dict] = []
    for shift in RULE_SHIFTS:
        for seed in seeds:
            print(f"\n===== rule_shift={shift}  seed={seed} =====", flush=True)
            results.append(_run_and_log(args, rule_shift=shift, seed=seed, tag=f"{shift}-s{seed}"))

    print("\n[oracle] techo de cada régimen (rule_ceiling)…", flush=True)
    ceilings = {
        shift: _oracle_ceilings(
            seeds, n_rows=args.n_rows, threshold=args.recovery_threshold, rule_shift=shift
        )
        for shift in RULE_SHIFTS
    }

    date = dt.date.today().isoformat()
    default_doc = (
        pathlib.Path(__file__).resolve().parents[3]
        / "research"
        / "docs"
        / "experiments"
        / f"{date}-generadores-drift.md"
    )
    doc = pathlib.Path(args.doc_out) if args.doc_out else default_doc
    command = (
        "python -m research.ml.adaptive.experiment --both "
        f"--seeds {','.join(str(s) for s in seeds)} --n-rows {args.n_rows}"
    )
    doc.parent.mkdir(parents=True, exist_ok=True)
    doc.write_text(
        render_generators_doc(results, ceilings, date=date, command=command), encoding="utf-8"
    )
    print(f"\n[doc] comparativa -> {doc}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Experimento estático vs. adaptativo (drift).")
    parser.add_argument("--n-rows", type=int, default=30_000)
    parser.add_argument("--window", type=int, default=1_000)
    parser.add_argument("--retrain-window", type=int, default=RETRAIN_WINDOW)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--recovery-threshold",
        type=float,
        default=RECOVERY_THRESHOLD,
        help="fracción del AUPRC pre-drift que define 'recuperado' (matriz: 0.95)",
    )
    parser.add_argument(
        "--rule-shift",
        choices=RULE_SHIFTS,
        default=RULE_SHIFT,
        help="cómo se construye la regla post-drift (sign_flip = dificultad equiparada)",
    )
    parser.add_argument("--retrain-strategy", choices=STRATEGIES, default="fresh")
    parser.add_argument("--n-retrains-per-drift", type=int, default=1)
    parser.add_argument(
        "--post-drift-weight",
        type=float,
        default=1.0,
        help="peso de las muestras post-drift (solo con --retrain-strategy weighted)",
    )
    parser.add_argument("--out", default=None, help="ruta para volcar el resultado en JSON")
    parser.add_argument(
        "--both",
        action="store_true",
        help="corre los DOS generadores en la misma invocación y emite el documento comparativo",
    )
    parser.add_argument(
        "--seeds",
        default=None,
        help="lista de semillas separadas por comas (con --both); por defecto usa --seed",
    )
    parser.add_argument(
        "--doc-out",
        default=None,
        help="markdown comparativo (default: research/docs/experiments/<hoy>-generadores-drift.md)",
    )
    args = parser.parse_args()

    uri = os.environ.get("MLFLOW_TRACKING_URI", "")
    if not uri.startswith(("http://", "https://")):
        uri = (pathlib.Path(__file__).resolve().parents[3] / "research" / "mlruns").as_uri()
    mlflow.set_tracking_uri(uri)
    mlflow.set_experiment(EXPERIMENT)

    if args.both:
        _run_both(args)
        return

    _run_and_log(args, rule_shift=args.rule_shift, seed=args.seed, tag="")


if __name__ == "__main__":
    main()
