"use client";

import { useEffect, useState } from "react";
import { KpiCard } from "@/components/dashboard/kpi-card";
import { latencyP95, latencySampleCount } from "@/lib/latency";

const TICK_MS = 2000;

/** El único KPI que se mide en el navegador: LP95 de D5. */
export function LatencyKpi() {
  const [p95, setP95] = useState<{ ms: number | null; n: number }>({ ms: null, n: 0 });

  useEffect(() => {
    const tick = () => setP95({ ms: latencyP95(), n: latencySampleCount() });
    tick();
    const id = setInterval(tick, TICK_MS);
    return () => clearInterval(id);
  }, []);

  return (
    <KpiCard
      label="Latencia P95"
      value={p95.ms == null ? null : Number(p95.ms.toFixed(0))}
      unit="ms"
      tone={p95.ms != null && p95.ms < 100 ? "ok" : undefined}
      hint={
        p95.n < 5 ? `midiendo… ${p95.n}/5 peticiones` : `${p95.n} peticiones · objetivo < 100 ms`
      }
      tip="Percentil 95 del header X-Response-Time del backend, sobre las peticiones que esta sesión ya hizo (indicador LP95 de D5)."
    />
  );
}
