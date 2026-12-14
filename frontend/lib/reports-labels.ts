import type { ReportAction, ReportStatus } from "@/lib/api";

/* Cómo se nombra una acción y un estado de reporte, en un solo sitio*/
export const ACTION_LABEL: Record<ReportAction, string> = {
  notify: "Notificar",
  partial: "Bloqueo parcial",
  total: "Bloqueo total",
  false_positive: "Falso positivo",
};

export const STATUS_LABEL: Record<ReportStatus, string> = {
  open: "Abierto",
  investigating: "En análisis",
  resolved: "Resuelto",
};

export const STATUS_TONE: Record<ReportStatus, "bad" | "warn" | "neutral"> = {
  open: "bad",
  investigating: "warn",
  resolved: "neutral",
};
