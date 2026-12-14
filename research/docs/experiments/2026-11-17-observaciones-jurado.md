# Evidencia para las observaciones del jurado (pre-sustentación del 06/11/2026)

**Fecha de medición:** 2026-11-17 (las reproducciones de `runtime_scenario` y `survey_stats` de
§2.1 y §4.1 se corrieron la noche del 2026-11-16, entre las 23:40 y las 23:50 hora local)
**Para:** tesis v5 · levantamiento de las 5 observaciones del presidente del jurado sobre la v4
**Entorno:** `backend/.venv` (Python 3.11.9 · xgboost 3.2.0 · scikit-learn 1.9.1 · river 0.26.1 ·
scipy 1.17.1 · pandas 2.3.3), semilla 42, artefacto servido
`xgboost-is_attack_ip-scale_pos_weight-freq-1.1.0` sin modificar
**CSV:** [`2026-11-17-observaciones-jurado-etiquetas.csv`](2026-11-17-observaciones-jurado-etiquetas.csv) ·
[`-gate.csv`](2026-11-17-observaciones-jurado-gate.csv) ·
[`-epocas.csv`](2026-11-17-observaciones-jurado-epocas.csv) ·
[`-encuesta.csv`](2026-11-17-observaciones-jurado-encuesta.csv)

Esta corrida no entrena ni reemplaza el modelo servido, no cambia la regla del gate, los umbrales
(95 %, 100 ms, α ≥ 0,70, 0,73/0,83), los indicadores ni las fórmulas, y no agrega ni quita pruebas.
Lo nuevo es de solo lectura: `research/ml/observaciones_jurado.py` y la función `feldt_ci()` de
`research/ml/survey_stats.py`. Las salidas de los scripts que regeneran documentos fechados se
mandaron a un directorio temporal (`<tmp>`), sin pisar los del 2026-09-26.

El RBA es un conjunto **sintetizado**; el cambio de época que se usa en §2 es **drift natural** del
propio RBA, no inducido.

## Resumen

| Obs. | Cifra nueva | § |
|---|---|---|
| 1 | En el primer 1 000 000 de accesos (modelo servido): 99 534 positivos de `is_attack_ip` y 11 de `is_account_takeover`; 7 de los 11 ATO vienen de una IP atacante. El test del servido (200 000) tiene 22 210 positivos de `is_attack_ip` y **0 ATO** | 1.2–1.3 |
| 1 | En los 300 000 de D3: 27 652 positivos de `is_attack_ip` y 5 ATO; el test (60 000) tiene 5 188 y **1 ATO**, que no es IP atacante | 1.2–1.3 |
| 2 | El escenario con drift natural reproduce exacto (veredictos, AUC del gate y comparación posterior) | 2.1 |
| 2 | En el veredicto promovido (1 713) el retador gana el gate por AUC-ROC (0,8619 > 0,8609) y **pierde en AUPRC sobre el mismo holdout** (0,4236 < 0,4534) | 2.2 |
| 2 | Campeón antes de cualquier promoción: AUPRC 0,4866 en los 1 500 accesos previos al cambio y 0,3289 en los 1 500 posteriores. Objetivo del 95 %: 0,4623. El modelo adaptado tras la promoción (0,2965) **no** lo alcanza | 2.3 |
| 3 | En las corridas controladas cada evento llega etiquetado en el acto (100 %); en operación la etiqueta es la resolución del administrador y solo existe para los casos revisados | 3 |
| 4 | ISA del bloque D6 (HE4, ítems 14 a 19) = **78,89 %**, aparte del ISA global de 78,33 %. α de D6 = 0,5864, IC 95 % de Feldt [0,0747; 0,8628] | 4.2 |

---

## §1 · Obs. 1 · Etiqueta sustituta (conteo; no se entrena nada)

### 1.1 Dónde se fija la etiqueta

