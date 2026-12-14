# Trazabilidad D1–D6: del indicador de la matriz al archivo que lo calcula

Esta tabla es el puente entre el Anexo 1 (matriz de consistencia) y el repositorio. Una fila
por dimensión: qué se mide, con qué fórmula, qué archivo lo calcula, dónde está la evidencia
fechada, qué valor salió y cuándo.

**Última actualización:** 2026-11-17

---

## Tabla maestra

| Dim | Indicador y fórmula | Ítems | Módulo que lo calcula | Evidencia | Valor medido | Fecha |
|---|---|---|---|---|---|---|
| **D1** | `TDD = (Dd/Di)×100` | 1–2 | `research/ml/adaptive/drift_suite.py` | `2026-08-15-drift-suite.md` · `drift_suite_raw.csv` | **76,7 %** (23/30) | 2026-08-15 |
| **D1** | `Tdet = Ea − Ed` | 1–2 | `research/ml/adaptive/drift_suite.py` | ídem | **1 023 ± 886 eventos** | 2026-08-15 |
| **D2** | `TPM = (Mp/Rd)×100` | 3–5 | `backend/app/adaptive/retrain_history.py::stats()` | `2026-08-17-loop-runtime-promocion-rechazo.md` | **50,0 %** (1 promoción de 2 ciclos, gate estricto) | 2026-08-17 |
| **D2** | `Tad = tp − ta` | 3–5 | `backend/app/adaptive/retrainer.py` | ídem | **0,0118 min (≈ 0,71 s)** sobre 3 362 eventos | 2026-08-17 |
| **D1** | Drift natural por ventanas (complementa TDD y Tdet; no los sustituye) | 1–2 | `research/ml/adaptive/runtime_scenario.py` | `2026-09-26-drift-natural-rba.md` · `.csv` | AUPRC del modelo servido **0,477 → 0,208** (jun 2020 → ene 2021) con prevalencia estable (8,59–10,00 %) | 2026-09-26 |
| **D1·D2** | Escenario de runtime con drift natural (demostración; D2 oficial sigue siendo la del 2026-08-17) | 1–5 | `backend/app/adaptive/scenario.py` | `2026-09-26-escenario-adaptacion-rba.md` | ADWIN alerta a **+163 accesos**; 1 promoción de 2 ciclos, por +0,001 de AUC; después, AUC +0,021 y AUPRC −0,015 frente al campeón | 2026-09-26 |
| **D1·D2** | Gate del escenario con drift natural: AUPRC al lado del AUC-ROC que decide (la regla no cambia) | 1–5 | `research/ml/observaciones_jurado.py gate` | `2026-11-17-observaciones-jurado.md` §2.2 · `-gate.csv` | Promoción en 1 713 por AUC **0,8619 > 0,8609**; sobre el mismo holdout (515 accesos, 214 posteriores al cambio, 56 ataques) AUPRC del retador **0,4236 < 0,4534** del campeón; tramo de entrenamiento con 0 accesos posteriores al cambio | 2026-11-17 |
| **D1·D2** | Objetivo del 95 % con drift natural (no redefine el TR de D4) | 1–5 | ídem | `2026-11-17-observaciones-jurado.md` §2.3 · `-epocas.csv` | Campeón: AUPRC **0,4866** en los 1 500 accesos previos y **0,3289** en los 1 500 posteriores; objetivo 0,95 × 0,4866 = **0,4623**; adaptado tras la promoción **0,2965**: **no** lo alcanza | 2026-11-17 |
| **D1·D2** | Disponibilidad de etiquetas: mismo escenario con etiquetado parcial (100/50/30/10 %, semillas 42, 7, 2026) o solo de casos con riesgo ≥ 0,73, y retraso de 0, 100 y 500 accesos | 1–5 | `research/ml/adaptive/label_availability.py` | `2026-11-17-disponibilidad-etiquetas.md` · `.csv` | Retraso `d`: alerta y promoción se desplazan exactamente `d` accesos (+163/+263/+663). 50 %: alerta entre **+219 y +268**; 30 %: entre **+268 y +618**; 10 %: **sin alerta**. Solo casos marcados: **sin alerta** con 598 etiquetas posteriores (error 0,6024 → 0,6716). Ninguna de las 21 configuraciones con promoción alcanza 0,4623 (máx. 0,4068) | 2026-11-17 |
| **D3** | AUPRC (principal) | 6–8 | `research/ml/metrics.py::evaluate()` | `2026-08-15-fuga-lstm-y-optuna.md` · `2026-08-15-codificacion-frecuencia.md` | XGBoost **0,4846** · LSTM 0,2542 · AE 0,0902 | 2026-08-15 |
| **D3** | AUC-ROC | 6–8 | ídem | ídem | XGBoost **0,8906** · LSTM 0,8174 · AE 0,5237 | 2026-08-15 |
| **D3** | F1 y recall@FPR 1 % | 6–8 | `research/ml/metrics.py::recall_at_fpr()` | ídem | XGBoost F1 0,4748 · **recall@FPR1 % 0,2093** | 2026-08-15 |
| **D3** | Curvas PR/ROC y matriz de confusión | 6–8 | `research/ml/metrics.py::curves()` | `backend/app/data/model_metrics.json` | 200 puntos por curva, servidas en `/metrics/models` | 2026-08-15 |
| **D3** | Etiqueta sustituta frente a ATO confirmado, en los tramos de D3 | 6–8 | `research/ml/observaciones_jurado.py etiquetas` | `2026-11-17-observaciones-jurado.md` §1 · `-etiquetas.csv` | 300 000 accesos: `is_attack_ip` **27 652**, ATO **5**; test (60 000): **5 188** frente a **1** ATO, que no es IP atacante | 2026-11-17 |
| **D3** | Etiqueta sustituta frente a ATO confirmado, en el modelo servido | 6–8 | ídem | ídem | 1 000 000 de accesos: `is_attack_ip` **99 534**, ATO **11** (7 también IP atacante); test (200 000): **22 210** frente a **0** ATO | 2026-11-17 |
| **D3** | Reproducibilidad del AUPRC oficial (no cambia la cifra citada) | 6–8 | `research/ml/observaciones_jurado.py d3` · `research/ml/train.py` | `2026-11-17-d3-reproducibilidad.md` · `2026-11-17-observaciones-jurado-d3.csv` | Configuración del oficial: 8 features (`--freq-encoding --freq-cols country,asn`), corrida del 2026-08-15 en `mlruns_summary.csv`. En el equipo actual da 0,4840 con Optuna y 0,4817 con sus hiperparámetros, frente a **0,4846**: no reproduce al último decimal | 2026-11-17 |
| **D4** | `TR = Er − Ed`, con AUPRC ≥ 95 % del previo | 9–10 | `research/ml/adaptive/experiment.py` | `2026-08-15-tr-umbral-95.md` · `2026-08-15-d4-analisis-recuperacion.md` | **9 000 eventos** (generador equiparado) | 2026-08-15 |
| **D5** | `LP95 = percentil 95(latencias) < 100 ms` | 11–13 | `research/load/locustfile.py` + middleware de `main.py` | `2026-08-17-carga-lp95-th.md` · `load_20260817_*_stats.csv` | `/score` **13 ms** a 25 usuarios (escenario de referencia); mezcla **64 ms** de P95 agregado | 2026-08-17 |
| **D5** | `TH = Nsol/t` | 11–13 | ídem | ídem | **184,3 req/s** a 25 usuarios, 0 fallos; 292,0 req/s a 40 | 2026-08-17 |
| **D6** | `ISA = (Σxi/(n×5))×100` | 14–19 | `frontend/lib/survey.ts::computeIsa()` · `research/ml/survey_stats.py` | `2026-09-26-analisis-encuesta.md` · `.csv` | **78,33 %** (n = 12, personal de una fintech, confidencial); las 6 dimensiones sobre el neutral (Wilcoxon p ≤ 0,0078). El piloto simulado (73,42 %) sigue sin ser citable | 2026-09-26 |
| **D6** | % de explicaciones SHAP coherentes | 14–19 | `research/ml/shap_coherence.py` | `2026-08-15-shap-coherencia.md` | **100,00 %** (2 000 eventos, tol. 1e-3) | 2026-08-15 |
| **D6** | Qué significa el índice que se explica: umbrales por FPR, bandas, calibración y peso de cada señal | 14–19 | `research/ml/evaluate_served.py --operating-point` | `2026-09-26-indice-de-riesgo.md` · `backend/app/data/risk_index.json` | Umbrales **0,73 / 0,83**; Bloquear = **3,3 %** de accesos con **63,0 %** de ataques (antes 29,1 % con 33,8 %); país y red concentran el peso SHAP | 2026-09-26 |
| — | `α = K/(K−1)·(1 − ΣSi²/ST²)`, K = 19 | — | `frontend/lib/survey.ts::cronbachAlpha()` · `research/ml/survey_stats.py` | `2026-09-26-analisis-encuesta.md` | **0,8255** global (≥ 0,70); por dimensión de 0,5565 (D3) a 0,7664 (D5), bajo 0,70 en D1, D2, D3 y D6 | 2026-09-26 |
| **D6** | ISA del bloque que sustenta HE4 (ítems 14–19), aparte del ISA global | 14–19 | `research/ml/observaciones_jurado.py encuesta` | `2026-11-17-observaciones-jurado.md` §4.2 · `-encuesta.csv` | **78,89 %** (284/(12 × 6 × 5)); el ISA global de 19 ítems sigue siendo 78,33 % | 2026-11-17 |
| — | IC 95 % de Feldt de cada α (n = 12) | — | `research/ml/survey_stats.py::feldt_ci()` | ídem | Global **[0,6408; 0,9402]**; D6 (HE4) α 0,5864 **[0,0747; 0,8628]**; D1 [−0,1811; 0,9021] · D2 [0,0923; 0,8927] · D3 [−0,1740; 0,8613] · D4 [0,0642; 0,9224] · D5 [0,3818; 0,9269] | 2026-11-17 |

