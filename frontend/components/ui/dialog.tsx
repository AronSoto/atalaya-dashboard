"use client";

import { useEffect, useId, useLayoutEffect, useRef, useState, type ReactNode } from "react";
import { createPortal } from "react-dom";
import { X } from "@phosphor-icons/react";
import { AnimatePresence, motion } from "motion/react";
import { cn } from "@/lib/utils";

const SIZES = {
  md: "max-w-lg",
  lg: "max-w-2xl",
  xl: "max-w-4xl",
} as const;

const FOCUSABLE =
  'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';

/**
 * Modal en portal a `document.body`: cualquier ancestro con `transform` rompe
 * `position: fixed`, y las páginas animan sus contenedores.
 *
 * A11y: focus trap cíclico, foco al abrir y devuelto al disparador al cerrar,
 * `aria-labelledby` y Escape. `prefers-reduced-motion` lo cubre el MotionConfig
 * de la raíz.
 */
export function Dialog({
  open,
  onClose,
  onDismiss,
  title,
  description,
  children,
  footer,
  headerLead,
  overlay,
  size = "md",
}: {
  open: boolean;
  /** La ✕ del encabezado. Cierra del todo. */
  onClose: () => void;
  /** El fondo y Escape. Si se omite, hacen lo mismo que la X */
  onDismiss?: () => void;
  title: ReactNode;
  description?: string;
  children: ReactNode;
  /** Barra fija bajo el cuerpo desplazable: la acción no se va con el scroll. */
  footer?: ReactNode;
  /** Contenido al inicio del encabezado (p. ej. «← Volver a la ficha»). */
  headerLead?: ReactNode;
  /** Espera que tapa el diálogo entero. Va aquí y no en `children` porque el
   *  cuerpo tiene scroll propio y lo recortaría. */
  overlay?: ReactNode;
  size?: keyof typeof SIZES;
}) {
  const dismiss = onDismiss ?? onClose;
  const [mounted, setMounted] = useState(false);
  const panelRef = useRef<HTMLDivElement>(null);
  const titleId = useId();
  useEffect(() => setMounted(true), []);

  useEffect(() => {
    if (!open) return;
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") {
        dismiss();
        return;
      }
      if (e.key !== "Tab") return;
      const panel = panelRef.current;
      if (!panel) return;
      const items = Array.from(panel.querySelectorAll<HTMLElement>(FOCUSABLE)).filter(
        (el) => el.offsetParent !== null,
      );
      if (items.length === 0) {
        e.preventDefault();
        return;
      }
      const first = items[0];
      const last = items[items.length - 1];
      // foco aún fuera: entra al panel
      if (!panel.contains(document.activeElement)) {
        e.preventDefault();
        (e.shiftKey ? last : first).focus();
        return;
      }
      if (e.shiftKey && document.activeElement === first) {
        e.preventDefault();
        last.focus();
      } else if (!e.shiftKey && document.activeElement === last) {
        e.preventDefault();
        first.focus();
      }
    }
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [open, dismiss]);

  // Con `mounted`: montado ya abierto, el panel aún no existe.
  useEffect(() => {
    if (!open || !mounted) return;
    const prev = document.activeElement as HTMLElement | null;
    const id = requestAnimationFrame(() => panelRef.current?.focus());
    return () => {
      cancelAnimationFrame(id);
      prev?.focus?.();
    };
  }, [open, mounted]);

  // Antes de pintar: en un `useEffect` la barra de scroll desaparecía con el
  // backdrop ya en pantalla y el fondo daba un salto de 10 px.
  useLayoutEffect(() => {
    if (!open) return;
    document.documentElement.dataset.modalOpen = "1";
    return () => {
      delete document.documentElement.dataset.modalOpen;
    };
  }, [open]);

  if (!mounted) return null;

  return createPortal(
    <AnimatePresence>
      {open && (
        /* Una sola capa animada, no un array de dos hermanos: con dos, cada
           salida se resuelve por separado y basta con que una no termine para
           que el diálogo se quede montado e invisible por encima del siguiente. */
        <motion.div
          key="layer"
          className="fixed inset-0 z-50"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.18, ease: "easeOut" }}
        >
          <div className="bg-overlay absolute inset-0" onClick={dismiss} aria-hidden />
          <div className="pointer-events-none absolute inset-0 flex items-center justify-center p-4">
            <div
              ref={panelRef}
              role="dialog"
              aria-modal="true"
              aria-labelledby={titleId}
              tabIndex={-1}
              className={cn(
                // `relative` para que una espera pueda taparlo por dentro
                // (`LoadingOverlay scope="container"`) sin cubrir la pantalla.
                "bg-surface border-line pointer-events-auto relative flex max-h-[88vh] w-full flex-col",
                "shadow-modal overflow-hidden rounded-lg border outline-none",
                SIZES[size],
              )}
            >
              <div className="border-line flex flex-none items-start justify-between gap-4 border-b px-5 py-3.5">
                <div className="min-w-0">
                  {headerLead}
                  <h3 id={titleId} className="text-ink text-base font-semibold tracking-tight">
                    {title}
                  </h3>
                  {description && <p className="text-ink-3 mt-0.5 text-xs">{description}</p>}
                </div>
                <button
                  onClick={onClose}
                  aria-label="Cerrar"
                  className="text-ink-3 hover:bg-surface-2 hover:text-ink -mr-1 rounded-md p-1.5 transition-colors"
                >
                  <X size={16} />
                </button>
              </div>
              <div className="bg-canvas text-ink-2 min-h-0 flex-1 overflow-y-auto px-5 py-5 text-sm">
                {children}
              </div>
              {footer && (
                <div className="bg-surface border-line flex-none border-t px-5 py-3.5">
                  {footer}
                </div>
              )}
              {overlay}
            </div>
          </div>
        </motion.div>
      )}
    </AnimatePresence>,
    document.body,
  );
}
