"""Pruebas del análisis de la encuesta (D6).

El alfa de Cronbach se calcula en dos lenguajes —Python aquí y TypeScript en la consola— y
tiene que dar el MISMO número. La constante de `test_cronbach_alpha_replicates_frontend` está
fijada también en `frontend/tests/survey.test.ts`: si una implementación se desvía, falla una
de las dos suites.
"""

from __future__ import annotations

import csv
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

import pytest  # noqa: E402

from research.ml.survey_stats import (  # noqa: E402
    DIMENSIONS,
    N_ITEMS,
    analyze,
    compute_isa,
    contrast_dimension,
    count_simulated,
    cronbach_alpha,
    read_responses,
    registration_summary,
    render_markdown,
    respondent_means,
    signed_rank_z,
)

# Fixture determinista de 12 encuestados × 19 ítems, replicable en TypeScript con la MISMA
# expresión: Math.min(5, 2 + (i % 4) + (j % 2)).
TWELVE = [[min(5, 2 + (i % 4) + (j % 2)) for j in range(N_ITEMS)] for i in range(12)]

# Valores producidos por esta misma fórmula; fijados también en el frontend.
ALPHA_TWELVE = 0.9972278691554242
ISA_TWELVE = 77.10526315789473


def test_cronbach_alpha_replicates_frontend() -> None:
    """Paridad con `frontend/lib/survey.ts::cronbachAlpha()` sobre el mismo conjunto."""
    alpha = cronbach_alpha(TWELVE)

    assert alpha is not None
    assert alpha == pytest.approx(ALPHA_TWELVE, abs=1e-12)


def test_cronbach_alpha_undefined_with_less_than_two_respondents() -> None:
    # Con un solo encuestado la varianza no está definida; el frontend devuelve null.
    assert cronbach_alpha(TWELVE[:1]) is None
    assert cronbach_alpha([[3] * N_ITEMS] * 5) is None  # varianza total nula


def test_compute_isa_matches_definition() -> None:
    assert compute_isa(TWELVE) == pytest.approx(ISA_TWELVE, abs=1e-12)
    # Todo 5 -> 100 %; todo 1 -> 20 % (el mínimo de la escala, no 0)
    assert compute_isa([[5] * N_ITEMS] * 3) == pytest.approx(100.0)
    assert compute_isa([[1] * N_ITEMS] * 3) == pytest.approx(20.0)


def test_wilcoxon_is_principal_and_reports_effect_size() -> None:
    """La prueba declarada de antemano es Wilcoxon, con r = Z/√N como tamaño del efecto."""
    scores = respondent_means(TWELVE, [6, 7, 8])
    out = contrast_dimension(scores)

    assert out["n"] == 12
    assert out["wilcoxon_p"] is not None and 0.0 <= out["wilcoxon_p"] <= 1.0
    assert out["r_efecto"] is not None and 0.0 <= out["r_efecto"] <= 1.0
    # la t pareada se reporta al lado, pero no decide
    assert out["t"] is not None and out["cohen_d"] is not None


def test_shapiro_reported_per_dimension_and_skipped_when_undefined() -> None:
    result = analyze(TWELVE)
    for dim in result["por_dimension"]:
        assert dim["shapiro_p"] is not None
        assert dim["normalidad"] in (True, False)

    # Sin variabilidad no hay Shapiro que calcular: se reporta ausente, no se inventa.
    flat = contrast_dimension([3.0] * 6)
    assert flat["shapiro_p"] is None and flat["normalidad"] is None
    assert flat["wilcoxon_p"] is None and flat["n_efectivo"] == 0


def test_signed_rank_z_handles_ties_and_zeros() -> None:
    # Todas las diferencias positivas e iguales: W+ es el máximo y Z > 0.
    z, n_eff = signed_rank_z([1.0, 1.0, 1.0, 1.0])
    assert n_eff == 4 and z > 0

    # Los ceros se descartan (zero_method de Wilcoxon), así que no cuentan en N.
    z_zero, n_zero = signed_rank_z([0.0, 0.0, 2.0])
    assert n_zero == 1 and z_zero > 0


