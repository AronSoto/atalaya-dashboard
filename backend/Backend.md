# Backend — Documentación

API y motor de inferencia de **Atalaya**, el sistema adaptativo de detección de fraude por
apropiación de cuenta (ATO) para cualquier plataforma con inicio de sesión. Es el "cerebro" **de ML puro**: expone el scoring de riesgo
y las métricas de los experimentos que consume el frontend ([`../frontend/Frontend.md`](../frontend/Frontend.md)).
La **persistencia operacional** (usuarios y casos en Postgres) la maneja el frontend Next.js con
Prisma, no FastAPI (decisión registrada en `.claude/00-PROYECTO.md`, documento de trabajo local).

> Parte de la Tesis 2026. La línea de investigación y los objetivos están en el Plan de Tesis
> v4 (Word) y el panorama del proyecto en `.claude/00-PROYECTO.md` (local, no versionado).

---

## 1. Stack

| Capa | Tecnología |
|---|---|
| Lenguaje | Python 3.11 |
| API | FastAPI + Uvicorn + Pydantic v2 / pydantic-settings |
| Seguridad | JWT (PyJWT) — guard `require_auth` en `/score*`, `/feedback`, `/adaptive/*` y `/metrics/*` (flag `AUTH_REQUIRED`, encendido por defecto); login demo con `secrets.compare_digest` |
| Inferencia (servida) | XGBoost (`xgboost-cpu`: sin CUDA ni NCCL) + joblib + numpy (carga el artefacto del modelo) |
| Calidad | ruff + black + mypy · pytest (CI en GitHub Actions) |

La ciencia de datos / entrenamiento vive en `../research/ml/` (no en `app/`) y **genera** los
artefactos JSON + el modelo que la API sirve. **Postgres** ya no lo toca FastAPI: lo usa el frontend
vía Prisma (usuarios/casos); por eso `SQLAlchemy`/`psycopg2` se retiraron de las dependencias.

---

## 2. Estructura

```
backend/
├── app/
│   ├── main.py                  # FastAPI app: lifespan (carga scorer) + CORS + timing middleware + routers
│   ├── config.py                # Settings (pydantic-settings): JWT, CORS, umbrales, ruta del artefacto
│   ├── api/routes/
│   │   ├── health.py            # GET /health
│   │   ├── auth.py              # POST /auth/login -> JWT (usuario demo desde config)
│   │   ├── scoring.py           # POST /score -> riesgo + decisión
│   │   ├── metrics.py           # GET /metrics/drift, GET /metrics/models
│   │   └── adaptive.py          # POST /feedback · POST /adaptive/retrain · POST /adaptive/scenario · GET /adaptive/status
│   ├── schemas/                 # Pydantic: auth.py · scoring.py (LoginEvent/ScoreResponse) · metrics.py (drift/models)
│   ├── services/
│   │   ├── features.py          # event_to_features + is_night_hour/has_country_mismatch (únicas definiciones)
│   │   ├── scoring_service.py   # Scorer (Protocol) · HeuristicScorer · ModelScorer · load_scorer()
│   │   └── metrics_service.py   # carga/validación de los JSON de experimentos
│   ├── core/security.py         # create/decode JWT · require_auth (guard Bearer)
│   ├── adaptive/                # loop MLOps runtime (ver §4.2)
│   │   ├── service.py           #   AdaptiveLoop: estado + reglas de disparo + lock (thread-safe)
│   │   ├── feedback_store.py    #   JSONL del feedback etiquetado (gitignored)
│   │   ├── drift_monitor.py     #   ADWIN (River) sobre el error de predicción
│   │   ├── retrainer.py         #   champion-challenger + respaldo .prev + promoción
│   │   └── scenario.py          #   escenario aislado con drift natural del RBA (POST /adaptive/scenario)
│   ├── data/                    # JSON servidos a la UI (generados por research/ml) — versionados
│   │   ├── drift_timeline.json  #   experimento F4 (estático vs adaptativo)
│   │   ├── model_metrics.json   #   métricas F2 (XGBoost / Autoencoder / LSTM)
│   │   ├── risk_index.json      #   umbrales por FPR, bandas y tasa de ataque por categoría
│   │   └── adaptive_scenario.json # 3 000 accesos del RBA de dos épocas para el escenario
│   └── artifacts/
│       └── scorer.joblib        # modelo XGBoost servido en /score (GITIGNORED, generado por export_model.py)
├── tests/                       # pytest: health · auth+guard · scoring · features · decision · metrics · model_scorer (SHAP + identidad) · adaptive (loop e2e: drift→promoción)
├── requirements.txt             # runtime de la API (incluye xgboost/joblib/numpy para inferencia)
├── requirements-ml.txt          # deps de entrenamiento (river, mlflow, optuna, …); torch va aparte (LSTM/AE)
├── requirements-dev.txt         # -r requirements.txt + pytest/ruff/black/mypy/httpx2
├── pyproject.toml               # config de ruff/black/mypy/pytest
├── Dockerfile                   # imagen de la API (slim, sin compilador; usuario no root que escribe en data/ y artifacts/)
└── .gitignore
```

