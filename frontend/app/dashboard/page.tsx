import { Suspense } from "react";
import Link from "next/link";
import { ModelQuality } from "@/components/dashboard/model-quality";
import { PageHeader } from "@/components/dashboard/page-header";
import { RecentAccess } from "@/components/dashboard/recent-access";
import { RecentReports } from "@/components/dashboard/recent-reports";
import { ScorerTest } from "@/components/dashboard/scorer-test";
import { SummaryKpis } from "@/components/dashboard/summary-kpis";
import { buttonClasses } from "@/components/ui/button";
import { Panel } from "@/components/ui/card";
import { Reveal } from "@/components/ui/reveal";
import { SectionHeader } from "@/components/ui/section-header";
import { TableSkeleton } from "@/components/ui/skeleton";
import { StatSkeleton } from "@/components/ui/stat";

// Los paneles leen Postgres en cada visita: sin esto Next intentaría prerenderizarlos.
export const dynamic = "force-dynamic";

function KpisSkeleton() {
  return (
    <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
      {[0, 1, 2, 3].map((i) => (
        <StatSkeleton key={i} />
      ))}
    </div>
  );
}

export default function DashboardOverview() {
  return (
    <div className="space-y-6">
      <PageHeader
        title="Resumen"
        summary="Riesgo de cada inicio de sesión, explicado y vigilado por un modelo que se reentrena solo."
      />

      {/* Cada panel transmite por su cuenta: el que tarda no retiene a los demás. */}
      <Reveal>
        <Suspense fallback={<KpisSkeleton />}>
          <SummaryKpis />
        </Suspense>
      </Reveal>

      <Reveal>
        <Panel>
          <SectionHeader
            title="Accesos recientes"
            tip="Últimos inicios de sesión del dataset RBA, con el riesgo que les asignó el modelo servido. Conservan su fecha original."
            action={
              <Link href="/dashboard/users" className={buttonClasses("secondary", "sm")}>
                Ver cuentas
              </Link>
            }
          />
          <Suspense fallback={<TableSkeleton weights={[23, 20, 19, 15, 10, 15]} rows={8} />}>
            <RecentAccess />
          </Suspense>
        </Panel>
      </Reveal>

      <div className="grid grid-cols-1 items-stretch gap-6 lg:grid-cols-[1.15fr_1fr]">
        <Reveal>
          <Panel className="flex h-full flex-col">
            <SectionHeader
              title="Calidad de los modelos"
              tip="Comparación de los baselines del benchmark de ATO. La métrica principal es AUPRC por el desbalance severo de clases."
            />
            <ModelQuality />
          </Panel>
        </Reveal>

        <Reveal>
          <Panel className="flex h-full flex-col">
            <SectionHeader
              title="Probar el scorer"
              tip="Dos eventos de ejemplo enviados a POST /score/explain: el índice real del modelo y las señales que más pesaron. Es una prueba manual, no tráfico observado."
            />
            <ScorerTest />
          </Panel>
        </Reveal>
      </div>

      <Reveal>
        <Panel className="overflow-hidden">
          <SectionHeader
            title="Casos resueltos"
            action={
              <Link href="/dashboard/reports" className={buttonClasses("secondary", "sm")}>
                Ver todos
              </Link>
            }
          />
          <Suspense fallback={<TableSkeleton weights={[12, 24, 11, 19, 17, 18]} rows={5} />}>
            <RecentReports />
          </Suspense>
        </Panel>
      </Reveal>
    </div>
  );
}