| Script | Fuente | Qué fija |
|---|---|---|
| `train.py` (D3) | `research/ml/train.py:179-183` (`--target`, **default `is_account_takeover`**) · `:221` (`frame_to_matrix(feats, args.target, …)`) | La etiqueta sale del argumento. D3 usa `is_attack_ip` porque su comando lo pasa: `--target is_attack_ip --nrows 300000` (`2026-08-15-fuga-lstm-y-optuna.md:9`, `2026-08-15-codificacion-frecuencia.md:38`) |
| `export_model.py` (modelo servido) | `research/ml/export_model.py:48` (`--target`, default `is_attack_ip`) · `:93` (`frame_to_matrix`) · `:123` (la versión del artefacto lleva el target) | `is_attack_ip` por defecto; la versión servida se llama `xgboost-is_attack_ip-…` |
| `evaluate_served.py` | `research/ml/evaluate_served.py:568` (`--target`, default `is_attack_ip`) · `:69` (`frame_to_matrix` en `served_split`) | `is_attack_ip` por defecto |
| Conversión común | `research/ml/data/features.py:138` | `y = feats[label].astype("float").fillna(0)`: un faltante cuenta como 0 |
| Escenario de §2 | `research/ml/adaptive/runtime_scenario.py:73` | La etiqueta de cada acceso del escenario es `is_attack_ip` |

Definiciones del README del RBA (`research/data/raw/rba/README.md:64-65`, descargado de Zenodo, no
versionado): `Is Attack IP` marca que la IP figura en un conjunto de datos de atacantes conocidos;
`Is Account Takeover` marca que el equipo de respuesta a incidentes del servicio identificó el
intento como apropiación de cuenta.

`research/ml/data/load.py:7-11` y `:40` (`LABEL = "is_account_takeover"`) conservan el diseño
inicial —ATO como objetivo e `is_attack_ip` solo para análisis—; ninguno de los comandos de D3 ni del
modelo servido usa ese valor por defecto.

### 1.2 Positivos por tramo

```bash
python -m research.ml.observaciones_jurado etiquetas
```

Mismo camino de datos que el código: `load_rba(nrows)` → `build_features_frame` (ordena por
`login_timestamp`, `features.py:36`) → `frame_to_matrix` → `temporal_split` con corte 80/20
(`preprocess.py:39-51`). Fuente: `research/ml/observaciones_jurado.py:57-100`.

| Segmento | Tramo | Accesos | `is_attack_ip` = 1 | % | `is_account_takeover` = 1 |
|---|---|---|---|---|---|
| D3 · 300 000 (`train.py`) | train | 240 000 | 22 464 | 9,36 % | 4 |
| | test | 60 000 | **5 188** | 8,65 % | **1** |
| | total | 300 000 | 27 652 | 9,22 % | 5 |
| Modelo servido · 1 000 000 (`export_model.py`, `evaluate_served.py`) | train | 800 000 | 77 324 | 9,67 % | 11 |
| | test | 200 000 | **22 210** | 11,11 % | **0** |
| | total | 1 000 000 | 99 534 | 9,95 % | **11** |

Ninguna de las dos etiquetas tiene faltantes en estos tramos, así que el `fillna(0)` no altera los
conteos. Controles contra cifras ya publicadas: los 5 188 positivos del test de D3 coinciden con
`metodologia-datos.md:73`; los 22 210 del test del servido, con
`2026-08-17-modelo-servido-auprc.md:24`; los 11 ATO del millón, con la cifra que hasta hoy solo
estaba en `metodologia-datos.md:90-91` y, citada, en `2026-08-15-codificacion-frecuencia.md:94`.

### 1.3 Tabla cruzada 2×2

| Segmento | Tramo | ATO = 1 e IP atacante = 1 | ATO = 1 e IP atacante = 0 | ATO = 0 e IP atacante = 1 | ATO = 0 e IP atacante = 0 |
|---|---|---|---|---|---|
| D3 · 300 000 | train | 1 | 3 | 22 463 | 217 533 |
| | test | 0 | 1 | 5 188 | 54 811 |
| | total | 1 | 4 | 27 651 | 272 344 |
| Servido · 1 000 000 | train | 7 | 4 | 77 317 | 722 672 |
| | test | 0 | 0 | 22 210 | 177 790 |
| | total | **7** | **4** | 99 527 | 900 462 |

Lectura: el modelo aprende y se evalúa contra `is_attack_ip`, el fenómeno etiquetado. De los 99 534
accesos marcados como IP atacante en el millón, 7 son ATO confirmados (0,0070 %); de los 11 ATO, 4 no
vienen de una IP atacante. El test del modelo servido no contiene ningún ATO y el de D3 contiene uno,
que no es IP atacante: con estos tramos no se puede medir la detección de apropiaciones confirmadas.