---

## 3. Endpoints

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/` | Info + link a `/docs` |
| GET | `/health` | Estado + **scorer servido** (`model`/`heuristic`), `model_version`, umbrales y `auth_required` — smoke-test de la demo |
| POST | `/auth/login` | `{username,password}` → `{access_token}` (demo: `analyst` / `atalaya-demo`) |
| POST | `/score` | `LoginEvent` → `{risk_score, decision(allow/step_up/block), reasons[], model_version}` |
| POST | `/score/explain` | `LoginEvent` → `ScoreResponse` + `base_value`, `contributions[]` (SHAP por feature; en `country_freq`/`asn_freq` añade `raw` —país o ASN— y `context` —cuota y tasa de ataque en train—), `explainer` |
| POST | `/feedback` | Etiqueta del administrador (`event` + `is_fraud` + `case_id` opcional) → persiste, alimenta ADWIN y puede disparar el reentrenamiento automático. Con `case_id`, reenviar el mismo caso no lo cuenta dos veces (`case_status`: `new` · `repeated` · `corrected`) |
| POST | `/adaptive/retrain` | Ciclo champion-challenger manual → `promoted / rejected / not_enough_data` + AUCs |
| POST | `/adaptive/scenario` | Reproduce dos épocas del RBA por el loop en un directorio temporal → detecciones, ciclos, error por tramo y comparación posterior a la promoción; no toca el modelo servido (404 si falta `data/adaptive_scenario.json`). Cuerpo opcional (`ScenarioRequest`): `fraction`, `reviewed_only`, `delay`, `seed`; sin cuerpo, todas las etiquetas en el acto (el escenario publicado). Devuelve `labeling` con cuántas llegaron |
| GET | `/adaptive/status` | Campeón vigente, nº de feedback, drift detectado, último retrain |
| GET | `/metrics/drift` | Serie temporal + resumen del experimento F4 (lee `data/drift_timeline.json`) |
| GET | `/metrics/models` | Métricas por modelo (lee `data/model_metrics.json`) |
| GET | `/metrics/risk-index` | Umbrales, bandas medidas, calibración y peso de cada señal (lee `data/risk_index.json`, sin la tabla de categorías); `thresholds_match` dice si esas bandas son las de los umbrales servidos |

OpenAPI/Swagger en `/docs`. CORS permite `http://localhost:3000` y `http://localhost:3001`
(configurable en `Settings.cors_origins`; 3001 cubre el caso en que Next.js cae ahí porque 3000
ya está ocupado).
`/score*` y `/metrics/*` llevan el guard `require_auth` (JWT Bearer). **Ya está activo**:
`AUTH_REQUIRED=true` por defecto en `config.py` y el frontend envía `Authorization: Bearer`.

