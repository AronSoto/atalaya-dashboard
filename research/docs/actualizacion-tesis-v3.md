# Actualización del repositorio para la tesis v3

**Fecha:** 2026-10-02 · **Tesis:** `Tesis_Soto_Picon_Completa_v3.docx` (149 páginas)
**Estado:** aplicada el 2026-10-02 en `develop`, sin commit, con las capturas de la consola
rehechas sobre una base reconstruida y verificada. Detalle en la §6.

La v3 de la tesis cambió la redacción, regeneró 16 de las 27 figuras y unificó algunos términos.
Esta lista reúne lo que hay que tocar en el repositorio para que la consola, los diagramas y la
documentación digan lo mismo que la tesis. Está ordenada por prioridad. Las figuras y el generador
de la v3 están en `Desktop\Work\Tesis 2026\Tesis 2026\Tesis_v3\generador_tesis_v3.zip`.

---

## 1. Prioridad alta: lo que se ve en la tesis

### 1.1 Textos de la consola (afectan a las Figuras 12 y 19)

La tesis llama al rol «administrador de fraude», describe la encuesta como **confidencial** y usa
identificadores correlativos (01 a 12). Las capturas actuales muestran otros términos.

| Archivo | Hoy | Cambiar a |
|---|---|---|
| `frontend/app/login/page.tsx:137` | `Acceso de analista` | `Acceso del administrador` |
| `frontend/components/dashboard/account-menu.tsx:81` | `Analista de fraude` | `Administrador de fraude` |
| `frontend/app/dashboard/survey/page.tsx:228` | `Instrumento del Anexo 2 para el panel de evaluadores; anónimo y de análisis agregado.` | `Instrumento del Anexo 2 aplicado al personal de una fintech; confidencial y de análisis agregado.` |
| `frontend/app/dashboard/survey/page.tsx:240` | `Identificador anonimizado` | `Identificador correlativo` |
| `frontend/app/dashboard/survey/page.tsx:246` | `placeholder="p. ej. EV-01"` | `placeholder="p. ej. P-01"` |
| `frontend/app/api/survey/route.ts:54` | `respondent requerido (identificador anonimizado).` | `respondent requerido (identificador correlativo).` |
| `frontend/tests/survey.test.ts:141` | `it("exige el identificador anonimizado", …)` | `it("exige el identificador correlativo", …)` (la prueba solo mira el estado 400) |
| `frontend/prisma/schema.prisma:68` | `Anónimo: respondent es un identificador que no permite reidentificar.` | `Confidencial: respondent es un identificador correlativo, sin el nombre del participante.` |

Después de cambiarlos:

1. `pnpm -C frontend test` y `pnpm -C frontend typecheck`.
2. Volver a capturar la consola con `python -m research.load.capture_console` (API en :8000 y
   consola en :3000). Como el menú de cuenta con «Analista de fraude» aparece en la barra lateral de
   todas las vistas, conviene repetir las ocho capturas `fig-consola-00` a `fig-consola-07`.
3. Pasarme las capturas nuevas para reemplazarlas en la tesis (Figuras 12 a 19).

### 1.2 Diagramas Mermaid (Figuras 3 a 11)

La tesis se renderizó con estos ajustes. Para que `render_diagrams.py` produzca lo mismo:

| Archivo | Cambio | Motivo |
|---|---|---|
| `research/docs/architecture/uml-08-erd.mmd:50` | `"identificador anonimizado"` → `"identificador correlativo"` | Encuesta confidencial con identificadores correlativos |
| `research/docs/architecture/uml-07-despliegue.mmd:20` | `"MLFLOW_TRACKING_URI=http://mlflow:5000"` → `"MLFLOW_TRACKING_URI=http#58;//mlflow#58;5000"` | Mermaid 11 interpreta la URL como enlace y dibuja «Unsupported markdown: link»; la v2 de la tesis salió con ese error |
| `research/docs/architecture/uml-05-secuencia-scoring.mmd:28` | `sobre 2000 eventos` → `sobre 2 000 eventos` | Espacio de millar, como en la tesis |
| `uml-05-secuencia-scoring.mmd:5` y `uml-06-secuencia-loop-adaptativo.mmd:5` | quitar `autonumber` | Con etiquetas de varias líneas, los círculos numerados tapan la última línea del mensaje |

Opcional, para que las imágenes del repositorio tengan el mismo aspecto que las de la tesis,
sustituir la llamada a `mermaid.initialize` de `render_diagrams.py` por esta (dentro de `PAGINA`,
con las llaves dobladas porque es una cadena con formato). La tesis, además, retira el título del
encabezado del `.mmd` porque lo lleva el epígrafe de la figura; en el repositorio puede quedarse.

