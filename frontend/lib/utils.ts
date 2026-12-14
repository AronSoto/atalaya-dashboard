import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]): string {
  return twMerge(clsx(inputs));
}

/*Configuración regional para la consola */
const LOCALE = "es-ES";
const GRUPO = "\u00a0"; // espacio de no separación

/** Cifra con decimales fijos en el convenio de la consola. */
export function formatNum(value: number | null | undefined, decimals = 0): string {
  if (value == null || Number.isNaN(value)) return "—";
  return new Intl.NumberFormat(LOCALE, {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
    useGrouping: "always", // es-ES no agrupa «9000»
  })
    .formatToParts(value)
    .map((p) => (p.type === "group" ? GRUPO : p.value))
    .join("");
}

/** Riesgo 0-1 sobre 100, truncado: redondear hacía que 82,96 se leyera «83» en la banda de verificar. */
export function formatRisk(score: number | null | undefined, decimals = 0): string {
  if (score == null || Number.isNaN(score)) return "—";
  const factor = 10 ** decimals;
  return formatNum(Math.floor(score * 100 * factor + 1e-9) / factor, decimals);
}

export function formatInt(n: number): string {
  return formatNum(n, 0);
}

/** Texto de búsqueda literal para `contains`: Prisma no escapa `%` ni `_`. */
export function likeLiteral(q: string): string {
  return q.replace(/[\\%_]/g, (c) => `\\${c}`);
}

export function plural(n: number, singular: string, pluralForm: string): string {
  return Math.abs(n) === 1 ? singular : pluralForm;
}

export function countLabel(n: number, singular: string, pluralForm: string): string {
  return `${n} ${plural(n, singular, pluralForm)}`;
}

/** Seudónimo de cuenta enmascarado: basta para reconocerla, no para copiarla entera. */
export function maskId(id: string): string {
  return id.length > 10 ? `${id.slice(0, 4)}…${id.slice(-4)}` : id;
}
