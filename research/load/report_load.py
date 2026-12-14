"""Genera el documento fechado de D5 a partir de los CSV que emite Locust.

Los números de latencia y throughput se leen de `load_<stamp>_<escenario>_stats.csv`; ninguno se
transcribe a mano (corrección F8: el barrido de concurrencia vivía solo en el markdown, sin CSV
por nivel, y `rule_ceiling` solo imprimía a stdout).

Uso (desde la raíz del repo, tras correr el barrido):
    python -m research.load.report_load --stamp 20260817
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import pathlib

# Escenario de referencia declarado para el indicador LP95 (decisión 7 de 03-CORRECCIONES.md).
REFERENCE = "score_u25"
SWEEP = ("score_u1", "score_u10", "score_u25", "score_u40")
MIXED = "mixto_u25"
# Segunda corrida de la mezcla, tras sacar la inferencia del lock del loop adaptativo (F12).
MIXED_AFTER = "mixto_u25_optimizado"
CRITERION_MS = 100.0

# Valores PUBLICADOS en 2026-08-15-carga-lp95-th.md §4, para el contraste de §5.
# No se recalculan: son la cita del documento anterior.
PREVIOUS_SWEEP = {"score_u1": 12.0, "score_u10": 39.0, "score_u25": 72.0, "score_u40": 250.0}
PREVIOUS_MIXED_AGG = 180.0


def read_stats(path: pathlib.Path) -> dict[str, dict[str, float]]:
    """`{nombre de ruta: métricas}` desde un `*_stats.csv` de Locust."""
    out: dict[str, dict[str, float]] = {}
    with path.open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            out[row["Name"]] = {
                "requests": float(row["Request Count"]),
                "failures": float(row["Failure Count"]),
                "p50": float(row["50%"]),
                "p95": float(row["95%"]),
                "p99": float(row["99%"]),
                "rps": float(row["Requests/s"]),
            }
    return out


def _users(scenario: str) -> str:
    return scenario.rsplit("_u", 1)[-1]


def _es(value: float, digits: int = 1) -> str:
    return f"{value:.{digits}f}".replace(".", ",")


def render(
    sweep: dict[str, dict[str, dict[str, float]]],
    mixed: dict[str, dict[str, float]] | None,
    *,
    date: str,
    stamp: str,
    mixed_after: dict[str, dict[str, float]] | None = None,
) -> str:
    ref = sweep.get(REFERENCE, {}).get("Aggregated")
    lines = [
        "# Prueba de carga: LP95 y throughput (D5)",
        "",
        f"**Fecha de medición:** {date}",
        "**Dimensión:** D5 · Viabilidad operativa · "
        f"`LP95 = percentil 95(latencias) < {int(CRITERION_MS)} ms` · `TH = Nsol/t`",
        "**Correcciones:** F8 (un CSV por nivel de concurrencia) y F12 (escenario de referencia "
        "declarado) de `research/docs/bitacora-correcciones-2026-08-17.md`",
        "**Sustituye a:** `2026-08-15-carga-lp95-th.md`, que reportaba el barrido sin CSV "
        "por nivel",
        "",
        "---",
        "",
        "## 1. Escenario de REFERENCIA del indicador (esto es lo que hay que declarar)",
        "",
        "> **`POST /score` con 25 usuarios concurrentes.**",
        "",
        "`LP95` mide la latencia de **la decisión de riesgo**, que es lo que bloquea un inicio de "
        "sesión. No mide la explicación bajo demanda (`/score/explain`, que el analista abre al "
        "revisar un caso) ni el registro de la etiqueta (`/feedback`, que ocurre después de "
        "resolver un reporte). Por eso el escenario de referencia es tráfico de scoring, y la "
        "mezcla de las tres rutas se reporta aparte como escenario secundario (§4).",
        "",
    ]

    if ref:
        verdict = "**se cumple**" if ref["p95"] < CRITERION_MS else "**NO se cumple**"
        lines += [
            "| Indicador | Valor | Criterio | Veredicto |",
            "|---|---|---|---|",
            f"| **LP95** | **{_es(ref['p95'], 0)} ms** | < {int(CRITERION_MS)} ms | {verdict} |",
            f"| **TH** | **{_es(ref['rps'])} req/s** | — | {int(ref['failures'])} fallos |",
            "",
        ]

    lines += [
        "## 2. Configuración",
        "",
        "- **Hardware:** portátil de 12 núcleos. **El generador de carga corre en la misma "
        "máquina que la API**, así que compite por CPU. Es la principal limitación de esta "
        "medición y hay que declararla en el Capítulo IV.",
        "- **API:** `uvicorn app.main:app --port 8000 --workers 4` con `RETRAIN_AUTO=false`. El "
        "reentrenamiento se apaga a propósito: el ciclo de adaptación se cronometra aparte como "
        "`Tad` (D2), y dejarlo activo mezclaría un evento de minutos en una medición de "
        "milisegundos.",
        "- **Locust**, 60 s por escenario, `wait_time` entre 0,05 y 0,2 s, `AUTH_REQUIRED=true` "
        "con token Bearer.",
        "",
        "## 3. Barrido de concurrencia sobre `/score` (F8)",
        "",
        "Un CSV versionado por nivel, no solo la tabla:",
        "",
        "| Usuarios | Peticiones | Fallos | P50 | **P95** | P99 | req/s | ¿< 100 ms? | CSV |",
        "|---|---|---|---|---|---|---|---|---|",
    ]

    for scenario in SWEEP:
        agg = sweep.get(scenario, {}).get("Aggregated")
        if not agg:
            continue
        ok = "sí" if agg["p95"] < CRITERION_MS else "**NO**"
        mark = " ← referencia" if scenario == REFERENCE else ""
        lines.append(
            f"| **{_users(scenario)}**{mark} | {int(agg['requests'])} | {int(agg['failures'])} "
            f"| {_es(agg['p50'], 0)} ms | **{_es(agg['p95'], 0)} ms** | {_es(agg['p99'], 0)} ms "
            f"| {_es(agg['rps'])} | {ok} | `load_{stamp}_{scenario}_stats.csv` |"
        )

    breaking = [
        s
        for s in SWEEP
        if sweep.get(s, {}).get("Aggregated", {}).get("p95", 0) >= CRITERION_MS
    ]
    if breaking:
        lines += [
            "",
            "El criterio deja de cumplirse a partir de "
            f"**{_users(breaking[0])} usuarios concurrentes**. Ese es el techo de concurrencia del "
            "prototipo en este hardware, y es lo que el Capítulo III debe declarar junto al "
            "indicador.",
        ]
    else:
        lines += [
            "",
            "El criterio se cumple en todos los niveles medidos. El techo de concurrencia queda "
            "por encima del máximo probado, así que no se puede afirmar dónde está: solo que hasta "
            f"{_users(SWEEP[-1])} usuarios se sostiene.",
        ]

    if mixed:
        lines += [
            "",
            "## 4. Escenario SECUNDARIO: mezcla realista de tráfico (F12)",
            "",
            "Por cada 10 scorings, ~3 explicaciones y ~1 etiqueta, con 25 usuarios:",
            "",
            "| Ruta | Peticiones | Fallos | P50 | **P95** | P99 | req/s |",
            "|---|---|---|---|---|---|---|",
        ]
        for name in ("/score", "/score/explain", "/feedback", "Aggregated"):
            row = mixed.get(name)
            if not row:
                continue
            label = "**Agregado**" if name == "Aggregated" else f"`{name}`"
            lines.append(
                f"| {label} | {int(row['requests'])} | {int(row['failures'])} "
                f"| {_es(row['p50'], 0)} ms | **{_es(row['p95'], 0)} ms** | "
                f"{_es(row['p99'], 0)} ms | {_es(row['rps'])} |"
            )
        score_mixed = mixed.get("/score", {}).get("p95")
        if score_mixed is not None and ref:
            lines += [
                "",
                f"El mismo endpoint `/score` pasa de **{_es(ref['p95'], 0)} ms** aislado a "
                f"**{_es(score_mixed, 0)} ms** cuando comparte proceso con las explicaciones y el "
                "feedback. La degradación es de despliegue —contención de CPU entre rutas en el "
                "mismo proceso—, no del modelo: la inferencia pura no cambia.",
                "",
                f"Datos crudos: `load_{stamp}_{MIXED}_stats.csv`.",
            ]

    if mixed and mixed_after:
        lines += [
            "",
            "### 4.1 Intento de bajar la mezcla: la inferencia fuera del lock (F12)",
            "",
            "`AdaptiveLoop.submit_feedback` mantenía el lock del loop **durante la predicción del "
            "campeón**, que no toca estado compartido. Con 25 usuarios eso serializaba cada "
            "`/feedback` detrás de la inferencia de los demás. La corrección deja dentro del lock "
            "solo lo que sí es estado compartido: el append al JSONL, el monitor de drift y el "
            "disparo del reentrenamiento.",
            "",
            "| Ruta | P95 antes | P95 después | Δ | P99 antes | P99 después |",
            "|---|---|---|---|---|---|",
        ]
        for name in ("/score", "/score/explain", "/feedback", "Aggregated"):
            before, after = mixed.get(name), mixed_after.get(name)
            if not before or not after:
                continue
            label = "**Agregado**" if name == "Aggregated" else f"`{name}`"
            delta = after["p95"] - before["p95"]
            sign = "−" if delta < 0 else "+"
            lines.append(
                f"| {label} | {_es(before['p95'], 0)} ms | **{_es(after['p95'], 0)} ms** | "
                f"{sign}{_es(abs(delta), 0)} ms | {_es(before['p99'], 0)} ms | "
                f"{_es(after['p99'], 0)} ms |"
            )
        agg_after = mixed_after.get("Aggregated")
        if agg_after:
            met = agg_after["p95"] < CRITERION_MS
            lines += [
                "",
                (
                    f"Con la corrección el P95 agregado de la mezcla queda en "
                    f"**{_es(agg_after['p95'], 0)} ms**, por debajo del criterio de "
                    f"{int(CRITERION_MS)} ms."
                    if met
                    else f"Con la corrección el P95 agregado de la mezcla queda en "
                    f"**{_es(agg_after['p95'], 0)} ms**, todavía por encima del criterio de "
                    f"{int(CRITERION_MS)} ms. Se reporta como límite del prototipo, no como "
                    "criterio cumplido."
                ),
                "",
                f"Datos crudos: `load_{stamp}_{MIXED_AFTER}_stats.csv`.",
            ]

    lines += [
        "",
        "## 5. Contraste con la medición del 2026-08-15",
        "",
        "Las cifras mejoran mucho y hay que explicar por qué antes de citarlas, porque un salto "
        "así invita a sospechar de la medición:",
        "",
        "| Escenario | P95 publicado el 15-ago | **P95 hoy** |",
        "|---|---|---|",
    ]
    for scenario in SWEEP:
        agg = sweep.get(scenario, {}).get("Aggregated")
        if not agg or scenario not in PREVIOUS_SWEEP:
            continue
        lines.append(
            f"| `/score`, {_users(scenario)} usuarios | {_es(PREVIOUS_SWEEP[scenario], 0)} ms "
            f"| **{_es(agg['p95'], 0)} ms** |"
        )
    if mixed and mixed.get("Aggregated"):
        lines.append(
            f"| Mezcla, 25 usuarios (agregado) | {_es(PREVIOUS_MIXED_AGG, 0)} ms "
            f"| **{_es(mixed['Aggregated']['p95'], 0)} ms** |"
        )

    lines += [
        "",
        "**Explicación probable, no confirmada:** el barrido del 15-ago se midió **antes** de los "
        "dos defectos que esa misma sesión destapó y corrigió (`2026-08-15-carga-lp95-th.md` §5): "
        "el artefacto servía con `n_jobs=-1` heredado del entrenamiento —cada predicción de una "
        "fila peleaba por los 12 núcleos— y `FeedbackStore.count()` releía el JSONL por cada "
        "append. El propio documento reporta que arreglar `n_jobs` dio −32 % de latencia y +19 % "
        "de throughput. La corrida de hoy es posterior a ambas correcciones.",
        "",
        "Es una hipótesis coherente con la evidencia disponible, pero **no se puede confirmar** "
        "sin volver al código de aquel momento. Lo que sí es verificable es esta corrida: cinco "
        "escenarios, un CSV por escenario, y el comando que los reproduce.",
        "",
        "## 6. Reproducir",
        "",
        "```bash",
        "cd backend && RETRAIN_AUTO=false python -m uvicorn app.main:app --port 8000 --workers 4",
        "# en otra terminal, con LOCUST_TOKEN exportado desde /auth/login:",
        "python -m locust -f research/load/locustfile.py --headless -u 25 -r 25 --run-time 60s \\",
        "    --host http://127.0.0.1:8000 --tags score \\",
        f"    --csv research/docs/experiments/load_{stamp}_score_u25",
        f"python -m research.load.report_load --stamp {stamp}",
        "```",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Documento fechado de D5 desde los CSV (F8/F12).")
    parser.add_argument("--stamp", required=True, help="sello de los CSV, p. ej. 20260817")
    parser.add_argument("--dir", default="research/docs/experiments")
    parser.add_argument("--date", default=None)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    base = pathlib.Path(args.dir)
    sweep = {}
    for scenario in SWEEP:
        path = base / f"load_{args.stamp}_{scenario}_stats.csv"
        if path.exists():
            sweep[scenario] = read_stats(path)
        else:
            print(f"[aviso] falta {path.name}: el escenario no entra en la tabla")

    mixed_path = base / f"load_{args.stamp}_{MIXED}_stats.csv"
    mixed = read_stats(mixed_path) if mixed_path.exists() else None
    if mixed is None:
        print(f"[aviso] falta {mixed_path.name}: sin escenario secundario")

    after_path = base / f"load_{args.stamp}_{MIXED_AFTER}_stats.csv"
    mixed_after = read_stats(after_path) if after_path.exists() else None

    date = args.date or dt.date.today().isoformat()
    out = pathlib.Path(args.out) if args.out else base / f"{date}-carga-lp95-th.md"
    out.write_text(
        render(sweep, mixed, date=date, stamp=args.stamp, mixed_after=mixed_after),
        encoding="utf-8",
    )
    print(f"[out] -> {out}")


if __name__ == "__main__":
    main()
