"""Escenario aislado: accesos del RBA de dos épocas, reproducidos por el mismo loop."""

from __future__ import annotations

import json
import pathlib
import statistics
import tempfile
import time
from collections import deque
from typing import Any

import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score

from app.adaptive.feedback_store import FeedbackStore
from app.adaptive.retrain_history import RetrainHistory
from app.adaptive.service import AdaptiveLoop
from app.config import get_settings
from app.schemas.adaptive import (
    ScenarioComparison,
    ScenarioCycle,
    ScenarioLabeling,
    ScenarioPoint,
    ScenarioRequest,
    ScenarioResult,
)
from app.schemas.scoring import LoginEvent
from app.services.scoring_service import Scorer, load_scorer

# generado por research/ml/adaptive/runtime_scenario.py
SCENARIO_DATA = pathlib.Path(__file__).resolve().parents[1] / "data" / "adaptive_scenario.json"
WINDOW = 100


def load_scenario(path: pathlib.Path = SCENARIO_DATA) -> dict[str, Any] | None:
    if not path.exists():
        return None
    data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return data


def run_scenario(
    champion: Scorer, data: dict[str, Any], options: ScenarioRequest | None = None
) -> ScenarioResult:
    """Cada acceso se puntúa; su etiqueta llega según `options`. Si el retador gana, puntúa él.

    Sin `options`, todas las etiquetas llegan en el acto: es el escenario publicado. Las demás
    políticas son las de `research/ml/adaptive/label_availability.py`.
    """
    opts = options or ScenarioRequest()
    start = time.perf_counter()
    events = data["events"]
    items = [(LoginEvent(**item["event"]), bool(item["label"])) for item in events]
    phases = [item["phase"] for item in events]
    change_at = phases.index("despues") if "despues" in phases else len(events)
    draw = np.random.default_rng(opts.seed).random(len(items))
    threshold = get_settings().threshold_step_up
    # error del modelo vigente en cada acceso, con su etiqueta real, llegue o no al loop
    errors: list[float] = []
    detections: list[int] = []
    cycles: list[ScenarioCycle] = []
    first_promotion: int | None = None
    # tras promover, el campeón original sigue puntuando en la sombra: así se ve si ayudó
    shadow: list[tuple[int, float, float]] = []
    pending: deque[tuple[int, int]] = deque()
    selected = labeled = labeled_after = 0
    # lo que ve ADWIN mientras puntúa el campeón original: decide si hay alerta
    seen: dict[bool, list[float]] = {False: [], True: []}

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
        for i, (event, label) in enumerate(items):
            # lo que vería el administrador: el acceso puntuado por el modelo vigente
            risk = current.score(event).risk_score
            errors.append(round(abs(risk - float(label)), 4))
            if current is not champion:
                shadow.append((int(label), champion.score(event).risk_score, risk))
            chosen = risk >= threshold if opts.reviewed_only else bool(draw[i] < opts.fraction)
            if chosen:
                selected += 1
                pending.append((i + opts.delay, i))

            while pending and pending[0][0] <= i:
                _, j = pending.popleft()
                event_j, label_j = items[j]
                was_drifting = loop.monitor.drift_detected
                response = loop.submit_feedback(event_j, label_j, current)
                labeled += 1
                labeled_after += int(j >= change_at)
                if current is champion:
                    seen[j >= change_at].append(response.prediction_error)
                retrain = response.retrain
                # una promoción en la misma llamada ya reinició ADWIN: el reentreno delata la alerta
                if (response.drift_detected or retrain is not None) and not was_drifting:
                    detections.append(i)
                if retrain is None:
                    continue
                minutes = retrain.adaptation_minutes
                cycles.append(
                    ScenarioCycle(
                        event=i,
                        status=retrain.status,
                        champion_auc=retrain.champion_auc,
                        challenger_auc=retrain.challenger_auc,
                        champion_auprc=retrain.champion_auprc,
                        challenger_auprc=retrain.challenger_auprc,
                        adaptation_seconds=None if minutes is None else round(minutes * 60, 2),
                    )
                )
                if retrain.status == "promoted":
                    current = load_scorer(artifact)
                    first_promotion = i if first_promotion is None else first_promotion

    timeline = [
        ScenarioPoint(
            event=min(i + WINDOW, len(errors)),
            error=round(statistics.fmean(errors[i : i + WINDOW]), 4),
            phase=phases[min(i + WINDOW, len(errors)) - 1],
        )
        for i in range(0, len(errors), WINDOW)
    ]
    # una promoción por falsa alarma antes del cambio dejaría vacío el tramo del campeón
    promoted_after_change = first_promotion is not None and first_promotion > change_at
    after_end = first_promotion if promoted_after_change else len(errors)
    return ScenarioResult(
        description=data.get("description", ""),
        before=data.get("before", ""),
        after=data.get("after", ""),
        n_events=len(events),
        change_at=change_at,
        detections=detections,
        cycles=cycles,
        timeline=timeline,
        error_before=round(statistics.fmean(errors[:change_at]), 4),
        error_after=round(statistics.fmean(errors[change_at:after_end] or [0.0]), 4),
        error_adapted=(
            round(statistics.fmean(errors[first_promotion + 1 :]), 4)
            if first_promotion is not None and first_promotion + 1 < len(errors)
            else None
        ),
        after_promotion=_compare(shadow),
        labeling=ScenarioLabeling(
            fraction=opts.fraction,
            reviewed_only=opts.reviewed_only,
            delay=opts.delay,
            seed=opts.seed,
            n_labeled=labeled,
            n_labeled_after_change=labeled_after,
            n_missing=selected - labeled,
            adwin_error_before=_mean(seen[False]),
            adwin_error_after=_mean(seen[True]),
        ),
        champion_version=champion.version,
        final_version=current.version,
        seconds=round(time.perf_counter() - start, 2),
    )


def _mean(values: list[float]) -> float | None:
    return round(float(np.mean(values)), 4) if values else None


def _compare(shadow: list[tuple[int, float, float]]) -> ScenarioComparison | None:
    labels = [s[0] for s in shadow]
    if len(set(labels)) < 2:
        return None
    champion = [s[1] for s in shadow]
    adapted = [s[2] for s in shadow]
    return ScenarioComparison(
        n_events=len(shadow),
        n_attacks=sum(labels),
        auprc_champion=round(float(average_precision_score(labels, champion)), 4),
        auprc_adapted=round(float(average_precision_score(labels, adapted)), 4),
        auc_champion=round(float(roc_auc_score(labels, champion)), 4),
        auc_adapted=round(float(roc_auc_score(labels, adapted)), 4),
    )
