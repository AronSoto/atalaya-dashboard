"use client";

import { LoaderCubes } from "@/components/ui/loader-cubes";
import { cn } from "@/lib/utils";

/** Capa de carga que cubre la pantalla o un contenedor */
export function LoadingOverlay({
  title,
  detail,
  scope = "screen",
  size = 116,
}: {
  title: string;
  detail?: string;
  /** `container` se ancla al ancestro posicionado más cercano: un diálogo. */
  scope?: "screen" | "container";
  size?: number;
}) {
  return (
    <div
      role="status"
      aria-live="polite"
      className={cn(
        "bg-canvas/80 grid place-items-center backdrop-blur-sm",
        scope === "screen" ? "fixed inset-0 z-50" : "absolute inset-0 z-20",
      )}
    >
      <div className="reveal-fast flex flex-col items-center px-6 text-center">
        <div
          className="bg-ink shadow-pop grid place-items-center rounded-2xl"
          // La caja crece con el dibujo; la proporción sale del diseño del login.
          style={{ width: Math.round(size * 1.38), height: Math.round(size * 1.38) }}
        >
          <LoaderCubes size={size} />
        </div>
        <p className="text-ink mt-5 text-sm font-semibold">{title}</p>
        {detail && <p className="text-ink-3 mt-1 text-xs">{detail}</p>}
      </div>
    </div>
  );
}
