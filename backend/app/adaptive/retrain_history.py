"""Historial persistente de ciclos champion-challenger (indicadores TPM y Tad, D2).

Una línea JSON por reentrenamiento ejecutado. Los contadores se reconstruyen leyendo el
archivo al arrancar, de modo que sobrevivan al reinicio del proceso.
"""

from __future__ import annotations

import json
import logging
import pathlib
import threading

from app.schemas.adaptive import RetrainResult, RetrainStats

logger = logging.getLogger(__name__)

# Un intento sin datos suficientes no entrena ningún retador: no cuenta como Rd.
COUNTED_STATUSES = ("promoted", "rejected")


class RetrainHistory:
    def __init__(self, path: pathlib.Path) -> None:
        self._path = path
        self._lock = threading.Lock()

    def append(self, result: RetrainResult) -> None:
        if result.status not in COUNTED_STATUSES:
            return
        with self._lock:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            with self._path.open("a", encoding="utf-8") as f:
                f.write(result.model_dump_json() + "\n")

    def read_all(self) -> list[RetrainResult]:
        if not self._path.exists():
            return []
        results: list[RetrainResult] = []
        with self._path.open(encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                try:
                    results.append(RetrainResult.model_validate(json.loads(line)))
                except (json.JSONDecodeError, ValueError):
                    logger.warning("Línea ilegible en %s; se omite", self._path)
        return results

    def last(self) -> RetrainResult | None:
        results = self.read_all()
        return results[-1] if results else None

    def stats(self) -> RetrainStats:
        """TPM = (Mp / Rd) × 100 ; Tad = promedio de (tp − ta) sobre las promociones."""
        results = self.read_all()
        triggered = len(results)
        promotions = sum(1 for r in results if r.status == "promoted")
        durations = [r.adaptation_minutes for r in results if r.adaptation_minutes is not None]
        return RetrainStats(
            n_retrains_triggered=triggered,
            n_promotions=promotions,
            tpm_pct=round(100.0 * promotions / triggered, 2) if triggered else 0.0,
            tad_minutes_avg=round(sum(durations) / len(durations), 4) if durations else None,
        )
