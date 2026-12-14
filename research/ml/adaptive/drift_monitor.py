"""Monitor de concept drift basado en River/ADWIN (Fase F4)."""

from __future__ import annotations

from river import drift


class DriftMonitor:
    """Envuelve ADWIN: recibe el error (0/1) por evento y avisa cuando detecta drift."""

    def __init__(self, delta: float = 0.002) -> None:
        self._delta = delta
        self._adwin = drift.ADWIN(delta=delta)

    def update(self, error: float) -> bool:
        """Actualiza con el error de la última predicción; devuelve True si detecta drift."""
        self._adwin.update(float(error))
        return bool(self._adwin.drift_detected)

    def reset(self) -> None:
        """Reinicia el detector (p. ej. tras un reentrenamiento)."""
        self._adwin = drift.ADWIN(delta=self._delta)