## Cuál es el AUPRC oficial de D3, y por qué circulan varios (F7)

Hay **cuatro** cifras de AUPRC de XGBoost en el repositorio y el jurado puede toparse con más de
una. No se contradicen: miden **configuraciones distintas**. La diferencia no es la semilla —todas
usan 42— sino el **vector de features** y el **conjunto de evaluación**.

| AUPRC | Configuración | Conjunto | Script | Dónde aparece | Estatus |
|---|---|---|---|---|---|
| **0,4846** | 8 features: 6 base + `country_freq` + `asn_freq` (`SERVED_FREQ_COLS`) | test de 60 000 (de 300 000) | `train.py` | `model_metrics.json`, `/metrics/models`, la consola | **OFICIAL de D3** |
| 0,4868 | **11** features: las 5 columnas de `FREQ_COLS` (añade `device_type`, `browser`, `os`) | test de 60 000 (de 300 000) | `train.py` | `2026-08-15-codificacion-frecuencia.md` §2 | **cota superior**, no citable como resultado |
| 0,4511 | 8 features, el artefacto **servido** | test de 200 000 (de 1 000 000) | `export_model.py` | `2026-08-17-modelo-servido-auprc.md` | válido, **es el del modelo en producción** |
| 0,4984 | 8 features, sin imputar ni escalar (camino del exportador) | test de 60 000 (de 300 000) | `export_model.py` | `2026-08-17-smote-vs-scale-pos-weight-v2.md` §5 | válido **solo** para comparar ramas de balanceo entre sí |

