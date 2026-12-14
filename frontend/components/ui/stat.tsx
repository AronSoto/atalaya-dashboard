import type { ReactNode } from "react";
import { InfoTip } from "@/components/ui/info-tip";
import { Skeleton } from "@/components/ui/skeleton";
import { cn } from "@/lib/utils";

/* Caja de métrica */
export function Stat({
  label,
  value,
  unit,
  hint,
  tip,
  tone,
  nested = false,
  className,
}: {
  label: string;
  value: ReactNode;
  unit?: string;
  hint?: ReactNode;
  tip?: string;
  /** `accent` destaca sin color: en monocromo sería la misma tinta. */
  tone?: "ok" | "warn" | "bad" | "accent";
  /** Dentro de un Panel blanco: baja al plano hundido para que se distinga. */
  nested?: boolean;
  className?: string;
}) {
  return (
    <div
      className={cn(
        "rounded-lg border px-4 py-3.5",
        nested ? "bg-surface-2 border-line-2" : "bg-surface border-line",
        // Sin color de marca, la métrica destacada se señala con una regla de
        // tinta arriba: `text-accent` daría exactamente la tinta por defecto.
        tone === "accent" && "border-t-ink border-t-2",
        className,
      )}
    >
      <div className="text-ink-2 flex items-center gap-1.5 text-xs">
        {label}
        {tip && <InfoTip text={tip} label={`Qué es ${label}`} />}
      </div>
      <div
        className={cn(
          "mt-2 font-mono text-xl font-medium tracking-tight tabular-nums",
          tone === "ok" && "text-ok",
          tone === "warn" && "text-warn",
          tone === "bad" && "text-bad",
          tone === "accent" && "text-ink font-semibold",
        )}
      >
        {value ?? <span className="text-ink-3">—</span>}
        {unit && value != null && <span className="text-ink-2 ml-1 text-base">{unit}</span>}
      </div>
      {hint && <div className="text-ink-3 mt-1.5 text-xs">{hint}</div>}
    </div>
  );
}

/** Hueco de una `Stat`, con su altura real. Antes cada vista se inventaba una
 *  (`h-24`, `h-[6.5rem]`, `h-22`) y la rejilla saltaba al resolver la carga. */
export function StatSkeleton({ nested = false }: { nested?: boolean }) {
  return (
    <div
      aria-hidden
      className={cn(
        "rounded-lg border px-4 py-3.5",
        nested ? "bg-surface-2 border-line-2" : "bg-surface border-line",
      )}
    >
      {/* Las separaciones cuadran los 104 px de una `Stat` real, medidos: si el
          hueco es más bajo, la rejilla de indicadores salta al resolverse. */}
      <Skeleton className="h-3 w-24" />
      <Skeleton className="mt-4 h-6 w-16" />
      <Skeleton className="mt-3 h-2.5 w-28" />
    </div>
  );
}

/** Par etiqueta/valor para rejillas de detalle dentro de un diálogo. */
export function Field({ label, children }: { label: string; children: ReactNode }) {
  // Un dato ausente tiene que verse ausente: sin esto la caja se quedaba en
  // blanco y no se distinguía de un valor que todavía no ha llegado.
  const empty = children == null || children === "" || children === false;
  return (
    <div className="bg-surface border-line rounded-md border px-3.5 py-2.5">
      <div className="microlabel">{label}</div>
      <div className={cn("mt-1 text-sm", empty ? "text-ink-3" : "text-ink")}>
        {empty ? "—" : children}
      </div>
    </div>
  );
}
