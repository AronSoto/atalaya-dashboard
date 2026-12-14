# Índice de figuras de la tesis

**Fecha de generación:** 2026-08-22 · **actualizado:** 2026-10-02 (tesis v3: numeración, figuras
nuevas y textos de la consola)
**Dimensiones:** D3, D4, D5, D6 y evidencia de despliegue
**Corrección:** G9 de `research/docs/bitacora-correcciones-2026-08-17.md` §6

Ninguna figura se dibuja a mano. Cada una sale del artefacto que la sostiene, así que si una
medición se repite, la figura se regenera con un comando y no queda desincronizada.

```bash
# figuras derivadas de datos ya medidos
python -m research.ml.export_figures

# capturas de la consola y del contrato OpenAPI (requiere el stack levantado)
python -m research.load.capture_console --console http://localhost:3000 --api http://localhost:8000
# si otra app ocupa el 3000 (p. ej. un Nuxt en [::1]:3000), la consola en el 3001:
python -m research.load.capture_console --console http://localhost:3001
```

---

## 0. Numeración en la tesis v3

La v3 (`Tesis_Soto_Picon_Completa_v3.docx`, 2026-10-02) no tiene capítulos y numera las figuras de
forma correlativa: 1 a 19 en la sección 4 (Metodología), 20 a 26 en la 5 (Resultados) y 27 en los
Anexos. Las 27 imágenes, tal como entraron en la tesis, están en [`tesis-v3/`](tesis-v3/) junto al
generador de 16 de ellas (ver su `README.md`).

| Figura | Archivo | Epígrafe en la tesis | De dónde sale |
|---|---|---|---|
| 1 | `fig-fases-metodologia.png` | Fases de la metodología de implementación de la solución | `tesis-v3/fig_fases.py` |
| 2 | `fig-proceso-actual-propuesto.png` | Proceso de decisión sobre un acceso sospechoso, actual y propuesto | `tesis-v3/fig_proceso.py` |
| 3 | `c4-01-contexto.png` | Contexto del sistema en el nivel 1 del modelo C4 | `architecture/c4-01-contexto.mmd` · `tesis-v3/diagramas.py` |
| 4 | `c4-02-contenedores.png` | Contenedores del sistema en el nivel 2 del modelo C4 | `architecture/c4-02-contenedores.mmd` · ídem |
| 5 | `c4-03-componentes-api.png` | Componentes del servicio de aprendizaje automático en el nivel 3 del modelo C4 | `architecture/c4-03-componentes-api.mmd` · ídem |
| 6 | `uml-04-casos-de-uso.png` | Diagrama de casos de uso del administrador de fraude | `architecture/uml-04-casos-de-uso.mmd` · ídem |
| 7 | `fig-openapi-contrato.png` | Contrato OpenAPI del servicio de puntuación | captura (§2) |
| 8 | `uml-05-secuencia-scoring.png` | Diagrama de secuencia de la puntuación y la explicación de un acceso | `architecture/uml-05-secuencia-scoring.mmd` · `tesis-v3/diagramas.py` |
| 9 | `uml-06-secuencia-loop-adaptativo.png` | Diagrama de secuencia del bucle adaptativo de detección, reentrenamiento y promoción | `architecture/uml-06-secuencia-loop-adaptativo.mmd` · ídem |
| 10 | `uml-08-erd.png` | Modelo entidad-relación de la persistencia operacional | `architecture/uml-08-erd.mmd` · ídem |
| 11 | `uml-07-despliegue.png` | Diagrama de despliegue con Docker Compose | `architecture/uml-07-despliegue.mmd` · ídem |
| 12 | `fig-consola-00-login.png` | Acceso a la consola Atalaya | captura (§2) |
| 13 | `fig-consola-01-resumen.png` | Vista de resumen de la consola Atalaya | captura (§2) |
| 14 | `fig-consola-02-usuarios.png` | Cuentas priorizadas por riesgo en la consola Atalaya | captura (§2) |
| 15 | `fig-consola-06-caso-shap.png` | Ficha de una cuenta con la explicación SHAP de su índice | captura (§2) |
| 16 | `fig-consola-07-acta-reporte.png` | Acta de un caso resuelto con lo detectado, su motivo, lo decidido y lo aprendido | captura (§2) |
| 17 | `fig-consola-03-drift.png` | Monitoreo del *concept drift* y de la adaptación en la consola Atalaya | captura (§2) |
| 18 | `fig-consola-04-reportes.png` | Cola de reportes y decisiones del administrador en la consola Atalaya | captura (§2) |
| 19 | `fig-consola-05-encuesta.png` | Instrumento de satisfacción y resultados de su aplicación en la consola Atalaya | captura (§2) |
| 20 | `mlflow-runtime.png` | Registro en MLflow de los dos ciclos de reentrenamiento en tiempo de ejecución | captura de MLflow (§2b) |
| 21 | `mlflow-runtime-promocion.png` | Detalle del ciclo promovido, con las métricas del campeón y del retador | captura de MLflow (§2b) |
| 22 | `fig-d3-curvas.png` | Curvas de precisión-recuperación y ROC de los tres modelos del grupo de control | `tesis-v3/graficos.py` · `model_metrics.json` |
| 23 | `fig-d4-drift-estatico-vs-adaptativo.png` | Degradación tras el *drift* y recuperación del sistema adaptativo frente al estático | `tesis-v3/graficos.py` · `drift_timeline.json` |
| 24 | `fig-d5-latencia-vs-concurrencia.png` | Latencia por percentil y *throughput* frente al nivel de concurrencia | `tesis-v3/graficos.py` · CSV de Locust del 17/08 |
| 25 | `fig-d6-indice-bandas.png` | Bandas del índice con el punto de operación vigente y con la política de comparación | `tesis-v3/graficos.py` · `risk_index.json` |
| 26 | `fig-d6-indice-senales.png` | Peso global de cada señal del índice y calibración por decil | `tesis-v3/graficos.py` · `risk_index.json` |
| 27 | `fig-gantt.png` | Diagrama de Gantt del cronograma de actividades | `tesis-v3/graficos.py` · cronograma de `metodologia-datos.md` §2 |

