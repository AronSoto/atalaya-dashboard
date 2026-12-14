"""Evidencia para las observaciones del jurado (pre-sustentación, 06/11/2026).

Tres mediciones de solo lectura. No entrena el modelo servido, no cambia la regla del gate ni
escribe en `backend/`:

- `etiquetas` (obs. 1): positivos de `is_attack_ip` y de `is_account_takeover`, y su tabla
  cruzada, en los mismos tramos que usan `train.py` (D3, 300 000 eventos) y `export_model.py` /
  `evaluate_served.py` (modelo servido, 1 000 000). Usa el mismo camino de datos: `load_rba` →
  `build_features_frame` (ordena por tiempo) → `frame_to_matrix` → `temporal_split`.
- `gate` (obs. 2): reproduce el escenario con drift natural (`app.adaptive.scenario.run_scenario`)
  y, en cada veredicto champion-challenger, registra el tramo de entrenamiento, el holdout y el
  AUPRC de ambos modelos sobre ese holdout. Envuelve `run_retrain` y la fábrica del retador en
  memoria, sin tocar la regla: el veredicto lo sigue decidiendo `retrainer.py`.
- `encuesta` (obs. 4): ISA del bloque D6 (ítems 14 a 19) e intervalo de Feldt de cada alfa.

Uso (desde la raíz del repo, con el venv del backend):
    python -m research.ml.observaciones_jurado etiquetas
    python -m research.ml.observaciones_jurado gate   # backend/app/data/adaptive_scenario.json
    python -m research.ml.observaciones_jurado encuesta --csv research/data/survey_responses.csv
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import pathlib
import sys
from typing import Any

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "backend"))

CSV_RBA = REPO / "research" / "data" / "raw" / "rba" / "rba-dataset.csv"
SCENARIO = REPO / "backend" / "app" / "data" / "adaptive_scenario.json"
SURVEY = REPO / "research" / "data" / "survey_responses.csv"
EXP = REPO / "research" / "docs" / "experiments"
STEM = "observaciones-jurado"
LABELS = ("is_attack_ip", "is_account_takeover")
# corte 80/20 de train.py:38 (TEST_SIZE) y export_model.py:95 / evaluate_served.py:569
TEST_SIZE = 0.2


def _write_csv(rows: list[dict[str, Any]], path: pathlib.Path) -> None:
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"[csv] -> {path}", flush=True)


# --------------------------------------------------------------------------- obs. 1


def count_labels(csv_path: pathlib.Path, nrows: int) -> list[dict[str, Any]]:
    """Conteos por tramo (train, test, total) en el orden temporal que usa el código."""
    from research.ml.data.features import build_features_frame, frame_to_matrix
    from research.ml.data.load import load_rba
    from research.ml.data.preprocess import temporal_split

    df = load_rba(csv_path, nrows=nrows)
    feats = build_features_frame(df)
    ys = {}
    nan = {}
    for label in LABELS:
        # mismo tratamiento que el código: NaN de la etiqueta -> 0 (features.py:138)
        x, y = frame_to_matrix(feats, label, impute=False)
        _, _, y_tr, y_te = temporal_split(x, y, test_size=TEST_SIZE)
        ys[label] = {"train": y_tr, "test": y_te, "total": y}
        raw = feats[label]
        cut = len(y_tr)
        nan[label] = {
            "train": int(raw.iloc[:cut].isna().sum()),
            "test": int(raw.iloc[cut:].isna().sum()),
            "total": int(raw.isna().sum()),
        }

    rows = []
    for part in ("train", "test", "total"):
        ip = ys["is_attack_ip"][part].to_numpy()
        ato = ys["is_account_takeover"][part].to_numpy()
        rows.append(
            {
                "nrows": nrows,
                "tramo": part,
                "eventos": len(ip),
                "is_attack_ip_pos": int(ip.sum()),
                "is_account_takeover_pos": int(ato.sum()),
                "ato1_ip1": int(((ato == 1) & (ip == 1)).sum()),
                "ato1_ip0": int(((ato == 1) & (ip == 0)).sum()),
                "ato0_ip1": int(((ato == 0) & (ip == 1)).sum()),
                "ato0_ip0": int(((ato == 0) & (ip == 0)).sum()),
                "is_attack_ip_nan": nan["is_attack_ip"][part],
                "is_account_takeover_nan": nan["is_account_takeover"][part],
            }
        )
    return rows


def cmd_etiquetas(args: argparse.Namespace) -> None:
    rows: list[dict[str, Any]] = []
    for nrows in (int(n) for n in args.nrows.split(",")):
        print(f"[etiquetas] cargando {nrows:,} filas…", flush=True)
        part = count_labels(pathlib.Path(args.csv), nrows)
        for r in part:
            print(
                f"  {r['tramo']:5s} n={r['eventos']:>9,} attack_ip={r['is_attack_ip_pos']:>7,} "
                f"ato={r['is_account_takeover_pos']:>3} ato&ip={r['ato1_ip1']} "
                f"ato&!ip={r['ato1_ip0']} nan_ip={r['is_attack_ip_nan']} "
                f"nan_ato={r['is_account_takeover_nan']}",
                flush=True,
            )
        rows += part
    _write_csv(rows, pathlib.Path(args.out_dir) / f"{args.date}-{STEM}-etiquetas.csv")


# --------------------------------------------------------------------------- obs. 2


def audit_gate(data: dict[str, Any]) -> dict[str, Any]:
    """Corre `run_scenario` tal cual y registra, en cada ciclo, lo que el gate no reporta."""
    import numpy as np
    from app.adaptive import retrainer, service
    from app.adaptive import scenario as sc
    from app.schemas.scoring import LoginEvent
    from app.services.features import FEATURE_ORDER, event_to_features
    from app.services.scoring_service import load_scorer
    from sklearn.metrics import average_precision_score, roc_auc_score
    from xgboost import XGBClassifier

    from research.ml.evaluate_served import ARTIFACT

    champion = load_scorer(ARTIFACT)
    if getattr(champion, "kind", None) != "model":
        raise SystemExit(f"El artefacto no cargó como modelo (scorer {champion.version})")

    phases = [item["phase"] for item in data["events"]]
    change_at = phases.index("despues")

    fitted: list[Any] = []

    def recording_xgb(*a: Any, **kw: Any) -> Any:
        # el mismo XGBClassifier con los mismos argumentos; solo se guarda la referencia
        model = XGBClassifier(*a, **kw)
        fitted.append(model)
        return model

    original = retrainer.run_retrain
    cycles: list[dict[str, Any]] = []

    def audited(store: Any, champ: Any, alerted_at: Any = None, **kw: Any) -> Any:
        before = len(fitted)
        result = original(store, champ, alerted_at, **kw)
        records = store.read_all()
        n = len(records)
        row: dict[str, Any] = {"evento": n - 1, "veredicto": result.status, "n_feedback": n}
        if len(fitted) == before:  # sin retador: not_enough_data
            cycles.append(row)
            return result
        challenger = fitted[-1]
        # mismo split, mismo vector y mismas puntuaciones que retrainer.py:51-72
        events = [LoginEvent(**r["event"]) for r in records]
        labels = np.array([r["label"] for r in records], dtype=float)
        split = int(n * (1 - retrainer.HOLDOUT_FRACTION))
        cols = list(getattr(champ, "feature_cols", FEATURE_ORDER))
        freq_maps = getattr(champ, "freq_maps", None)
        matrix = np.array(
            [[event_to_features(e, freq_maps)[c] for c in cols] for e in events], dtype=float
        )
        y_hold = labels[split:]
        champ_scores = [champ.score(e).risk_score for e in events[split:]]
        chall_scores = challenger.predict_proba(matrix[split:])[:, 1]
        auc_champ = float(roc_auc_score(y_hold, champ_scores))
        auc_chall = float(roc_auc_score(y_hold, chall_scores))
        same = (round(auc_champ, 4), round(auc_chall, 4)) == (
            result.champion_auc,
            result.challenger_auc,
        )
        if not same:
            raise SystemExit("La auditoría no reproduce el AUC que decidió el gate")
        hold_from = max(split, change_at)
        row.update(
            {
                "campeon": champ.version,
                "train_desde": 0,
                "train_hasta": split - 1,
                "train_n": split,
                "train_post_cambio": max(0, split - change_at),
                "train_ataques": int(labels[:split].sum()),
                "train_ataques_post_cambio": int(labels[change_at:split].sum())
                if split > change_at
                else 0,
                "holdout_desde": split,
                "holdout_hasta": n - 1,
                "holdout_n": n - split,
                "holdout_post_cambio": n - hold_from,
                "holdout_ataques": int(y_hold.sum()),
                "holdout_ataques_post_cambio": int(labels[hold_from:].sum()),
                "auc_campeon": round(auc_champ, 4),
                "auc_retador": round(auc_chall, 4),
                "auprc_campeon": round(float(average_precision_score(y_hold, champ_scores)), 4),
                "auprc_retador": round(float(average_precision_score(y_hold, chall_scores)), 4),
            }
        )
        cycles.append(row)
        return result

    # la fábrica del retador y run_retrain se envuelven solo en este proceso
    retrainer.XGBClassifier = recording_xgb
    service.run_retrain = audited
    try:
        result = sc.run_scenario(champion, data)
    finally:
        retrainer.XGBClassifier = XGBClassifier
        service.run_retrain = original

    # obs. 2.3: el campeón servido, antes de cualquier promoción, por época
    epochs = []
    for name, lo, hi in (("antes", 0, change_at), ("despues", change_at, len(phases))):
        items = data["events"][lo:hi]
        y = [int(it["label"]) for it in items]
        s = [champion.score(LoginEvent(**it["event"])).risk_score for it in items]
        epochs.append(
            {
                "epoca": name,
                "desde": lo,
                "hasta": hi - 1,
                "accesos": len(items),
                "ataques": sum(y),
                "auprc_campeon": round(float(average_precision_score(y, s)), 4),
                "auc_campeon": round(float(roc_auc_score(y, s)), 4),
            }
        )
    return {
        "champion": champion.version,
        "change_at": change_at,
        "result": result,
        "cycles": cycles,
        "epochs": epochs,
    }


def cmd_gate(args: argparse.Namespace) -> None:
    data = json.loads(pathlib.Path(args.scenario).read_text(encoding="utf-8"))
    out = audit_gate(data)
    res, cmp = out["result"], out["result"].after_promotion
    print(f"[escenario] campeón {out['champion']} · cambio en {out['change_at']}", flush=True)
    print(f"[escenario] detecciones {res.detections}", flush=True)
    for c in res.cycles:
        print(f"[ciclo] {c.event} {c.status} {c.champion_auc} {c.challenger_auc}", flush=True)
    if cmp is not None:
        print(
            f"[tras promoción] {cmp.n_events} accesos · {cmp.n_attacks} ataques · AUC "
            f"{cmp.auc_champion} -> {cmp.auc_adapted} · AUPRC {cmp.auprc_champion} -> "
            f"{cmp.auprc_adapted}",
            flush=True,
        )
    for c in out["cycles"]:
        print(f"[gate] {c}", flush=True)
    pre = out["epochs"][0]["auprc_campeon"]
    for e in out["epochs"]:
        print(f"[época] {e}", flush=True)
    target = 0.95 * pre
    print(f"[objetivo 95 %] 0,95 × {pre} = {target:.4f}", flush=True)
    if cmp is not None:
        print(f"[adaptado tras promoción] AUPRC {cmp.auprc_adapted} ≥ objetivo: "
              f"{'sí' if cmp.auprc_adapted >= target else 'no'}", flush=True)

    out_dir = pathlib.Path(args.out_dir)
    _write_csv(out["cycles"], out_dir / f"{args.date}-{STEM}-gate.csv")
    epochs = [
        *out["epochs"],
        *(
            [
                {
                    "epoca": "tras_promocion_campeon",
                    "desde": res.n_events - cmp.n_events,
                    "hasta": res.n_events - 1,
                    "accesos": cmp.n_events,
                    "ataques": cmp.n_attacks,
                    "auprc_campeon": cmp.auprc_champion,
                    "auc_campeon": cmp.auc_champion,
                },
                {
                    "epoca": "tras_promocion_adaptado",
                    "desde": res.n_events - cmp.n_events,
                    "hasta": res.n_events - 1,
                    "accesos": cmp.n_events,
                    "ataques": cmp.n_attacks,
                    "auprc_campeon": cmp.auprc_adapted,
                    "auc_campeon": cmp.auc_adapted,
                },
            ]
            if cmp is not None
            else []
        ),
    ]
    _write_csv(epochs, out_dir / f"{args.date}-{STEM}-epocas.csv")


# --------------------------------------------------------------------------- obs. 4


def cmd_encuesta(args: argparse.Namespace) -> None:
    from research.ml import survey_stats as ss

    responses = ss.read_responses(args.csv)
    n = len(responses)
    rows = []
    blocks = [("global", "19 ítems", list(range(1, ss.N_ITEMS + 1)))] + [
        (key, name, items) for key, name, items in ss.DIMENSIONS
    ]
    for key, name, items in blocks:
        sub = ss.subset(responses, items)
        total = sum(sum(r) for r in sub)
        isa = total / (n * len(items) * ss.MAX_SCORE) * 100
        alpha = ss.cronbach_alpha(sub)
        lo, hi = ss.feldt_ci(alpha, n, len(items)) if alpha is not None else (None, None)
        rows.append(
            {
                "bloque": key,
                "nombre": name,
                "items": f"{items[0]}-{items[-1]}",
                "k": len(items),
                "n": n,
                "suma_xi": total,
                "isa_pct": round(isa, 2),
                "alfa": None if alpha is None else round(alpha, 4),
                "feldt_ic95_inf": None if lo is None else round(lo, 4),
                "feldt_ic95_sup": None if hi is None else round(hi, 4),
            }
        )
        print(f"[encuesta] {rows[-1]}", flush=True)
    _write_csv(rows, pathlib.Path(args.out_dir) / f"{args.date}-{STEM}-encuesta.csv")


# --------------------------------------------------------------------------- D3 (reproducibilidad)

MLRUNS = REPO / "research" / "docs" / "experiments" / "mlruns_summary.csv"
# Corridas originales del 2026-08-15 en el extracto versionado de MLflow, por vector de frecuencia.
D3_RUNS = {
    "country,asn": "2026-08-15T14:55:23+00:00",  # 8 features: el D3 oficial (0,4846)
    "country,device_type,browser,os,asn": "2026-08-15T14:09:09+00:00",  # 11: la cota (0,4868)
}


def _parse(value: str) -> Any:
    for cast in (int, float):
        try:
            return cast(value)
        except ValueError:
            pass
    return value


def _original_run(start_time: str) -> dict[str, str]:
    with MLRUNS.open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if row["experiment_name"] == "ato-detection" and row["start_time"] == start_time:
                return row
    raise SystemExit(f"No está la corrida {start_time} en {MLRUNS}")


def cmd_d3(args: argparse.Namespace) -> None:
    """Reentrena XGBoost con los hiperparámetros originales: aísla el efecto de Optuna."""
    from research.ml.data.features import build_features_frame, frame_to_matrix, frequency_maps
    from research.ml.data.load import load_rba
    from research.ml.data.preprocess import prepare_dataset
    from research.ml.models.baseline_xgb import evaluate_xgb, train_xgb

    feats = build_features_frame(load_rba(args.csv, nrows=300_000))
    cut = int(len(feats) * (1 - TEST_SIZE))
    rows = []
    for cols, start in D3_RUNS.items():
        run = _original_run(start)
        params = {
            k.removeprefix("param."): _parse(v)
            for k, v in run.items()
            if k.startswith("param.") and v and k != "param.model"
        }
        maps = frequency_maps(feats.iloc[:cut], tuple(cols.split(",")))
        x, y = frame_to_matrix(feats, "is_attack_ip", impute=False, freq_maps=maps)
        data = prepare_dataset(x, y, test_size=TEST_SIZE, use_smote=True)
        model = train_xgb(data.x_train, data.y_train, **params)
        got = evaluate_xgb(model, data.x_test, data.y_test)
        for metric in ("auprc", "auc_roc", "recall_at_fpr_1pct"):
            official = float(run[f"metric.{metric}"])
            rows.append(
                {
                    "freq_cols": cols,
                    "features": x.shape[1],
                    "corrida_original": start,
                    "metrica": metric,
                    "publicado": official,
                    "reproducido": float(got[metric]),
                    "identico": float(got[metric]) == official,
                }
            )
            print(f"[d3] {rows[-1]}", flush=True)
    _write_csv(rows, pathlib.Path(args.out_dir) / f"{args.date}-{STEM}-d3.csv")


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Evidencia para las observaciones del jurado.")
    parser.add_argument("--out-dir", default=str(EXP))
    parser.add_argument("--date", default=dt.date.today().isoformat())
    sub = parser.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("etiquetas", help="obs. 1: conteo de etiquetas por tramo")
    p1.add_argument("--csv", default=str(CSV_RBA))
    p1.add_argument("--nrows", default="300000,1000000")
    p1.set_defaults(func=cmd_etiquetas)

    p2 = sub.add_parser("gate", help="obs. 2: AUPRC al lado del AUC que decide el gate")
    p2.add_argument("--scenario", default=str(SCENARIO))
    p2.set_defaults(func=cmd_gate)

    p4 = sub.add_parser("encuesta", help="obs. 4: ISA de cada bloque e IC de Feldt")
    p4.add_argument("--csv", default=str(SURVEY))
    p4.set_defaults(func=cmd_encuesta)

    p5 = sub.add_parser("d3", help="D3: reentrena con los hiperparámetros originales")
    p5.add_argument("--csv", default=str(CSV_RBA))
    p5.set_defaults(func=cmd_d3)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