```js
mermaid.initialize({
  startOnLoad: false, theme: "base",
  themeVariables: {
    fontFamily: "Liberation Sans, Arial, sans-serif", fontSize: "16px",
    primaryColor: "#eaf2fc", primaryBorderColor: "#2a78d6", primaryTextColor: "#0b0b0b",
    secondaryColor: "#f4f3f0", secondaryBorderColor: "#c3c2b7", secondaryTextColor: "#0b0b0b",
    tertiaryColor: "#ffffff", tertiaryBorderColor: "#c3c2b7", tertiaryTextColor: "#0b0b0b",
    lineColor: "#52514e", textColor: "#0b0b0b", mainBkg: "#eaf2fc", nodeBorder: "#2a78d6",
    clusterBkg: "#fafaf8", clusterBorder: "#c3c2b7", titleColor: "#0b0b0b",
    edgeLabelBackground: "#ffffff",
    actorBkg: "#eaf2fc", actorBorder: "#2a78d6", actorTextColor: "#0b0b0b", actorLineColor: "#c3c2b7",
    signalColor: "#52514e", signalTextColor: "#0b0b0b", labelBoxBkgColor: "#f4f3f0",
    labelBoxBorderColor: "#c3c2b7", labelTextColor: "#0b0b0b", loopTextColor: "#52514e",
    noteBkgColor: "#f4f3f0", noteBorderColor: "#c3c2b7", noteTextColor: "#0b0b0b",
    activationBkgColor: "#cde2fb", activationBorderColor: "#2a78d6"
  },
  // halo blanco bajo el texto de los mensajes: la línea de vida no lo atraviesa
  themeCSS: ".messageText, .loopText, .labelText { paint-order: stroke fill; stroke: #ffffff; stroke-width: 5px; stroke-linejoin: round; }",
  flowchart: { curve: "basis", padding: 12, htmlLabels: true, nodeSpacing: 34, rankSpacing: 44 },
  sequence: { showSequenceNumbers: false, actorMargin: 24, messageMargin: 30, wrap: true, width: 128,
              boxMargin: 8, noteMargin: 8, messageFontSize: 16, actorFontSize: 16, noteFontSize: 15 },
  er: { layoutDirection: "TB" }
});
```

Luego: `python research/docs/architecture/render_diagrams.py`.

---

## 2. Documentación del repositorio

| Archivo | Cambio |
|---|---|
| `research/data/README.md:32` | «se **anonimiza** con SHA-256 truncado y sal» → «se **seudonimiza** con SHA-256 truncado y sal». Un hash con sal es seudonimización, como dice la tesis en el apartado 3.1.3 |
| `research/docs/handoff-capitulo-iv.md` §3.1 | La numeración «Tablas 1 a 22» y «el Capítulo IV empieza en la Tabla 23» ya no aplica: la tesis no tiene capítulos. Sustituir por la tabla de la §5 de este archivo |
| `research/docs/figures/2026-08-22-indice-figuras.md` | `fig-d3-curvas-pr.png` y `fig-d3-curvas-roc.png` pasan a una sola figura de dos paneles, `fig-d3-curvas.png` (Figura 22). Entran `fig-fases-metodologia.png` (Figura 1), `fig-proceso-actual-propuesto.png` (Figura 2) y `fig-gantt.png` (Figura 27). «Acceso del analista» → «Acceso a la consola»; «Cola de reportes y decisiones del analista» → «… del administrador» |
| `research/docs/metodologia-datos.md` §4 | Título «(panel de 12 evaluadores)» → «(personal de una fintech)». La nota «Cómo se aplicó» ya refleja lo que consta; el resto queda como diseño previsto |
| `research/docs/experiments/2026-09-26-analisis-encuesta.md:18-19` | Es evidencia fechada: no cambiar cifras. Si se quiere, añadir debajo: «Estos tiempos miden la transcripción de la lista a la consola, no la aplicación; la tesis no los cita» |
| `README.md:34`, `README.md:115`, `backend/Backend.md:82`, `backend/Backend.md:179`, `frontend/Frontend.md` | Opcional: «analista» → «administrador» en el texto para personas. Los comentarios del código pueden quedarse |

Opcional: versionar el generador de figuras de la v3. Del zip, copiar `tesis/v3/figs/*.py` a
`research/docs/figures/tesis-v3/` y las 27 imágenes de `tesis/fig4/`, cambiando las rutas absolutas
(`/tmp/tesis/...` y `/mnt/user-data/...`) de los scripts por rutas relativas del repositorio. Las figuras de datos leen
`backend/app/data/model_metrics.json`, `drift_timeline.json`, `risk_index.json` y los CSV de Locust
`research/docs/experiments/load_20260817_score_u{1,10,25,40}_stats.csv`.

---

## 3. Carpeta `.claude` (cambios a mano: el puente de Cowork no puede escribir en ella)

