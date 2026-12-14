import { cn } from "@/lib/utils";

/** Relleno fijo: se difumina en lugar del tramo real, que así nunca llega al DOM. */
const FILLER = "8c2e9f4a";

/** Seudónimo de cuenta con el tramo central difuminado; no se puede copiar ni buscar. */
export function MaskedId({ id, className }: { id: string; className?: string }) {
  if (id.length <= 10) return <span className={cn("font-mono", className)}>{id}</span>;
  return (
    <span className={cn("inline-flex items-baseline font-mono whitespace-nowrap", className)}>
      <span className="sr-only">Cuenta terminada en {id.slice(-4)}</span>
      <span aria-hidden>{id.slice(0, 4)}</span>
      <span aria-hidden className="mx-0.5 blur-xs select-none">
        {FILLER}
      </span>
      <span aria-hidden>{id.slice(-4)}</span>
    </span>
  );
}
