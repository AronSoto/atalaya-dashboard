# Handoff al redactor de los Capítulos IV y V

**Fecha:** 2026-11-17 (primera versión: 2026-08-22) · **Rama:** `develop`

> **Este documento está versionado a propósito.** El handoff vivía en `.claude/02-EJECUCION.md`,
> que se lee sin problema en local pero **está en `.gitignore`**: no entra en el historial, no se
> respalda y no viaja si el repositorio se clona en otra máquina. Es la misma razón que motivó F3
> con la §10. El puntero `.claude/02-EJECUCION.md` se eliminó el 2026-09-26; la guía de
> redacción, local, es `.claude/02-GUIA-REDACCION.md`.
>
> Dice **en qué estado está el trabajo y de dónde sacar cada cifra**. No contiene resultados: los
> resultados viven en los documentos fechados de `research/docs/`. Si una cifra aparece solo aquí
> y no allí, no debe citarse.

---

## 1. Dónde está todo

| Necesitas | Está en |
|---|---|
| **Cifras oficiales por dimensión** | `research/docs/trazabilidad-dimensiones.md` (tabla maestra con su evidencia) |
| **La tabla indicador → fórmula → módulo → evidencia** | `research/docs/trazabilidad-dimensiones.md` |
| **Datos de metodología** (poblaciones, cronograma, costos) | `research/docs/metodologia-datos.md` |
| **Resultados medidos**, uno por experimento | `research/docs/experiments/*.md` + sus CSV |
| **Qué se hizo en la tanda T1–T22** (hallazgos, decisiones) | `research/docs/bitacora-ejecucion-2026-08-15.md` |
| **Qué se corrigió en la tanda F1–F15** | `research/docs/bitacora-correcciones-2026-08-17.md` |
| **Trazabilidad MLflow** (cada cifra con su run) | `research/docs/experiments/mlruns_summary.csv` |
| **Figuras de la tesis** (las 27 de la v3 con su número; drift, PR/ROC, carga, consola, OpenAPI) | `research/docs/figures/` + su índice fechado; las imágenes de la v3 y su generador, en `research/docs/figures/tesis-v3/` |
| **Diagramas** (C4, UML) y capturas de MLflow | `research/docs/architecture/` |
| **Qué significa el índice de riesgo** (umbrales, bandas, calibración, señales) | `research/docs/experiments/2026-09-26-indice-de-riesgo.md` + `backend/app/data/risk_index.json` |
| **Piloto simulado del cuestionario** (valida el instrumento; no es resultado) | `research/docs/experiments/2026-09-26-encuesta-piloto-simulado.md` |
| **Evidencia para las 5 observaciones del jurado** (06/11/2026): etiqueta sustituta frente a ATO, gate con su AUPRC, cuándo llegan las etiquetas, fiabilidad del bloque de HE4 | `research/docs/experiments/2026-11-17-observaciones-jurado.md` + 4 CSV |
| **Qué pasa con etiquetas parciales, con retraso o solo de los casos marcados** (obs. 3) | `research/docs/experiments/2026-11-17-disponibilidad-etiquetas.md` + CSV |
| **Reglas de trabajo y cómo correr todo** | `.claude/00-PROYECTO.md` (local, no versionado) |
| **Puente académico** (D1–D6, fórmulas, mapeo a capítulos) | `.claude/01-TESIS.md` (local, no versionado) |

Las dos tandas de trabajo están cerradas: **T1–T22** (2026-08-15) y **F1–F15** (2026-08-17,
30 de 30 criterios de aceptación en verde). El backlog `03-CORRECCIONES.md` se eliminó al cerrarse;
su contenido está en la bitácora de correcciones, versionada.

## 2. Verde al día de hoy

**132 tests:** 54 backend · 47 `research/tests` · 31 Vitest (el 2026-11-17 se añadió la regresión del
feedback por caso; la v4 citaba 131). Más `ruff`, `black`, `mypy`, `pnpm lint` y `pnpm typecheck`.
Los tres jobs del CI pasan.

El conteo **no se transcribe a mano**: el comando que lo produce está en el `README.md` de la raíz.
Si un documento cita otro número, ese comando manda.

```bash
python -m pytest research/tests -q                          # incluye el QA de la evidencia
python -m pytest research/tests/test_evidence_integrity.py -v
```

`test_evidence_integrity.py` vigila que los documentos y los datos que citan no se desincronicen:
enlaces rotos en la trazabilidad, cifras del markdown que no cuadran con su CSV, rutas absolutas
en el store de MLflow, documentos superados sin puntero a su reemplazo.