Las figuras de datos y los diagramas de la tesis llevan el estilo de `tesis-v3/estilo.py` (paleta
azul y gris, Liberation Sans, ancho útil de 6,1 pulgadas), así que no coinciden píxel a píxel con
las de esta carpeta y de `architecture/`, que siguen saliendo de `research.ml.export_figures` y de
`render_diagrams.py` con los mismos datos.

## 1. Figuras derivadas de datos

| Archivo | Dim | Qué muestra | Fuente de los datos |
|---|---|---|---|
| `fig-d4-drift-estatico-vs-adaptativo.png` (Figura 23) | D4 | Degradación tras el drift y recuperación del adaptativo, con el punto de quiebre, los reentrenamientos y el objetivo del 95 % | `backend/app/data/drift_timeline.json` |
| `fig-d3-curvas.png` (Figura 22) | D3 | Curvas Precisión-Recall (a) y ROC (b) de los tres modelos del grupo de control, con su AUPRC y su AUC, en una figura de dos paneles. `research.ml.export_figures` sigue escribiendo los dos paneles por separado (`fig-d3-curvas-pr.png` y `fig-d3-curvas-roc.png`) | `backend/app/data/model_metrics.json` (200 puntos por curva) |
| `fig-d5-latencia-vs-concurrencia.png` (Figura 24) | D5 | P50, P95 y throughput frente a 1, 10, 25 y 40 usuarios, con la línea del criterio de 100 ms | `load_20260817_score_u*_stats.csv` |
| `fig-d6-indice-bandas.png` (Figura 25) | D6 | Qué contiene cada banda con los umbrales anteriores (0,4/0,7) y los vigentes (0,73/0,83): cuota de accesos y accesos atacantes dentro de la banda | `backend/app/data/risk_index.json` (`2026-09-26-indice-de-riesgo.md`) |
| `fig-d6-indice-senales.png` (Figura 26) | D6 | Peso global de cada señal (\|SHAP\| medio) y calibración por decil: el índice ordena pero no es una probabilidad | ídem |

**Nota de lectura de la figura de drift.** Antes del punto de quiebre las dos curvas son
**idénticas** —el adaptativo parte del mismo modelo entrenado— y por eso el estático se dibuja
discontinuo y encima: si se dibujara debajo, desaparecería media figura y parecería que el
estático no existe hasta el evento 20 000.

## 1b. Figuras que entran con la v3

No tienen versión en esta carpeta: solo existen en `tesis-v3/`, con su generador.

| Archivo | Qué muestra | Generador |
|---|---|---|
| `fig-fases-metodologia.png` (Figura 1) | Las cuatro fases del desarrollo, cada una con sus fases de CRISP-DM, su entregable y sus objetivos, y el ciclo de MLOps entre la evaluación y la capa adaptativa | `tesis-v3/fig_fases.py` |
| `fig-proceso-actual-propuesto.png` (Figura 2) | El proceso de decisión sobre un acceso sospechoso, actual y con Atalaya, con las fases de Simon y el bucle MAPE-K | `tesis-v3/fig_proceso.py` |
| `fig-gantt.png` (Figura 27) | Gantt de las 16 semanas del cronograma (6 de julio al 25 de octubre de 2026) | `tesis-v3/graficos.py` (`gantt`) |

