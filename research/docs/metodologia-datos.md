# Datos de metodología: población, corpus, cronograma y costos

**Última actualización:** 2026-10-02
**Para:** Capítulo III (metodología). **Esta es la única fuente de verdad de estos números.**
Si uno cambia, cambia aquí y solo aquí; el capítulo se redacta leyendo de este archivo.

---

## 1. Población y corpus de evaluación

**Hay una sola población y no son los eventos.** La matriz aprobada declaraba como población al
staff de administradores de una empresa concreta. **Desde el 2026-09-26 el proyecto es genérico**
(Atalaya sirve a cualquier plataforma con inicio de sesión), así que la población pasa a ser un
**panel de evaluadores** con el perfil de quien decide sobre un acceso sospechoso. Este cambio lo
tiene que aprobar el asesor y reflejarse en la matriz de consistencia. Los eventos del RBA **no son
una población** en sentido metodológico: son **datos secundarios de acceso público** que funcionan
como **corpus de evaluación del artefacto**. El Capítulo III está redactado con este vocabulario
(3.1.4 y 3.1.5) y el repositorio lo respeta.

### Población del estudio (única)

| Concepto | Valor |
|---|---|
| Universo | Profesionales que revisan accesos sospechosos o diseñan controles de acceso: fraude, seguridad, autenticación, riesgo y producto digital |
| Tamaño | **n = 12** (dentro del rango 9–15 que fija la matriz) |
| Tipo de muestra | **No probabilística, intencional (por juicio)**, con cuotas por perfil |
| Cuotas | 4 de fraude o riesgo · 4 de seguridad, autenticación o MLOps · 2 de cumplimiento o auditoría · 2 de producto o soporte |
| Criterio de inclusión | Al menos 1 año de experiencia en alguno de esos campos y completar la sesión guiada (§4) |
| Criterio de exclusión | Haber participado en el desarrollo del sistema |
| Instrumento | Cuestionario de **19 ítems Likert (1–5)** + 3 preguntas abiertas (Anexo 2, aprobado, sin cambios de redacción) |
| Indicadores | `ISA = (Σxi/(n×5))×100` · `α = K/(K−1)·(1 − ΣSi²/ST²)` con **K = 19**, se espera α ≥ 0,70 |

**Por qué intencional y no probabilística:** no existe un marco muestral de «personas que revisan
accesos sospechosos» del que sortear; se elige por juicio a quien tiene el criterio que el
instrumento pregunta. La consecuencia metodológica es la misma que antes y se declara de antemano:
con `n < 30` la normalidad rara vez se sostiene, así que la prueba de hipótesis principal es
**Wilcoxon de rangos con signo**, y Shapiro-Wilk se reporta solo como verificación. Elegir la prueba
después de ver los datos es metodológicamente débil, y por eso queda fijado aquí antes de recolectar
(ver `research/ml/survey_stats.py`).

**Aplicación realizada.** El cuestionario se aplicó a **12 miembros del personal de una fintech** durante
varios días, de forma confidencial y sin consentimiento firmado. Las respuestas se recogieron en una
lista y después se transcribieron a la consola del prototipo con identificadores correlativos (01…12),
sin los nombres, y se analizaron en `experiments/2026-09-26-analisis-encuesta.md`. Por ser una
transcripción, las marcas de tiempo del registro no miden el tiempo de respuesta.
Respecto del diseño de esta tabla, no constan las cuotas por perfil ni la verificación de los
criterios de inclusión, y la muestra procede de una sola organización: el Capítulo III lo declara así
y el V lo trata como limitación.

**Piloto simulado (2026-09-26).** Antes de convocar al panel se probó el instrumento con 12
respuestas redactadas por una IA a partir de los mismos perfiles, marcadas como simuladas en la base
y en la evidencia. No son datos de la población ni contrastan HE4; enseñan que los ítems 7, 8, 13 y
18 necesitan consigna. Ver `experiments/2026-09-26-encuesta-piloto-simulado.md`.

### Corpus de evaluación del artefacto (no es una población)

Datos secundarios de acceso público sobre los que el software calcula sus indicadores **antes** de
que el administrador los valore. Sostiene D1 a D5; D6 se mide con el instrumento sobre la población.

| Concepto | Valor |
|---|---|
| Fuente | **RBA dataset** (Wiefling et al.), público y citable |
| Tamaño | **N ≈ 33 millones** de logins **sintetizados** a partir del comportamiento real de 3,3 M de usuarios de un servicio SSO noruego |
| Naturaleza | Los autores reasignaron países, ASN, IP y agentes de usuario al azar conservando las proporciones, y garantizan que reproduce los resultados del conjunto original. No es un registro literal de accesos reales |
| Unidad de análisis | Un evento de inicio de sesión |
| Muestreo | **Partición temporal sin fuga** (no aleatoria, no k-fold): el test es el tramo más reciente del stream |
| Etiqueta supervisada | `is_attack_ip` (≈ 8,65 % de positivos en el tramo usado) |

