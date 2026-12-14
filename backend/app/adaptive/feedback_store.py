"""Almacén del feedback etiquetado del analista (JSONL local, regenerable)."""

from __future__ import annotations

import json
import pathlib
import threading
from typing import Any


class FeedbackStore:
    def __init__(self, path: pathlib.Path) -> None:
        self._path = path
        self._lock = threading.Lock()
        self._count: int | None = None
        # case_id -> etiqueta vigente; se arma la primera vez que se consulta un caso
        self._cases: dict[str, float] | None = None

    def append(
        self,
        event: dict[str, Any],
        label: float,
        risk_score: float,
        case_id: str | None = None,
    ) -> int:
        record: dict[str, Any] = {"event": event, "label": label, "risk_score": risk_score}
        if case_id is not None:
            record["case_id"] = case_id
        with self._lock:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            with self._path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(record) + "\n")
            if self._count is None:
                self._count = self._count_lines()
            else:
                self._count += 1
            if case_id is not None and self._cases is not None:
                self._cases[case_id] = label
            return self._count

    def read_all(self) -> list[dict[str, Any]]:
        if not self._path.exists():
            return []
        with self._path.open(encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]

    def case_label(self, case_id: str) -> float | None:
        """Etiqueta vigente de un caso ya enviado; None si el caso no está en el loop."""
        with self._lock:
            if self._cases is None:
                self._cases = {
                    r["case_id"]: r["label"]
                    for r in self.read_all()
                    if r.get("case_id") is not None
                }
            return self._cases.get(case_id)

    def relabel(self, case_id: str, label: float) -> None:
        """Corrige la etiqueta del caso en su propio registro: el retador usa la vigente."""
        with self._lock:
            records = self.read_all()
            for record in records:
                if record.get("case_id") == case_id:
                    record["label"] = label
            tmp = self._path.with_name(self._path.name + ".tmp")
            tmp.write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
            tmp.replace(self._path)
            if self._cases is not None:
                self._cases[case_id] = label

    def count(self) -> int:
        """Cuenta cacheada: releer el JSONL por cada append hacía O(n²) el camino caliente."""
        if self._count is None:
            with self._lock:
                if self._count is None:
                    self._count = self._count_lines()
        return self._count

    def _count_lines(self) -> int:
        if not self._path.exists():
            return 0
        with self._path.open(encoding="utf-8") as f:
            return sum(1 for line in f if line.strip())