**El token dura 8 h** (`access_token_expire_minutes = 480`, configurable con
`ACCESS_TOKEN_EXPIRE_MINUTES` en el `.env`). Estaba en 60 min y caducaba a mitad de una
sustentación: la consola devolvía al login y —hasta que se arregló en `lib/api.ts`— el mensaje
culpaba a la contraseña. En producción conviene bajarlo. **Ojo:** hasta el 2026-09-26 el `.env`
local y el `.env.example` seguían fijando `60`, que pisa el default: el arreglo no estaba activo.

**La consola protege además sus propios datos.** El frontend guarda el mismo JWT en una cookie
httpOnly (`POST /api/session`) y `frontend/middleware.ts` la valida con la misma `SECRET_KEY` antes de
servir `/dashboard/*` o `/api/*`. Sin esto, cualquiera que llegara al puerto de Next leía las 50 000
cuentas, los reportes y la encuesta aunque FastAPI rechazara sus peticiones (medido el 2026-09-26:
`GET /api/users` sin credenciales daba 200).

> **`expose_headers=["X-Response-Time"]` no es decorativo.** El middleware de timing pone esa
> cabecera en cada respuesta y el KPI de latencia del frontend la lee para calcular su P95. Sin
> exponerla, el navegador se la oculta a JavaScript en una petición cross-origin —solo deja ver la
> lista segura— y el indicador se queda «midiendo» para siempre, **sin error ni fallo visible**. Si
> se toca la lista de `expose_headers`, se rompe ese KPI en silencio.

> ℹ️ **Usuarios, accesos y reportes NO están en FastAPI.** Viven en el frontend Next.js con Prisma
> sobre Postgres: `GET /api/users`, `GET /api/users/{id}`, `GET /api/events`, `GET|POST /api/reports`,
> `PATCH /api/reports/{id}` y `GET|POST /api/survey`. (Se llaman *reports*, no *cases*.) Ver
> [`../frontend/Frontend.md`](../frontend/Frontend.md) §7.

---

## 4. Scoring (`services/scoring_service.py`) — pieza clave

`load_scorer()` carga el scorer activo con **degradación elegante** y lo deja en `app.state`
durante el **lifespan** de FastAPI (reemplazable en runtime — prerequisito del loop MLOps):

1. Si existe el artefacto (`Settings.scorer_artifact_path`, default `app/artifacts/scorer.joblib`)
   y se puede cargar → **`ModelScorer`** (XGBoost real).
2. Si no (sin artefacto, o falla la carga) → **`HeuristicScorer`** (reglas explicables).

Cada carga se **loggea** (versión servida, o el motivo del fallback con stacktrace) — un
artefacto corrupto ya no degrada en silencio. Así la API **siempre responde**. Ambos scorers
devuelven el mismo contrato `ScoreResponse` y reusan
`_reasons(event)` para la explicación legible. La decisión sale de umbrales en `config.py`
(`threshold_step_up=0.73`, `threshold_block=0.83`), elegidos por FPR (20 % y 1 %) en la primera
mitad del test del modelo servido y medidos en la segunda (§4.1). Hasta el 2026-09-26 eran 0,4 y 0,7.

**`services/features.py`** mapea el `LoginEvent` de la API a las features del modelo
(`FEATURE_COLS`: `rtt_ms, login_successful, login_hour, is_night, country_mismatch, is_new_device`,
más `country_freq` y `asn_freq` cuando el artefacto trae mapas de frecuencia; la clave de cada
categoría la normaliza `category_key()`)
en **crudo** (XGBoost es invariante a escala). El `LoginEvent` y las features del modelo **no
coinciden 1:1** — este transformador es el puente. **RTT ausente viaja como `NaN`** (missing
nativo de XGBoost): imputar un valor típico inyectaba evidencia falsa de benignidad que
dominaba el score e invertía el ranking (hallazgo documentado en
`research/docs/experiments/2026-07-16-rtt-default-shap-finding.md`).

