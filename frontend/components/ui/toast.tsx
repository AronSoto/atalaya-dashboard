"use client";

import { useEffect } from "react";
import { CheckCircle, X } from "@phosphor-icons/react";
import { Button } from "@/components/ui/button";

const AUTO_DISMISS_MS = 8000;

/* Aviso de acción completada, sobre la lista y fuera de los diálogos */
export function Toast({
  open,
  title,
  detail,
  actionLabel,
  onAction,
  onClose,
}: {
  open: boolean;
  title: string;
  detail?: React.ReactNode;
  actionLabel?: string;
  onAction?: () => void;
  onClose: () => void;
}) {
  useEffect(() => {
    if (!open) return;
    const id = setTimeout(onClose, AUTO_DISMISS_MS);
    return () => clearTimeout(id);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div
      role="status"
      aria-live="polite"
      className="toast-in fixed inset-x-4 bottom-5 z-40 flex justify-center"
    >
      <div className="bg-surface border-line shadow-pop w-full max-w-lg overflow-hidden rounded-lg border">
        <div className="flex items-center gap-3 px-4 py-3">
          <span className="bg-ok-bg text-ok grid h-7 w-7 shrink-0 place-items-center rounded-full">
            <CheckCircle size={17} weight="fill" />
          </span>
          <div className="min-w-0 flex-1">
            <div className="text-ink text-sm font-semibold">{title}</div>
            {detail && <div className="text-ink-3 text-xs">{detail}</div>}
          </div>
          {actionLabel && onAction && (
            <Button size="sm" onClick={onAction} className="shrink-0">
              {actionLabel}
            </Button>
          )}
          {/* Con `p-1` sobre un icono de 14 el blanco de pulsación quedaba en
              22 px, por debajo del mínimo. `size="icon"` lo lleva a 32. */}
          <Button size="icon" variant="ghost" onClick={onClose} aria-label="Descartar aviso">
            <X size={14} />
          </Button>
        </div>
        {/* El plazo del «Deshacer», a la vista. */}
        <div className="bg-surface-2 h-0.5">
          <span
            aria-hidden
            className="bg-accent toast-timer block h-full origin-left"
            style={{ animationDuration: `${AUTO_DISMISS_MS}ms` }}
          />
        </div>
      </div>
    </div>
  );
}
