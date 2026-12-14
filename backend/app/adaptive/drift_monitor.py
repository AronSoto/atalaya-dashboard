"""Monitor de concept drift en runtime: ADWIN sobre el error de predicción."""

from __future__ import annotations

from river.drift import ADWIN


class DriftMonitor:
    def __init__(self) -> None:
        self._adwin = ADWIN()
        self.drift_detected = False
        self.n_updates = 0

    def update(self, error: float) -> bool:
        """Alimenta el error |riesgo − etiqueta|; True si ADWIN detecta cambio."""
        self._adwin.update(error)
        self.n_updates += 1
        if self._adwin.drift_detected:
            self.drift_detected = True
            return True
        return False

    def reset(self) -> None:
        # ventana nueva tras promoción
        self._adwin = ADWIN()
        self.drift_detected = False