**Modelo servido (coherente):** se entrena/sirve sobre **`is_attack_ip`** (~10%, la etiqueta
supervisable real del RBA), NO sobre `is_account_takeover` (ultra-escaso → frontera degenerada que
puntuaba incoherente). Tuneado con **Optuna** (`export_model.py --trials`). Versión servida:
`xgboost-is_attack_ip-scale_pos_weight-freq-1.1.0` (8 features; AUPRC 0,4511 · AUC-ROC 0,8727 sobre
su test de 200 000 eventos, `research/docs/experiments/2026-08-17-modelo-servido-auprc.md`).

### 4.1 Qué es el índice de riesgo (y qué no)

Medido en `research/docs/experiments/2026-09-26-indice-de-riesgo.md` y servido por
`/metrics/risk-index` desde `app/data/risk_index.json`:

- **Qué estima:** si el acceso viene de una **IP atacante** (`is_attack_ip`). No es ATO confirmado.
- **No es una probabilidad.** `scale_pos_weight` infla los puntajes altos: en el decil superior el
  modelo marca ~0,86 y la tasa real de ataque es del 40 %. Se lee como un orden.
- **Qué lo mueve:** país (|SHAP| medio 1,497) y red/ASN (1,043) de la IP; hora, resultado del acceso,
  RTT, país distinto al habitual y dispositivo nuevo pesan diez veces menos. La codificación por
  frecuencia da a cada país y a cada ASN un valor propio, así que el modelo aprende la tasa de
  ataque de cada uno en el histórico. Por eso `explain()` adjunta `raw` y `context`: la consola no
  muestra «frecuencia 0,219», muestra «Estados Unidos: el 31,2 % de sus accesos vino de IPs
  atacantes». El signo del SHAP coincide con esa tasa en el 95,2 % (país) y el 97,6 % (red) de los
  casos; el resto son interacciones y categorías raras que la frecuencia agrupa.
- **Bandas vigentes (mitad de evaluación):** Permitir 71,3 % de los accesos · Verificar MFA 25,4 %
  (30,0 % son ataques) · Bloquear 3,3 % (63,0 % son ataques, FPR 1,4 %). Con 0,4/0,7 Bloquear se
  llevaba el 29,1 % de los accesos y al 21,7 % de los legítimos.
- **Condición de servicio:** `/score` envía `login_successful = 1` porque el resultado aún no se
  conoce; forzarlo así en el test baja el AUPRC de 0,4511 a 0,4480. Limitación declarada.

Si se cambian los umbrales en el `.env`, `thresholds_match` pasa a `false` y la consola deja de
mostrar qué contiene cada banda: esas cifras solo valen para los umbrales con que se midieron.

### 4.2 Loop adaptativo en runtime (cierra el OE3)

`POST /feedback` persiste la etiqueta del administrador y alimenta un **ADWIN** con el error
|riesgo − etiqueta|. Al detectar drift (con ≥ `RETRAIN_MIN_SAMPLES`), el **retrainer** entrena
un challenger XGBoost con el feedback (split temporal 70/30) y lo promueve **solo si su AUC
supera estrictamente al campeón** en el holdout: escribe el nuevo `scorer.joblib`, recarga
`app.state.scorer` (sin redeploy) y resetea el monitor. `RETRAIN_AUTO=false` lo deja solo
manual (`POST /adaptive/retrain`); `MLFLOW_TRACKING_URI` activa el registro en MLflow.
Si el servidor de MLflow no responde, el registro **falla rápido** (sin reintentos, timeout de 5 s)
y solo deja un aviso: con los 7 reintentos por defecto del cliente, el ciclo colgaba `/feedback`
~5 min con el lock tomado (medido el 2026-09-24: 307,8 s; lo cubre un test de regresión).
La orquestación vive en `adaptive/service.py` (`AdaptiveLoop`, en `app.state.adaptive`): un
**lock** serializa feedback y reentrenos (los endpoints sync corren en threadpool), y antes de
promover se respalda el campeón como `scorer.prev.joblib` (rollback manual).
Corrida de referencia y hallazgos (ADWIN vs varianza, `min_child_weight`, gate estricto):
`research/docs/experiments/2026-07-17-runtime-mlops-loop.md`.

