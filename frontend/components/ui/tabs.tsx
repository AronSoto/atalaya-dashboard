"use client";

import { useRef } from "react";
import { cn } from "@/lib/utils";

export interface TabItem<T extends string> {
  value: T;
  label: string;
  /** Contador opcional a la derecha de la etiqueta (p. ej. nº de casos). */
  count?: number | null;
  disabled?: boolean;
}

/* Tabs de filtro con subrayado */
export function Tabs<T extends string>({
  items,
  value,
  onChange,
  label,
  className,
  action,
}: {
  items: readonly TabItem<T>[];
  value: T;
  onChange: (value: T) => void;
  label: string;
  className?: string;
  /** Contenido alineado a la derecha, sobre la misma línea (buscador, refresco). */
  action?: React.ReactNode;
}) {
  const listRef = useRef<HTMLDivElement>(null);

  function move(dir: -1 | 1 | "first" | "last") {
    const usable = items.filter((t) => !t.disabled);
    if (usable.length === 0) return;
    const at = usable.findIndex((t) => t.value === value);
    let next: TabItem<T>;
    if (dir === "first") next = usable[0];
    else if (dir === "last") next = usable[usable.length - 1];
    else next = usable[(at + dir + usable.length) % usable.length];

    onChange(next.value);
    // El foco sigue a la selección, que es lo que espera el patrón de activación
    // automática; sin esto la flecha cambia el filtro pero deja el foco atrás.
    listRef.current
      ?.querySelector<HTMLButtonElement>(`[data-tab="${CSS.escape(next.value)}"]`)
      ?.focus();
  }

  function onKeyDown(e: React.KeyboardEvent) {
    const map: Record<string, -1 | 1 | "first" | "last"> = {
      ArrowRight: 1,
      ArrowDown: 1,
      ArrowLeft: -1,
      ArrowUp: -1,
      Home: "first",
      End: "last",
    };
    const dir = map[e.key];
    if (dir === undefined) return;
    e.preventDefault();
    move(dir);
  }

  return (
    <div
      className={cn(
        "border-line flex flex-wrap items-end justify-between gap-x-6 gap-y-2 border-b",
        className,
      )}
    >
      <div
        ref={listRef}
        role="tablist"
        aria-label={label}
        onKeyDown={onKeyDown}
        className="flex flex-wrap gap-1"
      >
        {items.map((t) => {
          const active = t.value === value;
          return (
            <button
              key={t.value}
              data-tab={t.value}
              role="tab"
              type="button"
              aria-selected={active}
              disabled={t.disabled}
              tabIndex={active ? 0 : -1}
              onClick={() => onChange(t.value)}
              className={cn(
                "-mb-px flex items-center gap-2 border-b-2 px-3 pb-2.5 text-sm whitespace-nowrap",
                "focus-visible:ring-ink/25 rounded-t-sm focus-visible:ring-2 focus-visible:outline-none",
                "transition-[color,border-color] duration-150",
                "disabled:pointer-events-none disabled:opacity-45",
                active
                  ? "border-ink text-ink font-semibold"
                  : "text-ink-2 hover:text-ink hover:border-line-strong border-transparent",
              )}
            >
              {t.label}
              {t.count != null && (
                <span
                  className={cn(
                    "text-2xs rounded-sm px-1.5 py-px font-mono tabular-nums",
                    // Activo en negativo: el contador se lee sin depender del color.
                    active ? "bg-ink text-surface" : "bg-surface-2 text-ink-3",
                  )}
                >
                  {t.count}
                </span>
              )}
            </button>
          );
        })}
      </div>
      {action && <div className="flex shrink-0 items-center gap-2 pb-2">{action}</div>}
    </div>
  );
}