## 2. Capturas de la consola y del contrato

Regeneradas el **2026-09-26** desde el build de producción, con Atalaya: marca y nombre nuevos,
umbrales 0,73/0,83, la explicación SHAP con país y red reales y su tasa histórica de ataque, e
identificadores difuminados. Las del 2026-09-01 llevaban el nombre de trabajo anterior, mostraban «Frecuencia del país
0,219» y bloqueaban con 0,7.

> **Rehechas el 2026-10-02 con los textos de la v3**, sobre una base reconstruida: el equipo
> anterior se formateó y con él se perdieron Postgres y el `scorer.joblib`. La reconstrucción se
> verificó contra la evidencia antes de capturar:
>
> - **Modelo servido:** `export_model.py --nrows 1000000 --trials 30` en Windows con
>   `OMP_NUM_THREADS=12` reprodujo las seis métricas de la corrida `d30bc5c8` (2026-08-15) hasta el
>   último decimal, y `evaluate_served --operating-point` devolvió un `risk_index.json` idéntico byte
>   a byte al versionado.
> - **Cuentas:** `export_users_dataset.py` con la sal de desarrollo original dio los mismos 50 000 perfiles
>   (259 940 accesos, 209 959 en `login_events`) y la cuenta de la Figura 15 con 83,1, +1,52, +0,09
>   y punto de partida 49,3.
> - **Encuesta:** las 12 respuestas se restauraron desde el Anexo 7 de la tesis
>   (`2026-09-26-analisis-encuesta.md`, nota de restauración).
> - **Reportes:** los 11 casos se recrearon desde la consola con las mismas cuentas, acciones y
>   motivos. Cambian su código (ATO-3001…3011 en lugar de ATO-3003…3019), sus fechas y la decisión
>   de seis de ellos, que ahora se calcula con los umbrales vigentes 0,73/0,83: los originales se
>   abrieron antes del 2026-09-26, con 0,4/0,7.
>
> Frente a las capturas del 2026-09-26 cambian, además, el rol («Administrador de fraude»), el
> acceso («Acceso del administrador»), la encuesta (confidencial, identificador correlativo) y el
> millar (espacio en lugar de punto). La latencia de la vista de resumen es la de la sesión de
> captura y el feedback acumulado del panel de adaptación son las 11 resoluciones recreadas.

| Archivo | Qué muestra |
|---|---|
| `fig-consola-00-login.png` | Acceso a la consola: panel con el shader monocromo y las tres cifras del proyecto |
| `fig-consola-01-resumen.png` | Las 4 KPI sobre 259 940 logins y 50 000 cuentas, los accesos recientes del RBA y la calidad de los modelos |
| `fig-consola-02-usuarios.png` | Cuentas priorizadas por riesgo, con el seudónimo difuminado en el tramo central |
| `fig-consola-03-drift.png` | Monitoreo de drift: AUPRC pre-drift 0,896, estático 0,248, adaptativo 0,767 y **TR = 9 000 eventos**, declarando semilla 42, generador `sign_flip` y ventana 5 000. Debajo, el escenario de runtime con drift natural ya ejecutado (desde el 2026-09-26): detección a +163 accesos, promoción a +213 y AUPRC −0,015 frente al campeón. **Recapturada el 2026-11-17:** añade el selector de cómo llegan las etiquetas (en «Todas, al instante», el escenario publicado) y, en la promoción, «gana el gate por +0,001 de AUC · AUPRC −0,030 en ese holdout» |
| `fig-consola-04-reportes.png` | Cola de reportes y decisiones del administrador |
| `fig-consola-05-encuesta.png` | El instrumento del Anexo 2 con sus 19 ítems literales y, debajo, los resultados de la aplicación real (ISA 78,3 %, α 0,826). **Recapturada el 2026-11-17:** la tabla añade el ISA y el α de cada dimensión (D6: 78,9 % y 0,586), con las cuatro bajo 0,70 en tono de aviso, y la tarjeta global se rotula «19 ítems» |
| `fig-consola-06-caso-shap.png` | **La explicación de una decisión.** Cuenta bloqueada (83,1/100): qué contiene su banda (63 de cada 100 accesos de prueba eran ataques), el acceso analizado y la contribución SHAP por señal, con Estados Unidos (+1,52; el 31,2 % de sus accesos vino de IPs atacantes) y la red AS393398 (+0,09) |
| `fig-consola-07-acta-reporte.png` | **El acta de un caso cerrado** (ATO-3010, 83,1, bloqueado por país y red y resuelto como falso positivo): detectado → por qué → decidido → aprendió |
| `fig-openapi-contrato.png` | Contrato OpenAPI de la API (incluye `/adaptive/scenario` desde el 2026-09-26). **Recapturada el 2026-11-17:** la lista de esquemas añade `ScenarioLabeling` y `ScenarioRequest` |