def test_read_responses_validates_the_export(tmp_path: pathlib.Path) -> None:
    header = ["id", "respondent", "created_at", *[f"q{i}" for i in range(1, N_ITEMS + 1)]]
    good = tmp_path / "ok.csv"
    with good.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        for i, row in enumerate(TWELVE):
            writer.writerow([i, f"r{i}", "2026-08-17T00:00:00.000Z", *row])

    assert read_responses(good) == TWELVE

    out_of_range = tmp_path / "bad.csv"
    with out_of_range.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerow([0, "r0", "2026-08-17T00:00:00.000Z", 9, *([3] * (N_ITEMS - 1))])
    with pytest.raises(ValueError, match="fuera del rango"):
        read_responses(out_of_range)

    wrong_shape = tmp_path / "wrong.csv"
    wrong_shape.write_text("id,respondent\n1,r1\n", encoding="utf-8")
    with pytest.raises(ValueError, match="columnas"):
        read_responses(wrong_shape)

    with pytest.raises(FileNotFoundError):
        read_responses(tmp_path / "no-existe.csv")


def test_markdown_carries_everything_the_chapter_needs() -> None:
    """Criterio de aceptación de F10: n, alfa global y por dimensión, Shapiro, prueba y efecto."""
    md = render_markdown(analyze(TWELVE), source="synthetic.csv", date="2026-08-17")

    assert "**12**" in md  # n
    assert "α de Cronbach global" in md and "0,9972" in md
    assert "Shapiro-Wilk" in md
    assert "Wilcoxon de rangos con signo" in md
    assert "r = Z/√N" in md and "d de Cohen" in md
    # una fila por dimensión en las tres tablas
    for key, _name, _items in DIMENSIONS:
        assert md.count(f"**{key.upper()}**") == 3


def test_simulated_rows_are_counted(tmp_path: pathlib.Path) -> None:
    """La guarda de `main`: un CSV con filas simuladas no puede dar el ISA oficial."""
    path = tmp_path / "mixed.csv"
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["respondent", "simulated", *(f"q{i}" for i in range(1, N_ITEMS + 1))])
        writer.writerow(["SIM-01", "true", *([4] * N_ITEMS)])
        writer.writerow(["ADM-01", "false", *([3] * N_ITEMS)])
    assert count_simulated(path) == 1

    real_only = tmp_path / "real.csv"
    real_only.write_text("respondent,q1\nADM-01,3\n", encoding="utf-8")
    assert count_simulated(real_only) == 0


def test_simulated_report_says_it_is_not_a_measurement() -> None:
    md = render_markdown(analyze(TWELVE), source="piloto.csv", date="2026-09-26", simulated=True)
    assert md.startswith("# Piloto SIMULADO")
    assert "Simulación, no medición" in md
    assert "**Dimensión:** D6" in md


def _stamped(path: pathlib.Path, stamps: list[str]) -> pathlib.Path:
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["respondent", "created_at", *(f"q{i}" for i in range(1, N_ITEMS + 1))])
        for k, stamp in enumerate(stamps):
            writer.writerow([f"r{k}", stamp, *([4] * N_ITEMS)])
    return path


def test_registration_summary_reports_durations_without_dates(tmp_path: pathlib.Path) -> None:
    """Control de calidad: cuánto duró el registro y el menor intervalo entre dos envíos."""
    path = _stamped(
        tmp_path / "real.csv",
        ["2026-08-17T10:02:00.000Z", "2026-08-17T10:00:00.000Z", "2026-08-17T10:00:34.000Z"],
    )
    summary = registration_summary(path)
    assert summary == {"minutos": 2.0, "intervalo_min_s": 34.0, "intervalo_mediano_s": 60.0}

    md = render_markdown(analyze(TWELVE), source="real.csv", date="2026-08-17", registro=summary)
    assert "| Registro en la consola | 12 respuestas en 2,0 min |" in md
    assert "34 s (1,8 s por ítem)" in md
    assert "Registro en la consola" not in render_markdown(
        analyze(TWELVE), source="real.csv", date="2026-08-17"
    )


def test_registration_summary_skips_seeded_or_missing_times(tmp_path: pathlib.Path) -> None:
    seeded = _stamped(tmp_path / "piloto.csv", ["2026-09-26T18:03:17.944Z"] * 3)
    assert registration_summary(seeded) is None
    no_times = tmp_path / "sin-horas.csv"
    no_times.write_text("respondent,q1\nr0,3\n", encoding="utf-8")
    assert registration_summary(no_times) is None
