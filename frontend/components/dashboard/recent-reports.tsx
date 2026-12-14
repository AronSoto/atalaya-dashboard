import { RecentReportsTable } from "@/components/dashboard/recent-reports-table";
import { Alert } from "@/components/ui/alert";
import { EmptyState } from "@/components/ui/empty-state";
import { listReports } from "@/lib/reports";

/** Últimos reportes resueltos. La fila abre el acta; la cola completa vive en Reportes. */
export async function RecentReports() {
  let rows: Awaited<ReturnType<typeof listReports>>["reports"];
  try {
    rows = (await listReports({ status: "resolved", pageSize: 6 })).reports;
  } catch (err) {
    console.error("[RecentReports] error", err);
    return (
      <div className="p-4">
        <Alert
          title="No se pudieron cargar los reportes."
          hint="Postgres no responde · docker compose up -d db"
        />
      </div>
    );
  }

  if (rows.length === 0) {
    return (
      <EmptyState
        title="Todavía no hay casos resueltos"
        hint="Los reportes se abren desde la ficha de una cuenta, en Usuarios."
      />
    );
  }

  return <RecentReportsTable rows={rows} />;
}
