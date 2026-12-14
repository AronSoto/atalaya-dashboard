import { Panel } from "@/components/ui/card";
import { PageHeaderSkeleton, TableSkeleton, TabsSkeleton } from "@/components/ui/skeleton";

export default function UsersLoading() {
  return (
    <div className="space-y-6">
      <PageHeaderSkeleton />
      <TabsSkeleton tabs={4} action="search" />
      <Panel className="overflow-hidden">
        {/* Proporciones reales de las seis columnas, medidas sobre la tabla. */}
        <TableSkeleton weights={[22, 21, 13, 11, 17, 17]} rows={8} />
      </Panel>
    </div>
  );
}
