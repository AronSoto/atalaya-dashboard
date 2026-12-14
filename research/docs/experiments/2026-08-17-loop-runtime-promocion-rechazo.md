# Loop de reentrenamiento en runtime: un rechazo y una promoción reales (D2)

**Fecha de medición:** 2026-08-17
**Dimensión:** D2 · Reentrenamiento automático · `TPM = (Mp/Rd)×100` · `Tad = tp − ta`
**Corrección:** F5 de `research/docs/bitacora-correcciones-2026-08-17.md`
**Supera a:** `2026-08-15-mlflow-runtime.md`, cuyos 2 runs traían valores degenerados
(`champion_auc` 0,50 · `challenger_auc` 1,00) sobre decenas de eventos

---

## 1. Qué se corrigió

La corrida anterior tenía tres problemas: el experimento `runtime-retraining` vivía en el volumen
SQLite del compose (sin versionar), los dos runs registrados eran degenerados por el volumen de
feedback (decenas de eventos), y el conteo del documento (2 corridas) no coincidía con
`/adaptive/status` (`n_retrains_triggered = 1`).

Esta corrida usa el **file store de `research/mlruns`** como backend de tracking, de modo que los
runs entran en el extracto versionado ([`mlruns_summary.csv`](mlruns_summary.csv)) y no dependen de
un volumen de Docker.

## 2. Protocolo

**Estado aislado.** El ejercicio corre con `SCORER_ARTIFACT_PATH`, `FEEDBACK_PATH` y
`RETRAIN_HISTORY_PATH` apuntando a copias temporales: una promoción **sobrescribe el artefacto
servido**, y el modelo de D3 no debe alterarse por una prueba del loop.

```bash
cd backend
MLFLOW_ALLOW_FILE_STORE=true \
MLFLOW_TRACKING_URI="file:///<repo>/research/mlruns" \
SCORER_ARTIFACT_PATH=<tmp>/scorer.joblib \
FEEDBACK_PATH=<tmp>/feedback.jsonl \
RETRAIN_HISTORY_PATH=<tmp>/retrain_history.jsonl \
RETRAIN_AUTO=false python -m uvicorn app.main:app --port 8000 --workers 1
# los ciclos se disparan con POST /adaptive/retrain para que el momento sea determinista
```

Un solo worker a propósito: con varios, cada proceso tendría su propio `AdaptiveLoop` y su propio
contador de feedback, y el conteo dejaría de ser coherente.

**Los dos regímenes de feedback:**

| Ciclo | Feedback | Etiqueta | Qué se espera |
|---|---|---|---|
| 1 | 1 362 eventos de la prueba de carga | **ruido**: fraude al azar (10 %), sin relación con las features | rechazo: no hay nada que aprender |
| 2 | + 2 000 eventos con una táctica nueva | fraude si el acceso es en horario de oficina (9–17) **y** desde dispositivo conocido | promoción: el retador aprende el patrón |

La táctica del ciclo 2 es **lo contrario** de la que aprendió el campeón (madrugada, dispositivo
nuevo, país atípico). Es drift de concepto inducido, el mismo recurso metodológico que ya usan D1 y
D4, y es exactamente el escenario para el que existe el loop: las tácticas mutan y el feedback del
analista enseña el patrón nuevo.

## 3. Resultado

| Ciclo | Eventos | `champion_auc` | `challenger_auc` | Veredicto | `Tad` |
|---|---|---|---|---|---|
| 1 · ruido | 1 362 | **0,5462** | 0,5109 | **rechazado** | — |
| 2 · táctica nueva | 3 362 | 0,4789 | **0,9989** | **promovido** | **0,0118 min** (0,71 s) |

Nuevo campeón: `xgboost-feedback-3362ev-20260817165921`.

**Ningún valor es degenerado.** El rechazo se decide entre 0,5462 y 0,5109 —dos modelos que apenas
distinguen ruido, como debe ser— y no entre el 0,50 y el 1,00 de la corrida anterior.