---

## §2 · Obs. 2 · El gate del escenario con drift natural

### 2.1 Reproducción del escenario

```bash
python -m research.ml.adaptive.runtime_scenario --measure 2,5,9,14,20,26 --before 9 --after 26 \
  --n 1500 --seed 42 --date 2026-09-26 --out-json <tmp>/adaptive_scenario.json --out-dir <tmp>
```

Es el comando de `2026-09-26-escenario-adaptacion-rba.md:8`; `--date`, `--out-json` y `--out-dir`
solo cambian dónde escribe, para no pisar `backend/app/data/adaptive_scenario.json` ni los `.md`
fechados.

| Concepto | Publicado (2026-09-26) | Reproducción | ¿Exacto? |
|---|---|---|---|
| `adaptive_scenario.json` (3 000 accesos) | versionado | idéntico byte a byte | sí |
| `2026-09-26-drift-natural-rba.csv` y `.md` | — | idénticos byte a byte | sí |
| Primera detección de ADWIN | evento 1 663 | evento 1 663 | sí |
| Veredicto en 1 663 | rejected · 0,8717 / 0,8660 | rejected · 0,8717 / 0,8660 | sí |
| Veredicto en 1 713 | promoted · 0,8609 / 0,8619 | promoted · 0,8609 / 0,8619 | sí |
| Tras la promoción (1 286 accesos, 120 ataques) | AUC 0,8197 → 0,8403 · AUPRC 0,3118 → 0,2965 | ídem | sí |
| Error medio antes / después / tras la promoción | 0,2121 / 0,3975 / 0,1367 | ídem | sí |
| Tad del ciclo promovido | 0,98 s | 0,59 s | **no** (tiempo de reloj) |
| Duración de la reproducción | 9,3 s | 3,3 s | **no** (tiempo de reloj) |
| Versión del modelo final | `xgboost-feedback-1714ev-20260926230159` | `xgboost-feedback-1714ev-20261117045033` | solo cambia la marca de hora |

El Tad y la duración son segundos de cómputo de la máquina en el momento de la corrida
(`retrainer.py:108-111`, `scenario.py:40`); el documento del 2026-09-26 ya declara el Tad como
tiempo de cómputo, y ni `trazabilidad-dimensiones.md` ni la guía de redacción los citan.

### 2.2 Cada veredicto del gate, con el AUPRC al lado

```bash
python -m research.ml.observaciones_jurado gate --scenario <tmp>/adaptive_scenario.json
```

Corre `app.adaptive.scenario.run_scenario` sin cambios. En memoria, y solo en ese proceso, envuelve
`run_retrain` y la fábrica del `XGBClassifier` del retador para quedarse con el modelo ya entrenado;
con el mismo split, el mismo vector y las mismas puntuaciones que `retrainer.py:51-72` recalcula el
AUC y se detiene si no coincide con el que decidió el gate (`observaciones_jurado.py:122-242`,
control en `:182`). Coincidió en los dos ciclos. El AUPRC se calcula al lado; la regla no se toca.

| | Evento 1 663 | Evento 1 713 |
|---|---|---|
| Feedback acumulado | 1 664 | 1 714 |
| Campeón que se compara | `xgboost-is_attack_ip-scale_pos_weight-freq-1.1.0` | ídem |
| **Tramo de entrenamiento del retador** (70 % más antiguo) | accesos 0–1 163 (1 164) | accesos 0–1 198 (1 199) |
| … posteriores al cambio de época | 0 | 0 |
| … ataques | 107 | 109 |
| **Holdout del gate** (30 % más reciente) | accesos 1 164–1 663 (500) | accesos 1 199–1 713 (515) |
| … posteriores al cambio de época | 164 | 214 |
| … ataques (total / posteriores al cambio) | 50 / 18 | 56 / 26 |
| AUC-ROC campeón · retador | 0,8717 · 0,8660 | 0,8609 · **0,8619** |
| AUPRC campeón · retador | 0,4595 · 0,4160 | **0,4534** · 0,4236 |
| Veredicto del gate (AUC-ROC) | rechazado | **promovido** (+0,0010 de AUC) |
| Diferencia de AUPRC del retador frente al campeón | −0,0435 | **−0,0298** |

