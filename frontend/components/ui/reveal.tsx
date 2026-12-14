import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

/* Entrada de contenido, ahora en CSS puro */
export function Reveal({
  children,
  stagger = false,
  className,
}: {
  children: ReactNode;
  stagger?: boolean;
  className?: string;
}) {
  // `h-full`: como celda de un grid, este envoltorio se estira, pero sin altura
  // propia el Panel de dentro se quedaba con la de su contenido y las tarjetas
  // hermanas terminaban a distinta altura.
  return (
    <div className={cn(stagger ? "reveal-stagger" : "reveal", "h-full", className)}>{children}</div>
  );
}
