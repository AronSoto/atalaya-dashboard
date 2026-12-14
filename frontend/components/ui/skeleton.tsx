import { cn } from "@/lib/utils";

/**
 * Hueco de carga. Una sola implementación: antes cada tabla y cada panel
 * dibujaba el suyo con `animate-pulse` y retardos escalonados a mano.
 */
export function Skeleton({
  className,
  style,
}: {
  className?: string;
  style?: React.CSSProperties;
}) {
  return (
    <span
      aria-hidden
      style={style}
      className={cn(
        "bg-skeleton block rounded-sm",
        "[animation:skeleton_1.6s_ease-in-out_infinite]",
        className,
      )}
    />
  );
}

/**
 * Título y resumen de página. Reserva la altura de `PageHeader` —81 px con dos
 * líneas, medido—: si el hueco no la reserva, todo lo de abajo salta cuando
 * llegan los datos.
 */
export function PageHeaderSkeleton({ lines = 2 }: { lines?: 1 | 2 }) {
  return (
    <header aria-hidden className="flex flex-wrap items-end justify-between gap-x-6 gap-y-3">
      <div className="min-w-0 flex-1">
        <Skeleton className="h-8 w-52 rounded-md" />
        <Skeleton className="mt-3.5 h-3.5 w-full max-w-[46ch] rounded-sm" />
        {lines === 2 && <Skeleton className="mt-2 h-3.5 w-full max-w-[30ch] rounded-sm" />}
      </div>
    </header>
  );
}

/** Cabecera de panel: 47 px, los mismos que `SectionHeader` con su título. */
export function SectionHeaderSkeleton() {
  return (
    <div aria-hidden className="border-line flex h-[47.3px] items-center gap-2.5 border-b px-4">
      <Skeleton className="h-4 w-44 rounded-sm" />
    </div>
  );
}

// Anchos desiguales: una fila de barras idénticas no se lee como pestañas.
const TAB_W = ["w-14", "w-16", "w-24", "w-20", "w-12", "w-20"];

/**
 * Fila de pestañas con su acción a la derecha. Copia la caja de `Tabs` —41 px
 * con acción— porque es justo el bloque que el hueco anterior no reservaba: los
 * filtros y el buscador aparecían de golpe y empujaban la tabla 65 px.
 */
export function TabsSkeleton({
  tabs = 4,
  action = "none",
  counts = false,
}: {
  tabs?: number;
  /** `search` reserva el buscador de Usuarios; `button` el «Actualizar» de Reportes. */
  action?: "none" | "search" | "button";
  /** Reserva también el contador que llevan las pestañas de Reportes. */
  counts?: boolean;
}) {
  return (
    <div
      aria-hidden
      className="border-line flex flex-wrap items-end justify-between gap-x-6 gap-y-2 border-b"
    >
      <div className="flex flex-wrap gap-1">
        {Array.from({ length: tabs }).map((_, i) => (
          <span key={i} className="flex h-8 items-center gap-2 px-3">
            <Skeleton className={cn("h-3.5 rounded-sm", TAB_W[i % TAB_W.length])} />
            {counts && <Skeleton className="h-3.5 w-6 rounded-sm" />}
          </span>
        ))}
      </div>
      {action !== "none" && (
        <div className="flex shrink-0 items-center gap-2 pb-2">
          <Skeleton
            className={cn("h-8 rounded-md", action === "search" ? "w-56 sm:w-72" : "w-28")}
          />
        </div>
      )}
    </div>
  );
}

/**
 * Tabla completa: **cabecera y filas**. El hueco anterior solo dibujaba filas,
 * así que faltaban los 36 px de la cabecera y la tabla daba un tirón al llegar.
 */
export function TableSkeleton({
  weights,
  rows = 8,
}: {
  /** Proporciones reales de las columnas; sin ellas el hueco no encaja. */
  weights: number[];
  rows?: number;
}) {
  const grid = { gridTemplateColumns: weights.map((w) => `${w}fr`).join(" ") };
  return (
    <div role="status" aria-label="Cargando datos">
      <div
        aria-hidden
        className="border-line grid h-9 items-center gap-3 border-b px-4"
        style={grid}
      >
        {weights.map((_, i) => (
          <Skeleton key={i} className="h-2.5 w-12 rounded-sm" />
        ))}
      </div>
      {Array.from({ length: rows }).map((_, r) => (
        <div
          key={r}
          aria-hidden
          className="border-line grid h-12 items-center gap-3 border-b px-4 last:border-b-0"
          style={grid}
        >
          {weights.map((_, i) => (
            // Ancho variable por celda: con todas iguales el bloque parece una
            // rejilla dibujada, no datos a medio llegar.
            <Skeleton
              key={i}
              className="h-3 rounded-sm"
              style={{ width: `${58 + ((r * 3 + i * 5) % 4) * 8}%` }}
            />
          ))}
        </div>
      ))}
    </div>
  );
}