Segmentos del corpus por dimensión, tal como los fija el código:

| Dim | Segmento | Tamaño | Módulo que lo fija |
|---|---|---|---|
| **D3** | Corte temporal 80/20 sobre 300 000 eventos | 240 000 train · **60 000 test** (5 188 positivos) | `research/ml/train.py` · `data/preprocess.py::temporal_split` |
| **D3** (modelo servido) | Corte temporal 80/20 sobre 1 000 000 de eventos | 800 000 train · 200 000 test | `research/ml/export_model.py` |
| **D1** | Flujo sintético con drift inducido | **30 000 eventos** × **6 escenarios** × 3 semillas | `adaptive/drift_suite.py` (`--n-rows`, default 30 000) |
| **D4** | Flujo sintético con drift inducido | **30 000 eventos** | `adaptive/experiment.py` (`--n-rows`, default 30 000) |
| **D5** | Peticiones generadas contra la ruta de puntuación | 25 usuarios concurrentes, escenario de referencia | `research/load/locustfile.py` |
| **D6** (coherencia SHAP) | Eventos puntuados y explicados | **2 000 eventos** | `research/ml/shap_coherence.py` |

**Los tres números de D1 no son el mismo, y el Capítulo IV los necesita separados:**

| Concepto | Valor | De dónde sale |
|---|---|---|
| Escenarios | **6** | `abrupt · gradual · recurrent` × `concept · covariate` (`drift_suite.py::SCENARIOS`) |
| Corridas | **18** | 6 escenarios × 3 semillas (42, 7, 2026) |
| Cambios inducidos (`Di`) | **30** | Los recurrentes inducen **3** cada uno con `--period 5000` sobre 30 000 eventos: `(1+1+3)×2 = 10` por semilla × 3 |

Por eso `TDD = 23/30 = 76,7 %`: el denominador son los **cambios inducidos**, no las corridas.

**Por qué `is_attack_ip` y no `is_account_takeover`:** el ATO confirmado es ultra-escaso (11 casos
en 1 000 000 de logins; conteo fechado en `experiments/2026-11-17-observaciones-jurado.md` §1) y
produce un modelo degenerado. `is_attack_ip` es la etiqueta supervisable
real del dataset. La decisión está documentada y no se revisita.

**Por qué D1 y D4 usan el generador sintético y D3 el RBA:** el RBA no trae drift etiquetado. Sin
un punto de quiebre conocido (`Ed`) no existen ni `Tdet` ni `TR`. La asimetría es deliberada y se
justifica en el Capítulo III (ver `research/docs/trazabilidad-dimensiones.md`). Como complemento, el
drift natural del RBA se midió sin inducir nada (`2026-09-26-drift-natural-rba.md`).

---

## 2. Cronograma

**16 semanas, del 6 de julio al 25 de octubre de 2026.** Una fila por fase de CRISP-DM, con los
objetivos específicos que cada fase alimenta.

| Semanas | Fechas | Fase CRISP-DM | Actividades | OE |
|---|---|---|---|---|
| S1–S2 | 06/07 – 19/07 | **Comprensión del negocio** | Delimitación del ATO en la capa de autenticación; criterios de éxito por dimensión; matriz de consistencia | — |
| S3–S4 | 20/07 – 02/08 | **Comprensión de los datos** | EDA del RBA: cardinalidades, desbalance severo, escasez del ATO confirmado; decisión de etiqueta | — |
| S5–S6 | 03/08 – 16/08 | **Preparación de los datos** | Corte temporal sin fuga, imputación y escalado ajustados solo en train, balanceo, codificación por frecuencia | OE1 |
| S7–S9 | 17/08 – 06/09 | **Modelado** | Grupo de control (XGBoost + Optuna, LSTM, Autoencoder) y capa adaptativa (River/ADWIN + champion-challenger + MLflow) | OE1, OE2 |
| S10–S12 | 07/09 – 27/09 | **Evaluación** | D3 (AUPRC, AUC-ROC, F1, recall@FPR 1 %); D1 (TDD, Tdet); D4 (TR con umbral 95 %); D5 (LP95, TH); coherencia SHAP | OE1, OE2, OE3 |
| S13–S14 | 28/09 – 11/10 | **Despliegue** | Docker Compose, integración continua, consola Atalaya, loop de reentrenamiento en runtime | OE3 |
| S15 | 12/10 – 18/10 | **Evaluación (instrumento)** | Aplicación del cuestionario al panel de 12 evaluadores; ISA, α de Cronbach y contraste de hipótesis | OE4 |
| S16 | 19/10 – 25/10 | **Cierre** | Redacción de los Capítulos IV y V; consolidación de la evidencia fechada | — |

### Nota de consistencia con la evidencia del repositorio

El repositorio arranca el **2026-05-18** y su primera evidencia fechada es del **2026-06-01**, o
sea **antes** de la semana 1. Esas seis semanas corresponden a una **fase preparatoria** (montaje
del entorno, descarga del dataset de 8,43 GiB, notebook exploratorio y primer prototipo de la
consola) que precede al cronograma formal y **no** se cuenta dentro de las 16 semanas.

