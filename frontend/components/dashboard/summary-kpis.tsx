import { KpiCard } from "@/components/dashboard/kpi-card";
import { LatencyKpi } from "@/components/dashboard/latency-kpi";
import { Alert } from "@/components/ui/alert";
import { reportStats } from "@/lib/reports";
import { usersStats } from "@/lib/users";
import { formatInt, plural } from "@/lib/utils";

/** Indicadores del Resumen: tres de Postgres en el render, el cuarto del navegador. */
export async function SummaryKpis() {
  let users: Awaited<ReturnType<typeof usersStats>> | null = null;
  let investigating: number | null = null;
  try {
    const [u, r] = await Promise.all([usersStats(), reportStats()]);
    users = u;
    investigating = r.investigating;
  } catch {
    return (
      <Alert
        title="No se pudieron cargar los indicadores."
        hint="docker compose up -d db  ·  pnpm db:seed"
      />
    );
  }

  // Sin dato va «—», no 0.
  const avgRisk = users ? Number((users.avgRisk * 100).toFixed(1)) : null;

  return (
    <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
      <KpiCard
        label="Accesos evaluados"
        value={users?.events ?? null}
        hint={users ? `${formatInt(users.users)} cuentas` : undefined}
        tip="Inicios de sesión del dataset RBA puntuados por el modelo servido."
      />
      <KpiCard
        label="Riesgo promedio"
        value={avgRisk}
        decimals={1}
        unit="/100"
        hint={users ? `${formatInt(users.ato)} con ATO confirmado` : undefined}
        tip="Media del riesgo medio por cuenta (0-100) que produjo el modelo servido."
      />
      <KpiCard
        label="Casos en análisis"
        value={investigating}
        tone={investigating ? "bad" : undefined}
        hint={
          investigating
            ? `${plural(investigating, "espera", "esperan")} decisión`
            : "nada pendiente"
        }
        tip="Reportes que el administrador abrió y todavía no resolvió."
      />
      <LatencyKpi />
    </div>
  );
}
