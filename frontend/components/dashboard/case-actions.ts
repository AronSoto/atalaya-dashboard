import type { ReportAction } from "@/lib/api";

/**
 * Las cuatro resoluciones, **ordenadas de menor a mayor consecuencia para el
 * titular**. El orden no es decorativo: es lo que la escala de severidad dibuja,
 * y sustituye a la rejilla 2×2 anterior, que no seguía ningún criterio.
 */
export const SEVERITY: {
  action: ReportAction;
  /** 1-4: cuántos tramos de la escala se encienden. */
  level: 1 | 2 | 3 | 4;
  /** Qué le pasa al titular, en una línea. */
  impact: string;
  /** Qué hace el sistema, para el reporte. */
  consequence: string;
  tone: "ok" | "accent" | "warn" | "bad";
}[] = [
  {
    action: "false_positive",
    level: 1,
    impact: "Nada cambia para el titular.",
    consequence: "Se etiqueta el acceso como legítimo y alimenta el reentrenamiento del modelo.",
    tone: "ok",
  },
  {
    action: "notify",
    level: 2,
    impact: "Recibe un aviso; la cuenta sigue igual.",
    consequence: "Se avisa al titular por email o SMS para que verifique el acceso.",
    tone: "accent",
  },
  {
    action: "partial",
    level: 3,
    impact: "Pierde retiros y operaciones sensibles.",
    consequence: "Se restringen retiros y operaciones sensibles; la lectura queda permitida.",
    tone: "warn",
  },
  {
    action: "total",
    level: 4,
    impact: "Pierde el acceso hasta verificar su identidad.",
    consequence: "Se cierra la sesión y se congela la cuenta hasta verificar la identidad.",
    tone: "bad",
  },
];

export const SEVERITY_BY_ACTION = Object.fromEntries(SEVERITY.map((s) => [s.action, s])) as Record<
  ReportAction,
  (typeof SEVERITY)[number]
>;

export const SEVERITY_FILL: Record<"ok" | "accent" | "warn" | "bad", string> = {
  ok: "bg-ok",
  accent: "bg-accent",
  warn: "bg-warn",
  bad: "bg-bad",
};
