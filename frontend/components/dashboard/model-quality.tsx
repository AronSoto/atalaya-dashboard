"use client";

import { useEffect, useState } from "react";
import { ModelCurves } from "@/components/dashboard/model-curves";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Dialog } from "@/components/ui/dialog";
import { EmptyState } from "@/components/ui/empty-state";
import { InfoTip } from "@/components/ui/info-tip";
import { Skeleton } from "@/components/ui/skeleton";
import { getModelMetrics, type ModelMetric, type ModelMetricsResult } from "@/lib/api";
import { cn, formatNum } from "@/lib/utils";

/* Diccionario ÚNICO de métricas */
const METRICS: {
  label: string;
  get: (m: ModelMetric) => number | null;
  tip: string;
  group: "main" | "ops";
}[] = [
  {
    label: "AUPRC",
    get: (m) => m.auprc,
    group: "main",
    tip: "Área Precisión-Recall. La métrica que decide, porque las IP atacantes son minoría (≈ 9 % del test): el azar equivale a la tasa de positivos, así que un valor modesto ya lo supera. Mayor es mejor.",
  },
  {
    label: "AUC-ROC",
    get: (m) => m.auc_roc,
    group: "main",
    tip: "Capacidad de ordenar los accesos de IP atacantes por encima de los legítimos. 0,5 es azar y 1,0 perfecto. Se ve optimista cuando las clases están muy desbalanceadas.",
  },
  {
    label: "Recall@FPR≤1%",
    get: (m) => m.recall_at_fpr_1pct,
    group: "ops",
    tip: "Fracción de accesos de IP atacantes detectados permitiendo como mucho un 1 % de falsos positivos. Es el criterio operativo real del sistema.",
  },
  {
    label: "Precisión",
    get: (m) => m.precision,
    group: "ops",
    tip: "De lo que el modelo marca como IP atacante en el umbral 0,5, qué fracción lo era.",
  },
  {
    label: "Recall",
    get: (m) => m.recall,
    group: "ops",
    tip: "De todos los accesos de IP atacantes, qué fracción detectó el modelo en el umbral 0,5.",
  },
  {
    label: "F1",
    get: (m) => m.f1,
    group: "ops",
    tip: "Media armónica de precisión y recall en el umbral 0,5.",
  },
];

const num = (v: number | null | undefined) => formatNum(v, 3);

/* Una serie por modelo, en orden de AUPRC */
// Rampa de valor en orden de AUPRC: el más oscuro es el mejor, así que la
// posición y el tono dicen lo mismo.
const SERIES = ["bg-chart-1", "bg-chart-2", "bg-chart-3", "bg-chart-4"];

export function ModelQuality() {
  const [data, setData] = useState<ModelMetricsResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [selected, setSelected] = useState<ModelMetric | null>(null);

  useEffect(() => {
    getModelMetrics()
      .then(setData)
      .catch((e) => setError(e instanceof Error ? e.message : "Error"))
      .finally(() => setLoading(false));
  }, []);

  // Ordenados por la métrica que decide: una lista de barras que no baja de mayor
  // a menor obliga a comparar leyendo, que es justo lo que la barra evita.
  const models = [...(data?.models ?? [])].sort((a, b) => (b.auprc ?? 0) - (a.auprc ?? 0));
  const best = models[0] ?? null;

  if (loading) {
    return (
      <div className="space-y-4 p-4">
        {[0, 1, 2].map((i) => (
          <div key={i} className="space-y-2">
            <Skeleton className="h-3 w-40" />
            <Skeleton className="h-1.5 w-full rounded-full" />
          </div>
        ))}
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-4">
        <Alert
          title={`No se pudieron cargar las métricas: ${error}`}
          hint="uvicorn app.main:app --port 8000"
        />
      </div>
    );
  }

  if (models.length === 0) {
    return (
      <EmptyState
        title="Sin métricas de modelos"
        hint="Genera el benchmark con python -m research.ml.train --models xgb,ae,lstm"
      />
    );
  }

  return (
    <>
      <ul className="divide-line max-h-[19rem] min-h-0 flex-1 divide-y overflow-y-auto">
        {models.map((m, i) => {
          const auprc = m.auprc ?? 0;
          const isBest = best?.model === m.model;
          return (
            <li key={m.model}>
              <button
                onClick={() => setSelected(m)}
                className="hover:bg-surface-2 w-full px-4 py-3.5 text-left transition-colors"
                aria-label={`Ver el detalle de ${m.model}`}
              >
                <div className="flex items-baseline justify-between gap-3">
                  <span className="text-ink flex items-center gap-2 text-sm font-medium">
                    {m.model}
                    {isBest && <Badge tone="accent">Mejor AUPRC</Badge>}
                  </span>
                  <span className="text-ink font-mono text-sm font-semibold tabular-nums">
                    {num(m.auprc)}
                  </span>
                </div>
                <div className="bg-chart-grid mt-2 h-1.5 w-full overflow-hidden rounded-full">
                  <div
                    className={cn("h-full rounded-full", SERIES[i % SERIES.length])}
                    style={{ width: `${Math.max(1, Math.min(100, auprc * 100))}%` }}
                  />
                </div>
                <div className="text-ink-3 text-2xs mt-1.5 flex justify-between gap-4 font-mono tabular-nums">
                  <span>AUC-ROC {num(m.auc_roc)}</span>
                  <span>Recall@FPR≤1% {num(m.recall_at_fpr_1pct)}</span>
                </div>
              </button>
            </li>
          );
        })}
      </ul>

      <p className="border-line text-ink-3 mt-auto border-t px-4 py-2.5 text-xs">
        Benchmark ATO{data?.target ? ` · ${data.target}` : ""}. La barra es AUPRC; abre un modelo
        para ver sus curvas y su matriz de confusión.
      </p>

      <Dialog
        open={selected !== null}
        onClose={() => setSelected(null)}
        title={selected?.model ?? "Modelo"}
        description={data?.target ? `Benchmark ATO · ${data.target}` : undefined}
        size="lg"
      >
        {selected && (
          <div className="space-y-5">
            {(["main", "ops"] as const).map((group) => (
              <div key={group}>
                <div className="microlabel mb-2.5">
                  {group === "main" ? "Principales" : "Operativas · umbral 0,5 y FPR ≤ 1 %"}
                </div>
                <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
                  {METRICS.filter((d) => d.group === group).map((d) => {
                    const v = d.get(selected);
                    return (
                      <div key={d.label} className="bg-surface border-line rounded-md border p-3.5">
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-ink-2 flex items-center gap-1 text-xs">
                            {d.label}
                            <InfoTip text={d.tip} label={`Qué es ${d.label}`} />
                          </span>
                          <span className="text-ink font-mono text-base tabular-nums">
                            {num(v)}
                          </span>
                        </div>
                        <div className="bg-chart-grid mt-2 h-1.5 w-full overflow-hidden rounded-full">
                          <div
                            className="bg-chart-1 h-full rounded-full"
                            style={{ width: `${Math.max(0, Math.min(1, v ?? 0)) * 100}%` }}
                          />
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            ))}

            <div>
              <div className="microlabel mb-2.5">Curvas y matriz de confusión</div>
              <ModelCurves metric={selected} />
            </div>
          </div>
        )}
      </Dialog>
    </>
  );
}
