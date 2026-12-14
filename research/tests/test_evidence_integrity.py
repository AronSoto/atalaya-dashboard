"""QA de la evidencia: que los documentos y los datos que citan no se desincronicen.

Estos tests no miden el modelo: vigilan que la **trazabilidad** siga en pie. Cada uno cierra una
forma real en que este repositorio ya se contradijo a sí mismo:

- un AUPRC citado sin corrida detrás (F6),
- dos cifras distintas para el mismo indicador sin explicación (F7),
- un barrido cuyos números vivían solo en el markdown, transcritos a mano (F8),
- rutas absolutas de una máquina dentro del store de MLflow (F4),
- enlaces a documentos de evidencia que no existen.

Lo que depende de artefactos locales y regenerables (`research/mlruns/`, los CSV de carga) se
**salta** en vez de fallar: en el CI esos artefactos no existen.
"""

from __future__ import annotations

import csv
import json
import pathlib
import re

import pytest

REPO = pathlib.Path(__file__).resolve().parents[2]
DOCS = REPO / "research" / "docs"
EXP = DOCS / "experiments"
MLRUNS = REPO / "research" / "mlruns"
NOMBRE_MD = re.compile(r"`([\w\-.]+\.md)`")


def _read(path: pathlib.Path) -> str:
    if not path.exists():
        pytest.skip(f"{path.relative_to(REPO)} no está en esta máquina (regenerable)")
    return path.read_text(encoding="utf-8")


def _rows(path: pathlib.Path) -> list[dict[str, str]]:
    return list(csv.DictReader(_read(path).splitlines()))


def test_traceability_links_point_to_files_that_exist() -> None:
    """Un enlace roto en la tabla maestra es una cita que el jurado no puede seguir."""
    text = _read(DOCS / "trazabilidad-dimensiones.md")
    referenced = set(re.findall(r"`(\d{4}-\d{2}-\d{2}-[\w\-.]+\.(?:md|csv|png))`", text))
    assert referenced, "la trazabilidad deberia citar documentos fechados"

    missing = sorted(name for name in referenced if not (EXP / name).exists())
    assert not missing, f"la trazabilidad cita evidencia inexistente: {missing}"


def test_measurement_docs_say_what_they_measure_and_how_to_repeat_it() -> None:
    """Regla 7: un documento que se declara MEDICIÓN necesita dimensión y comando.

    El disparador es `**Fecha de medición:**`, que es como el repositorio marca la evidencia
    empírica. Los documentos narrativos de `experiments/` (hallazgos, notas de construcción) no
    llevan esa cabecera y quedan fuera a propósito: no aportan una cifra que citar.
    """
    measurements = [
        p for p in sorted(EXP.glob("20*-*.md")) if "**Fecha de medición:**" in p.read_text("utf-8")
    ]
    assert len(measurements) >= 10, "se esperaban al menos 10 documentos de medición"

    sin_dimension, sin_comando = [], []
    for path in measurements:
        text = path.read_text(encoding="utf-8")
        if not re.search(r"\bD[1-6]\b", text):
            sin_dimension.append(path.name)
        if not re.search(r"```bash|python -m |python research", text):
            sin_comando.append(path.name)

    assert not sin_dimension, f"mediciones que no declaran dimensión: {sin_dimension}"
    assert not sin_comando, f"mediciones sin comando para reproducirlas: {sin_comando}"


def test_official_auprc_is_declared_once_and_matches_the_served_metrics() -> None:
    """F7: el valor oficial de D3 tiene que ser el que sirve la API, no otro."""
    served = json.loads(_read(REPO / "backend/app/data/model_metrics.json"))
    xgb = next(m for m in served["models"] if m["model"] == "XGBoost")
    official = f"{xgb['auprc']:.4f}".replace(".", ",")

    traza = _read(DOCS / "trazabilidad-dimensiones.md")
    assert "OFICIAL de D3" in traza, "la trazabilidad debe declarar cuál es el AUPRC oficial"
    assert traza.count("OFICIAL de D3") == 1, "solo puede haber UN valor oficial"
    assert official in traza, (
        f"el oficial declarado no coincide con model_metrics.json ({official})"
    )


def test_load_document_numbers_come_from_the_csv() -> None:
    """F8: el barrido se reportaba a mano; ahora el markdown sale de los CSV."""
    doc = _read(EXP / "2026-08-17-carga-lp95-th.md")
    for level in ("score_u1", "score_u10", "score_u25", "score_u40"):
        stats = _rows(EXP / f"load_20260817_{level}_stats.csv")
        agg = next(r for r in stats if r["Name"] == "Aggregated")
        p95 = f"{float(agg['95%']):.0f} ms"
        assert p95 in doc, f"{level}: el P95 del CSV ({p95}) no aparece en el documento"


def test_reference_scenario_is_unambiguous_and_meets_the_criterion() -> None:
    """F12: el indicador LP95 necesita un escenario declarado, no 'depende'."""
    doc = _read(EXP / "2026-08-17-carga-lp95-th.md")
    assert "Escenario de REFERENCIA" in doc
    assert "`POST /score` con 25 usuarios concurrentes" in doc

    agg = next(
        r for r in _rows(EXP / "load_20260817_score_u25_stats.csv") if r["Name"] == "Aggregated"
    )
    assert float(agg["95%"]) < 100.0, "el escenario de referencia debe cumplir el criterio"
    assert int(agg["Failure Count"]) == 0, "una corrida con fallos no sirve como referencia"