La promoción del evento 1 713 se autorizó con **AUC-ROC** (0,8619 > 0,8609) sobre los 515 accesos más
recientes del feedback. Sobre ese mismo holdout el retador tiene **menor AUPRC** que el campeón
(0,4236 frente a 0,4534), y su tramo de entrenamiento no contiene ningún acceso posterior al cambio.

### 2.3 El campeón antes de cualquier promoción y el objetivo del 95 %

Misma ejecución que 2.2. El campeón servido puntúa por la misma vía que el escenario
(`Scorer.score(LoginEvent)`), sin que intervenga ninguna promoción.

| Tramo del escenario | Accesos | Ataques | AUPRC del campeón | AUC-ROC del campeón |
|---|---|---|---|---|
| Previos al cambio (0–1 499; 7–21 jun 2020) | 1 500 | 139 | **0,4866** | 0,8871 |
| Posteriores al cambio (1 500–2 999; 1–8 ene 2021) | 1 500 | 146 | 0,3289 | 0,8166 |
| Tras la promoción (1 714–2 999) · campeón en la sombra | 1 286 | 120 | 0,3118 | 0,8197 |
| Tras la promoción (1 714–2 999) · modelo adaptado | 1 286 | 120 | **0,2965** | 0,8403 |

| Concepto | Valor |
|---|---|
| Objetivo del 95 % = 0,95 × AUPRC previo de la reproducción | 0,95 × 0,4866 = **0,4623** |
| ¿El modelo adaptado lo alcanza tras la promoción? | **No** (0,2965 < 0,4623) |

El 0,4866 es el AUPRC de los 1 500 accesos muestreados por la API; no es el 0,477 de
`2026-09-26-drift-natural-rba.md`, que mide la ventana completa de 1 000 000 de accesos con el
pipeline de investigación. El TR de D4 (9 000 eventos, 3/3 semillas con `sign_flip` y
`retrain_window` = 5 000) sigue siendo el de drift **inducido** sobre el generador sintético
(`2026-08-15-d4-analisis-recuperacion.md`, `2026-08-17-generadores-drift.md`); aquí no se redefine.

### 2.4 Confirmación en código

| Afirmación | Fuente | ¿Confirmada? |
|---|---|---|
| El gate compara AUC-ROC (`roc_auc_score`) del campeón y del retador | `backend/app/adaptive/retrainer.py:13`, `:73-74` | sí |
| Promueve solo si `challenger_auc > champion_auc`, sin margen | `retrainer.py:76-78` (`if result.challenger_auc <= result.champion_auc: rejected`) | sí, **sobre los AUC redondeados a 4 decimales** (`:73-74`) |
| El holdout es el 30 % más reciente del feedback | `retrainer.py:25` (`HOLDOUT_FRACTION = 0.3`), `:53-54` (split temporal sin barajar), `:71-72` | sí |
| El retador se entrena con el 70 % más antiguo de **todo** el feedback acumulado | `retrainer.py:39` (`store.read_all()`), `:69` (`fit(matrix[:split], …)`) | sí |
| El retador no usa `scale_pos_weight` | `retrainer.py:66-68` (`n_estimators=50, max_depth=3, min_child_weight=0`) | sí |
| El campeón entra al gate con su `risk_score` | `retrainer.py:71`; `risk_score` redondeado a 4 decimales en `backend/app/services/scoring_service.py:193` | sí |

---

## §3 · Obs. 3 · Cuándo llegan las etiquetas

Lectura de código; sin experimentos nuevos.

