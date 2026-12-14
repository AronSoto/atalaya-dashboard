import type { Decision } from "@/lib/api";

/* Fuente única de cómo se nombra y se colorea una decisión */
export const DECISION_LABEL: Record<Decision, string> = {
  allow: "Permitir",
  step_up: "Verificar MFA",
  block: "Bloquear",
};

export type RiskTone = "ok" | "warn" | "bad";

export const DECISION_TONE: Record<Decision, RiskTone> = {
  allow: "ok",
  step_up: "warn",
  block: "bad",
};

/** Para SVG y estilos inline, que no pueden usar clases Tailwind. */
export const TONE_VAR: Record<RiskTone, string> = {
  ok: "var(--color-ok)",
  warn: "var(--color-warn)",
  bad: "var(--color-bad)",
};

export const DECISION_COLOR: Record<Decision, string> = {
  allow: TONE_VAR.ok,
  step_up: TONE_VAR.warn,
  block: TONE_VAR.bad,
};

/** Clase de texto por decisión, para cifras de riesgo en tablas. */
export const DECISION_TEXT: Record<Decision, string> = {
  allow: "text-ok",
  step_up: "text-warn",
  block: "text-bad",
};
