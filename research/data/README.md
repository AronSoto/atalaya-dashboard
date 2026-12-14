# Datos

> Los datasets **no se versionan** (ver `.gitignore`). Descárgalos aquí localmente.

## Estructura
```
data/
├── raw/         # datasets originales descargados (gitignored)
└── processed/   # parquet limpios y versionados por el pipeline (gitignored)
```

## 1. RBA Dataset (ancla — capa login/ATO)
- **Etiqueta clave:** `Is Account Takeover`
- GitHub: https://github.com/das-group/rba-dataset
- Zenodo: https://zenodo.org/records/6782156
- Coloca el CSV en `research/data/raw/rba/`.

## 2. Fuera de alcance

El plan contempló en su momento **IEEE-CIS Fraud Detection** (capa transaccional) y el
**Fraud Dataset Benchmark**. Ambos quedaron **fuera del alcance**: el estudio se circunscribe a
la capa de autenticación y añadir un segundo dataset duplicaría el pipeline sin aportar a las
hipótesis. Se mencionan en trabajo futuro, no se descargan.

## 3. Datos derivados (regenerables, gitignored)

| Archivo | Cómo se genera |
|---|---|
| `processed/users_dataset.jsonl` | `python -m research.ml.export_users_dataset --csv ... --nrows 2500000` |
| `backend/app/artifacts/scorer.joblib` | `python -m research.ml.export_model --csv ... --nrows 1000000` |

El `user_id` del RBA se **seudonimiza con SHA-256 truncado y sal** (`USER_ID_SALT`) antes de
llegar a Postgres; el identificador original nunca sale del CSV.
