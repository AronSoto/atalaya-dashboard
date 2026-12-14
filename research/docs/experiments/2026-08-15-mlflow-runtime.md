# Historial de versiones del modelo en runtime (MLflow) — D2

> **SUPERADO (2026-08-17, corrección F5).** Los dos ciclos que reporta traen valores
> **degenerados** (`champion_auc` 0,50 · `challenger_auc` 1,00) porque el retador se entrenó sobre
> decenas de eventos, y el experimento vivía en el volumen SQLite del compose, sin versionar.
> **No citar TPM ni Tad de aquí.** Medición vigente, con un rechazo y una promoción sobre 3 362
> eventos y valores no degenerados:
> [`2026-08-17-loop-runtime-promocion-rechazo.md`](2026-08-17-loop-runtime-promocion-rechazo.md).

**Fecha de medición:** 2026-08-15
**Dimensión:** D2 · Reentrenamiento automático (ítem 5 del Anexo 2: «el historial de versiones
del modelo permite identificar los nuevos índices de asertividad»).

---

## 1. Qué se corrigió

`MLFLOW_TRACKING_URI` estaba **comentado** en `.env.example`, así que `_log_to_mlflow()` era un
*no-op*: el experimento `runtime-retraining` no existía y ningún ciclo champion-challenger
quedaba registrado. Ahora:

- `MLFLOW_TRACKING_URI` viene activo y documentado en `.env.example`.
- El servicio `api` del compose apunta a `http://mlflow:5000` (dentro de la red, el host no es
  `localhost`). El servidor MLflow ya existía bajo el perfil `full`.
- `mlflow-skinny` se añadió a `backend/requirements.txt`: sin él, el contenedor de la API no
  tenía cliente de tracking y el registro fallaba en silencio (el `import mlflow` caía en el
  `except`). Es el cliente ligero, sin servidor ni *flavors*, para no inflar la imagen.
- Se registra **cada ciclo, promovido o rechazado**. El TPM necesita numerador y denominador
  auditables, no solo los éxitos.
- Campos registrados por corrida: `champion_auc`, `challenger_auc`, `promoted`,
  `adaptation_minutes`, `n_feedback` como métricas; `drift_event_id`, `champion_version`,
  `new_version`, `status`, `alerted_at`, `promoted_at` como parámetros; y el artefacto
  `scorer.joblib` bajo `model/`.

### Defecto encontrado y corregido

Al cerrar una corrida, MLflow 3.x escribe en `stdout` un banner con emojis
(`🏃 View run … / 🧪 View experiment at …`) mediante `sys.stdout.write`. En una consola Windows
con codificación cp1252 eso lanza `UnicodeEncodeError`, la excepción escapa del gestor de
contexto y **la corrida queda en estado `RUNNING` para siempre**: las métricas se guardan pero
el historial queda inconsistente. Se resuelve activando la variable oficial
`MLFLOW_SUPPRESS_PRINTING_URL_TO_STDOUT` desde el propio cliente, de modo que el registro no
dependa del locale de la consola.

## 2. Reproducción

```bash
# 1) servidor MLflow
docker compose --profile full up -d mlflow      # UI en http://localhost:5000

# 2) API con el tracking activo
cd backend && MLFLOW_TRACKING_URI=http://localhost:5000 uvicorn app.main:app --port 8000

# 3) disparar el ciclo: feedback estable, luego una campaña que el campeón no ve
#    (~40 eventos legítimos, luego fraudes con rtt_ms alto hasta que ADWIN alerte)
curl -X POST localhost:8000/feedback -H 'Content-Type: application/json' \
  -d '{"event":{"user_id":"u-fraud","ip_country":"PE","account_home_country":"PE","mfa_used":true,"login_hour":14,"rtt_ms":2800},"is_fraud":true}'

# 4) verificar
curl -s localhost:8000/adaptive/status
```

## 3. Resultado observado

Experimento `runtime-retraining`, 2 corridas registradas y **terminadas correctamente**
(`FINISHED`):

| Corrida | status | champion_auc | challenger_auc | promoted | adaptation_minutes | drift_event_id |
|---|---|---|---|---|---|---|
| `xgboost-feedback-65ev-20260815080248` | promoted | 0,50 | 1,00 | 1 | 0,0046 | `drift-20260815T080248Z` |
| `xgboost-feedback-65ev-20260815080323` | promoted | 0,50 | 1,00 | 1 | 0,0044 | `drift-20260815T080323Z` |

Cada corrida trae el artefacto del modelo en `model/scorer.joblib`.

`GET /adaptive/status` sobre la misma instancia: `tpm_pct = 100.0`, `n_promotions = 1`,
`n_retrains_triggered = 1`, `tad_minutes_avg = 0.0046` (≈ 0,28 s).

**Nota sobre el Tad medido:** el ciclo de adaptación tarda décimas de segundo porque el
retador se entrena sobre el feedback acumulado (decenas de eventos), no sobre el RBA completo.
Es el número real del prototipo y así debe reportarse; la matriz expresa Tad en minutos porque
anticipa volúmenes de producción, no los del banco de pruebas.

## 4. Pendiente

La figura del Capítulo IV (`research/docs/architecture/mlflow-runtime.png`) requiere una
captura de pantalla de la UI en `http://localhost:5000/#/experiments/1`, con el servidor
levantado según §2. El contenido a capturar ya está generado y verificado.
