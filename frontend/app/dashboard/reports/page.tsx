import { Suspense } from "react";
import { PageHeader } from "@/components/dashboard/page-header";
import { Alert } from "@/components/ui/alert";
import { listReports } from "@/lib/reports";
import ReportsLoading from "./loading";
import { ReportsView } from "./reports-view";

export const dynamic = "force-dynamic";

const PAGE_SIZE = 20;

async function ReportsQueue() {
  try {
    const initial = await listReports({ status: "all", page: 1, pageSize: PAGE_SIZE });
    return <ReportsView initial={initial} pageSize={PAGE_SIZE} />;
  } catch (err) {
    console.error("[ReportsPage] error", err);
    return (
      <div className="space-y-6">
        <PageHeader title="Reportes" summary="No se pudo consultar la cola." />
        <Alert
          title="No se pudo cargar la cola de reportes."
          hint="Postgres no responde · docker compose up -d db"
        />
      </div>
    );
  }
}

export default function ReportsPage() {
  return (
    <Suspense fallback={<ReportsLoading />}>
      <ReportsQueue />
    </Suspense>
  );
}
