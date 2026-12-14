"use client";

import { useEffect, useState } from "react";
import { AdaptivePanel } from "@/components/dashboard/adaptive-panel";
import { DriftChart } from "@/components/dashboard/drift-chart";
import { PageHeader } from "@/components/dashboard/page-header";
import { Alert } from "@/components/ui/alert";
import { Panel } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { Reveal } from "@/components/ui/reveal";
import { SectionHeader } from "@/components/ui/section-header";
import { Skeleton } from "@/components/ui/skeleton";
import { Stat } from "@/components/ui/stat";
import { getDriftTimeline, type DriftResult } from "@/lib/api";
import { cn, formatInt, plural, formatNum } from "@/lib/utils";

function fmt(v: number | null | undefined, digits = 3): string {
  return formatNum(v, digits);
}

function pct(v: number | null | undefined): string {
  return v == null ? "—" : `${formatNum(v * 100)} %`;
}

// El gráfico ya rotula «Drift» y «Reentreno» sobre sus líneas.
const LEGEND = [
  { label: "Adaptativo", swatch: "bg-chart-1" },
  { label: "Estático", swatch: "bg-chart-2" },
];

export default function DriftPage() {
  const [data, setData] = useState<DriftResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getDriftTimeline()
      .then(setData)
      .catch((e) => setError(e instanceof Error ? e.message : "Error"))
      .finally(() => setLoading(false));
  }, []);

  const hasData = !!data && data.timeline.length > 0;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Monitoreo de concept drift"
        summary="Cuánto se degrada el modelo cuando cambian las tácticas de fraude y cuántos eventos tarda en volver a su nivel previo."
      />

      {loading && (
        <>
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            {Array.from({ length: 4 }).map((_, i) => (
              <Skeleton key={i} className="h-24 rounded-lg" />
            ))}
          </div>
          <Panel>
            <SectionHeader title="Estático vs. adaptativo" />
            <div className="p-5">
              <Skeleton className="h-80 rounded-md" />
            </div>
          </Panel>
        </>
      )}

      {!loading && error && (
        <Alert
          title={`No se pudo cargar el experimento: ${error}`}
          hint="cd backend ; uvicorn app.main:app --port 8000"
        />
      )}

      {!loading && !error && !hasData && (
        <Panel>
          <EmptyState
            title="Aún no hay datos del experimento"
            hint={
              <span className="font-mono break-all">
                python -m research.ml.adaptive.experiment --seed 42 --out
                backend/app/data/drift_timeline.json
              </span>
            }
          />
        </Panel>
      )}

      {!loading && hasData && data && (
        <>
          <Reveal stagger className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            <Stat
              label="AUPRC pre-drift"
              value={fmt(data.pre_drift_auprc)}
              tip="AUPRC del modelo antes del cambio de táctica. Es la línea base con la que se compara todo lo demás."
            />
            <Stat
              label="Estático post-drift"
              value={fmt(data.post_drift_static_auprc)}
              tone="bad"
              hint="No se readapta"
              tip="AUPRC del modelo estático después del cambio de táctica."
            />
            <Stat
              label="Adaptativo tras reentreno"
              value={fmt(data.post_retrain_adaptive_auprc)}
              tone="accent"
              hint={
                data.n_retrains != null
                  ? `${formatInt(data.n_retrains)} ${plural(data.n_retrains, "reentreno", "reentrenos")}`
                  : undefined
              }
              tip="AUPRC del modelo adaptativo una vez detectado el drift y reentrenado."
            />
            <Stat
              label="Recuperación (TR)"
              value={data.tr_events != null ? formatInt(data.tr_events) : null}
              unit="eventos"
              tone={data.tr_events != null ? undefined : "warn"}
              hint={
                data.tr_events != null
                  ? `Objetivo ${fmt(data.recovery_target_auprc)}`
                  : `Sin recuperar: máximo ${fmt(data.max_post_drift_auprc)} frente a ${fmt(data.recovery_target_auprc)}`
              }
              tip={`Eventos entre el drift y el primer punto con AUPRC igual o mayor al ${pct(
                data.recovery_threshold,
              )} del nivel previo.`}
            />
          </Reveal>

          <Reveal>
            <Panel>
              <SectionHeader
                title="Estático vs. adaptativo"
                tip="AUPRC de ambos modelos a lo largo de los eventos del experimento, con el punto de cambio de táctica y cada reentreno marcados sobre la serie."
                action={
                  <ul className="text-ink-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs">
                    {LEGEND.map((l) => (
                      <li key={l.label} className="inline-flex items-center gap-2">
                        <span aria-hidden className={cn("h-0.5 w-5 rounded-full", l.swatch)} />
                        {l.label}
                      </li>
                    ))}
                  </ul>
                }
              />
              <div className="p-4">
                <DriftChart data={data} />
                {data.config && (
                  <p className="text-ink-3 mt-4 text-xs">
                    Semilla <span className="text-ink-2 font-mono">{String(data.config.seed)}</span>{" "}
                    · drift{" "}
                    <span className="text-ink-2 font-mono">{String(data.config.rule_shift)}</span> ·
                    ventana de reentreno{" "}
                    <span className="text-ink-2 font-mono">
                      {String(data.config.retrain_window)}
                    </span>
                  </p>
                )}
              </div>
            </Panel>
          </Reveal>
        </>
      )}

      <Reveal>
        <Panel>
          <SectionHeader
            title="Adaptación en runtime"
            tip="Estado del loop de adaptación que corre en producción. A diferencia del experimento, estos números vienen del servicio en vivo."
            meta="Contadores del servicio en vivo · el escenario de abajo corre aparte y no suma aquí"
          />
          <AdaptivePanel />
        </Panel>
      </Reveal>
    </div>
  );
}
