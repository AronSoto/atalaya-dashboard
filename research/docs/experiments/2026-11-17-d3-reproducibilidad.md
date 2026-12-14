# D3 · Qué comando produjo el 0,4846 y si se reproduce en el equipo actual

**Fecha de medición:** 2026-11-17
**Dimensión:** D3 · desempeño predictivo (reproducibilidad; no cambia ninguna cifra citada)
**Entorno:** equipo actual (Windows, 16 hilos, `OMP_NUM_THREADS=12`), `backend/.venv` con Python
3.11.9 · scikit-learn 1.9.1 · imbalanced-learn 0.14.2 · xgboost 3.2.0 · optuna 4.9.0
**CSV:** [`2026-11-17-observaciones-jurado-d3.csv`](2026-11-17-observaciones-jurado-d3.csv)

## 1. Por qué

`backend/Backend.md` §5 y `.claude/00-PROYECTO.md` §5 documentaban, para regenerar
`model_metrics.json`, un comando de `train.py` **sin codificación por frecuencia**. Ese comando es el
de `2026-08-15-fuga-lstm-y-optuna.md` y da XGBoost 0,1943, no el oficial 0,4846. La trazabilidad dice
que el oficial usa 8 features (6 base + `country_freq` + `asn_freq`), pero ningún documento fechado
traía su comando ni su cifra.

## 2. La corrida original

El extracto versionado de MLflow (`mlruns_summary.csv`, experimento `ato-detection`) guarda las dos
corridas de XGBoost del 2026-08-15 con su resultado y sus hiperparámetros (las elegidas por Optuna):

| Inicio (UTC) | AUPRC | AUC-ROC | recall@FPR 1 % | Es |
|---|---|---|---|---|
| 2026-08-15 14:55:23 | **0,4846** (0,4845532…) | 0,8906 | 0,2093 | el D3 oficial (`model_metrics.json`) |
| 2026-08-15 14:09:09 | 0,4868 | 0,8957 | 0,1991 | la cota de 11 features (`2026-08-15-codificacion-frecuencia.md` §2) |

Las métricas de la primera coinciden en todos sus decimales con `backend/app/data/model_metrics.json`.
`train.py` empezó a registrar `freq_cols` el 2026-08-17, así que esas corridas no lo traen; el
vector de 8 features corresponde a `--freq-encoding --freq-cols country,asn`.

## 3. Reproducción en el equipo actual

**(a) El comando completo, con Optuna** (`train.py`, 30 trials, semilla 42):

```bash
OMP_NUM_THREADS=12 python -m research.ml.train --models xgb \
  --csv research/data/raw/rba/rba-dataset.csv --target is_attack_ip --nrows 300000 \
  --freq-encoding --freq-cols country,asn
# control, con las 5 columnas: el mismo comando sin --freq-cols
```

**(b) Los hiperparámetros originales, sin Optuna** (aísla el efecto de la búsqueda):

```bash
OMP_NUM_THREADS=12 python -m research.ml.observaciones_jurado d3
```

| Vector | Métrica | Publicado (2026-08-15) | (a) con Optuna | (b) hiperparámetros originales |
|---|---|---|---|---|
| 8 features (`country,asn`) | AUPRC | **0,4846** | 0,4840 | 0,4817 |
| | AUC-ROC | 0,8906 | 0,8915 | 0,8896 |
| | recall@FPR 1 % | 0,2093 | 0,2049 | 0,2053 |
| 11 features (control) | AUPRC | 0,4868 | 0,4859 | 0,4844 |
| | AUC-ROC | 0,8957 | 0,8957 | 0,8952 |
| | recall@FPR 1 % | 0,1991 | 0,2008 | 0,1983 |

Las dos variantes quedan cerca de su cifra publicada, pero **ninguna la reproduce al último
decimal**. Con los hiperparámetros originales tampoco: la diferencia no está en la búsqueda de
Optuna, sino en la preparación de los datos o en las versiones de las librerías del entorno actual
(SMOTE, escalado). Esta corrida no aísla la causa. En el mismo equipo el resultado es estable: dos
ejecuciones de (b) dan el mismo CSV byte a byte. LSTM y Autoencoder no se reentrenaron: PyTorch no
está instalado en este equipo. [NO DISPONIBLE: reproducción de LSTM y Autoencoder en el equipo actual]

## 4. Qué queda

- **El 0,4846 se mantiene como cifra oficial de D3.** Su corrida está en `mlruns_summary.csv`, con
  hiperparámetros y métricas, y su resultado completo en `model_metrics.json`, que sirve la consola.
- **El comando del D3 oficial** es el de (a) con `--models xgb,ae,lstm` y
  `--out backend/app/data/model_metrics.json`. En el equipo actual no reproduce las cifras al último
  decimal: no regenerar `model_metrics.json` con él sin decidirlo, porque cambiaría las cifras que
  muestra la consola.
- Es la misma familia de límite que la reproducibilidad de D1 y D4 por hilos (`backend/Backend.md` §5):
  se declara y se conservan las cifras medidas. El camino del modelo servido (`export_model.py`) sí
  reprodujo idéntico en este equipo el 2026-10-02.
