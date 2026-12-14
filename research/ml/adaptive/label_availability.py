"""Disponibilidad de etiquetas en el loop adaptativo (obs. 3 del jurado).

El escenario con drift natural del 2026-09-26 entrega la etiqueta de cada acceso en el acto. En
operación la etiqueta llega solo para los casos revisados y con retraso. Este experimento repite
ese escenario con el mismo código de la API (`AdaptiveLoop`, ADWIN, champion-challenger con gate
estricto, un ciclo cada 50 etiquetas) y cambia solo CUÁNDO y PARA QUÉ accesos llega la etiqueta:

- `uniforme`: cada acceso recibe etiqueta con probabilidad `p` (semillas 42, 7 y 2026);
- `revisados`: solo los accesos que el modelo vigente marca para revisión, riesgo ≥ umbral de
  «Verificar MFA» (0,73), como si el administrador resolviera solo esos casos;
- retraso `d`: la etiqueta del acceso i llega cuando se puntúa el acceso i + d. Las que caerían
  después del último acceso no llegan.

Cada acceso se puntúa primero con el modelo vigente (lo que vería el administrador); la etiqueta,
cuando llega, entra por `submit_feedback`, que la vuelve a puntuar con el modelo vigente en ese
momento, igual que `POST /feedback`. Con `p = 1` y `d = 0` reproduce el escenario publicado.

Todo se cuenta en accesos y en etiquetas: el escenario no tiene reloj, así que nada se traduce a
tiempo de operación. Ningún resultado toca el modelo servido (directorio temporal).

Uso (desde la raíz del repo, con el venv del backend):
    python -m research.ml.adaptive.label_availability
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import pathlib
import sys
import tempfile
import time
from collections import deque
from typing import Any

REPO = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "backend"))

import numpy as np  # noqa: E402
from sklearn.metrics import average_precision_score, roc_auc_score  # noqa: E402

from research.ml.evaluate_served import ARTIFACT  # noqa: E402

SCENARIO = REPO / "backend" / "app" / "data" / "adaptive_scenario.json"
EXP = REPO / "research" / "docs" / "experiments"
STEM = "disponibilidad-etiquetas"
FRACTIONS = (1.0, 0.5, 0.3, 0.1)
DELAYS = (0, 100, 500)
SEEDS = (42, 7, 2026)
# Criterio de la matriz (D4): AUPRC ≥ 95 % del previo. Aquí solo se compara; no redefine el TR.
RECOVERY = 0.95


def _metrics(rows: list[tuple[int, float, float]]) -> dict[str, Any]:
    """AUPRC y AUC del campeón original y del modelo vigente sobre los mismos accesos."""
    labels = [r[0] for r in rows]
    if len(set(labels)) < 2:
        return {}
    champ = [r[1] for r in rows]
    current = [r[2] for r in rows]
    return {
        "tras_accesos": len(rows),
        "tras_ataques": sum(labels),
        "tras_auprc_campeon": round(float(average_precision_score(labels, champ)), 4),
        "tras_auprc_adaptado": round(float(average_precision_score(labels, current)), 4),
        "tras_auc_campeon": round(float(roc_auc_score(labels, champ)), 4),
        "tras_auc_adaptado": round(float(roc_auc_score(labels, current)), 4),
    }


def run(
    champion: Any,
    data: dict[str, Any],
    *,
    policy: str,
    fraction: float,
    delay: int,
    seed: int | None,
    threshold: float,
) -> dict[str, Any]:
    """Una corrida del escenario con la política de etiquetado dada."""
    from app.adaptive.feedback_store import FeedbackStore
    from app.adaptive.retrain_history import RetrainHistory
    from app.adaptive.service import AdaptiveLoop
    from app.schemas.scoring import LoginEvent
    from app.services.scoring_service import load_scorer

    events = data["events"]
    phases = [item["phase"] for item in events]
    change_at = phases.index("despues")
    items = [(LoginEvent(**item["event"]), int(item["label"])) for item in events]
    draw = np.random.default_rng(seed).random(len(items)) if policy == "uniforme" else None

    row: dict[str, Any] = {
        "politica": policy,
        "fraccion": fraction if policy == "uniforme" else None,
        "retraso": delay,
        "semilla": seed,
    }
    start = time.perf_counter()
    with tempfile.TemporaryDirectory() as tmp:
        workdir = pathlib.Path(tmp)
        artifact = workdir / "scorer.joblib"
        loop = AdaptiveLoop(
            FeedbackStore(workdir / "feedback.jsonl"),
            RetrainHistory(workdir / "retrain_history.jsonl"),
            artifact_path=artifact,
            track=False,
            auto=True,
        )
        current = champion
        pending: deque[tuple[int, int]] = deque()
        shadow: list[tuple[int, float, float]] = []
        chosen = {"antes": 0, "despues": 0}
        delivered = delivered_post = 0
        # lo que ve ADWIN del campeón: |riesgo − etiqueta| por etiqueta, según la época del acceso
        seen: dict[str, list[tuple[float, int]]] = {"antes": [], "despues": []}
        detection: dict[str, Any] | None = None
        promotion: dict[str, Any] | None = None
        n_cycles = n_promotions = 0

        for i, (event, label) in enumerate(items):
            # lo que ve el administrador: el acceso puntuado por el modelo vigente
            risk = current.score(event).risk_score
            if current is not champion:
                shadow.append((label, champion.score(event).risk_score, risk))
            selected = bool(draw[i] < fraction) if draw is not None else risk >= threshold
            if selected:
                chosen["antes" if i < change_at else "despues"] += 1
                pending.append((i + delay, i))

            while pending and pending[0][0] <= i:
                _, j = pending.popleft()
                event_j, label_j = items[j]
                was_drifting = loop.monitor.drift_detected
                response = loop.submit_feedback(event_j, bool(label_j), current)
                delivered += 1
                delivered_post += int(j >= change_at)
                if current is champion:  # hasta la 1.ª promoción: lo que decide la alerta
                    epoch = "despues" if j >= change_at else "antes"
                    seen[epoch].append((response.prediction_error, label_j))
                retrain = response.retrain
                alerted = response.drift_detected or retrain is not None
                if alerted and not was_drifting and detection is None:
                    detection = {
                        "deteccion_acceso": i - change_at,
                        "deteccion_etiquetas_post": delivered_post,
                    }
                if retrain is None or retrain.status == "not_enough_data":
                    continue
                n_cycles += 1
                if retrain.status != "promoted":
                    continue
                n_promotions += 1
                current = load_scorer(artifact)
                if promotion is None:
                    promotion = {
                        "promocion_acceso": i - change_at,
                        "promocion_etiquetas_post": delivered_post,
                        "gate_auc_campeon": retrain.champion_auc,
                        "gate_auc_retador": retrain.challenger_auc,
                        "gate_auprc_campeon": retrain.champion_auprc,
                        "gate_auprc_retador": retrain.challenger_auprc,
                    }

    row.update(
        {
            "seleccionadas_antes": chosen["antes"],
            "seleccionadas_despues": chosen["despues"],
            "entregadas": delivered,
            "entregadas_post": delivered_post,
            "sin_llegar": sum(chosen.values()) - delivered,
            **{
                f"{key}_{epoch}": (
                    round(float(np.mean([v[idx] for v in seen[epoch]])), 4)
                    if seen[epoch]
                    else None
                )
                for epoch in ("antes", "despues")
                for key, idx in (("error_adwin", 0), ("tasa_ataque", 1))
            },
            **(detection or {"deteccion_acceso": None, "deteccion_etiquetas_post": None}),
            "ciclos": n_cycles,
            "promociones": n_promotions,
            **(
                promotion
                or {
                    "promocion_acceso": None,
                    "promocion_etiquetas_post": None,
                    "gate_auc_campeon": None,
                    "gate_auc_retador": None,
                    "gate_auprc_campeon": None,
                    "gate_auprc_retador": None,
                }
            ),
            **(
                _metrics(shadow)
                or {
                    "tras_accesos": None,
                    "tras_ataques": None,
                    "tras_auprc_campeon": None,
                    "tras_auprc_adaptado": None,
                    "tras_auc_campeon": None,
                    "tras_auc_adaptado": None,
                }
            ),
            "segundos": round(time.perf_counter() - start, 1),
        }
    )
    return row


def _baseline(champion: Any, data: dict[str, Any]) -> dict[str, float]:
    """AUPRC del campeón en los accesos previos al cambio: la base del objetivo del 95 %."""
    from app.schemas.scoring import LoginEvent

    phases = [item["phase"] for item in data["events"]]
    pre = data["events"][: phases.index("despues")]
    labels = [int(it["label"]) for it in pre]
    scores = [champion.score(LoginEvent(**it["event"])).risk_score for it in pre]
    auprc = round(float(average_precision_score(labels, scores)), 4)
    return {"auprc_previo": auprc, "objetivo": round(RECOVERY * auprc, 4)}


def _num(value: Any, digits: int = 4) -> str:
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:.{digits}f}".replace(".", ",")
    return f"{value:,}".replace(",", " ")


def _signed(value: Any) -> str:
    if value is None:
        return "—"
    return ("+" if value >= 0 else "−") + _num(abs(int(value)))


def render(rows: list[dict[str, Any]], base: dict[str, float], date: str, command: str) -> str:
    target = base["objetivo"]

    def reached(r: dict[str, Any]) -> str:
        if r["tras_auprc_adaptado"] is None:
            return "sin promoción"
        return "sí" if r["tras_auprc_adaptado"] >= target else "no"

    def policy(r: dict[str, Any]) -> str:
        if r["politica"] == "revisados":
            return "revisados (riesgo ≥ 0,73)"
        return f"uniforme {_num(r['fraccion'] * 100, 0)} %"

    lines = [
        "# Disponibilidad de etiquetas en el loop adaptativo (obs. 3 del jurado)",
        "",
        f"**Fecha de medición:** {date}",
        "**Dimensión:** D1 · detección (ADWIN) y D2 · reentrenamiento, en aislado",
        "**Comando:**",
        "",
        "```bash",
        command,
        "```",
        "",
        "Los 3 000 accesos del escenario con drift natural"
        " (`backend/app/data/adaptive_scenario.json`, los mismos de"
        " `2026-09-26-escenario-adaptacion-rba.md`), el mismo código de la API y el"
        " mismo modelo servido. Solo cambia para qué accesos llega la etiqueta y con cuánto"
        " retraso. Todo se cuenta en accesos y en etiquetas: el escenario no tiene reloj.",
        "",
        f"Objetivo del 95 %: 0,95 × {_num(base['auprc_previo'])} (AUPRC del campeón en los 1 500"
        f" accesos previos al cambio) = **{_num(target)}**.",
        "",
        "| Política | Retraso (accesos) | Semilla | Etiquetas antes / después del cambio |"
        " Sin llegar | Error que ve ADWIN antes → después · tasa de ataque etiquetada |"
        " Detección: accesos · etiquetas post | Ciclos · promociones |"
        " 1.ª promoción: accesos · etiquetas post | Gate de la 1.ª promoción: AUC campeón/retador"
        " · AUPRC campeón/retador | Tras la promoción: accesos · AUPRC campeón/adaptado |"
        " ¿Alcanza el 95 %? |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        det = (
            f"{_signed(r['deteccion_acceso'])} · {_num(r['deteccion_etiquetas_post'])}"
            if r["deteccion_acceso"] is not None
            else "sin alerta"
        )
        promo = (
            f"{_signed(r['promocion_acceso'])} · {_num(r['promocion_etiquetas_post'])}"
            if r["promocion_acceso"] is not None
            else "—"
        )
        gate = (
            f"{_num(r['gate_auc_campeon'])}/{_num(r['gate_auc_retador'])} · "
            f"{_num(r['gate_auprc_campeon'])}/{_num(r['gate_auprc_retador'])}"
            if r["promocion_acceso"] is not None
            else "—"
        )
        after = (
            f"{_num(r['tras_accesos'])} · {_num(r['tras_auprc_campeon'])}/"
            f"{_num(r['tras_auprc_adaptado'])}"
            if r["tras_accesos"] is not None
            else "—"
        )
        error = (
            f"{_num(r['error_adwin_antes'])} → {_num(r['error_adwin_despues'])} · "
            f"{_num(r['tasa_ataque_antes'] * 100, 1)} % → "
            f"{_num(r['tasa_ataque_despues'] * 100, 1)} %"
            if r["error_adwin_antes"] is not None and r["error_adwin_despues"] is not None
            else "—"
        )
        lines.append(
            f"| {policy(r)} | {r['retraso']} | {r['semilla'] if r['semilla'] is not None else '—'} "
            f"| {_num(r['seleccionadas_antes'])} / {_num(r['seleccionadas_despues'])} "
            f"| {_num(r['sin_llegar'])} | {error} | {det} | {r['ciclos']} · {r['promociones']} "
            f"| {promo} "
            f"| {gate} | {after} | {reached(r)} |"
        )
    lines += [
        "",
        "Detección y promoción se expresan en accesos puntuados desde el cambio de época (negativo:"
        " antes del cambio, falsa alarma) y en etiquetas de accesos posteriores al cambio recibidas"
        " hasta ese momento. «Tras la promoción» compara, sobre los mismos accesos puntuados desde"
        " la primera promoción, el campeón original en la sombra y el modelo vigente. El error que"
        " ve ADWIN es la media de `prediction_error` (`abs(riesgo − etiqueta)`, 4 decimales) de las"
        " etiquetas que recibe mientras el campeón original sigue vigente, separadas por la época"
        " del acceso; la tasa de ataque es la fracción de esas etiquetas que son ataque.",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Disponibilidad de etiquetas en el loop.")
    parser.add_argument("--scenario", default=str(SCENARIO))
    parser.add_argument("--out-dir", default=str(EXP))
    parser.add_argument("--date", default=dt.date.today().isoformat())
    parser.add_argument("--only-baseline", action="store_true", help="solo p = 1 y d = 0")
    args = parser.parse_args()

    from app.config import get_settings
    from app.services.scoring_service import load_scorer

    champion = load_scorer(ARTIFACT)
    if getattr(champion, "kind", None) != "model":
        raise SystemExit(f"{ARTIFACT} no cargó como modelo (scorer {champion.version})")
    data = json.loads(pathlib.Path(args.scenario).read_text(encoding="utf-8"))
    threshold = get_settings().threshold_step_up
    base = _baseline(champion, data)
    print(f"[base] {base}", flush=True)

    grid: list[tuple[str, float, int, int | None]] = []
    for delay in DELAYS:
        grid.append(("uniforme", 1.0, delay, None))
        for fraction in FRACTIONS[1:]:
            grid += [("uniforme", fraction, delay, seed) for seed in SEEDS]
        grid.append(("revisados", 1.0, delay, None))
    if args.only_baseline:
        grid = [("uniforme", 1.0, 0, None)]

    rows = []
    for k, (policy, fraction, delay, seed) in enumerate(grid, start=1):
        row = run(
            champion,
            data,
            policy=policy,
            fraction=fraction,
            delay=delay,
            seed=seed,
            threshold=threshold,
        )
        rows.append(row)
        print(f"[{k}/{len(grid)}] {row}", flush=True)

    out_dir = pathlib.Path(args.out_dir)
    with (out_dir / f"{args.date}-{STEM}.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    command = "python -m research.ml.adaptive.label_availability"
    (out_dir / f"{args.date}-{STEM}.md").write_text(
        render(rows, base, args.date, command), encoding="utf-8"
    )
    print(f"[doc] -> {out_dir}", flush=True)


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