**Enfriamiento entre ciclos.** ADWIN solo se reinicia al promover: tras un rechazo sigue en
alerta y cada etiqueta nueva disparaba otro reentrenamiento. Ahora un ciclo espera
`RETRAIN_MIN_SAMPLES` etiquetas nuevas desde el anterior (`test_rejected_cycle_waits_for_new_labels`).

**Un caso, una etiqueta (2026-11-17).** La consola manda `case_id` (el `userId` de la cuenta: hay
un reporte por cuenta). Antes, resolver, pulsar «Deshacer» y volver a resolver metía el mismo acceso
dos veces en el feedback, en ADWIN y en el contador de 50. Ahora, si el caso ya está en el loop, la
API no lo vuelve a contar: con la misma etiqueta responde `repeated`; con otra, corrige la etiqueta
en su registro (`FeedbackStore.relabel`, el retador entrena con la vigente) y responde `corrected`.
Sin `case_id` (escenario, prueba de carga) cada envío sigue siendo un acceso nuevo, así que ninguna
cifra medida cambia. Verificado en la consola y contra la API el 2026-11-17.

**AUPRC y origen de la alerta en cada ciclo (2026-11-17).** `RetrainResult` trae, además del AUC
que decide el gate, `champion_auprc` y `challenger_auprc` sobre el **mismo holdout** (informativos:
la regla sigue siendo `challenger_auc > champion_auc`, con ambos AUC redondeados a 4 decimales), y
`alert_source`: `adwin` si `alerted_at` es la alerta de ADWIN, `cycle_start` si el ciclo fue manual
y `alerted_at` es su inicio (entonces Tad mide solo cómputo). MLflow registra los tres. Responde a
la obs. 2 del jurado: `2026-11-17-observaciones-jurado.md` §2.2.

**Escenario con drift natural (`POST /adaptive/scenario`).** Reproduce 3 000 accesos del RBA
—1 500 de junio de 2020, cuando el modelo aún acierta, y 1 500 de enero de 2021, con drift
natural— por el mismo `AdaptiveLoop`, en un directorio temporal y sin MLflow: no toca el modelo
servido, el feedback ni el historial. Tras promover, el campeón original sigue puntuando en la
sombra para medir si la adaptación ayudó. Evidencia: `2026-09-26-escenario-adaptacion-rba.md`.
ADWIN alerta 163 accesos después del cambio (el error del campeón sube de 0,212 a 0,398); el
primer retador se rechaza y el segundo gana el gate por +0,001 de AUC, entrenado sin ningún
acceso de enero; en los 1 286 accesos siguientes mejora el AUC (+0,021) pero no el AUPRC
(−0,015). El error baja a 0,137 sobre todo porque el retador sale calibrado, no porque separe mejor.
Sobre el holdout del propio gate, el retador promovido tenía menor AUPRC (0,4236 frente a 0,4534;
`2026-11-17-observaciones-jurado.md` §2.2), y cada ciclo del escenario ahora lo devuelve. El
escenario entrega la etiqueta de cada acceso en el acto; con etiquetado parcial, con retraso o solo
de los casos marcados, ver `2026-11-17-disponibilidad-etiquetas.md`.

**Cómo llegan las etiquetas (2026-11-17).** `ScenarioRequest` elige la política: `fraction` (cada
acceso recibe etiqueta si un sorteo con `seed` sale bajo esa fracción), `reviewed_only` (solo los
que el modelo vigente marca, riesgo ≥ `THRESHOLD_STEP_UP`) y `delay` (la etiqueta del acceso i llega
al puntuar el i + `delay`; las que caerían después del último acceso no llegan). Cada acceso se
puntúa con el modelo vigente; el error de la línea de tiempo y de `error_before`/`error_after` se mide
sobre **todos** los accesos con su etiqueta real, llegue o no al loop, así que sin cuerpo las cifras
son las publicadas. `labeling` trae además `adwin_error_before`/`adwin_error_after`: la media del
`prediction_error` de las etiquetas que ADWIN recibe mientras puntúa el campeón original, por época
del acceso (con solo los casos marcados, 0,6024 → 0,6716: ya alto antes del cambio, por eso no
alerta). Verificado el 2026-11-17: sin cuerpo reproduce exacto el escenario del 2026-09-26, y las 33
filas de `2026-11-17-disponibilidad-etiquetas.csv` coinciden en alerta, promoción, ciclos,
etiquetas, error que ve ADWIN y AUPRC posterior.