| Corrida | Fuente de la etiqueta | Cuándo la recibe el detector respecto de la puntuación | Fracción etiquetada | Qué error ve ADWIN | Cuándo y con qué datos se reentrena | Granularidad de Tdet y TR | Fuente |
|---|---|---|---|---|---|---|---|
| **D1** · `drift_suite.py` | Regla lineal-logística sobre el generador sintético; el cambio se induce (regla B en *concept*; desplazamiento de `rtt_ms` y `login_hour` en *covariate*) | En el acto: se puntúa una ventana de 1 000 y sus 1 000 etiquetas entran a ADWIN enseguida, evento por evento | 100 % | Binario: `(score ≥ 0,5) ≠ y`; ADWIN δ = 0,002, reiniciado tras cada alerta | No se reentrena: el modelo se entrena una vez con el 20 % inicial | Tdet por evento (`start + offset`); TR no aplica | `research/ml/adaptive/drift_suite.py:66-81`, `:95`, `:114-128`, `:136`, `:140-148`, `:157` · `research/ml/adaptive/drift_monitor.py:11-18` |
| **D4** · `experiment.py` / `recovery_sweep.py` | Regla sintética `make_concept_drift_labels` (`sign_flip`), cambio en el evento 15 000 | Prequential por ventanas de 1 000: la ventana se puntúa y sus etiquetas alimentan ADWIN en el acto | 100 % | Binario del modelo adaptativo con umbral 0,5 | Cuando se acumulan `retrain_window` = 5 000 eventos etiquetados desde el cierre de la ventana que detectó; con `fresh`, solo esos 5 000. ADWIN se reinicia tras reentrenar | Detección registrada al **cierre** de la ventana (`end`); TR = inicio de la primera ventana que alcanza el objetivo − 15 000. Ambos en múltiplos de 1 000 (semilla 42: detección en 16 000 → Tdet = 1 000; TR = 9 000) | `research/ml/adaptive/experiment.py:69-70`, `:81-124`, `:165-178`, `:181-185`, `:189-205`, `:211`, `:261-263`, `:278` · `recovery_sweep.py:102-108` |
| **D2** · loop del 2026-08-17 | Bloque 1: 1 362 `POST /feedback` de la prueba de carga con `is_fraud` al azar (p = 0,1). Bloque 2: 2 000 eventos con una regla inducida (09–17 h y dispositivo conocido). [NO DISPONIBLE: el script que inyectó el bloque 2 no está versionado; solo consta su regla en el documento] | Con cada `POST /feedback`; la API puntúa el evento con el campeón vigente en ese momento y usa su etiqueta en el acto | 100 % del feedback inyectado. Los eventos del feedback no son los puntuados por `/score` en la prueba de carga: cada petición genera su propio evento aleatorio | Continuo: `abs(riesgo − etiqueta)` | A mano, con `POST /adaptive/retrain` (`RETRAIN_AUTO=false`), sin exigir alerta de ADWIN ni 50 etiquetas; con todo el feedback acumulado, 70/30 temporal (ciclo 1 sobre 1 362, ciclo 2 sobre 3 362) | Sin Tdet ni TR en eventos. Tad en reloj = `promoted_at − alerted_at`; `alerted_at` es la alerta de ADWIN si la hubo y, si no, el inicio del ciclo. [NO DISPONIBLE: el registro de MLflow guarda `alerted_at` pero no si provino de una alerta de ADWIN] | `2026-08-17-loop-runtime-promocion-rechazo.md:28-47` · `research/load/locustfile.py:44-54`, `:77-84` · `backend/app/api/routes/adaptive.py:32-49` · `backend/app/adaptive/service.py:50-62`, `:70-72` · `retrainer.py:39-40`, `:54`, `:108-111` · `mlruns_summary.csv` filas 61-62 |
| **Escenario natural** 2026-09-26 | `is_attack_ip` del RBA de cada acceso | En el mismo paso en que se puntúa: `submit_feedback` puntúa el acceso con el modelo vigente y usa su etiqueta en el acto, como si un analista lo hubiera etiquetado al instante | 100 % (3 000 de 3 000) | Continuo: `abs(riesgo − etiqueta)`; ADWIN de river con parámetros por defecto | Automático: el primer ciclo, en la misma etiqueta que dispara la alerta (1 663); luego uno cada 50 etiquetas mientras siga la alerta (1 713). Datos: todo el feedback acumulado, 70 % más antiguo para entrenar y 30 % más reciente para el gate. Una promoción reinicia ADWIN | Detección y ciclos registrados por acceso (+163 respecto del cambio); Tad en segundos de cómputo | `runtime_scenario.py:73` · `backend/app/adaptive/scenario.py:52-58`, `:60-73`, `:76-88` · `service.py:50-62`, `:85-87` · `backend/app/adaptive/drift_monitor.py:10-21` · `retrainer.py:39`, `:54`, `:69-77` |
| **Operación** (API y consola) | La resolución del administrador: cualquier acción distinta de «falso positivo» se envía como fraude. No es `is_attack_ip` ni un ATO confirmado por un equipo de incidentes | Cuando el administrador resuelve el caso, con el retraso que tome el análisis. La API vuelve a puntuar el evento con el campeón vigente al recibir la etiqueta (coincide con la puntuación que vio el administrador mientras no haya habido una promoción entre medio). El envío es *best-effort*: si falla, el caso queda resuelto en Postgres sin feedback | Solo los casos que el administrador abre y resuelve. [NO DISPONIBLE: no hay medición de la fracción revisada en operación] | Continuo: `abs(riesgo − etiqueta)`, solo sobre los casos revisados; ADWIN y el contador de 50 avanzan por etiqueta, no por acceso puntuado | Con `RETRAIN_AUTO=true`, cuando ADWIN alerta y hay ≥ 50 etiquetas desde el último ciclo; con todo el feedback acumulado, 70/30. Una promoción reemplaza el modelo servido | Tdet y TR no se registran; el loop cuenta etiquetas, no accesos. Tad en minutos de reloj desde la alerta | `frontend/components/dashboard/use-case-report.ts:123-139` (`:133`: `submitFeedback(event, action !== "false_positive")`) · `adaptive.py:27-41` · `service.py:50-62` · `backend/app/config.py:48-49` · `retrainer.py:88-111` |

