import { Panel } from "@/components/ui/card";
import {
  PageHeaderSkeleton,
  SectionHeaderSkeleton,
  Skeleton,
  TableSkeleton,
} from "@/components/ui/skeleton";
import { StatSkeleton } from "@/components/ui/stat";

/** Hueco de la ruta; ver el porqué en `users/loading.tsx`. */
export default function DashboardLoading() {
  return (
    <div className="space-y-6">
      <PageHeaderSkeleton />

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {[0, 1, 2, 3].map((i) => (
          <StatSkeleton key={i} />
        ))}
      </div>

      <Panel className="overflow-hidden">
        <SectionHeaderSkeleton />
        <TableSkeleton weights={[23, 20, 19, 15, 10, 15]} rows={8} />
      </Panel>

      {/* Las dos columnas de abajo se reservan con su alto real para que el
          resto de la página no se recoloque cuando terminan de resolverse. */}
      <div className="grid grid-cols-1 items-stretch gap-6 lg:grid-cols-[1.15fr_1fr]">
        {[0, 1].map((i) => (
          <Panel key={i} className="flex h-full flex-col">
            <SectionHeaderSkeleton />
            {/* Tres bloques: es la forma que comparten «Calidad de los modelos»
                y «Probar el scorer». */}
            <div className="flex-1 space-y-4 p-4">
              {[0, 1, 2].map((j) => (
                <Skeleton key={j} className="h-16 rounded-md" />
              ))}
            </div>
          </Panel>
        ))}
      </div>
    </div>
  );
}