**Explicabilidad (SHAP):** `scorer.explain(event)` (`/score/explain`) devuelve la contribución de
cada feature al riesgo. Usa el **SHAP nativo de XGBoost** (`booster.predict(dmatrix, pred_contribs=True)`,
TreeSHAP en espacio log-odds) — **sin** la librería `shap` ni dependencias nuevas. El último término
es el `base_value`. El `HeuristicScorer` (fallback) explica con los pesos de sus reglas
(`explainer="heuristic"`). `/score` se mantiene lean (no calcula SHAP) para no afectar el P95.
La **hoja de usuario** no reconstruye eventos: muestra el SHAP **precalculado del login de mayor
riesgo** (columna `User.shap`, generada por `export_users_dataset.py`) → coherente con el `risk_max`.

---

## 5. Datos servidos y cómo se generan

Los JSON en `app/data/` y el modelo en `app/artifacts/` los produce `../research/ml/`:

```bash
# (con el venv de backend activo, deps ML instaladas: pip install -r requirements-ml.txt)
# Modelo servido en /score (XGBoost tuneado con Optuna sobre is_attack_ip — coherente):
python research/ml/export_model.py --csv research/data/raw/rba/rba-dataset.csv --nrows 1000000 --trials 30

# Métricas de modelos (/metrics/models) — los 3 tuneados/mejorados:
# Es la configuración del D3 oficial (8 features: country_freq + asn_freq). OJO: en el equipo
# actual no reproduce el 0,4846 al último decimal (da 0,4840; 2026-11-17-d3-reproducibilidad.md):
# no regenerar model_metrics.json sin decidirlo. Sin --freq-encoding da 0,1943 (otro experimento).
OMP_NUM_THREADS=12 python research/ml/train.py --models xgb,ae,lstm --csv research/data/raw/rba/rba-dataset.csv --target is_attack_ip --nrows 300000 --freq-encoding --freq-cols country,asn --out backend/app/data/model_metrics.json

# Experimento de drift (/metrics/drift):
python research/ml/adaptive/experiment.py --out backend/app/data/drift_timeline.json

# Índice de riesgo (/metrics/risk-index y el contexto de categoría de /score/explain):
python -m research.ml.evaluate_served --operating-point --csv research/data/raw/rba/rba-dataset.csv

# Drift natural por ventanas + datos del escenario de /adaptive/scenario (~11 min):
python -m research.ml.adaptive.runtime_scenario

# Usuarios para Postgres (los sirve el frontend vía Prisma, no FastAPI). Exige USER_ID_SALT:
USER_ID_SALT=<secreta> python research/ml/export_users_dataset.py --csv research/data/raw/rba/rba-dataset.csv --nrows 2500000 --max-users 50000
# luego, en frontend/: pnpm db:seed
```

> **La sal de los identificadores.** `export_users_dataset.py` ya no trae una sal por defecto: sin
> `USER_ID_SALT` (o `--salt`) se niega a correr. La base sembrada del prototipo se generó con una sal
> de desarrollo que no se publica. Como las 50 000 cuentas se muestrean sobre los identificadores ya
> seudonimizados, otra sal da otra muestra de cuentas en la consola; el modelo, los JSON de
> `app/data/` y las cifras de la tesis no cambian. Con el dataset público, un hash de sal conocida se
> puede revertir al seudónimo del RBA (que ya es un número aleatorio, no una persona); en un
> despliegue real, la sal es secreta. La consola, además, difumina el tramo central del identificador.