Contraste con la lectura del pedido:

| Corrida | ¿Se confirma? | Precisión |
|---|---|---|
| D1 | sí | La puntuación va por lotes de 1 000, pero cada etiqueta entra a ADWIN por separado y la alerta se fecha en el evento |
| D4 | sí | La detección se fecha en el cierre de la ventana y la recuperación en el inicio de la ventana que alcanza el objetivo |
| D2 | sí | El bloque 1 son los `POST /feedback` de la prueba de carga (etiqueta aleatoria); los ciclos manuales no requieren alerta de ADWIN |
| Escenario natural | sí | El primer ciclo no espera 50 etiquetas: ocurre en la alerta misma, porque el contador parte de cero (`service.py:60`); desde ahí, uno cada 50 |
| Operación | sí | La etiqueta es la decisión del administrador (toda acción salvo «falso positivo»), y el error que ve ADWIN usa el riesgo recalculado al recibirla |

**Cómo condiciona los tiempos expresados en eventos.** En D1, D4 y el escenario natural cada evento
puntuado llega etiquetado en el acto, así que «eventos» y «etiquetas» son lo mismo: el Tdet de +163
del escenario y el TR de 9 000 de D4 cuentan etiquetas que el detector recibió sin demora. En
operación ADWIN y el contador de 50 solo avanzan cuando llega una resolución, de modo que esas cifras
equivalen a 163 o 9 000 **etiquetas** revisadas, no a accesos puntuados, y su duración en tiempo
depende del ritmo de resolución. [NO DISPONIBLE: el ritmo de etiquetado en operación no está medido;
no se puede expresar Tdet ni TR en tiempo de operación.]

**Sensibilidad medida.** `2026-11-17-disponibilidad-etiquetas.md` repite el escenario natural con el
mismo código, variando qué accesos reciben etiqueta y con cuánto retraso; con todas y sin retraso
reproduce +163 y +213. El retraso desplaza la alerta y la promoción exactamente `d` accesos sin
cambiar las decisiones. Con el 50 % y el 30 % de los accesos etiquetados la alerta llega entre +219
y +618 accesos; con el 10 % no hay alerta. Si solo se etiquetan los casos con riesgo ≥ 0,73, ADWIN
no alerta, aunque recibe 598 etiquetas posteriores al cambio.

---

## §4 · Obs. 4 · Confiabilidad del bloque de HE4

### 4.1 Reproducción del análisis de la encuesta

```bash
python -m research.ml.survey_stats --csv research/data/survey_responses.csv --out-dir <tmp> --date 2026-09-26
```

