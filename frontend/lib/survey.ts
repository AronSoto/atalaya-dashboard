/** Instrumento del Anexo 2: 19 ítems Likert (1-5) + 3 preguntas abiertas.
 *
 *  Los enunciados están COPIADOS LITERALMENTE del cuestionario validado por juicio de
 *  expertos. No se reescriben: cualquier cambio invalidaría la validez de contenido.
 *  La agrupación por dimensión es la de la matriz de consistencia (Anexo 1).
 */

export const LIKERT = [
  { value: 1, label: "Totalmente en desacuerdo" },
  { value: 2, label: "En desacuerdo" },
  { value: 3, label: "Ni de acuerdo ni en desacuerdo" },
  { value: 4, label: "De acuerdo" },
  { value: 5, label: "Totalmente de acuerdo" },
] as const;

export const N_ITEMS = 19;
export const MAX_SCORE = 5;

export type DimensionKey = "d1" | "d2" | "d3" | "d4" | "d5" | "d6";

export interface Dimension {
  key: DimensionKey;
  variable: "independiente" | "dependiente";
  name: string;
  indicator: string;
  items: number[];
}

export const DIMENSIONS: Dimension[] = [
  {
    key: "d1",
    variable: "independiente",
    name: "Monitoreo de concept drift",
    indicator: "Tasa de detección de drift (%) y tiempo de detección (n.º de eventos)",
    items: [1, 2],
  },
  {
    key: "d2",
    variable: "independiente",
    name: "Reentrenamiento automático",
    indicator: "Tasa de promoción de modelos (%) y tiempo del ciclo de adaptación (min)",
    items: [3, 4, 5],
  },
  {
    key: "d3",
    variable: "dependiente",
    name: "Desempeño predictivo",
    indicator: "AUPRC, AUC-ROC, F1 y recall a una FPR fija",
    items: [6, 7, 8],
  },
  {
    key: "d4",
    variable: "dependiente",
    name: "Recuperación ante drift",
    indicator: "Tiempo de recuperación (n.º de eventos)",
    items: [9, 10],
  },
  {
    key: "d5",
    variable: "dependiente",
    name: "Viabilidad operativa",
    indicator: "Latencia P95 (< 100 ms) y throughput",
    items: [11, 12, 13],
  },
  {
    key: "d6",
    variable: "dependiente",
    name: "Soporte a la decisión (explicabilidad)",
    indicator: "Índice de satisfacción del administrador (%) y % de explicaciones SHAP coherentes",
    items: [14, 15, 16, 17, 18, 19],
  },
];

/** Enunciados literales del Anexo 2. El índice del array + 1 es el número de ítem. */
export const QUESTIONS: string[] = [
  "¿El sistema alerta oportunamente cuando su desempeño empieza a cambiar por nuevas tácticas de fraude?",
  "¿Las alertas de cambio de comportamiento que muestra el sistema resultan confiables?",
  "¿Se evidencia la autonomía del sistema, sin intervención humana?",
  "¿Luego de una actualización del modelo, las alertas continúan con el nivel de precisión establecido?",
  "¿El historial de versiones del modelo permite identificar los nuevos índices de asertividad?",
  "¿Los accesos que el sistema marca como riesgosos corresponden efectivamente a casos sospechosos?",
  "¿La cantidad de falsas alarmas recibidas dentro de la jornada laboral es gestionable?",
  "¿El sistema detecta casos de riesgo que en el proceso anterior podían pasar desapercibidos?",
  "¿Cuándo cambian las tácticas de fraude, el sistema vuelve a acertar en poco tiempo?",
  "¿El sistema mantiene de forma sostenida su nivel de acierto ante la aparición de nuevos patrones de fraude?",
  "¿El puntaje de riesgo de un acceso se muestra de forma inmediata durante la revisión del caso?",
  "¿La consola de análisis responde con fluidez cuando se revisan varios casos consecutivos?",
  "¿El sistema muestra estabilidad durante los periodos de mayor carga de trabajo?",
  "¿La explicación del sistema (SHAP) indica con claridad por qué el acceso es riesgoso?",
  "¿Las variables que destaca la explicación coinciden con el criterio técnico del especialista?",
  "¿La aplicación facilita de manera interactiva la decisión de permitir, verificar o bloquear el acceso al usuario?",
  "¿La información del sistema permite sustentar las acciones tomadas ante revisiones o auditorías?",
  "¿En comparación con el proceso anterior, el sistema mejora la toma de decisiones?",
  "¿En general, el sistema resulta satisfactorio para la detección de ATO?",
];

