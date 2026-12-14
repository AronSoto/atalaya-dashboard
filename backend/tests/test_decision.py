"""Pruebas de la política de decisión (umbrales de Settings)."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from app.config import get_settings
from app.services.scoring_service import _decision


def test_default_threshold_boundaries() -> None:
    """Umbrales por FPR 20 % (verificar MFA, 0.73) y 1 % (bloquear, 0.83), inclusivos."""
    assert _decision(0.0).value == "allow"
    assert _decision(0.7299).value == "allow"
    assert _decision(0.73).value == "step_up"
    assert _decision(0.8299).value == "step_up"
    assert _decision(0.83).value == "block"
    assert _decision(1.0).value == "block"


@pytest.fixture
def custom_thresholds(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setenv("THRESHOLD_STEP_UP", "0.1")
    monkeypatch.setenv("THRESHOLD_BLOCK", "0.2")
    get_settings.cache_clear()
    yield
    # cache compartido entre tests
    get_settings.cache_clear()


def test_thresholds_come_from_settings(custom_thresholds: None) -> None:
    assert _decision(0.05).value == "allow"
    assert _decision(0.15).value == "step_up"
    assert _decision(0.25).value == "block"