El CSV generado es **idéntico byte a byte** a `2026-09-26-analisis-encuesta.csv`. En el `.md` solo
cambian las tres filas del control de registro (12 respuestas en 0,0 min), y eso ya lo explica la
nota de restauración del 2026-10-02 de ese documento: las respuestas se cargaron en el mismo segundo.
La tesis no cita esas filas.

| Bloque | Ítems | α publicado | α reproducido |
|---|---|---|---|
| Global | 1–19 | 0,8255 | 0,8255 |
| D1 | 1–2 | 0,6600 | 0,6600 |
| D2 | 3–5 | 0,6571 | 0,6571 |
| D3 | 6–8 | 0,5565 | 0,5565 |
| D4 | 9–10 | 0,7306 | 0,7306 |
| D5 | 11–13 | 0,7664 | 0,7664 |
| **D6 (HE4)** | **14–19** | **0,5864** | **0,5864** |

### 4.2 ISA de cada bloque e intervalo de Feldt de cada α

```bash
python -m research.ml.observaciones_jurado encuesta
```

ISA del bloque con la fórmula de la matriz, `ISA = (Σxi/(n×5))×100`, donde n es el número de
respuestas del bloque (12 encuestados × k ítems): para D6, 284/(12 × 6 × 5) × 100. Intervalo de
Feldt (1965) con n = 12: `[1 − (1 − α)·F₀,₉₇₅, 1 − (1 − α)·F₀,₀₂₅]`, con `F(n − 1, (n − 1)(k − 1))`, la
misma fórmula que `psych::alpha.ci` de R. Fuente: `research/ml/survey_stats.py:41-48` (agrupaciones),
`:87-90` (ISA global), `:93-104` (α), `:107-119` (`feldt_ci`, nueva) ·
`research/ml/observaciones_jurado.py:306-336`.

| Bloque | Ítems | k | Σxi | ISA del bloque | α | IC 95 % de Feldt |
|---|---|---|---|---|---|---|
| ISA global | 1–19 | 19 | 893 | **78,33 %** | 0,8255 | [0,6408; 0,9402] |
| D1 · Monitoreo de concept drift | 1–2 | 2 | 92 | 76,67 % | 0,6600 | [−0,1811; 0,9021] |
| D2 · Reentrenamiento automático | 3–5 | 3 | 145 | 80,56 % | 0,6571 | [0,0923; 0,8927] |
| D3 · Desempeño predictivo | 6–8 | 3 | 138 | 76,67 % | 0,5565 | [−0,1740; 0,8613] |
| D4 · Recuperación ante drift | 9–10 | 2 | 87 | 72,50 % | 0,7306 | [0,0642; 0,9224] |
| D5 · Viabilidad operativa | 11–13 | 3 | 147 | 81,67 % | 0,7664 | [0,3818; 0,9269] |
| **D6 · Soporte a la decisión (HE4)** | **14–19** | **6** | **284** | **78,89 %** | **0,5864** | **[0,0747; 0,8628]** |

El bloque que sustenta HE4 (D6) tiene α = 0,5864, bajo el umbral de 0,70, con un intervalo del
95 % que va de 0,0747 a 0,8628. Es distinto del α global de 0,8255, que se calcula sobre los 19
ítems. Cuatro de las seis agrupaciones (D1, D2, D3 y D6) quedan bajo 0,70, y con n = 12 el límite
inferior del intervalo del α global (0,6408) también queda bajo 0,70. Los límites negativos de D1 y
D3 se reportan tal cual sale la fórmula.

No se modificaron respuestas, ítems ni agrupaciones.

---

## Archivos

| Archivo | Qué es |
|---|---|
| `research/ml/observaciones_jurado.py` | Nuevo. Subcomandos `etiquetas`, `gate` y `encuesta`; solo lectura |
| `research/ml/survey_stats.py` | Se agrega `feldt_ci()`; las funciones existentes no cambian |
| `2026-11-17-observaciones-jurado-etiquetas.csv` | §1.2 y §1.3 |
| `2026-11-17-observaciones-jurado-gate.csv` | §2.2 |
| `2026-11-17-observaciones-jurado-epocas.csv` | §2.3 |
| `2026-11-17-observaciones-jurado-encuesta.csv` | §4.2 |
