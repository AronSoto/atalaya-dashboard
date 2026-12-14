"use client";

import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ConfusionMatrix } from "@/components/dashboard/confusion-matrix";
import { EmptyState } from "@/components/ui/empty-state";
import { InfoTip } from "@/components/ui/info-tip";
import type { ModelMetric } from "@/lib/api";
import { formatNum } from "@/lib/utils";

const AXIS = "var(--color-ink-3)";

const TOOLTIP = {
  background: "var(--color-surface)",
  border: "1px solid var(--color-line)",
  borderRadius: 8,
  boxShadow: "var(--shadow-pop)",
  fontSize: 12,
  fontFamily: "var(--font-mono)",
  color: "var(--color-ink)",
} as const;

function decimals(n: number, d = 2): string {
  return formatNum(n, d);
}

function Curve({
  title,
  tip,
  data,
  xLabel,
  yLabel,
  baseline,
}: {
  title: string;
  tip: string;
  data: { x: number; y: number }[];
  xLabel: string;
  yLabel: string;
  baseline?: number;
}) {
  return (
    <figure className="border-line bg-surface rounded-md border p-3.5">
      <figcaption className="text-ink-2 flex items-center gap-1.5 text-xs">
        {title}
        <InfoTip text={tip} label={`Qué mide la ${title}`} />
      </figcaption>
      <div className="mt-2 h-52">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart
            accessibilityLayer
            data={data}
            margin={{ top: 8, right: 12, bottom: 2, left: 0 }}
          >
            <CartesianGrid strokeDasharray="3 3" stroke="var(--color-chart-grid)" />
            <XAxis
              dataKey="x"
              type="number"
              domain={[0, 1]}
              ticks={[0, 0.25, 0.5, 0.75, 1]}
              stroke={AXIS}
              fontSize={11}
              tickLine={false}
              axisLine={false}
              tickFormatter={(v: number) => decimals(v)}
            />
            <YAxis
              domain={[0, 1]}
              ticks={[0, 0.25, 0.5, 0.75, 1]}
              stroke={AXIS}
              fontSize={11}
              tickLine={false}
              axisLine={false}
              width={40}
              tickFormatter={(v: number) => decimals(v)}
            />
            <Tooltip
              contentStyle={TOOLTIP}
              labelStyle={{ color: "var(--color-ink-2)" }}
              labelFormatter={(v) => `${xLabel} ${decimals(Number(v), 3)}`}
              formatter={(v) => [decimals(Number(v), 3), yLabel]}
            />
            {baseline != null && (
              <ReferenceLine
                y={baseline}
                stroke="var(--color-chart-2)"
                strokeDasharray="4 4"
                label={{
                  value: "azar",
                  fill: AXIS,
                  fontSize: 11,
                  // toda PR acaba abajo-derecha
                  position: "insideTopLeft",
                }}
              />
            )}
            <Line
              type="monotone"
              dataKey="y"
              stroke="var(--color-chart-1)"
              strokeWidth={2}
              dot={false}
              isAnimationActive={false}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
      <p className="text-ink-3 text-2xs mt-1 text-center">{xLabel}</p>
    </figure>
  );
}

/** Curvas PR/ROC y matriz de confusión de un modelo del grupo de control (D3). */
export function ModelCurves({ metric }: { metric: ModelMetric }) {
  const pr = metric.pr_curve ?? [];
  const roc = metric.roc_curve ?? [];
  const cm = metric.confusion;

  if (!pr.length && !roc.length && !cm) {
    return (
      <EmptyState
        className="py-8"
        title="Sin curvas para este modelo"
        hint="Se midió antes de que la evaluación exportara curvas y matriz de confusión."
      />
    );
  }

  const total = cm ? cm.tn + cm.fp + cm.fn + cm.tp : 0;
  const positives = cm ? cm.tp + cm.fn : 0;

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 gap-2.5 lg:grid-cols-2">
        {pr.length > 0 && (
          <Curve
            title="Curva Precisión-Recall"
            tip="El área bajo esta curva es el AUPRC, la métrica principal. La línea de azar está en la tasa de positivos del test: superarla es la prueba de que el modelo aporta."
            data={pr}
            xLabel="Recall"
            yLabel="Precisión"
            baseline={total > 0 ? positives / total : undefined}
          />
        )}
        {roc.length > 0 && (
          <Curve
            title="Curva ROC"
            tip="TPR frente a FPR al barrer el umbral. El área es el AUC-ROC; la diagonal es el azar. Bajo desbalance severo se ve optimista, por eso manda el AUPRC."
            data={roc}
            xLabel="FPR"
            yLabel="TPR"
          />
        )}
      </div>

      {cm && <ConfusionMatrix cm={cm} />}
    </div>
  );
}
