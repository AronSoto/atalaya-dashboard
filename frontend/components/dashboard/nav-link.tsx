"use client";

import type { ReactNode } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/utils";

/* Enlace de navegación en la barra lateral */
export function NavLink({
  href,
  icon,
  kbd,
  collapsed = false,
  tab = false,
  onNavigate,
  children,
}: {
  href: string;
  icon?: ReactNode;
  kbd?: string;
  /** Rail estrecho: el texto pasa al nombre accesible y a un tooltip. */
  collapsed?: boolean;
  /** Pestaña de la barra inferior en móvil. */
  tab?: boolean;
  onNavigate?: () => void;
  children: ReactNode;
}) {
  const pathname = usePathname();
  const active = pathname === href;

  if (tab) {
    return (
      <Link
        href={href}
        aria-current={active ? "page" : undefined}
        onClick={onNavigate}
        className={cn(
          "flex flex-1 flex-col items-center gap-1 py-2 text-[10px] font-medium transition-colors",
          active ? "text-ink font-semibold" : "text-ink-3 hover:text-ink",
        )}
      >
        <span className={cn("shrink-0", !active && "opacity-70")}>{icon}</span>
        <span className="truncate">{children}</span>
      </Link>
    );
  }

  return (
    <Link
      href={href}
      aria-current={active ? "page" : undefined}
      aria-label={collapsed ? String(children) : undefined}
      onClick={onNavigate}
      title={collapsed ? String(children) : undefined}
      className={cn(
        "group relative flex items-center rounded-md text-sm transition-colors duration-150",
        collapsed ? "justify-center px-0 py-2.5" : "gap-2.5 px-2.5 py-2",
        active
          ? "bg-accent-soft text-ink font-semibold"
          : "text-ink-2 hover:bg-surface-2 hover:text-ink font-medium",
      )}
    >
      {/* Marca de activo que sobrevive al colapso: en estrecho el fondo solo no
          basta para distinguir el item actual de un hover. */}
      {active && (
        <span
          aria-hidden
          className="bg-ink absolute top-1.5 bottom-1.5 -left-2 w-[3px] rounded-r-full"
        />
      )}
      {icon && <span className="shrink-0">{icon}</span>}

      {!collapsed && <span className="truncate">{children}</span>}

      {!collapsed && kbd && (
        <kbd
          className={cn(
            "border-line text-ink-3 ml-auto hidden rounded border px-1.5",
            "text-2xs font-mono leading-4 lg:block",
            active && "border-ink/30 text-ink",
          )}
        >
          {kbd}
        </kbd>
      )}

      {/* Tooltip propio: `title` solo aparece tras un segundo largo. */}
      {collapsed && (
        <span
          aria-hidden
          className={cn(
            "bg-ink pointer-events-none absolute left-full z-50 ml-2 rounded-md px-2 py-1",
            "text-surface text-2xs whitespace-nowrap opacity-0 shadow-md transition-opacity",
            "group-hover:opacity-100 group-focus-visible:opacity-100",
          )}
        >
          {children}
          {kbd && <span className="text-ink-3 ml-1.5 font-mono">{kbd}</span>}
        </span>
      )}
    </Link>
  );
}