## 3. Antes de citar un número

1. **No cites cifras de junio** («P95 = 19 ms, 346,7 req/s», «XGBoost 0,20 > LSTM 0,12»): son de
   código y protocolo que ya no existen.
2. **No cites las de D5 y D2 del 15-ago** («LP95 72 ms / 120 ms», «TPM 100 %»): fueron superadas el
   2026-08-17. Los documentos viejos llevan banner de superado y puntero al vigente.
3. **No cites el «2,3× mejor» de `scale_pos_weight` frente a SMOTE.** Era artefacto de una fuga.
   Sin ella las dos ramas empatan en configuración base y la ventaja es 1,08× en la servida. La
   decisión se mantiene, pero la sostiene el argumento estructural (SMOTE obliga a imputar el RTT).

4. **No llames «reales» a los accesos del RBA.** Es un conjunto **sintetizado** a partir del
   comportamiento real de 3,3 M de usuarios; los países y los ASN se reasignaron al azar
   conservando las proporciones (README del dataset).
5. **No cites la política 0,4 / 0,7.** Desde el 2026-09-26 los umbrales son **0,73 / 0,83**, elegidos
   por FPR (`2026-09-26-indice-de-riesgo.md`). Con los anteriores, Bloquear se llevaba el 29,1 % de
   los accesos.
6. **No cites el ISA ni el α del piloto** (73,42 % y 0,8795): son respuestas redactadas por una IA
   para validar el instrumento.
7. **No presentes el escenario de runtime como D2.** `2026-09-26-escenario-adaptacion-rba.md` es una
   demostración con drift natural; TPM y Tad oficiales siguen siendo los del 2026-08-17. Y no cites su
   caída del error (0,398 → 0,137) como mejora: es sobre todo calibración. La comparación que vale es
   la del AUPRC y el AUC sobre los mismos accesos (AUC +0,021, AUPRC −0,015).
8. **No digas que la promoción del escenario mejoró el modelo.** Se autorizó por AUC-ROC (0,8619 >
   0,8609) y, sobre ese mismo holdout, el AUPRC del retador era menor (0,4236 frente a 0,4534). El
   objetivo del 95 % con drift natural (0,4623) no se alcanza (0,2965). El 95 % de D4 (TR = 9 000)
   es de drift **inducido**: no se mezcla con el natural. → `2026-11-17-observaciones-jurado.md` §2
9. **Las métricas miden `is_attack_ip`, no ATO confirmado.** En el primer millón de accesos hay
   99 534 IP atacantes y 11 ATO; el test del modelo servido no tiene ningún ATO. → misma fuente, §1
10. **No mezcles el α global (0,8255) con el del bloque de HE4.** D6 (ítems 14 a 19): α 0,5864, IC 95 %
    de Feldt [0,0747; 0,8628], ISA del bloque 78,89 %. → misma fuente, §4
11. **Las cifras del escenario en accesos suponen etiqueta inmediata y completa.** Con etiquetado
    parcial la alerta llega más tarde; con solo los casos marcados (riesgo ≥ 0,73) ADWIN no alerta.
    → `2026-11-17-disponibilidad-etiquetas.md`

Los cuatro AUPRC de XGBoost que circulan **no se contradicen**: miden configuraciones distintas, y
`trazabilidad-dimensiones.md` declara cuál es el oficial (**0,4846**) y por qué difieren los otros.

## 3.1 Numeración de tablas y figuras de la tesis v3

La v3 (`Tesis_Soto_Picon_Completa_v3.docx`, 2026-10-02) no tiene capítulos: se organiza en
secciones numeradas y numera tablas y figuras de forma correlativa en todo el documento. La
numeración anterior («Tablas 1 a 22», «el Capítulo IV empieza en la Tabla 23») ya no aplica.

| Sección | Tablas | Figuras |
|---|---|---|
| 1. Introducción | 1 | |
| 2. Estado del arte | 2 | |
| 3. Marco teórico | 3 a 5 | |
| 4. Metodología | 6 a 13 | 1 a 19 |
| 5. Resultados | 14 a 27 | 20 a 26 |
| 6. Discusión | 28 y 29 | |
| 8. Declaración de uso de IA | 30 | |
| 10. Anexos | 31 a 46 | 27 |

Detalle de la sección 5:

| N.º | Contenido |
|---|---|
| Tabla 14 | Tasa de detección y tiempo de detección de *drift* por escenario |
| Tabla 15 | Desempeño del modelo servido a lo largo del año, sin *drift* inducido |
| Tabla 16 | Ciclos campeón-retador ejecutados en tiempo de ejecución |
| Tabla 17 | Ciclos del escenario de adaptación con *drift* natural |
| Tabla 18 | Desempeño predictivo de los tres modelos del grupo de control |
| Tabla 19 | Matrices de confusión de los tres modelos en el umbral de 0,5 |
| Tabla 20 | Tiempo de recuperación bajo los dos generadores de *drift*, con su techo de aprendizaje |
| Tabla 21 | Barrido de concurrencia sobre la ruta de puntuación |
| Tabla 22 | Latencia del tráfico mixto antes y después de optimizar el cerrojo del bucle adaptativo |
| Tabla 23 | Contenido de cada banda del índice en la mitad de evaluación |
| Tabla 24 | Descriptivos, fiabilidad y normalidad del cuestionario por dimensión |
| Tabla 25 | Contraste de cada dimensión frente al valor neutral de la escala |
| Tabla 26 | Síntesis de los resultados por dimensión |
| Tabla 27 | Contraste de las hipótesis específicas frente a su criterio declarado |
| Figura 20 | `mlflow-runtime.png` · registro en MLflow de los dos ciclos en tiempo de ejecución |
| Figura 21 | `mlflow-runtime-promocion.png` · detalle del ciclo promovido |
| Figura 22 | `fig-d3-curvas.png` · curvas PR y ROC (`backend/app/data/model_metrics.json`) |
| Figura 23 | `fig-d4-drift-estatico-vs-adaptativo.png` · degradación y recuperación (`backend/app/data/drift_timeline.json`) |
| Figura 24 | `fig-d5-latencia-vs-concurrencia.png` · latencia y throughput (CSV de Locust del 17/08) |
| Figura 25 | `fig-d6-indice-bandas.png` · bandas del índice (`backend/app/data/risk_index.json`) |
| Figura 26 | `fig-d6-indice-senales.png` · peso de cada señal y calibración (`backend/app/data/risk_index.json`) |

Las 27 figuras, con su número, su epígrafe y el archivo del que sale cada una, están en
`research/docs/figures/2026-08-22-indice-figuras.md` §0.

## 4. Lo que falta, en orden

| # | Pendiente | Bloquea | Naturaleza |
|---|---|---|---|
| 1 | ~~Aplicar el cuestionario del Anexo 2~~ **Hecho:** 12 miembros del personal de una fintech, confidencial (lista transcrita a la consola) → `2026-09-26-analisis-encuesta.md` (ISA 78,33 %, α 0,8255) | — | queda redactarlo con sus límites (guía §7.5 y §8.3) |
| 2 | Redactar el **Capítulo III** leyendo de `metodologia-datos.md` | — | redacción |
| 3 | Redactar los **Capítulos IV y V** con los hallazgos de las dos bitácoras | — | redacción |
| 4 | Declarar en el Cap. III la **asimetría sintético/real** (D1 y D4 inducidos, D3 sobre el RBA) | — | redacción; justificación ya escrita en la trazabilidad, con el drift natural medido como complemento (`2026-09-26-drift-natural-rba.md`) |
| 5 | ~~Re-medir D5 con cliente y servidor separados~~ **No se hace** (2026-09-26): una sola máquina; la co-ubicación penaliza por CPU y el margen es amplio (13 ms frente a 100 ms) | — | queda declarada en su evidencia |
| 6 | ~~Consentimiento informado y sesión de inducción~~ **No se hicieron:** la encuesta fue confidencial y sin consentimiento firmado, y la inducción no consta | — | declararlo en el Capítulo III (3.7.1) tal como fue |
| 7 | **Generalizar el texto de la tesis**: quitar la empresa del producto (la encuesta sí la respondió personal de la empresa), RBA sintetizado, variables reales del modelo, umbrales | — | redacción; lista de pasajes en la guía local |
| 8 | **Levantar las 5 observaciones del jurado en la v5** (06/11/2026). La evidencia está medida (`2026-11-17-observaciones-jurado.md`, `2026-11-17-disponibilidad-etiquetas.md`); la obs. 5 no necesita nada nuevo (`2026-08-17-carga-lp95-th.md`) | — | redacción; guía local §14 |
| 9 | **Recapturar en la v5** el panel de adaptación y la barra del caso si van como figuras: desde el 2026-11-17 muestran el AUPRC del gate y si el caso ya estaba en el loop | — | capturas (`research/load/capture_console.py`) |

Con el pendiente 1 hecho, ningún indicador de la matriz queda sin dato. Lo que queda es redacción: el
procedimiento real de la encuesta en el Capítulo III y sus límites en el V.