`fig-consola-06` y `fig-consola-07` son nuevas: sostienen el aporte central —que cada decisión se
explica y queda archivada con su explicación— y hasta ahora no tenían figura.

Hay una novena, `fig-consola-08-decision.png` (la escala de severidad del diálogo de decisión), que
**no se genera por defecto**: abrirlo inserta un caso «En análisis» en la base. Se pide con
`--decision` cuando haga falta.

### Tres avisos sobre las capturas

1. **El panel «Adaptación en runtime» de la captura de drift muestra TPM 0 % y 0/0 promociones, y
   eso NO contradice el TPM oficial del 50 %.** Los dos ciclos champion-challenger de D2 se
   ejercitaron en **estado aislado** (`FEEDBACK_PATH` y `RETRAIN_HISTORY_PATH` a un directorio
   temporal) para no sobrescribir el modelo servido de la tesis. La instancia que aparece en la
   captura tiene su propio historial vacío. **La evidencia de D2 son
   `mlflow-runtime.png`, `mlflow-runtime-promocion.png` y
   `2026-08-17-loop-runtime-promocion-rechazo.md`**, no este panel. No emparejar esta figura con
   la cifra de TPM.
2. **Hay que capturar desde `http://localhost:3000`, no desde `127.0.0.1:3000`.** La allowlist de
   CORS del backend declara `localhost`, y para CORS los dos orígenes son distintos: desde la IP
   la consola renderiza pero todos los paneles que dependen de la API salen con «Failed to fetch»
   y el estado en «SIN CONEXIÓN». Pasó dos veces —la segunda el 2026-09-01, porque los valores por
   defecto del script seguían apuntando a la IP pese a este aviso—. Ya están corregidos; si se
   pasan `--console` o `--api` a mano, usar `localhost`.
3. **El alto de la captura lo manda el scroller interno.** El shell no desplaza el `body`: el
   scroll vive en `[data-app-scroll]`, así que `full_page=True` recortaba las vistas largas al alto
   del viewport. El script mide ese contenedor y agranda la ventana antes de disparar; por eso
   Usuarios sale a 1 804 px y la Encuesta a 2 608.

## 2b. Diagramas de arquitectura (`research/docs/architecture/`)

Ocho diagramas C4/UML, cada uno con su fuente **Mermaid** (`.mmd`) y su par PNG + SVG. Se
regeneran con:

```bash
python research/docs/architecture/render_diagrams.py
python research/docs/architecture/render_diagrams.py --solo uml-08-erd   # uno concreto
```

Renderiza con **Playwright**, no con `mermaid-cli`: la herramienta ya está en el entorno para las
capturas de consola y `mermaid-cli` arrastra su propio Chromium por Puppeteer. La versión de
mermaid está **fijada** (11.4.1) para que una figura de tesis no cambie de aspecto sola.

**Generalizados el 2026-09-26:** «Atalaya» en lugar del nombre de trabajo anterior, «Plataforma digital» y «Usuario
de la plataforma» en el contexto, el RBA como conjunto **sintetizado**, `risk_index.json` y
`/metrics/risk-index` en contenedores y componentes, y la columna `simulated` en el ERD.

**Ajustados a la v3 el 2026-10-02**, para que `render_diagrams.py` dibuje lo mismo que la tesis:

- `uml-08-erd`: `respondent` es un «identificador correlativo» (la encuesta es confidencial).
- `uml-07-despliegue`: la URL de MLflow se escribe `http#58;//mlflow#58;5000`. Mermaid 11 la
  interpretaba como enlace y dibujaba «Unsupported markdown: link», que es como salió la v2.
- `uml-05` y `uml-06`: sin `autonumber`. Con las etiquetas en varias líneas, los círculos numerados
  tapaban la última línea del mensaje.
- `uml-05`: «100 %» y «2 000» llevan espacio de no separación (U+00A0, invisible en el editor), la
  regla de cifras de la tesis.
