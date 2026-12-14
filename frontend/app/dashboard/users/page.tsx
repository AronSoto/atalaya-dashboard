import { Suspense } from "react";
import { PageHeader } from "@/components/dashboard/page-header";
import { Alert } from "@/components/ui/alert";
import { serverThresholds } from "@/lib/health-server";
import { listUsers } from "@/lib/users";
import UsersLoading from "./loading";
import { UsersView } from "./users-view";

export const dynamic = "force-dynamic";

const PAGE_SIZE = 30;

async function UsersList() {
  try {
    const [initial, thresholds] = await Promise.all([
      listUsers({ page: 1, pageSize: PAGE_SIZE }),
      serverThresholds(),
    ]);
    return <UsersView initial={initial} initialThresholds={thresholds} pageSize={PAGE_SIZE} />;
  } catch (err) {
    console.error("[UsersPage] error", err);
    return (
      <div className="space-y-6">
        <PageHeader title="Usuarios" summary="No se pudo consultar la base de datos." />
        <Alert
          title="No se pudo consultar la base de cuentas."
          hint="Postgres no responde · docker compose up -d db"
        />
      </div>
    );
  }
}

export default function UsersPage() {
  // El mismo hueco que `loading.tsx`: una sola definición, así la espera de la
  // ruta y la de los datos no pueden dibujar formas distintas.
  return (
    <Suspense fallback={<UsersLoading />}>
      <UsersList />
    </Suspense>
  );
}
