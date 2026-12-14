"""Análisis estadístico de la encuesta del Anexo 2 (D6): ISA, alfa de Cronbach y contraste de HE4.

Consume el CSV que exporta `frontend/app/api/survey/route.ts` con `?format=csv` (columnas
`q1..q19`) y emite un markdown fechado más su CSV a `research/docs/experiments/`.

**Diseño del contraste (declarado antes de recolectar).** El instrumento se aplica UNA vez, así
que no hay medida pre/post que aparear. El par es (puntuación del encuestado en la dimensión,
valor neutral de la escala = 3): se contrasta si la valoración se sitúa por encima del punto
neutral. Sobre esas diferencias:

1. `scipy.stats.shapiro` como verificación de normalidad, y
2. **Wilcoxon de rangos con signo** (`scipy.stats.wilcoxon`) como prueba PRINCIPAL, fijada de
   antemano porque con n < 30 la normalidad rara vez se sostiene y elegir la prueba después de
   ver los datos es metodológicamente débil. La t pareada (`scipy.stats.ttest_rel`) se reporta
   al lado, no como prueba principal.

El alfa de Cronbach replica exactamente `frontend/lib/survey.ts::cronbachAlpha()` (varianza
muestral con ddof = 1, K = número de ítems). Si los dos números no coinciden, uno de los dos
está mal: hay un test que lo fija en las dos suites.

Uso (desde la raíz del repo):
    python -m research.ml.survey_stats --csv research/data/survey_responses.csv
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import math
import pathlib
import statistics
from itertools import pairwise

N_ITEMS = 19
MAX_SCORE = 5
NEUTRAL = 3.0
ALPHA_LEVEL = 0.05

# Agrupación de ítems por dimensión: espeja frontend/lib/survey.ts::DIMENSIONS. No alterar.
DIMENSIONS: list[tuple[str, str, list[int]]] = [
    ("d1", "Monitoreo de concept drift", [1, 2]),
    ("d2", "Reentrenamiento automático", [3, 4, 5]),
    ("d3", "Desempeño predictivo", [6, 7, 8]),
    ("d4", "Recuperación ante drift", [9, 10]),
    ("d5", "Viabilidad operativa", [11, 12, 13]),
    ("d6", "Soporte a la decisión (explicabilidad)", [14, 15, 16, 17, 18, 19]),
]

Responses = list[list[int]]


# --------------------------------------------------------------------------- lectura


def read_responses(csv_path: str | pathlib.Path) -> Responses:
    """Lee las columnas `q1..q19` del export de `/api/survey?format=csv`."""
    path = pathlib.Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"No se encontró el CSV de la encuesta en {path}")

    out: Responses = []
    with path.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        fields = reader.fieldnames or []
        missing = [f"q{i}" for i in range(1, N_ITEMS + 1) if f"q{i}" not in fields]
        if missing:
            raise ValueError(
                f"El CSV no trae las columnas {missing}; ¿es el export de /api/survey?"
            )
        for line, row in enumerate(reader, start=2):
            values = [int(row[f"q{i}"]) for i in range(1, N_ITEMS + 1)]
            if any(v < 1 or v > MAX_SCORE for v in values):
                raise ValueError(f"Línea {line}: hay ítems fuera del rango 1..{MAX_SCORE}")
            out.append(values)
    return out


# --------------------------------------------------------------------------- descriptivos


def _variance(xs: list[float]) -> float:
    """Varianza muestral (ddof = 1). Con menos de 2 datos vale 0, como en el frontend."""
    return statistics.variance(xs) if len(xs) > 1 else 0.0


def compute_isa(responses: Responses) -> float:
    """`ISA = (Σxi / (n × 19 × 5)) × 100`. Replica `computeIsa()` del frontend."""
    total = sum(sum(r) for r in responses)
    return total / (len(responses) * N_ITEMS * MAX_SCORE) * 100


def cronbach_alpha(responses: Responses) -> float | None:
    """`α = K/(K−1)·(1 − ΣSi²/ST²)`. Replica `cronbachAlpha()` del frontend (ddof = 1)."""
    if len(responses) < 2:
        return None
    k = len(responses[0])
    if k < 2:
        return None
    item_variance = sum(_variance([r[i] for r in responses]) for i in range(k))
    total_variance = _variance([float(sum(r)) for r in responses])
    if total_variance == 0:
        return None
    return (k / (k - 1)) * (1 - item_variance / total_variance)


def feldt_ci(alpha: float, n: int, k: int, level: float = 0.95) -> tuple[float, float]:
    """IC de Feldt (1965) para α: `(1 − α)/(1 − α̂) ~ F(n − 1, (n − 1)(k − 1))`.

    `[1 − (1 − α̂)·F₁₋γ/₂, 1 − (1 − α̂)·Fγ/₂]`, la misma fórmula que `psych::alpha.ci` de R.
    Con n pequeño el límite inferior puede ser negativo: se reporta tal cual.
    """
    from scipy.stats import f

    gamma = 1 - level
    df1, df2 = n - 1, (n - 1) * (k - 1)
    lower = 1 - (1 - alpha) * float(f.ppf(1 - gamma / 2, df1, df2))
    upper = 1 - (1 - alpha) * float(f.ppf(gamma / 2, df1, df2))
    return lower, upper


def subset(responses: Responses, items: list[int]) -> Responses:
    """Recorta las respuestas a los ítems de una dimensión (1-indexados)."""
    return [[r[i - 1] for i in items] for r in responses]


def pooled_stats(responses: Responses, items: list[int]) -> tuple[float, float]:
    """Media y desviación agrupando todas las respuestas a los ítems (replica el frontend)."""
    values = [float(v) for r in subset(responses, items) for v in r]
    return statistics.fmean(values), math.sqrt(_variance(values))


def respondent_means(responses: Responses, items: list[int]) -> list[float]:
    """Puntuación de cada encuestado en la dimensión: la unidad del contraste pareado."""
    return [statistics.fmean([float(v) for v in r]) for r in subset(responses, items)]


# --------------------------------------------------------------------------- inferencia


def signed_rank_z(diffs: list[float]) -> tuple[float, int]:
    """Z de la aproximación normal del Wilcoxon y nº de diferencias no nulas.

    Se calcula aquí (y no se deriva del valor p) porque `wilcoxon` devuelve el estadístico W,
    y `r = Z/√N` necesita el Z. Incluye corrección por empates.
    """
    from scipy.stats import rankdata

    nonzero = [d for d in diffs if d != 0]
    n = len(nonzero)
    if n == 0:
        return 0.0, 0

    ranks = rankdata([abs(d) for d in nonzero])
    w_plus = sum(rank for rank, d in zip(ranks, nonzero, strict=True) if d > 0)
    mean_w = n * (n + 1) / 4

    # Corrección por empates en |d|: resta Σ(t³−t)/48 a la varianza.
    counts: dict[float, int] = {}
    for value in (abs(d) for d in nonzero):
        counts[value] = counts.get(value, 0) + 1
    tie_term = sum(t**3 - t for t in counts.values()) / 48
    var_w = n * (n + 1) * (2 * n + 1) / 24 - tie_term
    if var_w <= 0:
        return 0.0, n
    return (w_plus - mean_w) / math.sqrt(var_w), n


def contrast_dimension(scores: list[float], neutral: float = NEUTRAL) -> dict[str, object]:
    """Shapiro-Wilk + Wilcoxon (principal) + t pareada (referencia) contra el valor neutral."""
    from scipy.stats import shapiro, ttest_rel, wilcoxon

    n = len(scores)
    diffs = [s - neutral for s in scores]
    reference = [neutral] * n
    out: dict[str, object] = {
        "n": n,
        "media": statistics.fmean(scores),
        "sd": math.sqrt(_variance(scores)),
        "media_diferencias": statistics.fmean(diffs),
    }

    # Shapiro-Wilk exige n >= 3 y algo de variabilidad.
    if n >= 3 and _variance(diffs) > 0:
        sw = shapiro(diffs)
        out["shapiro_w"] = float(sw.statistic)
        out["shapiro_p"] = float(sw.pvalue)
        out["normalidad"] = bool(sw.pvalue > ALPHA_LEVEL)
    else:
        out["shapiro_w"] = out["shapiro_p"] = None
        out["normalidad"] = None

    z, n_eff = signed_rank_z(diffs)
    out["n_efectivo"] = n_eff
    if n_eff > 0:
        wx = wilcoxon(scores, reference)
        out["wilcoxon_w"] = float(wx.statistic)
        out["wilcoxon_p"] = float(wx.pvalue)
        out["wilcoxon_z"] = z
        out["r_efecto"] = abs(z) / math.sqrt(n_eff)
    else:
        # Todas las diferencias son cero: no hay nada que contrastar.
        out["wilcoxon_w"] = out["wilcoxon_p"] = out["wilcoxon_z"] = out["r_efecto"] = None

    if n >= 2 and _variance(diffs) > 0:
        tt = ttest_rel(scores, reference)
        out["t"] = float(tt.statistic)
        out["t_p"] = float(tt.pvalue)
        out["cohen_d"] = statistics.fmean(diffs) / math.sqrt(_variance(diffs))
    else:
        out["t"] = out["t_p"] = out["cohen_d"] = None

    return out


def analyze(responses: Responses, neutral: float = NEUTRAL) -> dict[str, object]:
    """Todo el análisis: descriptivos, fiabilidad y contraste por dimensión."""
    if not responses:
        raise ValueError("No hay respuestas que analizar")

    por_dimension = []
    for key, name, items in DIMENSIONS:
        media, sd = pooled_stats(responses, items)
        stats = contrast_dimension(respondent_means(responses, items), neutral)
        por_dimension.append(
            {
                "key": key,
                "nombre": name,
                "items": items,
                "media_agrupada": media,
                "sd_agrupada": sd,
                "alfa": cronbach_alpha(subset(responses, items)),
                **stats,
            }
        )

    return {
        "n": len(responses),
        "isa": compute_isa(responses),
        "alfa_global": cronbach_alpha(responses),
        "neutral": neutral,
        "por_dimension": por_dimension,
    }


# --------------------------------------------------------------------------- salida


def _fmt(value: object, digits: int = 4) -> str:
    if value is None:
        return "—"
    if isinstance(value, bool):
        return "sí" if value else "no"
    if isinstance(value, float):
        return f"{value:.{digits}f}".replace(".", ",")
    return str(value)


def count_simulated(csv_path: str | pathlib.Path) -> int:
    """Filas marcadas `simulated=true`: el piloto no puede pasar por medición real."""
    with pathlib.Path(csv_path).open(encoding="utf-8-sig", newline="") as fh:
        return sum(
            1
            for row in csv.DictReader(fh)
            if str(row.get("simulated", "")).strip().lower() in {"true", "1"}
        )


def registration_summary(csv_path: str | pathlib.Path) -> dict[str, float] | None:
    """Duración del registro e intervalos entre envíos (sin fechas); None si no hay horas útiles."""
    with pathlib.Path(csv_path).open(encoding="utf-8-sig", newline="") as fh:
        stamps = sorted(
            dt.datetime.fromisoformat(row["created_at"].replace("Z", "+00:00"))
            for row in csv.DictReader(fh)
            if row.get("created_at")
        )
    gaps = [(b - a).total_seconds() for a, b in pairwise(stamps)]
    # filas sembradas de una vez (el piloto) no tienen registro que medir
    if not gaps or max(gaps) == 0:
        return None
    return {
        "minutos": (stamps[-1] - stamps[0]).total_seconds() / 60,
        "intervalo_min_s": min(gaps),
        "intervalo_mediano_s": statistics.median(gaps),
    }


def render_markdown(
    result: dict[str, object],
    *,
    source: str,
    date: str,
    simulated: bool = False,
    registro: dict[str, float] | None = None,
) -> str:
    """Markdown citable desde el Capítulo IV."""
    dims: list[dict[str, object]] = result["por_dimension"]  # type: ignore[assignment]
    alfa = result["alfa_global"]
    alfa_ok = "≥ 0,70 (aceptable)" if isinstance(alfa, float) and alfa >= 0.70 else "< 0,70"

    title = "# Análisis de la encuesta del Anexo 2: ISA, fiabilidad y contraste de HE4 (D6)"
    banner: list[str] = []
    if simulated:
        title = "# Piloto SIMULADO de la encuesta del Anexo 2: validación del instrumento (D6)"
        banner = [
            "> **Simulación, no medición.** Las respuestas las generó un asistente de IA a partir "
            "de 12 perfiles de evaluador. Sirven para probar el instrumento y este análisis; "
            "**no** son evidencia de HE4 ni sustituyen al ISA oficial, que sale solo de respuestas "
            "reales.",
            "",
        ]

    lines = [
        title,
        "",
        *banner,
        f"**Fecha de medición:** {date}",
        "**Dimensión:** D6 · Soporte a la decisión",
        f"**Fuente:** `{source}`",
        "**Generado por:** `research/ml/survey_stats.py` · valor neutral = "
        f"{_fmt(result['neutral'], 1)}",
        "",
        "---",
        "",
        "## 1. Muestra y fiabilidad",
        "",
        "| Concepto | Valor |",
        "|---|---|",
        f"| Encuestados (n) | **{result['n']}** |",
        f"| Ítems (K) | {N_ITEMS} |",
        f"| **ISA** = (Σxi/(n×19×5))×100 | **{_fmt(result['isa'], 2)} %** |",
        f"| **α de Cronbach global** | **{_fmt(alfa)}** — {alfa_ok} |",
        *(
            [
                f"| Registro en la consola | {result['n']} respuestas en "
                f"{_fmt(registro['minutos'], 1)} min |",
                f"| Intervalo mínimo entre envíos | {_fmt(registro['intervalo_min_s'], 0)} s "
                f"({_fmt(registro['intervalo_min_s'] / N_ITEMS, 1)} s por ítem) |",
                "| Intervalo mediano entre envíos | "
                f"{_fmt(registro['intervalo_mediano_s'], 0)} s |",
            ]
            if registro
            else []
        ),
        "",
        *(
            [
                "Control de calidad del registro. Si cada persona respondió directamente en la "
                "consola del mismo equipo, el intervalo entre dos envíos acota el tiempo que tuvo "
                "la segunda para leer y contestar los 19 ítems; si las respuestas se "
                "transcribieron desde papel, esos tiempos miden la transcripción.",
                "",
            ]
            if registro
            else []
        ),
        "## 2. Descriptivos y fiabilidad por dimensión",
        "",
        "| Dim | Nombre | Ítems | Media | SD | α |",
        "|---|---|---|---|---|---|",
    ]
    for d in dims:
        items = ",".join(str(i) for i in d["items"])  # type: ignore[union-attr]
        lines.append(
            f"| **{d['key'].upper()}** | {d['nombre']} | {items} | "
            f"{_fmt(d['media_agrupada'], 3)} | {_fmt(d['sd_agrupada'], 3)} | {_fmt(d['alfa'])} |"
        )

    lines += [
        "",
        "La media y la desviación se calculan agrupando todas las respuestas a los ítems de la "
        "dimensión, igual que `statsByDimension()` del frontend, para que la consola y este "
        "documento no reporten números distintos.",
        "",
        "## 3. Normalidad (Shapiro-Wilk sobre las diferencias)",
        "",
        f"Diferencia = puntuación del encuestado en la dimensión − {_fmt(result['neutral'], 1)} "
        "(valor neutral de la escala).",
        "",
        "| Dim | W | p | ¿Normalidad? |",
        "|---|---|---|---|",
    ]
    for d in dims:
        lines.append(
            f"| **{d['key'].upper()}** | {_fmt(d['shapiro_w'])} | {_fmt(d['shapiro_p'])} | "
            f"{_fmt(d['normalidad'])} |"
        )

    lines += [
        "",
        "## 4. Contraste de hipótesis",
        "",
        "**Prueba principal: Wilcoxon de rangos con signo**, fijada de antemano (n < 30). La t "
        "pareada se reporta como referencia, no decide.",
        "",
        "| Dim | n efectivo | W | p (Wilcoxon) | r = Z/√N | t | p (t) | d de Cohen |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for d in dims:
        lines.append(
            f"| **{d['key'].upper()}** | {_fmt(d['n_efectivo'])} | {_fmt(d['wilcoxon_w'], 1)} | "
            f"{_fmt(d['wilcoxon_p'])} | {_fmt(d['r_efecto'], 3)} | {_fmt(d['t'], 3)} | "
            f"{_fmt(d['t_p'])} | {_fmt(d['cohen_d'], 3)} |"
        )

    lines += [
        "",
        f"Nivel de significancia declarado: α = {_fmt(ALPHA_LEVEL, 2)}. Interpretación de r: "
        "0,10 pequeño · 0,30 mediano · 0,50 grande.",
        "",
        "## 5. Reproducir",
        "",
        "```bash",
        *(
            [f"python -m research.ml.survey_stats --simulated --date {date} --csv {source}"]
            if simulated
            else [
                "# exportar las respuestas reales (la API de la consola exige la cookie de sesión)",
                "curl -s -b 'atalaya_session=<token>' \\",
                "  'http://localhost:3000/api/survey?format=csv&source=real' \\",
                "  -o research/data/survey_responses.csv",
                "python -m research.ml.survey_stats --csv research/data/survey_responses.csv",
            ]
        ),
        "```",
        "",
    ]
    return "\n".join(lines)


def write_csv(result: dict[str, object], path: pathlib.Path) -> None:
    """Una fila por dimensión con todos los estadísticos, para adjuntar como anexo."""
    dims: list[dict[str, object]] = result["por_dimension"]  # type: ignore[assignment]
    columns = [
        "dimension",
        "nombre",
        "items",
        "n",
        "media_agrupada",
        "sd_agrupada",
        "alfa",
        "media_respondentes",
        "sd_respondentes",
        "media_diferencias",
        "shapiro_w",
        "shapiro_p",
        "normalidad",
        "n_efectivo",
        "wilcoxon_w",
        "wilcoxon_p",
        "wilcoxon_z",
        "r_efecto",
        "t",
        "t_p",
        "cohen_d",
    ]
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(columns)
        for d in dims:
            writer.writerow(
                [
                    d["key"],
                    d["nombre"],
                    " ".join(str(i) for i in d["items"]),  # type: ignore[union-attr]
                    d["n"],
                    d["media_agrupada"],
                    d["sd_agrupada"],
                    d["alfa"],
                    d["media"],
                    d["sd"],
                    d["media_diferencias"],
                    d["shapiro_w"],
                    d["shapiro_p"],
                    d["normalidad"],
                    d["n_efectivo"],
                    d["wilcoxon_w"],
                    d["wilcoxon_p"],
                    d["wilcoxon_z"],
                    d["r_efecto"],
                    d["t"],
                    d["t_p"],
                    d["cohen_d"],
                ]
            )


def main() -> None:
    parser = argparse.ArgumentParser(description="Análisis estadístico de la encuesta (D6).")
    parser.add_argument("--csv", required=True, help="CSV de /api/survey?format=csv")
    parser.add_argument(
        "--out-dir",
        default="research/docs/experiments",
        help="directorio de salida del markdown y su CSV",
    )
    parser.add_argument("--date", default=None, help="fecha del documento (AAAA-MM-DD)")
    parser.add_argument(
        "--neutral",
        type=float,
        default=NEUTRAL,
        help="valor neutral de la escala contra el que se contrasta",
    )
    parser.add_argument(
        "--simulated",
        action="store_true",
        help="analiza el piloto simulado: otro nombre de archivo y aviso de que no es medición",
    )
    args = parser.parse_args()

    n_sim = count_simulated(args.csv)
    if n_sim and not args.simulated:
        raise SystemExit(
            f"El CSV trae {n_sim} respuestas simuladas: el ISA oficial sale solo de respuestas "
            "reales. Exporta con source=real o usa --simulated para el informe del piloto."
        )

    responses = read_responses(args.csv)
    result = analyze(responses, args.neutral)
    date = args.date or dt.date.today().isoformat()

    out_dir = pathlib.Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = "encuesta-piloto-simulado-analisis" if args.simulated else "analisis-encuesta"
    md_path = out_dir / f"{date}-{stem}.md"
    csv_path = out_dir / f"{date}-{stem}.csv"

    registro = None if args.simulated else registration_summary(args.csv)
    md_path.write_text(
        render_markdown(
            result, source=args.csv, date=date, simulated=args.simulated, registro=registro
        ),
        encoding="utf-8",
    )
    write_csv(result, csv_path)

    print(f"[encuesta] n={result['n']}  ISA={result['isa']:.2f}%  alfa={result['alfa_global']}")
    print(f"[encuesta] -> {md_path}")
    print(f"[encuesta] -> {csv_path}")


if __name__ == "__main__":
    main()
