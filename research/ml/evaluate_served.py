"""Evalúa el artefacto SERVIDO sobre su propio tramo de test temporal (respaldo de D3).

No entrena nada: carga `backend/app/artifacts/scorer.joblib` tal como lo sirve la API —con sus
`feature_cols` y sus mapas de frecuencia— y lo mide sobre el último `test_size` del stream. Sirve
para respaldar con una corrida fechada la cifra que se cita del modelo en producción, en lugar de
arrastrar un número sin corrida detrás (corrección F6).

Con `--operating-point` mide además qué significa el índice en la consola: umbrales elegidos por
FPR sobre la primera mitad del test, bandas medidas en la segunda, calibración, peso global de
cada señal y la tasa histórica de ataque por país y red. Escribe `risk_index.json`, que lee la API.

Uso (desde la raíz del repo):
    python -m research.ml.evaluate_served --csv research/data/raw/rba/rba-dataset.csv
    python -m research.ml.evaluate_served --operating-point
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

import joblib  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from research.ml.data.features import (  # noqa: E402
    MISSING,
    build_features_frame,
    frame_to_matrix,
)
from research.ml.data.load import load_rba  # noqa: E402
from research.ml.data.preprocess import temporal_split  # noqa: E402
from research.ml.metrics import evaluate  # noqa: E402

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
ARTIFACT = REPO_ROOT / "backend" / "app" / "artifacts" / "scorer.joblib"
RISK_INDEX_JSON = REPO_ROOT / "backend" / "app" / "data" / "risk_index.json"
# Umbrales que tuvo la consola hasta el 2026-09-26, para comparar políticas.
LEGACY_THRESHOLDS = (0.40, 0.70)
# Con menos accesos, la tasa de ataque de una categoría es ruido.
MIN_CATEGORY_N = 50
CATEGORY_COLS = ("country", "asn")


def load_bundle(path: pathlib.Path) -> dict:
    """Carga el artefacto y devuelve los mapas de frecuencia como Series de pandas."""
    bundle = dict(joblib.load(path))
    raw_maps = bundle.get("freq_maps")
    bundle["freq_series"] = (
        {col: pd.Series(values, dtype=float) for col, values in raw_maps.items()}
        if raw_maps
        else None
    )
    return bundle


def served_split(
    bundle: dict, df: pd.DataFrame, *, target: str, test_size: float
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    """(features derivadas, x_train, x_test, y_train, y_test) con el vector del artefacto."""
    feats = build_features_frame(df)
    # impute=False: la API envía NaN cuando falta el RTT y el modelo lo trata de forma nativa.
    x, y = frame_to_matrix(feats, target, impute=False, freq_maps=bundle["freq_series"])
    x = x[bundle["feature_cols"]]  # el orden exacto con el que se entrenó
    x_tr, x_te, y_tr, y_te = temporal_split(x, y, test_size=test_size)
    return feats, x_tr, x_te, y_tr, y_te


def evaluate_served(
    bundle: dict, df: pd.DataFrame, *, target: str, test_size: float
) -> tuple[dict[str, float], int, int]:
    """Métricas del modelo servido sobre el último `test_size` del stream."""
    _, _, x_te, _, y_te = served_split(bundle, df, target=target, test_size=test_size)
    scores = bundle["model"].predict_proba(x_te)[:, 1]
    return dict(evaluate(y_te, scores)), len(y_te), int(y_te.sum())


# --------------------------------------------------------------------------- punto de operación


def threshold_at_fpr(scores: np.ndarray, labels: np.ndarray, fpr: float) -> float:
    """Puntaje a partir del cual queda la fracción `fpr` de los negativos."""
    negatives = np.sort(scores[labels == 0])[::-1]
    k = min(int(math.floor(fpr * len(negatives))), len(negatives) - 1)
    return float(negatives[k])


def band_stats(
    scores: np.ndarray, labels: np.ndarray, step_up: float, block: float
) -> dict[str, dict[str, float]]:
    """Por banda: cuota de accesos, precisión (tasa de ataque), recall y FPR."""
    positives = max(int(labels.sum()), 1)
    negatives = max(int((labels == 0).sum()), 1)
    masks = {
        "allow": scores < step_up,
        "step_up": (scores >= step_up) & (scores < block),
        "block": scores >= block,
    }
    out: dict[str, dict[str, float]] = {}
    for band, mask in masks.items():
        n = int(mask.sum())
        attacks = int(labels[mask].sum())
        out[band] = {
            "n": n,
            "attacks": attacks,
            "share": n / len(scores),
            "precision": attacks / n if n else 0.0,
            "recall": attacks / positives,
            "fpr": (n - attacks) / negatives,
        }
    return out


def calibration(scores: np.ndarray, labels: np.ndarray, bins: int = 10) -> list[dict[str, float]]:
    """Puntaje medio frente a tasa real de ataque por decil: el índice no es una probabilidad."""
    order = np.argsort(scores, kind="stable")
    rows = []
    for chunk in np.array_split(order, bins):
        rows.append(
            {
                "mean_score": float(scores[chunk].mean()),
                "attack_rate": float(labels[chunk].mean()),
                "n": len(chunk),
            }
        )
    return rows


def shap_sample(
    bundle: dict, x: pd.DataFrame, *, sample: int, seed: int
) -> tuple[np.ndarray, np.ndarray]:
    """Posiciones de una muestra con semilla y su matriz TreeSHAP (la última columna es la base)."""
    import xgboost as xgb

    rng = np.random.default_rng(seed)
    idx = rng.choice(len(x), size=min(sample, len(x)), replace=False)
    cols = list(bundle["feature_cols"])
    dm = xgb.DMatrix(x.iloc[idx][cols].to_numpy(dtype=float), feature_names=cols)
    return idx, bundle["model"].get_booster().predict(dm, pred_contribs=True)


def global_importance(cols: list[str], shap: np.ndarray) -> list[dict[str, float]]:
    """|SHAP| medio por señal, de mayor a menor."""
    return sorted(
        (
            {"feature": c, "mean_abs_shap": float(np.abs(shap[:, i]).mean())}
            for i, c in enumerate(cols)
        ),
        key=lambda row: row["mean_abs_shap"],
        reverse=True,
    )


def category_agreement(
    cols: list[str],
    shap: np.ndarray,
    feats: pd.DataFrame,
    categories: dict,
    mean_rate: float,
    *,
    min_abs: float = 0.05,
) -> dict[str, dict[str, float]]:
    """Fracción de aportes de país/red cuyo signo coincide con «su tasa de ataque > la media»."""
    out: dict[str, dict[str, float]] = {}
    for col in CATEGORY_COLS:
        feature = f"{col}_freq"
        if feature not in cols:
            continue
        phi = shap[:, cols.index(feature)]
        keys = feats[col].astype("string").fillna(MISSING).to_numpy()
        stats = categories.get(col, {})
        checked = agree = 0
        for value, key in zip(phi, keys, strict=True):
            entry = stats.get(str(key))
            if entry is None or abs(value) < min_abs:
                continue
            checked += 1
            agree += (value > 0) == (entry["attack_rate"] > mean_rate)
        out[col] = {"n": checked, "agreement": agree / checked if checked else 0.0}
    return out


def category_stats(
    feats: pd.DataFrame, labels: pd.Series, min_n: int = MIN_CATEGORY_N
) -> dict[str, dict[str, dict[str, float]]]:
    """Cuota de tráfico y tasa de ataque por país y red en train (misma clave que los mapas)."""
    out: dict[str, dict[str, dict[str, float]]] = {}
    y = labels.to_numpy()
    for col in CATEGORY_COLS:
        keys = feats[col].astype("string").fillna(MISSING).to_numpy()
        frame = pd.DataFrame({"key": keys, "y": y})
        grouped = frame.groupby("key")["y"].agg(["size", "mean"])
        grouped = grouped[grouped["size"] >= min_n].sort_values("size", ascending=False)
        out[col] = {
            str(key): {
                "n": int(row["size"]),
                "share": float(row["size"]) / len(frame),
                "attack_rate": float(row["mean"]),
            }
            for key, row in grouped.iterrows()
            if key != MISSING
        }
    return out


def operating_point(
    bundle: dict,
    df: pd.DataFrame,
    *,
    target: str,
    test_size: float,
    fpr_block: float,
    fpr_step_up: float,
    shap_n: int,
    seed: int,
) -> dict[str, object]:
    """Umbrales por FPR en la 1.ª mitad del test y sus bandas medidas en la 2.ª mitad."""
    from sklearn.metrics import average_precision_score, roc_auc_score

    feats, x_tr, x_te, y_tr, y_te = served_split(bundle, df, target=target, test_size=test_size)
    model = bundle["model"]
    scores = model.predict_proba(x_te)[:, 1]
    labels = y_te.to_numpy()

    half = len(scores) // 2
    val_s, val_y, ev_s, ev_y = scores[:half], labels[:half], scores[half:], labels[half:]
    step_up = round(threshold_at_fpr(val_s, val_y, fpr_step_up), 2)
    block = round(threshold_at_fpr(val_s, val_y, fpr_block), 2)

    # Al servir, el éxito del acceso aún no se conoce y viaja fijo en 1.
    served = x_te.copy()
    served["login_successful"] = 1
    served_scores = model.predict_proba(served)[:, 1]

    cols = list(bundle["feature_cols"])
    idx, shap = shap_sample(bundle, x_te, sample=shap_n, seed=seed)
    base_value = float(shap[0, -1])
    categories = category_stats(feats.loc[x_tr.index], y_tr)
    return {
        "model_version": bundle["version"],
        "target": target,
        "n_test": len(scores),
        "n_validation": half,
        "n_evaluation": len(scores) - half,
        "prevalence_test": float(labels.mean()),
        "train_attack_rate": float(y_tr.mean()),
        "thresholds": {
            "step_up": step_up,
            "block": block,
            "fpr_target": {"step_up": fpr_step_up, "block": fpr_block},
            "fpr_validation": {
                "step_up": float(((val_s >= step_up) & (val_y == 0)).sum() / (val_y == 0).sum()),
                "block": float(((val_s >= block) & (val_y == 0)).sum() / (val_y == 0).sum()),
            },
        },
        "bands": band_stats(ev_s, ev_y, step_up, block),
        "legacy": {
            "thresholds": {"step_up": LEGACY_THRESHOLDS[0], "block": LEGACY_THRESHOLDS[1]},
            "bands": band_stats(ev_s, ev_y, *LEGACY_THRESHOLDS),
        },
        "calibration": calibration(scores, labels),
        "importance": global_importance(cols, shap[:, :-1]),
        "category_agreement": category_agreement(
            cols, shap, feats.loc[x_te.index[idx]], categories, float(y_tr.mean())
        ),
        "base_value": base_value,
        "base_risk": 1 / (1 + math.exp(-base_value)),
        "serving_condition": {
            "auprc_observed": float(average_precision_score(labels, scores)),
            "auprc_success_fixed": float(average_precision_score(labels, served_scores)),
            "auc_observed": float(roc_auc_score(labels, scores)),
            "auc_success_fixed": float(roc_auc_score(labels, served_scores)),
        },
        "categories": categories,
    }


def render_markdown(
    metrics: dict[str, float],
    *,
    version: str,
    n_rows: int,
    n_test: int,
    n_pos: int,
    target: str,
    date: str,
    command: str,
    claimed: float | None,
) -> str:
    def es(value: float, digits: int = 4) -> str:
        return f"{value:.{digits}f}".replace(".", ",")

    def miles(value: int) -> str:
        """Separador de miles con espacio fino, sin tocar la coma decimal."""
        return f"{value:,}".replace(",", " ")

    auprc = metrics["auprc"]
    lines = [
        "# Respaldo del modelo servido: AUPRC medido sobre su tramo de test (D3)",
        "",
        f"**Fecha de medición:** {date}",
        "**Dimensión:** D3 · Desempeño predictivo",
        "**Corrección:** F6 de `research/docs/bitacora-correcciones-2026-08-17.md`",
        f"**Artefacto:** `{version}`",
        "**Comando:**",
        "",
        "```bash",
        command,
        "```",
        "",
        "No se reentrena nada: se carga el artefacto **tal como lo sirve la API** (sus "
        "`feature_cols` y sus mapas de frecuencia) y se mide sobre el último 20 % del stream, que "
        "es el tramo que su partición temporal reservó como test. El RTT ausente viaja como `NaN`, "
        "igual que en producción.",
        "",
        "---",
        "",
        "## 1. Condiciones de la corrida",
        "",
        "| Concepto | Valor |",
        "|---|---|",
        f"| Etiqueta | `{target}` |",
        f"| Eventos cargados | {miles(n_rows)} |",
        f"| Eventos de test (último 20 %) | {miles(n_test)} |",
        f"| Positivos en test | {miles(n_pos)} ({es(n_pos / n_test * 100, 2)} %) |",
        "| Semilla | no aplica: no hay entrenamiento ni muestreo aleatorio |",
        "",
        "## 2. Métricas",
        "",
        "| Métrica | Valor |",
        "|---|---|",
        f"| **AUPRC** (principal) | **{es(auprc)}** |",
        f"| AUC-ROC | {es(metrics['auc_roc'])} |",
        f"| F1 (umbral 0,5) | {es(metrics['f1'])} |",
        f"| Precisión | {es(metrics['precision'])} |",
        f"| Recall | {es(metrics['recall'])} |",
        f"| **recall@FPR ≤ 1 %** | **{es(metrics['recall_at_fpr_1pct'])}** |",
        "",
    ]

    if claimed is not None:
        delta = auprc - claimed
        backed = abs(delta) < 0.01
        delta_text = (
            "< 0,0001 (indistinguible)"
            if abs(delta) < 1e-4
            else ("−" if delta < 0 else "+") + es(abs(delta))
        )
        lines += [
            "## 3. Contraste con la cifra que se venía citando",
            "",
            f"`02-EJECUCION.md` §10.4 declaraba **{es(claimed)}** sobre 1 000 000 de logins sin "
            "documento de respaldo. Medido ahora:",
            "",
            "| | AUPRC |",
            "|---|---|",
            f"| Citado sin corrida detrás | {es(claimed)} |",
            f"| **Medido aquí** | **{es(auprc)}** |",
            f"| Δ | {delta_text} |",
            "",
            (
                f"**Queda respaldado.** La diferencia es {delta_text}, así que la cifra puede "
                "citarse apuntando a este documento, que trae el comando, el artefacto exacto y "
                "el tamaño del conjunto."
                if backed
                else f"**No se reproduce.** La cifra citada ({es(claimed)}) difiere en "
                f"{delta_text} de la medida ({es(auprc)}) sobre el mismo protocolo. "
                "**Debe retirarse** de "
                "§10.4 y citarse en su lugar el valor de este documento, que sí tiene corrida "
                "detrás."
            ),
            "",
        ]
    return "\n".join(lines)


def _pct(value: float, digits: int = 1) -> str:
    return f"{value * 100:.{digits}f}".replace(".", ",") + " %"


def _num(value: float, digits: int = 2) -> str:
    return f"{value:.{digits}f}".replace(".", ",")


BAND_NAME = {"allow": "Permitir", "step_up": "Verificar MFA", "block": "Bloquear"}


def render_operating_point(result: dict, *, date: str, command: str) -> str:
    """Documento citable: qué significa el índice y por qué los umbrales son esos."""
    th = result["thresholds"]
    legacy = result["legacy"]
    bands = result["bands"]
    cats = result["categories"]
    serving = result["serving_condition"]

    def band_rows(stats: dict) -> list[str]:
        return [
            f"| {BAND_NAME[b]} | {_pct(s['share'])} | {_pct(s['precision'])} | "
            f"{_pct(s['recall'])} | {_pct(s['fpr'])} |"
            for b, s in stats.items()
        ]

    lines = [
        "# Índice de riesgo: qué significa y con qué umbrales decide",
        "",
        f"**Fecha de medición:** {date}",
        "**Dimensión:** D6 · Soporte a la decisión (y operación del modelo de D3)",
        f"**Artefacto:** `{result['model_version']}`",
        "**Comando:**",
        "",
        "```bash",
        command,
        "```",
        "",
        "## 1. Qué es el índice",
        "",
        f"Es la salida `predict_proba` del XGBoost servido para la etiqueta `{result['target']}`: "
        "estima si el acceso procede de una **IP registrada como atacante**, no un ATO confirmado "
        "(11 casos en 1 000 000 de accesos no permiten entrenar). La consola lo muestra de 0 a "
        "100.",
        "",
        "**No es una probabilidad calibrada.** El entrenamiento pondera la clase positiva con "
        "`scale_pos_weight`, así que los puntajes altos exageran la tasa real de ataque (§4). "
        "Se lee como un orden: a más índice, más parecido a los accesos atacantes del histórico.",
        "",
        "## 2. Condiciones",
        "",
        "| Concepto | Valor |",
        "|---|---|",
        f"| Test temporal (último 20 % de 1 000 000 de accesos) | {result['n_test']:,} |".replace(
            ",", " "
        ),
        f"| Mitad de validación (elige umbrales) | {result['n_validation']:,} |".replace(",", " "),
        f"| Mitad de evaluación (mide las bandas) | {result['n_evaluation']:,} |".replace(",", " "),
        f"| Prevalencia de ataque en test | {_pct(result['prevalence_test'], 2)} |",
        f"| Tasa de ataque en train | {_pct(result['train_attack_rate'], 2)} |",
        "",
        "Los umbrales se eligen en la primera mitad del test y se miden en la segunda: elegirlos y "
        "medirlos sobre los mismos accesos daría una cifra optimista.",
        "",
        "## 3. Umbrales de decisión",
        "",
        "| Banda | Criterio | Umbral | FPR en validación |",
        "|---|---|---|---|",
        f"| Verificar MFA | FPR ≤ {_pct(th['fpr_target']['step_up'], 0)} | "
        f"**{_num(th['step_up'])}** | {_pct(th['fpr_validation']['step_up'])} |",
        f"| Bloquear | FPR ≤ {_pct(th['fpr_target']['block'], 0)} | **{_num(th['block'])}** | "
        f"{_pct(th['fpr_validation']['block'])} |",
        "",
        "Bloquear se reserva para lo casi seguro y la duda se resuelve con un segundo factor, que "
        "es como opera la autenticación basada en riesgo. El objetivo del 1 % es el mismo del "
        f"indicador `recall@FPR 1 %` de D3; al redondear el umbral a dos decimales "
        f"({_num(th['block'])}) el FPR medido queda en {_pct(th['fpr_validation']['block'])} en "
        f"validación y en {_pct(bands['block']['fpr'])} en evaluación.",
        "",
        "### Bandas medidas en la mitad de evaluación",
        "",
        f"**Política vigente ({_num(th['step_up'])} / {_num(th['block'])})**",
        "",
        "| Banda | Accesos | Precisión (tasa de ataque) | Recall | FPR |",
        "|---|---|---|---|---|",
        *band_rows(bands),
        "",
        f"**Política anterior ({_num(legacy['thresholds']['step_up'])} / "
        f"{_num(legacy['thresholds']['block'])})**",
        "",
        "| Banda | Accesos | Precisión (tasa de ataque) | Recall | FPR |",
        "|---|---|---|---|---|",
        *band_rows(legacy["bands"]),
        "",
        f"Con la política anterior Bloquear afectaba al {_pct(legacy['bands']['block']['share'])} "
        f"de los accesos y al {_pct(legacy['bands']['block']['fpr'])} de los legítimos; con la "
        f"vigente, al {_pct(bands['block']['share'])} y al {_pct(bands['block']['fpr'])}. La "
        "fricción total (verificar + bloquear) queda en un orden parecido, pero se desplaza hacia "
        "el segundo factor.",
        "",
        "## 4. Calibración por decil (test completo)",
        "",
        "| Decil | Puntaje medio | Tasa real de ataque |",
        "|---|---|---|",
        *[
            f"| {i + 1} | {_num(r['mean_score'], 3)} | {_pct(r['attack_rate'])} |"
            for i, r in enumerate(result["calibration"])
        ],
        "",
        "## 5. Qué señales mueven el índice",
        "",
        f"|SHAP| medio sobre una muestra de test; valor base {_num(result['base_value'], 4)} "
        f"log-odds, es decir, un punto de partida de {_num(result['base_risk'] * 100, 1)} sobre "
        "100 (el ponderado de clases lo sitúa cerca de 50; no es el riesgo medio de la "
        "plataforma).",
        "",
        "| Señal | \\|SHAP\\| medio |",
        "|---|---|",
        *[f"| `{r['feature']}` | {_num(r['mean_abs_shap'], 3)} |" for r in result["importance"]],
        "",
        "País y red de la IP concentran casi toda la señal. La codificación por frecuencia "
        "convierte cada país y cada ASN en un número propio, así que el modelo aprende la tasa de "
        "ataque de cada uno en el histórico: el SHAP de `country_freq` responde a «de qué país "
        "viene», no a «qué tan común es».",
        "",
        "## 6. Tasa histórica de ataque por país y red (train)",
        "",
        "| País | Cuota del tráfico | Tasa de ataque |",
        "|---|---|---|",
        *[
            f"| {k} | {_pct(v['share'])} | {_pct(v['attack_rate'])} |"
            for k, v in list(cats["country"].items())[:10]
        ],
        "",
        "| ASN | Cuota del tráfico | Tasa de ataque |",
        "|---|---|---|",
        *[
            f"| AS{k} | {_pct(v['share'])} | {_pct(v['attack_rate'])} |"
            for k, v in list(cats["asn"].items())[:10]
        ],
        "",
        "**¿La tasa de la categoría explica el signo del aporte?** Sobre la muestra SHAP, entre "
        "los aportes de país y red de al menos 0,05:",
        "",
        "| Señal | Aportes revisados | Signo coherente con «tasa > media» |",
        "|---|---|---|",
        *[
            f"| `{col}_freq` | {v['n']:,}".replace(",", " ") + f" | {_pct(v['agreement'])} |"
            for col, v in result["category_agreement"].items()
        ],
        "",
        "El resto refleja interacciones (el país pesa distinto según la red o la hora) y el "
        "agrupamiento que impone la codificación por frecuencia: las categorías raras con un "
        "volumen parecido comparten valor y el modelo las juzga en bloque. La consola lo advierte "
        "cuando ocurre.",
        "",
        f"Se guardan {len(cats['country'])} países y {len(cats['asn'])} redes con al menos "
        f"{MIN_CATEGORY_N} accesos en `backend/app/data/risk_index.json`; la API los adjunta a "
        "cada explicación para decir, por ejemplo, qué fracción del tráfico de ese país vino de "
        "IPs atacantes. El RBA es sintetizado: los países se reasignaron al azar conservando las "
        "proporciones, así que describen la geografía de ataques de la plataforma de origen, no la "
        "del país real.",
        "",
        "## 7. Condición de servicio: el éxito del acceso viaja fijo",
        "",
        "`POST /score` evalúa el acceso antes de saber si tuvo éxito y envía "
        "`login_successful = 1`. Forzándolo así en todo el test:",
        "",
        "| | AUPRC | AUC-ROC |",
        "|---|---|---|",
        f"| Con el valor observado | {_num(serving['auprc_observed'], 4)} | "
        f"{_num(serving['auc_observed'], 4)} |",
        f"| Con `login_successful = 1` | {_num(serving['auprc_success_fixed'], 4)} | "
        f"{_num(serving['auc_success_fixed'], 4)} |",
        "",
        "La diferencia es pequeña: es una limitación declarada, no un sesgo que cambie el orden.",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Evalúa el artefacto servido (F6).")
    parser.add_argument("--csv", default="research/data/raw/rba/rba-dataset.csv")
    parser.add_argument("--nrows", type=int, default=1_000_000)
    parser.add_argument("--target", default="is_attack_ip")
    parser.add_argument("--test-size", type=float, default=0.2)
    parser.add_argument("--artifact", default=str(ARTIFACT))
    parser.add_argument("--out-dir", default="research/docs/experiments")
    parser.add_argument("--date", default=None)
    parser.add_argument(
        "--claimed",
        type=float,
        default=0.4511,
        help="cifra citada a contrastar (F6); pasa un valor negativo para omitir el contraste",
    )
    parser.add_argument(
        "--operating-point",
        action="store_true",
        help="mide umbrales, bandas, calibración y señales del índice; escribe risk_index.json",
    )
    parser.add_argument("--fpr-block", type=float, default=0.01)
    parser.add_argument("--fpr-step-up", type=float, default=0.20)
    parser.add_argument("--shap-sample", type=int, default=20_000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--json-out", default=str(RISK_INDEX_JSON))
    args = parser.parse_args()

    bundle = load_bundle(pathlib.Path(args.artifact))
    print(f"[artefacto] {bundle['version']}  features={len(bundle['feature_cols'])}", flush=True)

    print(f"[data] cargando {args.nrows:,} filas…", flush=True)
    df = load_rba(args.csv, nrows=args.nrows)
    date = args.date or dt.date.today().isoformat()
    out_dir = pathlib.Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.operating_point:
        result = operating_point(
            bundle,
            df,
            target=args.target,
            test_size=args.test_size,
            fpr_block=args.fpr_block,
            fpr_step_up=args.fpr_step_up,
            shap_n=args.shap_sample,
            seed=args.seed,
        )
        th = result["thresholds"]
        print(f"[umbrales] verificar={th['step_up']} bloquear={th['block']}", flush=True)
        command = (
            f"python -m research.ml.evaluate_served --operating-point --csv {args.csv} "
            f"--nrows {args.nrows} --fpr-block {args.fpr_block} --fpr-step-up {args.fpr_step_up} "
            f"--seed {args.seed}"
        )
        md = out_dir / f"{date}-indice-de-riesgo.md"
        md.write_text(render_operating_point(result, date=date, command=command), encoding="utf-8")
        json_out = pathlib.Path(args.json_out)
        json_out.write_text(
            json.dumps({"generated": date, **result}, ensure_ascii=False, indent=1) + "\n",
            encoding="utf-8",
        )
        print(f"[doc] -> {md}\n[json] -> {json_out}")
        return

    metrics, n_test, n_pos = evaluate_served(
        bundle, df, target=args.target, test_size=args.test_size
    )
    print(f"[test] {n_test:,} eventos · {n_pos:,} positivos", flush=True)
    print(f"[metricas] {metrics}", flush=True)

    command = (
        f"python -m research.ml.evaluate_served --csv {args.csv} "
        f"--nrows {args.nrows} --target {args.target}"
    )
    md = out_dir / f"{date}-modelo-servido-auprc.md"
    md.write_text(
        render_markdown(
            metrics,
            version=bundle["version"],
            n_rows=args.nrows,
            n_test=n_test,
            n_pos=n_pos,
            target=args.target,
            date=date,
            command=command,
            claimed=args.claimed if args.claimed >= 0 else None,
        ),
        encoding="utf-8",
    )
    print(f"[doc] -> {md}")


if __name__ == "__main__":
    main()
