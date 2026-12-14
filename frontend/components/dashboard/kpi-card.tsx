"use client";

import { Counter } from "@/components/ui/counter";
import { InfoTip } from "@/components/ui/info-tip";
import { cn } from "@/lib/utils";

export function KpiCard({
  label,
  value,
  decimals = 0,
  unit,
  hint,
  tone,
  spark,
  tip,
}: {
  label: string;
  value: number | null;
  decimals?: number;
  unit?: string;
  hint?: string;
  tone?: "ok" | "warn" | "bad";
  spark?: number[];
  tip?: string;
}) {
  return (
    <div className="bg-surface border-line shadow-panel rounded-lg border px-4 py-4">
      <div className="text-ink-2 flex items-center gap-1 text-xs">
        {label}
        {tip && <InfoTip text={tip} label={`Qué es ${label}`} />}
      </div>

      <div
        className={cn(
          "mt-2.5 font-mono text-xl font-medium tracking-[-0.03em]",
          tone === "ok" && "text-ok",
          tone === "warn" && "text-warn",
          tone === "bad" && "text-bad",
        )}
      >
        {value == null ? (
          <span className="text-ink-3">—</span>
        ) : (
          <>
            <Counter value={value} decimals={decimals} />
            {unit && <span className="text-ink-2 ml-1 text-base font-normal">{unit}</span>}
          </>
        )}
      </div>

      {hint && <div className="text-ink-3 mt-1.5 text-xs">{hint}</div>}
      {spark && spark.length > 1 && <Sparkline points={spark} tone={tone} />}
    </div>
  );
}

function Sparkline({ points, tone }: { points: number[]; tone?: "ok" | "warn" | "bad" }) {
  const min = Math.min(...points);
  const max = Math.max(...points);
  const range = max - min || 1;
  const d = points
    .map((p, i) => {
      const x = (i / (points.length - 1)) * 100;
      const y = 24 - ((p - min) / range) * 22;
      return `${i === 0 ? "M" : "L"}${x.toFixed(1)} ${y.toFixed(1)}`;
    })
    .join(" ");

  const stroke =
    tone === "bad"
      ? "var(--color-bad)"
      : tone === "warn"
        ? "var(--color-warn)"
        : "var(--color-chart-2)";

  return (
    <svg
      aria-hidden
      viewBox="0 0 100 26"
      preserveAspectRatio="none"
      className="mt-3 block h-6 w-full"
    >
      <path d={d} fill="none" stroke={stroke} strokeWidth="1.5" vectorEffect="non-scaling-stroke" />
    </svg>
  );
}