**El valor oficial de D3 es 0,4846.** Es el que mide el vector que el sistema desplegado puede
reconstruir de un `LoginEvent`, bajo el protocolo homogéneo del grupo de control (imputación y
escalado ajustados solo en train, SMOTE solo en train). Es también el que sirve la API y el que
grafica la consola, así que es el único que un revisor puede verificar en vivo.

**El 0,4868 no debe citarse como resultado.** Incluye `device_type`, `browser` y `os`, que no
viajan en el contrato de `POST /score`: es la cota superior de lo que daría ampliar ese contrato.
`2026-08-15-codificacion-frecuencia.md` §4 ya lo declara así.

**Los dos valores del exportador (0,4511 y 0,4984) no son comparables con los de `train.py`**
porque `export_model.py` no imputa ni escala —alimenta las features en crudo, como la API— y
porque el tamaño del conjunto es distinto. Cada uno tiene su documento fechado.

Desde el 2026-08-17, `train.py` registra `freq_cols`, `nrows`, `trials`, `smote` y `target` como
parámetros de MLflow en los tres modelos. Antes no lo hacía, y por eso dos corridas con distinto
vector de features quedaban indistinguibles en el store: ese fue el origen del desconcierto entre
0,4846 y 0,4868. Ahora se resuelve consultando `mlruns_summary.csv`.