export const OPEN_QUESTIONS: string[] = [
  "¿En qué situaciones la explicación del sistema (SHAP) resultó insuficiente para decidir?",
  "¿Qué información adicional se debería mostrar en la consola de análisis al revisar un acceso sospechoso?",
  "Comentarios o sugerencias adicionales sobre el sistema:",
];

/** Literales explícitos: un `q${number}` genérico no sirve para indexar la fila de Prisma. */
export const ITEM_KEYS = [
  "q1",
  "q2",
  "q3",
  "q4",
  "q5",
  "q6",
  "q7",
  "q8",
  "q9",
  "q10",
  "q11",
  "q12",
  "q13",
  "q14",
  "q15",
  "q16",
  "q17",
  "q18",
  "q19",
] as const;

export type ItemKey = (typeof ITEM_KEYS)[number];

export interface DimensionStats {
  media: number;
  sd: number;
  n_items: number;
  /** α del bloque (K = sus ítems); null con menos de 2 respuestas o sin varianza. */
  alfa: number | null;
  /** ISA del bloque: Σxi / (n × k × 5) × 100, con k = sus ítems. */
  isa: number;
}

export interface SurveyStats {
  n: number;
  isa: number | null;
  porDimension: Record<DimensionKey, DimensionStats> | null;
  alfaCronbach: number | null;
}

/** Lo que devuelve `GET /api/survey`: las respuestas reales y, aparte, el piloto simulado. */
export interface SurveyOverview extends SurveyStats {
  pilot: SurveyStats;
}

function mean(xs: number[]): number {
  return xs.reduce((a, b) => a + b, 0) / xs.length;
}

/** Varianza muestral (ddof = 1). Con una sola observación no está definida. */
function variance(xs: number[]): number {
  if (xs.length < 2) return 0;
  const m = mean(xs);
  return xs.reduce((acc, x) => acc + (x - m) ** 2, 0) / (xs.length - 1);
}

/** `ISA = (Σxi / (n × 5)) × 100`, con n = nº de ítems × nº de encuestados. */
export function computeIsa(responses: number[][]): number {
  const total = responses.flat().reduce((a, b) => a + b, 0);
  return (total / (responses.length * N_ITEMS * MAX_SCORE)) * 100;
}

/** `α = K/(K−1) · (1 − ΣSi² / ST²)` con K = 19. Requiere ≥ 2 encuestados. */
export function cronbachAlpha(responses: number[][]): number | null {
  if (responses.length < 2) return null;
  const k = N_ITEMS;
  const itemVariances = Array.from({ length: k }, (_, i) =>
    variance(responses.map((r) => r[i])),
  ).reduce((a, b) => a + b, 0);
  const totalVariance = variance(responses.map((r) => r.reduce((a, b) => a + b, 0)));
  if (totalVariance === 0) return null;
  return (k / (k - 1)) * (1 - itemVariances / totalVariance);
}

/**
 * α de Cronbach de un bloque de ítems, con K = nº de ítems del bloque. Es el que reporta
 * `research/ml/survey_stats.py` por dimensión; `cronbachAlpha` es el global (K = 19).
 */
export function blockAlpha(responses: number[][], items: number[]): number | null {
  if (responses.length < 2 || items.length < 2) return null;
  const block = responses.map((r) => items.map((item) => r[item - 1]));
  const k = items.length;
  const itemVariances = Array.from({ length: k }, (_, j) =>
    variance(block.map((r) => r[j])),
  ).reduce((a, b) => a + b, 0);
  const totalVariance = variance(block.map((r) => r.reduce((a, b) => a + b, 0)));
  if (totalVariance === 0) return null;
  return (k / (k - 1)) * (1 - itemVariances / totalVariance);
}

export function statsByDimension(responses: number[][]): Record<DimensionKey, DimensionStats> {
  const out = {} as Record<DimensionKey, DimensionStats>;
  for (const dim of DIMENSIONS) {
    // todas las respuestas a los ítems de la dimensión, agrupadas
    const values = responses.flatMap((r) => dim.items.map((item) => r[item - 1]));
    out[dim.key] = {
      media: mean(values),
      sd: Math.sqrt(variance(values)),
      n_items: dim.items.length,
      alfa: blockAlpha(responses, dim.items),
      isa: (mean(values) / MAX_SCORE) * 100,
    };
  }
  return out;
}

export function summarize(responses: number[][]): SurveyStats {
  if (responses.length === 0) {
    return { n: 0, isa: null, porDimension: null, alfaCronbach: null };
  }
  return {
    n: responses.length,
    isa: computeIsa(responses),
    porDimension: statsByDimension(responses),
    alfaCronbach: cronbachAlpha(responses),
  };
}