> **El RBA (8.4 GB)** vive en `research/data/raw/rba/rba-dataset.csv` y está **gitignored**
> (no se versiona un CSV de 8.4 GB). El `scorer.joblib` también es gitignored. Los JSON de `app/data/`
> sí se versionan (son pequeños y hacen que la UI muestre datos reales sin re-ejecutar nada).

> **Regenerar `drift_timeline.json` en otra máquina puede cambiar las cifras.** D1 y D4 entrenan con
> `baseline_xgb.py` (`n_jobs=-1`) y dependen del número de hilos, no solo de la semilla. Verificado el
> 2026-09-24: con 1 o 4 hilos, o en Linux, D4 difiere del JSON versionado y D1 da otra TDD; solo
> reproduce idéntico con los 12 hilos del equipo de referencia (Windows). La evidencia fechada no cambia.

> **Reconstruir el modelo servido en otro equipo (2026-10-02).** Tras formatear el equipo de
> referencia, el modelo y la base se rehicieron en otro Windows (16 hilos, Python 3.11.9 y las
> versiones fijadas de `requirements-ml.txt`) limitando XGBoost a 12 hilos con `OMP_NUM_THREADS=12`.
> Con `export_model.py --nrows 1000000 --trials 30`, las seis métricas coincidieron hasta el último
> decimal con la corrida servida `d30bc5c8` de `mlruns_summary.csv`, `evaluate_served
> --operating-point` dio un `risk_index.json` idéntico byte a byte y `export_users_dataset.py`, con la
> sal de desarrollo original, los mismos 50 000 perfiles. Antes de sembrar, compara siempre con esa corrida.

### El pipeline `research/ml/`
- `data/load.py` — carga del RBA (columnas → snake_case). Etiqueta: `is_account_takeover`.
- `data/synthetic.py` — generador tipo-RBA con señales probabilísticas (para correr sin el CSV).
- `data/features.py` — `FEATURE_COLS`, `build_features_frame`, `build_feature_matrix` (sin fuga: `is_attack_ip`/`is_account_takeover` son etiquetas, no features).
- `data/preprocess.py` — split **temporal** + escalado (fit en train) + SMOTE (solo train).
- `data/drift_injection.py` — concept drift sintético (abrupt/gradual/recurrent · covariate/concept).
- `models/` — `baseline_xgb.py`, `autoencoder.py` (PyTorch), `lstm.py` (PyTorch).
- `metrics.py` — AUPRC (primaria), AUC-ROC, F1, recall@FPR≤1%.
- `models/baseline_xgb.py` — `train_xgb` + **`tune_xgb`** (búsqueda Optuna, AUPRC en holdout temporal).
- `train.py` — entrena los 3 baselines + MLflow. XGBoost con **Optuna** (`--trials`); AE/LSTM con
  entrenamiento por **minibatches** y más capacidad/épocas.
- `adaptive/experiment.py` — **F4**: estático vs adaptativo (River/ADWIN + reentrenamiento).
- `export_model.py` — entrena (Optuna) y exporta el `scorer.joblib` servido (default `is_attack_ip`).
- `export_users_dataset.py` — exporta ~50k perfiles (JSONL) para sembrar `users`, **incluyendo el
  SHAP del login de mayor riesgo** de cada usuario (columna `User.shap`), con ese acceso (`shap.event`:
  hora, país, ASN, dispositivo, resultado) y el país y el ASN detrás de cada `*_freq`. La consola
  muestra el acceso que explica y lo reenvía tal cual a `/feedback`. Lo consume `frontend/prisma/seed.mjs`.
- `evaluate_served.py --operating-point` — umbrales por FPR, bandas, calibración, peso de cada señal
  y tasa de ataque por país y red; escribe `app/data/risk_index.json` y el documento fechado.

---

## 6. Resultados de referencia

La autoridad es [`../research/docs/trazabilidad-dimensiones.md`](../research/docs/trazabilidad-dimensiones.md),
con su evidencia fechada; este resumen no la sustituye.