def test_mlruns_summary_agrees_with_the_metrics_the_api_serves() -> None:
    """F2: el extracto versionado es la unica prueba de que cada cifra tiene un run detras."""
    rows = _rows(EXP / "mlruns_summary.csv")
    served = json.loads(_read(REPO / "backend/app/data/model_metrics.json"))

    for model in served["models"]:
        target = round(model["auprc"], 4)
        hits = [
            r
            for r in rows
            if r["run_name"].lower() == model["model"].lower()
            and r.get("metric.auprc")
            and abs(float(r["metric.auprc"]) - target) < 5e-5
        ]
        assert hits, f"{model['model']}: AUPRC {target} sin run que lo respalde en mlruns_summary"


def test_runtime_loop_evidence_is_not_degenerate() -> None:
    """F5: dos runs con champion 0,50 y challenger 1,00 no prueban que el loop funcione."""
    runtime = [
        r for r in _rows(EXP / "mlruns_summary.csv") if r["experiment_name"] == "runtime-retraining"
    ]
    if not runtime:
        pytest.skip("el experimento runtime-retraining no está en este store")

    assert len(runtime) >= 2, "hacen falta al menos un rechazo y una promoción"
    assert {"promoted", "rejected"} <= {r.get("param.status") for r in runtime}
    for run in runtime:
        champion = float(run["metric.champion_auc"])
        challenger = float(run["metric.challenger_auc"])
        assert 0.0 < champion < 1.0 and 0.0 < challenger < 1.0, "valores degenerados"
        assert float(run["metric.n_feedback"]) >= 1000, "volumen de feedback demasiado pequeño"


def test_mlruns_store_has_no_absolute_machine_paths() -> None:
    """F4: con rutas absolutas el store solo resuelve en el portátil donde se creó."""
    if not MLRUNS.is_dir():
        pytest.skip("research/mlruns/ no está en esta máquina (regenerable)")

    offenders = [
        str(meta.relative_to(REPO))
        for meta in MLRUNS.rglob("meta.yaml")
        if "file:///" in meta.read_text(encoding="utf-8")
    ]
    assert not offenders, f"meta.yaml con rutas absolutas: {offenders[:5]}"


def test_superseded_documents_point_to_their_replacement() -> None:
    """Un documento superado sin puntero es una cifra vieja esperando ser citada.

    Los pares se **derivan** de las declaraciones «Supera a / Sustituye a» de los documentos
    nuevos, en lugar de fijarse a mano: una lista fija se queda corta en cuanto se publica otro
    documento, que es justo lo que pasó con `f6_load_test.md`.
    """
    pares: list[tuple[str, str]] = []
    for reemplazo in sorted(EXP.glob("*.md")):
        for linea in reemplazo.read_text(encoding="utf-8").splitlines():
            if "Supera a" not in linea and "Sustituye a" not in linea:
                continue
            for superado in re.findall(NOMBRE_MD, linea):
                if superado != reemplazo.name:
                    pares.append((superado, reemplazo.name))

    assert len(pares) >= 4, f"se esperaban >= 4 pares declarados, hay {len(pares)}: {pares}"

    sin_banner, sin_puntero = [], []
    for superado, reemplazo_nombre in pares:
        path = EXP / superado
        if not path.exists():
            continue  # el documento superado pudo archivarse
        texto = path.read_text(encoding="utf-8").upper()
        if "SUPERAD" not in texto and "SUSTITUID" not in texto:
            sin_banner.append(superado)
        elif reemplazo_nombre.upper() not in texto:
            sin_puntero.append(f"{superado} -> {reemplazo_nombre}")

    assert not sin_banner, f"documentos superados sin banner: {sin_banner}"
    assert not sin_puntero, f"con banner pero sin puntero al reemplazo: {sin_puntero}"


def test_readme_test_count_matches_reality() -> None:
    """El conteo declarado es la autoridad del proyecto; si miente, miente el Capítulo IV.

    Ya se desincronizó dos veces (25→26 Vitest y 33→42 research). El conteo es estático —cuenta
    `def test_` y `it(`—, así que si algún día se usa `parametrize` habrá que ajustarlo; hoy no
    se usa y coincide con lo que recolecta pytest.
    """
    declarado = re.search(
        r"\*\*(\d+) backend · (\d+) research · (\d+) Vitest = (\d+)\*\*",
        _read(REPO / "README.md"),
    )
    assert declarado, (
        "el README debe declarar el conteo como «N backend · N research · N Vitest = N»"
    )

    real = {
        "backend": _contar(REPO / "backend/tests", "test_*.py", r"^def test_"),
        "research": _contar(REPO / "research/tests", "test_*.py", r"^def test_"),
        "frontend": _contar(REPO / "frontend/tests", "*.test.ts", r"^\s*it\("),
    }
    esperado = (real["backend"], real["research"], real["frontend"], sum(real.values()))
    obtenido = tuple(int(g) for g in declarado.groups())
    assert obtenido == esperado, (
        f"el README declara {obtenido} y la realidad es {esperado}; "
        "corre el comando de la sección «Conteo de tests»"
    )


def _contar(directorio: pathlib.Path, patron: str, regex: str) -> int:
    return sum(
        len(re.findall(regex, f.read_text(encoding="utf-8"), re.MULTILINE))
        for f in sorted(directorio.glob(patron))
    )