Conviene declararlo así en el capítulo en lugar de dejar que el jurado encuentre commits de mayo
en un cronograma que empieza en julio. Si se prefiere que el cronograma cubra toda la evidencia,
hay que moverlo a **mayo–octubre (22 semanas)**, y entonces cambia la carátula del Formato.

---

## 3. Costos

**Base: presupuesto aprobado en el Plan de Tesis, S/ 21 400.** El total no se altera. Las
categorías son las del Capítulo III (3.6 a 3.10), no las del borrador anterior.

| Categoría | Monto (S/) | Desagregado |
|---|---|---|
| **Personal** | **12 000** | 320 h de investigación e implementación a S/ 37,50/h, repartidas **80 · 70 · 110 · 60** entre las cuatro fases |
| **Materiales** | **8 600** | Equipo de cómputo 7 200 (GPU RTX 4070 12 GB, Ryzen 7, 32 GB DDR5, SSD 1 TB) · monitor, periféricos y UPS 1 200 · impresión y empastado 200 |
| **Indirectos** | **800** | Energía e internet, 4 meses |
| Costos fijos | 0 | — |
| Costos variables | 0 | — |
| Datos | **0** | RBA dataset público (Zenodo) |
| **Total** | **21 400** | |

> **Los presupuestos de prototipo NO se suman al total.** El 3.10.1 (80 h / S/ 3 000) y el 3.10.2
> (40 h / S/ 1 500) **desagregan** el rubro de personal: son parte de las 320 h ya contadas. Sumarlos
> daría S/ 25 900 y es el error que un jurado detecta al cuadrar el presupuesto.

El rubro de datos es **cero** y es un argumento a favor de la reproducibilidad: el dataset es
público y citable, así que cualquiera puede repetir las mediciones de D3 sin coste ni convenio.

---

## 4. Protocolo de aplicación del cuestionario (personal de una fintech)

Lo que hay que hacer para que el ISA y el α de la tesis salgan de personas reales. Cada paso deja
rastro verificable.

> **Cómo se aplicó.** Constan: 12 miembros del personal de la empresa, participación confidencial durante
> varios días, respuestas recogidas en una lista y transcritas después en `/dashboard/survey` con
> identificadores correlativos (sin nombres) y análisis con `survey_stats.py` (paso 7). El paso 2 no se hizo
> como estaba previsto: no hubo consentimiento firmado. Los pasos 1 (cuotas), 3 (inducción), 4 (sesión
> guiada) y 5 (consigna escrita) no constan, y el 6 no fue una aplicación directa en la consola sino una
> transcripción. El Capítulo III describe solo lo que consta; el protocolo de abajo queda como el diseño
> previsto.

1. **Convocatoria.** Doce personas que cumplan el perfil y las cuotas de §1. Se registra en una hoja
   aparte (no en el repositorio) el perfil y los años de experiencia de cada una, sin nombre.
2. **Consentimiento informado** por escrito antes de empezar: objetivo del estudio, que la
   participación es voluntaria, que las respuestas son anónimas y de análisis agregado, que no se
   recogen datos personales y que puede retirarse sin dar razones. El identificador que se escribe
   en la encuesta es `EV-01`…`EV-12`, nunca un nombre ni un correo.
3. **Inducción de 10 minutos** con la consola: qué estima el índice (IP atacante, no ATO
   confirmado), qué es un ASN, cómo leer las dos columnas de la explicación y qué hace cada acción.
4. **Sesión guiada de 15 minutos**, igual para todos: revisar **10 cuentas** de la banda Bloquear y
   Verificar, abrir la ficha, leer la explicación, resolver 3 casos (sin guardar si se prefiere) y
   recorrer la página de Concept drift. Así los ítems 7, 12 y 13 dejan de ser hipotéticos.
5. **Consigna escrita** antes del cuestionario, sin tocar la redacción validada: «Por *proceso
   anterior* entienda la revisión manual de un acceso sin puntaje ni explicación».
6. **Aplicación** en `/dashboard/survey`, con el identificador `EV-nn`. Las respuestas quedan con
   `simulated = false`.
7. **Exportación y análisis:** `GET /api/survey?format=csv&source=real` y
   `python -m research.ml.survey_stats --csv <export>`, que emite el documento fechado
   `<fecha>-analisis-encuesta.md` con ISA, α, Shapiro-Wilk y Wilcoxon. El script se niega a correr si
   el CSV trae filas simuladas.

## 5. Qué NO está en este archivo

Las fórmulas de los indicadores y el mapeo indicador → módulo → evidencia viven en
`research/docs/trazabilidad-dimensiones.md`. Las cifras medidas viven en los documentos fechados
de `research/docs/experiments/`. Aquí solo están los datos de metodología que el Capítulo III
necesita y que no se pueden derivar del código.
