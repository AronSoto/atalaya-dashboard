"use client";

import { useCallback, useEffect, useId, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { Info } from "@phosphor-icons/react";
import { cn } from "@/lib/utils";

const TIP_WIDTH = 248;
const MARGIN = 8;

/* Ayuda contextual */
export function InfoTip({
  text,
  label = "Más información",
  className,
}: {
  text: string;
  label?: string;
  className?: string;
}) {
  const ref = useRef<HTMLButtonElement>(null);
  const tipId = useId();
  const [mounted, setMounted] = useState(false);
  const [pos, setPos] = useState<{ left: number; top: number; above: boolean } | null>(null);

  useEffect(() => setMounted(true), []);

  const hide = useCallback(() => setPos(null), []);

  useEffect(() => {
    if (!pos) return;
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") hide();
    }
    document.addEventListener("keydown", onKey);
    // La posición se fija una sola vez en coordenadas de viewport. Sin cerrar al
    // desplazar, el globo abierto con el teclado se queda flotando lejos de su
    // icono en cuanto la tabla o la página se mueven. `true` para capturar
    // también el scroll de los contenedores internos, que no burbujea.
    window.addEventListener("scroll", hide, true);
    window.addEventListener("resize", hide);
    return () => {
      document.removeEventListener("keydown", onKey);
      window.removeEventListener("scroll", hide, true);
      window.removeEventListener("resize", hide);
    };
  }, [pos, hide]);

  function show() {
    const el = ref.current;
    if (!el) return;
    const r = el.getBoundingClientRect();
    const left = Math.max(
      MARGIN,
      Math.min(r.left + r.width / 2 - TIP_WIDTH / 2, window.innerWidth - TIP_WIDTH - MARGIN),
    );
    const above = r.top > 120;
    setPos({ left, top: above ? r.top - MARGIN : r.bottom + MARGIN, above });
  }

  return (
    <>
      <button
        ref={ref}
        type="button"
        aria-label={label}
        aria-expanded={!!pos}
        aria-describedby={pos ? tipId : undefined}
        onMouseEnter={show}
        onMouseLeave={hide}
        onFocus={show}
        onBlur={hide}
        onClick={() => (pos ? hide() : show())}
        className={cn(
          "text-ink-3 hover:text-ink hover:bg-surface-2 grid h-6 w-6 shrink-0 place-items-center",
          "-my-1 rounded-full transition-colors",
          "focus-visible:ring-ink/30 focus-visible:ring-2 focus-visible:outline-none",
          pos && "text-ink bg-surface-2",
          className,
        )}
      >
        <Info size={14} aria-hidden weight={pos ? "fill" : "regular"} />
      </button>

      {mounted &&
        pos &&
        createPortal(
          // Dos capas a propósito: la de fuera coloca (su `transform` sube el
          // globo cuando abre hacia arriba) y la de dentro anima. En una sola,
          // `reveal-fast` acaba en `transform: none` con relleno `both` y
          // borraría el desplazamiento, dejando el globo sobre su propio icono.
          <span
            style={{
              position: "fixed",
              left: pos.left,
              top: pos.top,
              width: TIP_WIDTH,
              transform: pos.above ? "translateY(-100%)" : "none",
            }}
            className="pointer-events-none z-100"
          >
            <span
              id={tipId}
              role="tooltip"
              className={cn(
                "bg-ink text-surface block rounded-md px-3 py-2",
                "shadow-pop reveal-fast text-xs leading-relaxed font-normal",
              )}
            >
              {text}
            </span>
          </span>,
          document.body,
        )}
    </>
  );
}
