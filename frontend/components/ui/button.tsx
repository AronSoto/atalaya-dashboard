import type { ButtonHTMLAttributes, ReactNode } from "react";
import { cn } from "@/lib/utils";

type Variant = "primary" | "secondary" | "ghost" | "danger";
type Size = "sm" | "md" | "icon";

/**
 * En monocromo el acento ya no distingue nada por sí solo —es la misma tinta del
 * texto—, así que la jerarquía la marcan el **relleno** y el **peso del borde**:
 * primario relleno, secundario con borde de control, fantasma sin caja.
 */
const VARIANT: Record<Variant, string> = {
  primary: [
    "bg-accent text-accent-ink border-transparent",
    "hover:bg-accent-2 active:bg-accent",
    // La sombra da el relieve que en color daba el contraste de tono.
    "shadow-[0_1px_2px_rgba(11,11,11,0.18)] hover:shadow-[0_2px_6px_rgba(11,11,11,0.22)]",
  ].join(" "),
  secondary: [
    "bg-surface text-ink border-line-strong",
    "hover:border-ink hover:bg-surface-2 active:bg-accent-soft",
  ].join(" "),
  ghost:
    "bg-transparent text-ink-2 border-transparent hover:bg-surface-2 hover:text-ink active:bg-accent-soft",
  danger: "bg-bad-bg text-bad border-bad/25 hover:bg-bad hover:border-bad hover:text-surface",
};

const SIZE: Record<Size, string> = {
  // 32px de alto: por debajo de eso el área de pulsación se queda corta.
  sm: "h-8 px-3 text-xs gap-1.5",
  md: "h-9.5 px-4 text-sm gap-2",
  // 32×32: el mínimo de área de pulsación que exige WCAG 2.5.8 es 24×24.
  icon: "h-8 w-8 p-0 text-sm",
};

export function buttonClasses(
  variant: Variant = "secondary",
  size: Size = "md",
  className?: string,
) {
  return cn(
    "inline-flex items-center justify-center rounded-md border font-medium whitespace-nowrap",
    "select-none transition-[background-color,border-color,box-shadow,transform] duration-150",
    "active:scale-[0.985] motion-reduce:active:scale-100",
    "disabled:pointer-events-none disabled:opacity-45",
    VARIANT[variant],
    SIZE[size],
    className,
  );
}

export function Button({
  variant = "secondary",
  size = "md",
  loading = false,
  className,
  children,
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: Variant;
  size?: Size;
  /** Bloquea el botón y muestra el giro, sin que el ancho salte. */
  loading?: boolean;
  children: ReactNode;
}) {
  return (
    <button
      className={buttonClasses(variant, size, className)}
      disabled={loading || props.disabled}
      aria-busy={loading || undefined}
      {...props}
    >
      {loading && (
        <span
          aria-hidden
          className="h-3.5 w-3.5 shrink-0 animate-[spin_0.7s_linear_infinite] rounded-full border-2 border-current border-t-transparent"
        />
      )}
      {children}
    </button>
  );
}
