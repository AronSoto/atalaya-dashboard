import { RecentAccessTable } from "@/components/dashboard/recent-access-table";
import { Alert } from "@/components/ui/alert";
import { EmptyState } from "@/components/ui/empty-state";
import { listAccessEvents } from "@/lib/events";
import { serverThresholds } from "@/lib/health-server";
import { getUsersByIds } from "@/lib/users";
import { formatInt } from "@/lib/utils";

const LIMIT = 8;

function fmtSpan(from: string | null, to: string | null): string | null {
  if (!from || !to) return null;
  const y = (iso: string) => new Date(iso).getUTCFullYear();
  return y(from) === y(to) ? `${y(from)}` : `${y(from)}–${y(to)}`;
}

/** Accesos reales del RBA con su fecha original (UTC), puntuados por el modelo servido. */
export async function RecentAccess() {
  let data: Awaited<ReturnType<typeof listAccessEvents>>;
  let thresholds: Awaited<ReturnType<typeof serverThresholds>>;
  try {
    [data, thresholds] = await Promise.all([
      listAccessEvents({ limit: LIMIT }),
      serverThresholds(),
    ]);
  } catch (err) {
    // El mensaje de Prisma trae el code frame entero del chunk compilado: útil en
    // el log del servidor, ilegible en pantalla.
    console.error("[RecentAccess] error", err);
    return (
      <div className="p-4">
        <Alert
          title="No se pudieron leer los accesos."
          hint="Postgres no responde · docker compose up -d db"
        />
      </div>
    );
  }

  if (data.events.length === 0) {
    return (
      <EmptyState
        title="No hay accesos cargados"
        hint="Siembra la base con pnpm db:seed para poblar usuarios y accesos."
      />
    );
  }

  const span = fmtSpan(data.stats.from, data.stats.to);
  // Las fichas viajan con los accesos: así la fila abre el diálogo sin ir al
  // servidor. Son 8 accesos de ~6 cuentas distintas, una consulta por clave.
  const profiles = await getUsersByIds([...new Set(data.events.map((e) => e.user_id))]);

  return (
    <>
      <RecentAccessTable events={data.events} thresholds={thresholds} profiles={profiles} />
      <div className="border-line text-ink-3 border-t px-4 py-2.5 text-xs">
        {formatInt(data.stats.total)} accesos del dataset RBA
        {span && ` (${span})`}, puntuados por el modelo servido.
      </div>
    </>
  );
}
