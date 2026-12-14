"""Exporta un dataset AMPLIO de perfiles de usuario del RBA para ingestar a Postgres.

Emite **todos** los usuarios con ``>= min_logins`` hasta un tope (``--max-users``), en formato
**JSONL** (una línea por usuario), pensado para sembrar la tabla ``users`` de Postgres vía Prisma
(lo consume ``frontend/prisma/seed.mjs``). Cada perfil reusa exactamente el pipeline de features
del modelo servido, así el ``risk`` por login coincide con ``/score``.

Uso (desde la raíz del repo, con el venv del backend activo y `USER_ID_SALT` definida):
    python research/ml/export_users_dataset.py \
        --csv research/data/raw/rba/rba-dataset.csv --nrows 2500000 --max-users 50000
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import pathlib
import random
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

import joblib  # noqa: E402
import pandas as pd  # noqa: E402

from research.ml.data.features import (  # noqa: E402
    FEATURE_COLS,
    MISSING,
    build_features_frame,
    frame_to_matrix,
)
from research.ml.data.load import load_rba  # noqa: E402
from research.ml.data.synthetic import make_synthetic_rba  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[2]
ARTIFACT = REPO / "backend" / "app" / "artifacts" / "scorer.joblib"
RISK_INDEX = REPO / "backend" / "app" / "data" / "risk_index.json"
OUT = REPO / "research" / "data" / "processed" / "users_dataset.jsonl"
CATEGORY_COLS = ("country", "asn")


def _clean(v: float) -> float | None:
    return None if (isinstance(v, float) and math.isnan(v)) else v


def _category(feature: str, keys: dict[str, str], categories: dict) -> dict:
    """País o ASN detrás de `*_freq`, con su peso en train: lo mismo que adjunta la API."""
    col = feature.removesuffix("_freq")
    if not feature.endswith("_freq") or keys.get(col, MISSING) == MISSING:
        return {}
    return {"raw": keys[col], "context": categories.get(col, {}).get(keys[col])}


def _peak_event(row: pd.Series) -> dict:
    """El acceso que explica el SHAP: la ficha lo muestra y el feedback lo reenvía tal cual."""
    success = row["login_successful"]
    return {
        "time": str(row["login_timestamp"]),
        "country": None if pd.isna(row["country"]) else str(row["country"]),
        "asn": None if pd.isna(row["asn"]) else str(row["asn"]),
        "device": None if pd.isna(row["device_type"]) else str(row["device_type"]),
        "success": None if pd.isna(success) else bool(success),
        "hour": int(row["login_hour"]),
        "rtt_ms": _clean(float(row["rtt_ms"])),
        "new_device": bool(row["is_new_device"]),
        "country_mismatch": bool(row["country_mismatch"]),
    }


def _anonymize(ids: pd.Series, *, salt: str, length: int) -> pd.Series:
    """SHA-256 truncado con sal: el identificador del RBA no viaja a Postgres en claro.

    Sin sal el hash sería reversible por fuerza bruta —el espacio de IDs del RBA es pequeño—,
    así que la sal debe venir del entorno (`USER_ID_SALT`) y NO versionarse. Con `--salt ''`
    se conserva el id original, útil solo para depurar contra el CSV.
    """
    if not salt:
        return ids.astype(str)
    return ids.astype(str).map(
        lambda raw: hashlib.sha256(f"{salt}:{raw}".encode()).hexdigest()[:length]
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Exporta perfiles de usuario (JSONL) desde el RBA."
    )
    parser.add_argument("--csv", default=None)
    parser.add_argument("--nrows", type=int, default=2_500_000)
    parser.add_argument("--max-users", type=int, default=50_000)
    parser.add_argument("--min-logins", type=int, default=3)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--salt",
        default=os.environ.get("USER_ID_SALT"),
        help="sal del hash de user_id (env USER_ID_SALT). Cadena vacía = sin hashear",
    )
    parser.add_argument("--id-length", type=int, default=16, help="longitud del hash truncado")
    parser.add_argument("--out", default=str(OUT))
    args = parser.parse_args()
    if args.salt is None:
        parser.error("falta la sal: define USER_ID_SALT (secreta, no se versiona) o pasa --salt")

    t0 = time.time()
    if args.csv and pathlib.Path(args.csv).exists():
        print(f"[data] RBA {args.csv} (nrows={args.nrows})", flush=True)
        df = load_rba(args.csv, nrows=args.nrows)
    else:
        print("[data] sin CSV -> datos sintéticos", flush=True)
        df = make_synthetic_rba(n_rows=args.nrows or 60_000)
    print(f"[data] {len(df):,} logins cargados en {time.time() - t0:.0f}s", flush=True)

    # El vector y los mapas de frecuencia salen del ARTEFACTO, no de constantes: así el `risk`
    # de cada login coincide exactamente con el que devolvería /score para ese mismo evento.
    bundle = joblib.load(ARTIFACT) if ARTIFACT.exists() else None
    cols = list(bundle["feature_cols"]) if bundle else list(FEATURE_COLS)
    maps = bundle.get("freq_maps") if bundle else None

    feats = build_features_frame(df).reset_index(drop=True)
    # impute=False: el modelo servido se entrena con el RTT ausente como NaN
    x, _ = frame_to_matrix(feats, impute=False, freq_maps=maps)
    x = x.reindex(columns=cols)
    print(f"[feat] features listas ({len(cols)} cols) en {time.time() - t0:.0f}s", flush=True)

    if bundle:
        model = bundle["model"]
        feats["risk"] = model.predict_proba(x)[:, 1]
        print(
            f"[score] {len(feats):,} logins puntuados con {bundle['version']} "
            f"en {time.time() - t0:.0f}s",
            flush=True,
        )
    else:
        print("[score] sin artefacto -> risk=0.0", flush=True)
        feats["risk"] = 0.0

    feats["user_id"] = _anonymize(feats["user_id"], salt=args.salt, length=args.id_length)

    # Filtra usuarios con >= min_logins ANTES del loop (evita iterar millones de grupos).
    sizes = feats.groupby("user_id").size()
    eligible = sizes[sizes >= args.min_logins].index
    print(f"[agg] {len(eligible):,} usuarios con >= {args.min_logins} logins", flush=True)

    # Muestreo (semilla fija) si excede el tope, conservando la distribución natural de riesgo.
    eligible_list = list(eligible)
    if len(eligible_list) > args.max_users:
        rng = random.Random(args.seed)
        eligible_list = rng.sample(eligible_list, args.max_users)
    eligible_set = set(eligible_list)

    feats = feats[feats["user_id"].isin(eligible_set)].sort_values(["user_id", "login_timestamp"])

    # SHAP del login de MAYOR riesgo por usuario (el que define risk_max) → explicación coherente.
    # Se usa el SHAP nativo de XGBoost (pred_contribs), sin la librería `shap`.
    shap_by_user: dict[str, dict] = {}
    categories = (
        json.loads(RISK_INDEX.read_text("utf-8"))["categories"] if RISK_INDEX.exists() else {}
    )
    if bundle:
        try:
            import xgboost as xgb  # noqa: PLC0415

            booster = model.get_booster()
            peak_idx = feats.groupby("user_id", sort=False)["risk"].idxmax()
            x_peak = x.loc[peak_idx.to_numpy(), cols]
            dm = xgb.DMatrix(x_peak.to_numpy(dtype=float), feature_names=cols)
            contribs = booster.predict(dm, pred_contribs=True)  # (n_users, n_feat + 1)
            peak_keys = {
                col: feats.loc[peak_idx.to_numpy(), col].astype("string").fillna(MISSING)
                for col in CATEGORY_COLS
            }
            for uid_val, row_idx, shap_row in zip(
                peak_idx.index, peak_idx.to_numpy(), contribs, strict=False
            ):
                feat_vals = x.loc[row_idx]
                keys = {col: str(peak_keys[col].loc[row_idx]) for col in CATEGORY_COLS}
                items = sorted(
                    (
                        {
                            "feature": c,
                            # NaN no es JSON válido: el RTT ausente llega así a propósito
                            "value": _clean(float(feat_vals[c])),
                            "contribution": round(float(shap_row[i]), 4),
                            **_category(c, keys, categories),
                        }
                        for i, c in enumerate(cols)
                    ),
                    key=lambda d: abs(float(d["contribution"] or 0.0)),
                    reverse=True,
                )
                shap_by_user[str(uid_val)] = {
                    "base_value": round(float(shap_row[-1]), 4),
                    "contributions": items,
                    "event": _peak_event(feats.loc[row_idx]),
                }
            print(f"[shap] SHAP por usuario listo en {time.time() - t0:.0f}s", flush=True)
        except Exception as exc:  # noqa: BLE001 — el dataset sale igual sin SHAP
            print(f"[shap] aviso: no se pudo calcular SHAP ({exc})", flush=True)

    out_path = pathlib.Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    n = 0
    bands = {"allow": 0, "step_up": 0, "block": 0}
    with out_path.open("w", encoding="utf-8") as fh:
        for uid, g in feats.groupby("user_id", sort=False):
            recent = [
                {
                    "time": str(row.login_timestamp),
                    "country": row.country,
                    "device": row.device_type,
                    "success": bool(row.login_successful),
                    "risk": round(float(row.risk), 3),
                }
                for row in g.tail(6).itertuples()
            ]
            risk_max = round(float(g["risk"].max()), 4)
            country_mode = g["country"].dropna().mode()
            home_country = country_mode.iat[0] if not country_mode.empty else None
            profile = {
                "user_id": uid,
                "n_logins": int(len(g)),
                "countries": sorted(g["country"].dropna().unique().tolist()),
                "home_country": home_country,  # país más frecuente (de dónde es el usuario)
                "n_countries": int(g["country"].nunique()),
                "devices": sorted(g["device_type"].dropna().unique().tolist()),
                "failed_rate": round(1 - float(g["login_successful"].astype(float).mean()), 3),
                "attack_ip_rate": round(float(g["is_attack_ip"].astype(float).mean()), 3),
                "is_ato": bool(g["is_account_takeover"].astype(float).max() >= 1),
                "avg_rtt_ms": _clean(round(float(g["rtt_ms"].mean()), 1)),
                "risk_max": risk_max,
                "risk_mean": round(float(g["risk"].mean()), 4),
                "recent": recent,
                "shap": shap_by_user.get(uid),
            }
            # allow_nan=False: un NaN produce JSON inválido que solo revienta al sembrar
            fh.write(json.dumps(profile, ensure_ascii=False, allow_nan=False) + "\n")
            n += 1
            bands["block" if risk_max >= 0.7 else "step_up" if risk_max >= 0.4 else "allow"] += 1

    print(
        f"[out] {n:,} perfiles -> {out_path}  "
        f"(allow={bands['allow']:,} step_up={bands['step_up']:,} block={bands['block']:,}) "
        f"en {time.time() - t0:.0f}s",
        flush=True,
    )


if __name__ == "__main__":
    main()
