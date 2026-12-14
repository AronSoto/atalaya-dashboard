"""Pruebas del inyector de drift: lo que hace medibles D1 (TDD, Tdet) y D4 (TR).

Sin un punto de quiebre conocido y con la naturaleza del cambio bien separada —P(X) frente a
P(y|X)— ni `Tdet` ni `TR` significan nada. Cada test fija una de esas propiedades.
"""

from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pytest  # noqa: E402

from research.ml.data.drift_injection import (  # noqa: E402
    inject_concept_shift,
    inject_covariate_shift,
    switch_points,
)

N = 200
DRIFT_AT = 100


@pytest.fixture
def stream() -> tuple[pd.DataFrame, pd.Series]:
    """Stream con una regla clara: es fraude cuando `rtt_ms` está por encima de la mediana."""
    rng = np.random.default_rng(42)
    x = pd.DataFrame(
        {
            "rtt_ms": rng.gamma(2.0, 50.0, size=N),
            "login_hour": rng.integers(0, 24, size=N).astype(float),
        }
    )
    y = (x["rtt_ms"] > x["rtt_ms"].median()).astype("int8").rename("y")
    return x, y


def _old_rule(x: pd.DataFrame) -> np.ndarray:
    return (x["rtt_ms"] > x["rtt_ms"].median()).to_numpy().astype(int)


def _inverted_rule(x: pd.DataFrame) -> np.ndarray:
    return 1 - _old_rule(x)


def test_concept_shift_inverts_the_label_relation_after_the_drift_point(
    stream: tuple[pd.DataFrame, pd.Series],
) -> None:
    """P(y|X) cambia: la misma feature pasa a implicar lo contrario."""
    x, y = stream
    out = inject_concept_shift(x, y, drift_point=DRIFT_AT, new_rule=_inverted_rule)

    old = _old_rule(x)
    # antes del quiebre la etiqueta sigue la regla original; después, la contraria
    assert (out.to_numpy()[:DRIFT_AT] == old[:DRIFT_AT]).all()
    assert (out.to_numpy()[DRIFT_AT:] == 1 - old[DRIFT_AT:]).all()
    # y el cambio es real, no cosmético: la concordancia con la regla vieja se derrumba
    assert (out.to_numpy()[DRIFT_AT:] == old[DRIFT_AT:]).mean() == 0.0


def test_covariate_shift_moves_the_input_without_touching_the_label(
    stream: tuple[pd.DataFrame, pd.Series],
) -> None:
    """P(X) cambia y P(y|X) no: la etiqueta que viaja en el frame queda intacta."""
    x, y = stream
    frame = x.assign(is_account_takeover=y.to_numpy())
    std = float(frame["rtt_ms"].std())

    out = inject_covariate_shift(
        frame, columns=["rtt_ms"], drift_point=DRIFT_AT, magnitude=2.0
    )

    # el tramo previo no se toca
    assert out["rtt_ms"].iloc[:DRIFT_AT].to_numpy() == pytest.approx(
        frame["rtt_ms"].iloc[:DRIFT_AT].to_numpy()
    )
    # el posterior se desplaza ~2 desviaciones
    delta = out["rtt_ms"].iloc[DRIFT_AT:].mean() - frame["rtt_ms"].iloc[DRIFT_AT:].mean()
    assert delta == pytest.approx(2.0 * std, rel=0.15)
    # la etiqueta y las columnas no pedidas siguen igual
    assert (out["is_account_takeover"] == frame["is_account_takeover"]).all()
    assert (out["login_hour"] == frame["login_hour"]).all()


def test_switch_points_respects_the_requested_number_of_changes() -> None:
    # abrupt y gradual inducen UN cambio
    assert switch_points(N, DRIFT_AT, "abrupt") == [DRIFT_AT]
    assert switch_points(N, DRIFT_AT, "gradual") == [DRIFT_AT]
    # recurrent induce uno por periodo desde el quiebre
    assert switch_points(30_000, 15_000, "recurrent", period=5_000) == [15_000, 20_000, 25_000]
    assert len(switch_points(N, DRIFT_AT, "recurrent", period=25)) == 4
    # un quiebre fuera del stream no induce ninguno (Di = 0, no un drift fantasma)
    assert switch_points(N, N + 1, "abrupt") == []


def test_recurrent_scenario_returns_to_the_initial_regime(
    stream: tuple[pd.DataFrame, pd.Series],
) -> None:
    """El escenario estacional alterna: tras un periodo con la regla nueva, vuelve la vieja."""
    x, y = stream
    period = 50
    out = inject_concept_shift(
        x, y, drift_point=DRIFT_AT, new_rule=_inverted_rule, mode="recurrent", period=period
    ).to_numpy()
    old = _old_rule(x)

    first_new = slice(DRIFT_AT, DRIFT_AT + period)
    back_to_old = slice(DRIFT_AT + period, DRIFT_AT + 2 * period)

    assert (out[first_new] == 1 - old[first_new]).all()
    assert (out[back_to_old] == old[back_to_old]).all()  # régimen inicial de vuelta


def test_gradual_transition_adopts_the_new_rule_progressively(
    stream: tuple[pd.DataFrame, pd.Series],
) -> None:
    x, y = stream
    window = 80
    out = inject_concept_shift(
        x, y, drift_point=DRIFT_AT, new_rule=_inverted_rule, mode="gradual", window=window
    ).to_numpy()
    old = _old_rule(x)
    switched = out != old

    early = switched[DRIFT_AT : DRIFT_AT + window // 4].mean()
    late = switched[DRIFT_AT + 3 * window // 4 : DRIFT_AT + window].mean()
    assert early < late  # la adopción crece a lo largo de la ventana
    assert not switched[:DRIFT_AT].any()  # nada cambia antes del quiebre


def test_invalid_mode_is_rejected(stream: tuple[pd.DataFrame, pd.Series]) -> None:
    x, y = stream
    with pytest.raises(ValueError, match="mode inválido"):
        inject_concept_shift(x, y, drift_point=DRIFT_AT, new_rule=_old_rule, mode="seasonal")
    with pytest.raises(ValueError, match="mode inválido"):
        switch_points(N, DRIFT_AT, "seasonal")


def test_injection_does_not_mutate_its_arguments(
    stream: tuple[pd.DataFrame, pd.Series],
) -> None:
    """El docstring del módulo promete operar sobre copias; el stream original es evidencia."""
    x, y = stream
    x_before, y_before = x.copy(), y.copy()

    inject_covariate_shift(x, columns=["rtt_ms"], drift_point=DRIFT_AT)
    inject_concept_shift(x, y, drift_point=DRIFT_AT, new_rule=_inverted_rule)

    pd.testing.assert_frame_equal(x, x_before)
    pd.testing.assert_series_equal(y, y_before)