- **D3 · baselines** (RBA real, `is_attack_ip`): XGBoost AUPRC **0,4846** / AUC-ROC 0,8906 /
  recall@FPR 1 % 0,2093 · LSTM 0,2542 / 0,8174 · Autoencoder 0,0902 / 0,5237.
- **D4 · drift:** TR = **9 000 eventos** con el generador `sign_flip`.
- **D5 · carga:** `/score` LP95 = **13 ms** a 25 usuarios · TH **184,3 req/s**, 0 fallos.

Las de junio («XGBoost 0,20», «P95 19 ms», «347 req/s») son de código y protocolo que ya no existen.

---

## 7. Cómo correrlo

```powershell
cd backend
py -3.11 -m venv .venv ; .\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt          # API + tests
uvicorn app.main:app --port 8000             # http://localhost:8000/docs
pytest ; ruff check . ; black --check . ; mypy app tests   # calidad (CI corre lo mismo)
```

Con Docker (desde la raíz): `docker compose up -d` (db + api + mlflow) · `--profile full` añade el
frontend. `pull_policy: build` reconstruye la imagen en cada `up` (~2 s si nada cambió): sin eso,
Compose reutilizaba una imagen del 2026-06-07 sin `/adaptive/*`, sin curvas y sin `expose_headers`.
Desde el 2026-11-23 Postgres se publica en `localhost:5433` (otro Postgres con reinicio automático le
quitaba el 5432) y `db`, `api` y `mlflow` llevan `restart: unless-stopped`: vuelven solos al
reiniciar Docker Desktop. El estado del loop sobrevive a ese reinicio (el contenedor no se recrea).

---

## 8. Limitaciones actuales / deuda

- **Usuarios y casos → PostgreSQL (hecho):** ya **no** los sirve FastAPI. Viven en **Next.js + Prisma
  sobre Postgres** (`frontend/app/api/users` con 50.000 usuarios reales; `frontend/app/api/reports`
  con la cola de casos, más `frontend/app/api/events` para los 209.959 accesos del RBA). Se retiraron
  del backend `app/db/` (SQLAlchemy) y `app/api/routes/users.py` por quedar obsoletos. Ver
  `.claude/00-PROYECTO.md`.
- `/metrics/*` aún leen **JSON precalculados** (generados por `research/ml/`), no una BD — y está
  bien: son resultados de experimentos, no datos operacionales. Están tipados con response
  models (`schemas/metrics.py`) y un archivo corrupto responde vacío (con log) en vez de 500.
- El loop adaptativo runtime (§4.2) reentrena sobre el feedback etiquetado acumulado — la
  validación científica a escala del mecanismo drift→recuperación sigue siendo el experimento
  F4 offline (`research/ml/adaptive/experiment.py`).
- **Adaptación con pocas etiquetas (medido con drift natural).** Con historial largo anterior al
  drift, el retador aprende sobre todo de la época vieja y el gate por AUC sin margen promueve por
  diferencias mínimas; un retador de cientos de etiquetas no alcanza en AUPRC a un campeón entrenado
  con millones. Entrenar solo con etiquetas posteriores a la alerta tampoco lo resolvió (sonda en
  memoria, sin evidencia fechada). Se mantiene el método que describe la tesis (decisión del
  2026-09-26) y queda como limitación declarada; son trabajo futuro el gate por AUPRC con margen y
  continuar el entrenamiento del campeón (warm start) en vez de un retador desde cero.
- El login usa un usuario demo desde config (comparación en tiempo constante; no hay tabla de
  usuarios real). El guard JWT de `/score*` y `/metrics/*` existe, está testeado y **está encendido**
  (`AUTH_REQUIRED=true`); el frontend envía el header desde el refactor de 2026-08-30.
- ATO real del RBA es ultra-escaso → la validación supervisada con datos reales usa `is_attack_ip`.
- **En Docker el estado del loop es efímero:** feedback, historial y modelo promovido viven en la capa
  del contenedor y se pierden al recrearlo; cada imagen nueva arranca del modelo oficial. No se monta
  un volumen sobre `app/data/` a propósito: taparía los JSON versionados y volvería a servir cifras viejas.
