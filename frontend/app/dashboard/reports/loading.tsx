import { Panel } from "@/components/ui/card";
import { PageHeaderSkeleton, TableSkeleton, TabsSkeleton } from "@/components/ui/skeleton";

/** Hueco de la ruta; ver el porqué en `../users/loading.tsx`. */
export default function ReportsLoading() {
  return (
    <div className="space-y-6">
      {/* El resumen de Reportes ocupa una sola línea, no dos. */}
      <PageHeaderSkeleton lines={1} />
      <TabsSkeleton tabs={3} action="button" counts />
      <Panel className="overflow-hidden">
        <TableSkeleton weights={[9, 17, 8, 14, 12, 22, 12, 13]} rows={6} />
      </Panel>
    </div>
  );
}