**Sobre el 0,9989 del retador.** La regla inyectada es **determinista** en dos features, así que un
árbol la aprende casi perfectamente. Ese número mide que el loop **es capaz** de incorporar un
patrón nuevo desde el feedback, no que el fraude real sea así de aprendible. No debe citarse como
desempeño del sistema en producción; para eso está D3.

**Sobre el `champion_auc` de 0,4789 en el ciclo 2.** Está por debajo de 0,5, es decir, peor que el
azar sobre ese holdout. Es coherente: la táctica nueva es la inversa de la que el campeón aprendió,
así que ordena los casos al revés. Es la firma de un drift de concepto real, y es justo lo que debe
disparar la adaptación.

## 4. Indicadores de D2 y coherencia del conteo

`/adaptive/status` tras los dos ciclos:

| Campo | Valor |
|---|---|
| `n_retrains_triggered` | **2** |
| `n_promotions` | **1** |
| `tpm_pct` (TPM) | **50,0 %** |
| `tad_minutes_avg` (Tad) | **0,0118 min** |
| `champion_version` | `xgboost-feedback-3362ev-20260817165921` |

**El documento y el endpoint coinciden:** 2 ciclos registrados en MLflow, 2 en
`n_retrains_triggered`, 1 promoción, TPM = 50 %. La inconsistencia que F5 reportaba queda cerrada.

`Tad` sube de los 0,0046 min de la corrida anterior a 0,0118 min, y es esperable: el retador se
entrena sobre 3 362 eventos en lugar de decenas.

> **TPM = 50 % no es un defecto.** El gate es estricto (`challenger_auc > champion_auc`), así que
> rechazar el retador entrenado sobre ruido es el comportamiento correcto. Un TPM del 100 % con un
> gate estricto significaría que nunca se probó un caso que debiera rechazarse. El Capítulo IV debe
> presentar el denominador —cuántos ciclos— junto al numerador.

## 5. Trazabilidad en MLflow

Los dos ciclos quedan en el experimento `runtime-retraining` del file store, con parámetros
(`status`, `champion_version`, `new_version`, `drift_event_id`) y métricas (`champion_auc`,
`challenger_auc`, `n_feedback`, `promoted`, `adaptation_minutes`). El artefacto del retador
promovido se registra bajo `model/`.

Verificable sin abrir la UI:

```bash
python -m research.ml.export_mlruns_summary
# runtime-retraining: 2 runs, visibles en research/docs/experiments/mlruns_summary.csv
```

### Capturas de la UI

| Figura | Qué muestra |
|---|---|
| [`mlflow-runtime.png`](../architecture/mlflow-runtime.png) | La lista del experimento con **los dos ciclos**: la promoción y el rechazo |
| [`mlflow-runtime-promocion.png`](../architecture/mlflow-runtime-promocion.png) | El detalle del run promovido, con `challenger_auc 0,9989` frente a `champion_auc 0,4789`, `n_feedback 3362` y `adaptation_minutes 0,0118` |

La segunda es la que conviene llevar al Capítulo IV: trae los números del ciclo, no solo la
existencia de los runs.

Ambas se regeneran sin intervención manual, con Chrome en modo headless (no hace falta instalar
nada en Windows):

```bash
cd research && mlflow ui --backend-store-uri ./mlruns   # deja la UI en :5000
# EXPID y RUNID salen de la API REST de MLflow (/api/2.0/mlflow/{experiments,runs}/search)
chrome --headless=new --disable-gpu --hide-scrollbars --window-size=1600,1000 \
  --virtual-time-budget=15000 \
  --screenshot=research/docs/architecture/mlflow-runtime.png \
  "http://127.0.0.1:5000/#/experiments/<EXPID>/runs"
chrome --headless=new --disable-gpu --hide-scrollbars --window-size=1600,1200 \
  --virtual-time-budget=15000 \
  --screenshot=research/docs/architecture/mlflow-runtime-promocion.png \
  "http://127.0.0.1:5000/#/experiments/<EXPID>/runs/<RUNID>"
```

`--virtual-time-budget` es imprescindible: la UI de MLflow es una SPA y sin esa espera la captura
sale con los paneles en «Loading…».