## 5. Decisiones que conviene no reabrir sin leer primero

1. **Balanceo del modelo servido: `scale_pos_weight`.** El argumento es estructural (SMOTE exige
   imputar el RTT y reintroduce el sesgo entrenar↔servir, ya demostrado capaz de invertir el
   ranking), no empírico. → `2026-08-17-smote-vs-scale-pos-weight-v2.md`
2. **Generador de drift por defecto: `sign_flip`.** No se bajó el umbral del 95 %; se corrigió un
   generador cuyo objetivo era inalcanzable incluso para un modelo con información perfecta. Los dos
   generadores se publican con su techo oracle. → `2026-08-17-generadores-drift.md`
3. **LP95: el escenario de referencia es `/score` con 25 usuarios.** El indicador mide la latencia
   de la decisión de riesgo, no la de la explicación bajo demanda ni la del registro de la etiqueta.
   La mezcla se reporta como escenario secundario. → `2026-08-17-carga-lp95-th.md`

4. **Umbrales del índice: 0,73 (verificar) y 0,83 (bloquear).** Se eligen por FPR (20 % y 1 %) en la
   primera mitad del test del modelo servido y se miden en la segunda. No tocan ninguna cifra de
   D1–D6: cambian qué hace la consola con el índice. → `2026-09-26-indice-de-riesgo.md`
5. **Reentrenador: se mantiene como lo describe la tesis** (todo el feedback, corte temporal 70/30,
   gate estricto por AUC). Con drift natural detecta el cambio, pero el retador promovido no mejora
   el AUPRC (−0,015). Cambiarlo exigiría volver a medir D2 y reescribir el Capítulo III, así que se
   declara como limitación del Capítulo V. → `2026-09-26-escenario-adaptacion-rba.md`
6. **Reproducibilidad de D1 y D4: se conservan las cifras oficiales.** Solo se reproducen idénticas
   con los 12 hilos del equipo de referencia, porque XGBoost en paralelo suma en un orden que depende
   del número de hilos. Fijarlo obligaría a repetir las mediciones, así que la dependencia se declara
   como limitación. → `backend/Backend.md` §5. **D3 también (2026-11-17):** su comando ya está
   identificado, pero en el equipo actual no reproduce el 0,4846 al último decimal (da 0,4840); se
   conserva la cifra y no se regenera `model_metrics.json`. → `2026-11-17-d3-reproducibilidad.md`

7. **Cambios de producto del 2026-11-17 sin cifras nuevas.** El feedback de la consola es uno por
   caso (`case_id`), y cada ciclo reporta el AUPRC del holdout y el origen de la alerta al lado del
   AUC. La regla del gate, los umbrales y el modelo servido no cambian: la auditoría del gate da CSV
   idénticos antes y después. El panel del escenario permite elegir cómo llegan las etiquetas
   (todas, 30 %, 10 %, solo casos marcados; con o sin retraso); por defecto reproduce el escenario
   publicado y las demás opciones dan las cifras de `2026-11-17-disponibilidad-etiquetas.md`.
   → `backend/Backend.md` §4.2 · `frontend/Frontend.md` §18

Cada una tiene su contraargumento anotado en el documento correspondiente, porque el jurado va a
preguntar por todas.

## 6. Anti-objetivos que siguen vigentes

- No reescribas la arquitectura ni cambies de framework. El stack está declarado en la tesis:
  FastAPI, Next.js, PostgreSQL, Docker, MLflow, River, SHAP.
- No añadas modelos nuevos al grupo de control. Son exactamente tres: XGBoost, LSTM y Autoencoder.
- No cambies las métricas declaradas ni sus nombres.
- No toques el umbral del 95 % de recuperación ni ningún otro criterio de la matriz.
- No borres ni reescribas los documentos fechados de `research/docs/experiments/`. Si un número
  cambia, se emite un documento nuevo y el anterior queda anotado como superado, con puntero.
- No toques el cuestionario del Anexo 2: los 19 ítems ya fueron validados por juicio de expertos.

## 7. Reglas que siguen rigiendo

Están completas en `.claude/00-PROYECTO.md` §1. Las tres que más importan al redactar:

- **Nunca inventes un número.** Si un experimento no se corrió, se dice que no se corrió.
- **Nunca muevas un umbral para que el resultado salga bonito.** Si con el criterio declarado el
  sistema no cumple, ese es el resultado y se reporta.
- **Aron commitea.** Claude hace los cambios y avisa qué está listo.
