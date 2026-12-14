"""Drift natural del RBA y escenario de adaptación en runtime (D1 · D2).

Una pasada por el CSV: mide el AUPRC del modelo servido en ventanas de 1 M de filas —drift natural,
sin inducir nada— y extrae dos muestras de accesos, una de una época en que el modelo aún
acierta y otra en que ya no. Con ellas escribe `backend/app/data/adaptive_scenario.json` y reproduce
el escenario con el mismo loop de la API (`app.adaptive.scenario`), en un directorio temporal.

Uso (desde la raíz del repo, con el venv del backend; ~11 min por la lectura del CSV):
    python -m research.ml.adaptive.runtime_scenario
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import math
import pathlib
import sys
from typing import Any

REPO = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "backend"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.metrics import average_precision_score, roc_auc_score  # noqa: E402

from research.ml.data.features import build_features_frame, frame_to_matrix  # noqa: E402
from research.ml.data.load import BOOL_COLUMNS, COLUMN_RENAME  # noqa: E402
from research.ml.evaluate_served import ARTIFACT, load_bundle  # noqa: E402

CSV_PATH = REPO / "research" / "data" / "raw" / "rba" / "rba-dataset.csv"
SCENARIO_JSON = REPO / "backend" / "app" / "data" / "adaptive_scenario.json"
EXP = REPO / "research" / "docs" / "experiments"
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def _prepare(chunk: pd.DataFrame) -> pd.DataFrame:
    df = chunk.rename(columns=COLUMN_RENAME)
    df["login_timestamp"] = pd.to_datetime(df["login_timestamp"], errors="coerce", utc=True)
    for col in BOOL_COLUMNS:
        if col in df.columns:
            df[col] = df[col].astype("boolean")
    return build_features_frame(df)


def _span(ts: pd.Series) -> str:
    lo, hi = ts.min(), ts.max()
    if (lo.year, lo.month) == (hi.year, hi.month):
        return f"{lo.day}–{hi.day} {MESES[hi.month - 1]} {hi.year}"
    return f"{lo.day} {MESES[lo.month - 1]} – {hi.day} {MESES[hi.month - 1]} {hi.year}"


def _events(feats: pd.DataFrame, n: int, seed: int, phase: str) -> list[dict]:
    """Muestra de accesos con los campos del `LoginEvent`; el país habitual es el modal."""
    pool = feats[feats["country"].notna()]
    sample = pool.sample(n=min(n, len(pool)), random_state=seed).sort_values("login_timestamp")
    home = (
        feats[feats["user_id"].isin(sample["user_id"])]
        .groupby("user_id")["country"]
        .agg(lambda s: s.mode().iat[0] if not s.mode().empty else None)
    )
    out = []
    for k, row in enumerate(sample.itertuples(index=False)):
        rtt = float(row.rtt_ms)
        out.append(
            {
                "phase": phase,
                "time": row.login_timestamp.isoformat(),
                "label": 0 if pd.isna(row.is_attack_ip) else int(bool(row.is_attack_ip)),
                "event": {
                    "user_id": f"esc-{phase}-{k:04d}",
                    "ip_country": str(row.country),
                    "ip_asn": None if pd.isna(row.asn) else str(row.asn),
                    "account_home_country": home.get(row.user_id),
                    "is_new_device": bool(row.is_new_device),
                    "login_hour": int(row.login_hour),
                    "rtt_ms": None if math.isnan(rtt) else rtt,
                },
            }
        )
    return out


def _num(x: float, d: int = 4) -> str:
    return f"{x:.{d}f}".replace(".", ",")


def main() -> None:
    parser = argparse.ArgumentParser(description="Drift natural del RBA y escenario de runtime.")
    parser.add_argument("--csv", default=str(CSV_PATH))
    parser.add_argument("--chunk", type=int, default=1_000_000)
    parser.add_argument("--measure", default="2,5,9,14,20,26", help="ventanas a medir (índice)")
    parser.add_argument("--before", type=int, default=9, help="ventana en que el modelo acierta")
    parser.add_argument("--after", type=int, default=26, help="ventana con drift")
    parser.add_argument("--n", type=int, default=1500, help="accesos por época en el escenario")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out-json", default=str(SCENARIO_JSON))
    parser.add_argument("--out-dir", default=str(EXP))
    parser.add_argument("--date", default=None)
    args = parser.parse_args()

    date = args.date or dt.date.today().isoformat()
    measure = {int(i) for i in args.measure.split(",")}
    wanted = measure | {args.before, args.after}
    bundle = load_bundle(ARTIFACT)
    model, cols = bundle["model"], bundle["feature_cols"]

    rows: list[dict] = []
    samples: dict[str, list[dict]] = {}
    spans: dict[str, str] = {}
    for i, chunk in enumerate(pd.read_csv(args.csv, chunksize=args.chunk)):
        if i > max(wanted):
            break
        if i not in wanted:
            continue
        feats = _prepare(chunk)
        x, y = frame_to_matrix(feats, "is_attack_ip", impute=False, freq_maps=bundle["freq_series"])
        scores = model.predict_proba(x[cols])[:, 1]
        # un ASN ausente del entrenamiento se codifica con frecuencia 0
        unseen = x["asn_freq"] == 0
        row = {
            "ventana": i,
            "desde": f"{feats['login_timestamp'].min():%Y-%m-%d}",
            "hasta": f"{feats['login_timestamp'].max():%Y-%m-%d}",
            "prevalencia": float(y.mean()),
            "auprc": float(average_precision_score(y, scores)),
            "auc": float(roc_auc_score(y, scores)),
            "asn_no_vistos": float(unseen.mean()),
            "asn_no_vistos_ataques": float(unseen[y == 1].mean()),
        }
        rows.append(row)
        print(f"[ventana {i}] {row['desde']} -> {row['hasta']} AUPRC {row['auprc']:.4f}")
        for phase, idx in (("antes", args.before), ("despues", args.after)):
            if i == idx:
                samples[phase] = _events(feats, args.n, args.seed, phase)
                spans[phase] = _span(feats["login_timestamp"])

    by_idx = {r["ventana"]: r for r in rows}
    data = {
        "generated": date,
        "model_version": bundle["version"],
        "description": (
            f"Accesos del RBA: {spans['antes']}, cuando el modelo aún acierta "
            f"(AUPRC {_num(by_idx[args.before]['auprc'], 3)}), seguidos de {spans['despues']}, "
            f"con drift natural (AUPRC {_num(by_idx[args.after]['auprc'], 3)})."
        ),
        "before": spans["antes"],
        "after": spans["despues"],
        "events": samples["antes"] + samples["despues"],
    }
    out_json = pathlib.Path(args.out_json)
    out_json.write_text(json.dumps(data, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"[json] {len(data['events'])} accesos -> {out_json}", flush=True)

    from app.adaptive.scenario import run_scenario
    from app.services.scoring_service import load_scorer

    champion = load_scorer(ARTIFACT)
    # load_scorer cae a la heurística sin avisar: el escenario saldría con otras cifras
    if getattr(champion, "kind", None) != "model":
        raise SystemExit(f"{ARTIFACT} no cargó como modelo (scorer {champion.version})")
    result = run_scenario(champion, data)
    print(
        f"[escenario] detecciones {result.detections} · ciclos {len(result.cycles)} · "
        f"{result.seconds} s",
        flush=True,
    )

    out_dir = pathlib.Path(args.out_dir)
    with (out_dir / f"{date}-drift-natural-rba.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    command = (
        "python -m research.ml.adaptive.runtime_scenario "
        f"--measure {args.measure} --before {args.before} --after {args.after} "
        f"--n {args.n} --seed {args.seed}"
    )
    (out_dir / f"{date}-drift-natural-rba.md").write_text(
        _drift_md(rows, date, command, bundle["version"]), encoding="utf-8"
    )
    (out_dir / f"{date}-escenario-adaptacion-rba.md").write_text(
        _scenario_md(result, data, date, command), encoding="utf-8"
    )
    print(f"[doc] -> {out_dir}", flush=True)


def _drift_md(rows: list[dict], date: str, command: str, version: str) -> str:
    peak = max(r["auprc"] for r in rows)
    last = rows[-1]
    lines = [
        "# Drift natural en el RBA: el modelo servido se degrada con el tiempo",
        "",
        f"**Fecha de medición:** {date}",
        "**Dimensión:** D1 · Monitoreo de concept drift (y D3 por ventana temporal)",
        f"**Artefacto:** `{version}` (entrenado con los accesos de febrero de 2020)",
        "**Comando:**",
        "",
        "```bash",
        command,
        "```",
        "",
        "D1 y D4 se midieron con drift **inducido** sobre el generador sintético, porque el RBA no "
        "trae el punto de quiebre marcado. Esta medición no induce nada: puntúa ventanas de 1 M de "
        "accesos del propio RBA, repartidas a lo largo del año, con el modelo servido tal cual.",
        "",
        "| Ventana | Desde | Hasta | Prevalencia de ataque | AUPRC | AUC-ROC "
        "| ASN no vistos en train | … entre los ataques |",
        "|---|---|---|---|---|---|---|---|",
        *[
            f"| {r['ventana']} | {r['desde']} | {r['hasta']} | "
            f"{_num(r['prevalencia'] * 100, 2)} % | {_num(r['auprc'])} | {_num(r['auc'])} | "
            f"{_num(r['asn_no_vistos'] * 100, 1)} % | "
            f"{_num(r['asn_no_vistos_ataques'] * 100, 1)} % |"
            for r in rows
        ],
        "",
        f"La prevalencia se mantiene estable y el AUPRC cae de {_num(peak, 3)} a "
        f"{_num(last['auprc'], 3)} en {last['desde'][:7]}: el modelo pierde capacidad de separar "
        "los ataques sin que cambie cuántos hay. Los ASN que no existían en el entrenamiento "
        f"llegan al {_num(last['asn_no_vistos'] * 100, 1)} % de los accesos "
        f"({_num(last['asn_no_vistos_ataques'] * 100, 1)} % de los ataques): "
        + (
            "la novedad explica una parte menor; el grueso apunta a que las mismas señales dejan "
            "de indicar ataque (drift de concepto). "
            if last["asn_no_vistos"] < 0.10
            else "una parte importante de la caída viene de categorías nuevas. "
        )
        + "Es la situación para la que existe el loop adaptativo, medida sin inducir nada. La "
        "ventana de febrero de 2020 no se incluye porque contiene el tramo de entrenamiento.",
        "",
    ]
    return "\n".join(lines)


def _signed(x: float) -> str:
    return ("+" if x >= 0 else "−") + _num(abs(x), 3)


def _reading(result: Any) -> list[str]:
    """Lectura de la promoción calculada con las cifras: margen, datos de entrenamiento y efecto."""
    from app.adaptive.retrainer import HOLDOUT_FRACTION
    from app.config import get_settings

    promoted = [c for c in result.cycles if c.status == "promoted"]
    if not promoted:
        return ["Ningún retador superó al campeón: el escenario termina con el modelo original."]
    first, cmp = promoted[0], result.after_promotion
    split = int((first.event + 1) * (1 - HOLDOUT_FRACTION))
    lines = [
        f"El primer retador ganó el gate por {_signed(first.challenger_auc - first.champion_auc)} "
        "de AUC sobre el 30 % más reciente del feedback; el gate estricto no exige margen. Al "
        f"promover, su tramo de entrenamiento tenía {max(0, split - result.change_at)} accesos "
        "posteriores al cambio de época.",
        "",
    ]
    if cmp is not None:
        auc = f"el AUC ({_signed(cmp.auc_adapted - cmp.auc_champion)})"
        auprc = f"el AUPRC ({_signed(cmp.auprc_adapted - cmp.auprc_champion)})"
        verdict = {
            (True, True): f"mejora {auc} y {auprc}",
            (True, False): f"mejora {auc} pero no {auprc}",
            (False, True): f"no mejora {auc} pero sí {auprc}",
            (False, False): f"no mejora ni {auc} ni {auprc}",
        }[(cmp.auc_adapted > cmp.auc_champion, cmp.auprc_adapted > cmp.auprc_champion)]
        lines += [
            "Desde la promoción, el campeón original sigue puntuando en la sombra los mismos "
            f"{cmp.n_events} accesos ({cmp.n_attacks} ataques): el modelo adaptado {verdict}.",
            "",
        ]
    lines += [
        "El error medio baja tras la promoción también porque el retador, entrenado sin "
        "`scale_pos_weight`, sale calibrado a la prevalencia: la mejora se juzga con AUPRC y AUC "
        "sobre los mismos accesos, no con el error. El Tad de la tabla es tiempo de cómputo de la "
        "reproducción; en operación lo domina el ritmo de etiquetado (un ciclo cada "
        f"{get_settings().retrain_min_samples} etiquetas).",
        "",
    ]
    return lines


def _scenario_md(result: Any, data: dict, date: str, command: str) -> str:
    def fmt(value: float | None, digits: int = 4, unit: str = "") -> str:
        return "—" if value is None else _num(value, digits) + unit

    cycles = [
        f"| {c.event} | {c.status} | {fmt(c.champion_auc)} | {fmt(c.challenger_auc)} | "
        f"{fmt(c.adaptation_seconds, 2, ' s')} |"
        for c in result.cycles
    ]
    promoted = [c for c in result.cycles if c.status == "promoted"]
    tried = [c for c in result.cycles if c.status != "not_enough_data"]
    first = result.detections[0] if result.detections else None
    tpm = fmt(len(promoted) / len(tried) * 100, 1, " %") if tried else "—"
    cmp = result.after_promotion
    lines = [
        "# Escenario de adaptación en runtime con drift natural del RBA",
        "",
        f"**Fecha de medición:** {date}",
        "**Dimensión:** D1 · detección (ADWIN) y D2 · reentrenamiento (TPM, Tad), en aislado",
        "**Comando:**",
        "",
        "```bash",
        command,
        "```",
        "",
        data["description"],
        "",
        "Cada acceso entra al loop como si un analista lo hubiera etiquetado con su valor real "
        "(`is_attack_ip`). Es **el mismo código de la API** (`AdaptiveLoop`, ADWIN, "
        "champion-challenger con gate estricto) en un directorio temporal: una promoción no toca "
        "el modelo servido. La consola lo ejecuta desde el panel «Adaptación en runtime».",
        "",
        "| Concepto | Valor |",
        "|---|---|",
        f"| Accesos reproducidos | {result.n_events} ({result.change_at} antes del cambio) |",
        f"| Error medio del campeón antes del cambio | {_num(result.error_before)} |",
        f"| Error medio del campeón después del cambio | {_num(result.error_after)} |",
        (
            f"| Error medio tras la primera promoción | {_num(result.error_adapted)} |"
            if result.error_adapted is not None
            else "| Error medio tras la primera promoción | sin promoción |"
        ),
        *(
            [
                f"| AUPRC tras la promoción ({cmp.n_events} accesos, {cmp.n_attacks} ataques) "
                f"| campeón {_num(cmp.auprc_champion)} · adaptado {_num(cmp.auprc_adapted)} |",
                f"| AUC-ROC tras la promoción | campeón {_num(cmp.auc_champion)} · "
                f"adaptado {_num(cmp.auc_adapted)} |",
            ]
            if cmp is not None
            else []
        ),
        (
            f"| Primera detección de ADWIN | evento {first} "
            f"({first - result.change_at:+d} respecto del cambio) |"
            if first is not None
            else "| Primera detección de ADWIN | ninguna |"
        ),
        f"| Ciclos champion-challenger | {len(tried)} con retador · {len(promoted)} "
        f"{'promovido' if len(promoted) == 1 else 'promovidos'} |",
        f"| TPM del escenario | {tpm} |",
        f"| Modelo final | `{result.final_version}` |",
        f"| Duración de la reproducción | {_num(result.seconds, 1)} s |",
        "",
        "| Evento | Veredicto | AUC campeón | AUC retador | Tad |",
        "|---|---|---|---|---|",
        *(cycles or ["| — | sin ciclos | — | — | — |"]),
        "",
        *_reading(result),
        "Estas cifras describen el escenario de demostración. Las de D2 que cita la tesis siguen "
        "siendo las de `2026-08-17-loop-runtime-promocion-rechazo.md`.",
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
