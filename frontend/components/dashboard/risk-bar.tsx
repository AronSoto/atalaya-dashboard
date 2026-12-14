"use client";

import { useEffect, useState } from "react";
import { decisionFromScore, type Decision, type DecisionThresholds } from "@/lib/api";
import { DECISION_LABEL, DECISION_TONE } from "@/lib/decisions";
import { useRiskIndex, useThresholds } from "@/lib/use-thresholds";
import { cn, formatRisk } from "@/lib/utils";

const FILL: Record<"ok" | "warn" | "bad", string> = {
  ok: "bg-ok",
  warn: "bg-warn",
  bad: "bg-bad",
};

/** Qué contiene la banda según la evidencia medida; nada si sus umbrales no son los servidos. */
function BandMeaning({ decision }: { decision: Decision }) {
  const index = useRiskIndex();
  const band = index?.thresholds_match ? index.bands[decision] : undefined;
  if (!band) return null;
  return (
    <p className="text-ink-3 text-2xs mt-1.5">
      En esta banda, {Math.round(band.precision * 100)} de cada 100 accesos de prueba venían de IPs
      atacantes.
    </p>
  );
}

/* Índice 0-100 con las zonas de decisión marcadas */
export function RiskBar({
  score,
  thresholds: given,
  label = "Índice de riesgo",
  meaning = false,
  className,
}: {
  score: number;
  thresholds?: DecisionThresholds;
  label?: string;
  /** Añade qué fracción de la banda eran ataques en el test del modelo servido. */
  meaning?: boolean;
  className?: string;
}) {
  const fetched = useThresholds();
  const thresholds = given ?? fetched;
  const stepUp = thresholds.step_up * 100;
  const block = thresholds.block * 100;
  const pct = Math.max(0, Math.min(100, score * 100));
  const decision = decisionFromScore(score, thresholds);
  const tone = DECISION_TONE[decision];

  // Anima el llenado tras el primer pintado, no durante la hidratación.
  const [width, setWidth] = useState(0);
  useEffect(() => {
    const id = requestAnimationFrame(() => setWidth(pct));
    return () => cancelAnimationFrame(id);
  }, [pct]);

  // Una línea de leyenda: con zonas estrechas, las etiquetas centradas se pisaban.
  const legend: { band: Decision; text: string }[] = [
    { band: "allow", text: `${DECISION_LABEL.allow} < ${formatRisk(thresholds.step_up)}` },
    {
      band: "step_up",
      text: `${DECISION_LABEL.step_up} ${formatRisk(thresholds.step_up)}–${formatRisk(thresholds.block)}`,
    },
    { band: "block", text: `${DECISION_LABEL.block} ≥ ${formatRisk(thresholds.block)}` },
  ];

  return (
    <div className={className}>
      <div className="flex items-baseline justify-between gap-3">
        <span className="text-ink-2 text-xs">{label}</span>
        <span className="text-ink font-mono text-lg font-semibold tabular-nums">
          {formatRisk(score, 1)}
          <span className="text-ink-3 ml-1 text-xs font-normal">/100</span>
        </span>
      </div>

      <div
        className="bg-surface-2 relative mt-2 h-2.5 overflow-hidden rounded-full"
        role="meter"
        aria-valuenow={Math.round(pct)}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label={`Índice ${formatRisk(score, 1)} de 100 · ${DECISION_LABEL[decision]}`}
      >
        <div
          className={cn("h-full rounded-full transition-[width] duration-700 ease-out", FILL[tone])}
          style={{ width: `${width}%` }}
        />
        {[stepUp, block].map((t) => (
          <span
            key={t}
            aria-hidden
            className="bg-line-strong absolute inset-y-0 w-0.5"
            style={{ left: `${t}%` }}
          />
        ))}
      </div>

      <p className="text-ink-3 text-2xs mt-1.5 flex flex-wrap gap-x-2">
        {legend.map((z, i) => (
          <span key={z.band} className={cn(z.band === decision && "text-ink font-medium")}>
            {z.text}
            {i < legend.length - 1 && <span aria-hidden> ·</span>}
          </span>
        ))}
      </p>
      {meaning && <BandMeaning decision={decision} />}
    </div>
  );
}
