"""Pruebas del experimento D4: la comparativa de generadores que sostiene la decisión de F11.

El techo oracle es la pieza que justifica haber cambiado el generador por defecto. Si la tabla
que lo publica se rompe o pierde una fila, la defensa deja de ser verificable.
"""

from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

import pytest  # noqa: E402

from research.ml.adaptive import experiment  # noqa: E402


def _result(rule_shift: str, seed: int, *, pre: float, target: float, mx: float, tr: int | None):
    return {
        "pre_drift_auprc": pre,
        "recovery_target_auprc": target,
        "max_post_drift_auprc": mx,
        "tr_events": tr,
        "config": {"rule_shift": rule_shift, "seed": seed},
    }


def test_generators_doc_reads_both_regimes_in_one_table() -> None:
    """El criterio de F11: una sola tabla con objetivo, techo y veredicto por generador."""
    results = [
        _result("independent", 42, pre=0.9211, target=0.8750, mx=0.5120, tr=None),
        _result("sign_flip", 42, pre=0.8958, target=0.8510, mx=0.9032, tr=9000),
    ]
    ceilings = {
        "independent": {42: {"oracle_max": 0.8016, "train_n": 12_000}},
        "sign_flip": {42: {"oracle_max": 0.9171, "train_n": 9_000}},
    }

    md = experiment.render_generators_doc(results, ceilings, date="2026-08-17", command="cmd")

    # independent: objetivo por encima del techo -> inalcanzable, no recuperó, sin TR
    assert "`independent`" in md and "0,8750" in md and "0,8016" in md
    assert "| NO | **no** | — |" in md
    # sign_flip: techo por encima del objetivo -> alcanzable, recuperó, con su TR
    assert "`sign_flip`" in md and "0,8510" in md and "0,9171" in md
    assert "| sí | sí | **9000** |" in md
    # sin techo alcanzable y sin recuperación, no hay nada que atribuir al sistema
    assert "Casos que NO se pueden atribuir al generador" not in md


def test_generators_doc_flags_a_reachable_target_that_did_not_recover() -> None:
    """El caso incómodo: el objetivo estaba al alcance y la capa adaptativa no llegó."""
    results = [_result("independent", 7, pre=0.3817, target=0.3626, mx=0.0602, tr=None)]
    ceilings = {"independent": {7: {"oracle_max": 0.6914, "train_n": 6_000}}}

    md = experiment.render_generators_doc(results, ceilings, date="2026-08-17", command="cmd")

    assert "Casos que NO se pueden atribuir al generador" in md
    assert "`independent` semilla 7" in md
    assert "0,6914" in md and "0,0602" in md


def test_generators_doc_marks_missing_ceiling_instead_of_inventing_one() -> None:
    results = [_result("sign_flip", 7, pre=0.90, target=0.855, mx=0.91, tr=8000)]

    md = experiment.render_generators_doc(results, {}, date="2026-08-17", command="cmd")

    assert "| — | — | sí | **8000** |" in md  # techo ausente, veredicto sin decidir


def test_oracle_ceiling_keeps_the_best_train_size(monkeypatch: pytest.MonkeyPatch) -> None:
    """El techo es el mejor caso: ¿es alcanzable con la mayor cantidad de datos puros?"""
    rows = [
        {"seed": 42, "train_n": 6_000, "oracle_max": 0.71, "target": 0.875},
        {"seed": 42, "train_n": 9_000, "oracle_max": 0.8016, "target": 0.875},
        {"seed": 42, "train_n": 12_000, "oracle_max": 0.78, "target": 0.875},
        {"seed": 7, "train_n": 6_000, "oracle_max": 0.66, "target": 0.875},
    ]
    monkeypatch.setattr(
        "research.ml.adaptive.rule_ceiling.run", lambda *a, **k: rows, raising=True
    )

    best = experiment._oracle_ceilings((42, 7), n_rows=30_000, threshold=0.95, rule_shift="x")

    assert best[42]["oracle_max"] == 0.8016 and best[42]["train_n"] == 9_000
    assert best[7]["oracle_max"] == 0.66


def test_es_formats_with_spanish_comma_and_marks_absent_values() -> None:
    assert experiment._es(0.8016) == "0,8016"
    assert experiment._es(9000) == "9000"
    assert experiment._es(None) == "—"
    assert experiment._es(float("nan")) == "—"