| Archivo | Cambio |
|---|---|
| `.claude/02-GUIA-REDACCION.md:81, 165, 170, 259, 267, 391, 474` | «anónima», «anónimo» → «confidencial» (decisión del 27/09: la lista original tenía nombres) |
| `.claude/02-GUIA-REDACCION.md:263` | Quitar «de 34 s entre envíos (1,8 s por ítem)»: el tiempo de registro mide la transcripción y no se menciona |
| `.claude/02-GUIA-REDACCION.md:122, 293` | Opcional: «analista» → «administrador» |
| `.claude/01-TESIS.md:155` | «Usuarios anonimizados» → «Usuarios seudonimizados» |
| `.claude/03-ESTADO-Y-SIGUIENTES.md:68` | «anónimo» → «confidencial» |
| `.claude/03-ESTADO-Y-SIGUIENTES.md:72-73` | Quitar la mención al control del registro (15,6 min; 34 s) en la limitación 5: la tesis no lo cita |

Reglas de redacción de la v3 para añadir a la guía (sección nueva «Reglas de la v3»):

- **Dos puntos:** fuera de la prosa. Se usan «,», «;» o «.»; solo quedan para presentar la pregunta
  de investigación o una lista formal.
- **Primera mención:** «SIGLA (Expansión)» con mayúscula inicial en cada palabra, por ejemplo
  «ATO (Apropiación de Cuenta)». El resumen sigue la misma regla. La palabra clave conserva
  «ATO – Apropiación de cuenta».
- **Viñetas:** rótulo en negrita cerrado con punto, por ejemplo «**Limpieza.** Eliminación de…».
- **Rol:** «administrador de fraude», no «analista».
- **Encuesta:** «confidencial» e «identificador correlativo».
- **Cifras:** espacio de no separación entre la cifra y «%», su unidad o su grupo de millar.
- **Resumen:** resultados en dos planos, técnico (el sistema) y metodológico (el instrumento).
- **Declaración de IA (sección 8):** se mantiene completa. Las doce respuestas simuladas del piloto
  se describen como prueba del cuestionario, fuera de los datos de la investigación.

---

## 4. Formato numérico de la consola (opcional)

`frontend/lib/utils.ts:9` usa `LOCALE = "es-ES"`, que agrupa los millares con punto: la captura del
inicio de sesión muestra «209.959», mientras la tesis escribe «209 959». Si se quiere el mismo
convenio, basta con cambiar el separador de grupo:

```ts
const GRUPO = " "; // espacio de no separación, como en la tesis

export function formatNum(value: number | null | undefined, decimals = 0): string {
  if (value == null || Number.isNaN(value)) return "—";
  return new Intl.NumberFormat(LOCALE, {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
    // es-ES no agrupa las cifras de cuatro dígitos y la tesis sí («9 000»). Si `tsc` no acepta
    // "always" (TypeScript anterior a 5.5), usar `true` y aceptar «9000».
    useGrouping: "always",
  })
    .formatToParts(value)
    .map((p) => (p.type === "group" ? GRUPO : p.value))
    .join("");
}

export function formatInt(n: number): string {
  return formatNum(n, 0);
}
```

Si se aplica, conviene repetir las capturas de la consola (paso 1.1).

---

## 5. Numeración de la tesis v3 (para el handoff y el índice de figuras)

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

---

## 6. Estado de la aplicación (2026-10-02)

| Sección | Estado |
|---|---|
| 1.1 Textos de la consola | Hechos los ocho cambios. Además, «analista» → «administrador» en tres textos visibles que no estaban en la lista: el párrafo del escenario con *drift* natural (sale en la Figura 17) y dos ayudas emergentes. `pnpm typecheck`, `lint`, `test` (31) y `build` en verde; comprobado en la consola servida |
| 1.1 Capturas | Hechas las ocho (`fig-consola-00` a `07`), listas para sustituir las Figuras 12 a 19. La base se perdió al formatear el equipo anterior y se reconstruyó: modelo servido idéntico a la corrida `d30bc5c8`, `risk_index.json` idéntico, los mismos 50 000 perfiles, la encuesta restaurada desde el Anexo 7 y los 11 reportes recreados. Detalle y diferencias con las capturas anteriores en el índice de figuras §2 |
| 1.2 Diagramas | Hechos los cuatro cambios y el tema opcional. «100 %» y «2 000» llevan U+00A0, como en la tesis. Regenerados con `render_diagrams.py` |
| 2. Documentación | Hecha, opcionales incluidos. También: `Frontend.md` §3.5b (convenio numérico) y la página de la encuesta (`P-01`), la casilla de la encuesta del `README.md` y una sección 0 en el índice de figuras con las 27 numeradas |
| 2. Generador de la v3 | Versionado en `research/docs/figures/tesis-v3/` con rutas relativas; sus diagramas reproducen píxel a píxel los de la tesis |
| 3. `.claude` | Hecho. También la línea 95 de la guía («de forma anónima») y los 34 s del texto sugerido de la limitación 5, por la misma razón que la línea 263. Las reglas de la v3 son la §13 de la guía |
| 4. Formato numérico | Aplicado: `9 000`, `209 959` con espacio de no separación |
| 5. Numeración | En `handoff-capitulo-iv.md` §3.1 y en el índice de figuras §0, contrastada con el texto fuente de la v3 (46 tablas, 27 figuras) |