- `render_diagrams.py` aplica el tema de la tesis: paleta azul y gris, Liberation Sans (o Arial,
  de métrica idéntica) y el halo blanco bajo el texto de los mensajes. La tesis retira además el
  título del encabezado, porque lo lleva el epígrafe; en el repositorio se conserva.

Regenerados el mismo día con esos cambios; los ocho SVG validan como XML. Sobre estos `.mmd`,
`tesis-v3/diagramas.py` reproduce píxel a píxel las Figuras 3 a 6 y 8 a 11 de la tesis.

**Revisados uno a uno el 2026-09-01.** Estaban generados el 2026-08-15 y se habían quedado atrás:

| Diagrama | Estado |
|---|---|
| `c4-01-contexto` · `uml-04-casos-de-uso` · `uml-07-despliegue` | correctos, sin cambios |
| `c4-02-contenedores` | decía «Consola Sentinel» y a la base le faltaba `login_events` |
| `c4-03-componentes-api` · `uml-05-secuencia-scoring` · `uml-06-secuencia-loop-adaptativo` | decían «Consola Sentinel» |
| `uml-08-erd` | **le faltaba la tabla `login_events` entera** (209 959 filas, materializada el 2026-08-30) y la columna `Report.shap` |

> **Los cinco de flowchart tenían el SVG mal formado.** Las etiquetas llevan `<br/>` dentro de un
> `foreignObject`, y al reconstruir el SVG a mano salían sin cerrar: `ElementTree` no podía
> parsearlos. Ahora se serializan con `XMLSerializer` del navegador y los ocho validan.

### Las capturas de MLflow: se refotografían, NO se re-ejecutan

`mlflow-runtime.png` y `mlflow-runtime-promocion.png` son **evidencia de dos corridas concretas**
del loop champion-challenger (2026-08-17). Repetir el experimento cambiaría las cifras de D2 que ya
están citadas, así que **nunca se re-ejecuta**: se vuelven a fotografiar *las mismas* corridas, que
siguen guardadas en `research/mlruns/`.

Regeneradas así el 2026-09-01, con las cifras intactas:

```bash
cd research
export MLFLOW_ALLOW_FILE_STORE=true
python -m mlflow server --host 127.0.0.1 --port 5002 --backend-store-uri ./mlruns
# en otra terminal
python -m research.load.capture_console --mlflow http://localhost:5002
```

Verificado contra el almacén antes de capturar: `xgboost-feedback-3362ev-20260817165921`
(promovida, `n_feedback` 3 362, `adaptation_minutes` **0,0118**, AUC 0,4789 → 0,9989) y
`drift-20260817T165845Z` (rechazada, 1 362 eventos, AUC 0,5462 → 0,5109). **1 promoción de 2
ciclos = TPM 50 %**, que es justo lo que cita D2.

**Tres trampas de MLflow que cuestan una tarde:**

1. **`MLFLOW_ALLOW_FILE_STORE=true` hay que exportarlo**, no pasarlo en línea: MLflow 3.13 declara
   el file store «en mantenimiento» y sin la variable en el entorno de los *workers* la interfaz se
   queda en esqueletos aunque el servidor responda 200.
2. **La imagen del compose (`mlflow:v2.16.2`) NO puede leer este almacén.** Los `meta.yaml` están en
   formato 3.x y la 2.16.2 revienta con `RunInfo.__init__() missing 'run_uuid'`. Además su volumen
   `mlflowdata` contiene **otras** corridas (del 15-ago, 2 de 2 promovidas → TPM 100 %): si se abre
   `localhost:5000` en la sustentación se enseña un dato que **no** es el de la tesis.
3. **MLflow 3.x abre en «Traces»**, la vista de GenAI. Las corridas están tras el botón
   **«Model training»**; sin ese clic se fotografía una pantalla vacía.

## 3. Herramientas

`export_figures.py` usa matplotlib, que ya estaba en el entorno. `capture_console.py` usa
**Playwright**, instalado solo en el entorno local:

```bash
pip install playwright && playwright install chromium
```

**No se añadió a `requirements*.txt`** a propósito: es una herramienta de generación de figuras, no
una dependencia del sistema, y el CI no debe descargar un navegador para correr los tests.

Playwright es necesario —y no basta el `--headless --screenshot` de Chrome— porque la consola
guarda el JWT en `localStorage` y no tiene middleware de servidor: hay que sembrar el token
**antes** del primer render o el layout redirige al login. Las capturas de MLflow sí se hicieron
con Chrome headless directo, porque su UI no exige sesión.
