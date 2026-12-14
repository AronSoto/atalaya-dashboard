"use client";

import type { ReactNode, ThHTMLAttributes, TdHTMLAttributes } from "react";
import { cn } from "@/lib/utils";

/** Tabla de datos. Envuelve su propio scroll horizontal: el cuerpo nunca se desplaza. */
export function Table({
  minWidth,
  className,
  children,
}: {
  minWidth?: number;
  className?: string;
  children: ReactNode;
}) {
  return (
    <div className="w-full overflow-x-auto">
      <table
        className={cn("w-full border-collapse text-sm", className)}
        style={minWidth ? { minWidth } : undefined}
      >
        {children}
      </table>
    </div>
  );
}

export function Th({
  className,
  align,
  children,
  ...props
}: ThHTMLAttributes<HTMLTableCellElement> & { align?: "left" | "right" }) {
  return (
    <th
      scope="col"
      className={cn(
        "border-line text-ink-3 border-b px-4 py-2.5 font-medium whitespace-nowrap",
        "text-2xs tracking-[0.06em] uppercase",
        align === "right" ? "text-right" : "text-left",
        className,
      )}
      {...props}
    >
      {children}
    </th>
  );
}

export function Td({ className, children, ...props }: TdHTMLAttributes<HTMLTableCellElement>) {
  return (
    <td
      className={cn("border-line text-ink-2 h-12 border-b px-4 whitespace-nowrap", className)}
      {...props}
    >
      {children}
    </td>
  );
}

/**
 * Fila que abre un detalle. Es alcanzable por teclado: antes las filas de
 * `ModelQuality` y `Reportes` llevaban solo `onClick` sobre el `<tr>`, así que
 * el detalle era inaccesible sin ratón.
 */
export function RowButton({
  onActivate,
  label,
  className,
  children,
}: {
  onActivate: () => void;
  label: string;
  className?: string;
  children: ReactNode;
}) {
  return (
    <tr
      role="button"
      tabIndex={0}
      aria-label={label}
      onClick={onActivate}
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          onActivate();
        }
      }}
      className={cn(
        "hover:bg-surface-2 focus-visible:bg-surface-2 cursor-pointer transition-colors",
        "focus-visible:outline-accent focus-visible:outline-2 focus-visible:-outline-offset-2",
        className,
      )}
    >
      {children}
    </tr>
  );
}
