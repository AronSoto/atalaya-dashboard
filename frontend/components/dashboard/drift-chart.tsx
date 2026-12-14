"use client";

import {
  Area,
  CartesianGrid,
  ComposedChart,
  Line,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { DriftResult } from "@/lib/api";
import { formatNum, formatInt } from "@/lib/utils";

export const AXIS = "var(--color-ink-3)";

export const TOOLTIP_STYLE = {
  background: "var(--color-surface)",
  border: "1px solid var(--color-line)",
  borderRadius: 8,
  boxShadow: "var(--shadow-pop)",
  fontSize: 12,
  color: "var(--color-ink)",
} as const;

export function DriftChart({ data }: { data: DriftResult }) {
  const tl = data.timeline.map((p) => ({
    event: p.event,
    Estático: p.static_auprc,
    Adaptativo: p.adaptive_auprc,
  }));
  const retrains = data.retrains ?? [];

  return (
    <figure>
      {/* En pantalla las series solo se distinguen por color. */}
      <figcaption className="sr-only">
        AUPRC del modelo estático frente al adaptativo a lo largo de los eventos.
        {data.drift_point != null ? ` Drift en el evento ${data.drift_point}.` : ""}
        {retrains.length > 0
          ? ` Reentrenamiento${retrains.length > 1 ? "s" : ""} en ${retrains.join(", ")}.`
          : ""}
      </figcaption>

      <div className="h-80 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <ComposedChart data={tl} margin={{ top: 12, right: 16, bottom: 4, left: 0 }}>
            <CartesianGrid
              strokeDasharray="3 3"
              stroke="var(--color-chart-grid)"
              vertical={false}
            />
            {/* Los ejes también siguen el convenio de la consola: sin esto
                Recharts pinta «0.75» junto a un KPI que dice «0,896». */}
            <XAxis
              dataKey="event"
              stroke={AXIS}
              fontSize={11}
              tickLine={false}
              axisLine={false}
              tickFormatter={(v: number) => formatInt(v)}
            />
            <YAxis
              domain={[0, 1]}
              stroke={AXIS}
              fontSize={11}
              tickLine={false}
              axisLine={false}
              width={40}
              tickFormatter={(v: number) => formatNum(v, 2)}
            />
            <Tooltip
              contentStyle={TOOLTIP_STYLE}
              labelStyle={{ color: "var(--color-ink-2)" }}
              cursor={{ stroke: "var(--color-line-strong)", strokeWidth: 1 }}
              labelFormatter={(v) => `Evento ${v}`}
              formatter={(v) => (
                <span className="font-mono tabular-nums">
                  {typeof v === "number" ? formatNum(v, 3) : "—"}
                </span>
              )}
            />
            {data.drift_point != null && (
              <ReferenceLine
                x={data.drift_point}
                stroke="var(--color-bad)"
                strokeDasharray="4 4"
                label={{
                  value: "Drift",
                  fill: "var(--color-bad)",
                  fontSize: 11,
                  position: "insideTopRight",
                }}
              />
            )}
            {retrains.map((r) => (
              <ReferenceLine
                key={r}
                x={r}
                stroke="var(--color-warn)"
                strokeDasharray="2 4"
                label={{
                  value: "Reentreno",
                  fill: "var(--color-warn)",
                  fontSize: 11,
                  position: "insideBottomRight",
                }}
              />
            ))}
            <Area
              type="monotone"
              dataKey="Estático"
              stroke="var(--color-chart-2)"
              fill="var(--color-chart-2)"
              fillOpacity={0.22}
              strokeWidth={1.5}
              dot={false}
              isAnimationActive={false}
              connectNulls
            />
            <Line
              type="monotone"
              dataKey="Adaptativo"
              stroke="var(--color-chart-1)"
              strokeWidth={2.5}
              dot={false}
              isAnimationActive={false}
              connectNulls
            />
          </ComposedChart>
        </ResponsiveContainer>
      </div>
    </figure>
  );
}