**Comando del oficial (2026-11-17).** Las dos corridas del 2026-08-15 están en `mlruns_summary.csv`
con sus hiperparámetros: el 0,4846 es el vector de 8 features, es decir
`train.py --target is_attack_ip --nrows 300000 --freq-encoding --freq-cols country,asn`. En el equipo
actual ese comando no reproduce la cifra al último decimal, ni siquiera fijando los hiperparámetros
originales (`2026-11-17-d3-reproducibilidad.md`). La cifra oficial no cambia; se declara como límite
de reproducibilidad, igual que D1 y D4.

## Estado de las hipótesis

| Hipótesis | Criterio declarado | Resultado | Veredicto |
|---|---|---|---|
| **HE1** · sostenimiento del desempeño | El adaptativo mantiene AUPRC/F1 mientras los estáticos se degradan | Estático 0,896 → 0,248 tras el drift; adaptativo 0,767 tras reentrenar | **respaldada** en el experimento controlado; con drift natural, el retador del loop en runtime no mejoró el AUPRC (`2026-09-26-escenario-adaptacion-rba.md`) |
| **HE2** · recuperación ante drift | Reducción del tiempo de recuperación por el reentrenamiento | TR = 9 000 eventos con el umbral del 95 % | **respaldada** en el experimento controlado; mismo matiz que HE1 |
| **HE3** · viabilidad operativa | `LP95 < 100 ms` | **13 ms** en el escenario de referencia (`/score`, 25 usuarios) y **< 100 ms en los cuatro niveles medidos** (1, 10, 25, 40); la mezcla realista queda en 64 ms tras sacar la inferencia del lock del loop | **respaldada** (2026-08-17) — declarando el escenario de referencia y que el generador de carga comparte máquina con la API |
| **HE4** · soporte a la decisión | Los evaluadores valoran útiles y coherentes las explicaciones | SHAP coherente al 100 %; D6 con media 3,944 sobre el neutral 3 (Wilcoxon p = 0,0005, r = 0,886); ISA 78,33 % y α global 0,8255 (`2026-09-26-analisis-encuesta.md`) | **respaldada** (2026-09-26) — declarando la muestra (12 miembros del personal de una fintech, confidencial, sin consentimiento firmado; respuestas recogidas en una lista durante varios días y transcritas a la consola), que no consta sesión guiada y el α de D6 = 0,5864 |

## Lo que falta para cerrar la medición

1. **Cuestionario del Anexo 2: aplicado.** 12 respuestas del personal de una fintech, confidenciales,
   recogidas en una lista durante varios días y transcritas a la consola, analizadas en
   `2026-09-26-analisis-encuesta.md`. Declarado en la tesis v2 (4.6 y limitación 5): quién respondió,
   cómo se recogió, sin consentimiento firmado y sin sesión guiada documentada. Como las respuestas
   se transcribieron, las marcas de tiempo del registro miden la transcripción y no se citan.
2. **Declarar las condiciones de HE3.** La medición se hizo con el generador de carga en la
   misma máquina que la API. Una corrida con cliente y servidor separados daría una cifra
   limpia; mientras tanto, hay que reportar el umbral de concurrencia al que se sostiene.

## Nota sobre D1 y D4

Ambas se miden sobre **drift inducido de forma controlada** sobre datos sintéticos, mientras
D3 se mide sobre el RBA (que a su vez es un conjunto sintetizado de un servicio real). La asimetría es deliberada y hay que justificarla en el
Capítulo III: el RBA no trae drift etiquetado, así que medir la detección y la recuperación
exige inducir el cambio con un punto de quiebre conocido. Sin `Ed` conocido no existen ni
`Tdet` ni `TR`.

Desde el 2026-09-26 hay además una medición que no induce nada: el modelo servido, entrenado con
febrero de 2020, cae de AUPRC 0,477 (junio) a 0,208 (enero de 2021) con la prevalencia estable
(`2026-09-26-drift-natural-rba.md`). No da TDD ni Tdet —el RBA sigue sin marcar `Ed`—, pero prueba
que el drift que motiva el loop existe en el RBA sin inducirlo y responde a la objeción de que solo se
midió sobre el generador sintético. El escenario de runtime (`2026-09-26-escenario-adaptacion-rba.md`) reproduce
esas dos épocas por el loop: ADWIN detecta el cambio, y el retador promovido mejora el AUC pero no
el AUPRC, una limitación que hay que discutir en el Capítulo V.

Además, el generador de la regla post-drift importa: con reglas sorteadas de forma
independiente el objetivo del 95 % puede ser inalcanzable incluso para un modelo con
información perfecta. Ver `2026-08-15-d4-analisis-recuperacion.md` §2.
