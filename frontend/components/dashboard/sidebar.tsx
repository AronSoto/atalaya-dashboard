"use client";

import { useEffect, useState } from "react";
import {
  CaretDown,
  ChartLine,
  ClipboardText,
  FileText,
  SidebarSimple,
  SquaresFour,
  UsersThree,
} from "@phosphor-icons/react";
import { AccountMenu } from "@/components/dashboard/account-menu";
import { NavLink } from "@/components/dashboard/nav-link";
import { useNavShortcuts } from "@/components/dashboard/use-nav-shortcuts";
import { Logo, LogoMark } from "@/components/ui/logo";
import { getHealth, type HealthResponse } from "@/lib/api";
import { latencyP95, latencySampleCount } from "@/lib/latency";
import { cn, formatRisk } from "@/lib/utils";

const ICON = { size: 16, weight: "regular" } as const;

const GROUPS = [
  {
    label: "Operación",
    links: [
      {
        href: "/dashboard",
        label: "Resumen",
        short: "Resumen",
        icon: <SquaresFour {...ICON} />,
        kbd: "1",
      },
      {
        href: "/dashboard/users",
        label: "Usuarios",
        short: "Usuarios",
        icon: <UsersThree {...ICON} />,
        kbd: "2",
      },
      {
        href: "/dashboard/reports",
        label: "Reportes",
        short: "Reportes",
        icon: <FileText {...ICON} />,
        kbd: "3",
      },
    ],
  },
  {
    label: "Modelo",
    links: [
      {
        href: "/dashboard/drift",
        label: "Concept drift",
        short: "Drift",
        icon: <ChartLine {...ICON} />,
        kbd: "4",
      },
      {
        href: "/dashboard/survey",
        label: "Encuesta",
        short: "Encuesta",
        icon: <ClipboardText {...ICON} />,
        kbd: "5",
      },
    ],
  },
];

const HEALTH_POLL_MS = 15_000;

const ROUTES = GROUPS.flatMap((g) => g.links.map((l) => l.href));
export const NAV_LINKS = GROUPS.flatMap((g) => g.links);

/**
 * Estado del servicio en **una línea**, desplegable. Antes era una tabla mono de
 * tres filas anclada al fondo del rail, con la versión del modelo cortada a la
 * mitad: el sitio más visible de la navegación para un dato que se mira una vez
 * al día. Todo lo que muestra viene de `/health` y de la latencia medida.
 */
export function HealthChip({ compact = false }: { compact?: boolean }) {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [down, setDown] = useState(false);
  const [p95, setP95] = useState<{ ms: number | null; n: number }>({ ms: null, n: 0 });
  const [open, setOpen] = useState(false);

  // Sondeo periódico: un indicador que solo consulta al montar se queda en
  // «Operativo» aunque el backend se caiga.
  useEffect(() => {
    let cancelled = false;
    const tick = () =>
      getHealth()
        .then((h) => {
          if (cancelled) return;
          setHealth(h);
          setDown(false);
        })
        .catch(() => !cancelled && setDown(true));
    tick();
    const id = setInterval(tick, HEALTH_POLL_MS);
    return () => {
      cancelled = true;
      clearInterval(id);
    };
  }, []);

  useEffect(() => {
    const tick = () => setP95({ ms: latencyP95(), n: latencySampleCount() });
    tick();
    const id = setInterval(tick, 2000);
    return () => clearInterval(id);
  }, []);

  const label = down ? "Sin conexión" : health ? "Operativo" : "Conectando…";
  const latency = p95.ms == null ? null : `${p95.ms.toFixed(0)} ms`;
  const dot = down ? "bg-bad" : health ? "bg-ok" : "bg-ink-3";

  if (compact) {
    return (
      <div
        className="flex justify-center py-1.5"
        title={`${label}${latency ? ` · ${latency}` : ""}`}
      >
        <span className={cn("h-2 w-2 rounded-full", dot)} aria-hidden />
        <span className="sr-only">{label}</span>
      </div>
    );
  }

  return (
    <div className="px-3 pb-2">
      <button
        onClick={() => setOpen((o) => !o)}
        aria-expanded={open}
        className="bg-surface-2 hover:bg-accent-soft border-line-strong flex w-full items-center gap-2 rounded-md border px-2.5 py-2 text-left transition-colors"
      >
        <span className={cn("h-1.5 w-1.5 shrink-0 rounded-full", dot)} aria-hidden />
        <span className="text-ink-2 truncate text-xs">
          {label}
          {latency && <span className="text-ink-3 font-mono"> · {latency}</span>}
        </span>
        <CaretDown
          size={11}
          className={cn("text-ink-3 ml-auto shrink-0 transition-transform", open && "rotate-180")}
        />
      </button>

      {open && (
        <dl className="text-2xs border-line mt-1.5 space-y-1 rounded-md border px-2.5 py-2">
          <div className="flex justify-between gap-2">
            <dt className="text-ink-3">Modelo</dt>
            <dd className="text-ink-2 truncate font-mono" title={health?.model_version}>
              {health?.model_version ?? "—"}
            </dd>
          </div>
          <div className="flex justify-between gap-2">
            <dt className="text-ink-3">Latencia P95</dt>
            <dd className="text-ink-2 font-mono tabular-nums">
              {latency ?? `midiendo… ${p95.n}/5`}
            </dd>
          </div>
          <div className="flex justify-between gap-2">
            <dt className="text-ink-3">Umbrales</dt>
            <dd className="text-ink-2 font-mono tabular-nums">
              {health
                ? `${formatRisk(health.thresholds.step_up)} / ${formatRisk(health.thresholds.block)}`
                : "—"}
            </dd>
          </div>
        </dl>
      )}
    </div>
  );
}

function Nav({ collapsed }: { collapsed: boolean }) {
  return (
    <>
      {GROUPS.map((g) => (
        <div key={g.label}>
          {collapsed ? (
            <div className="bg-line mx-2 my-2 h-px" role="separator" aria-label={g.label} />
          ) : (
            <span className="microlabel block px-2.5 pt-4 pb-1.5">{g.label}</span>
          )}
          {g.links.map((l) => (
            <NavLink key={l.href} href={l.href} icon={l.icon} kbd={l.kbd} collapsed={collapsed}>
              {l.label}
            </NavLink>
          ))}
        </div>
      ))}
    </>
  );
}

export function Sidebar({ collapsed, onToggle }: { collapsed: boolean; onToggle: () => void }) {
  useNavShortcuts(ROUTES);

  return (
    <aside
      className={cn(
        "border-line bg-surface hidden flex-col border-r lg:flex",
        "transition-[width] duration-200 ease-out motion-reduce:transition-none",
      )}
    >
      {/* Colapsado el rail mide 60 px: la marca va arriba y el control debajo,
          los dos centrados. Antes el botón se quedaba solo y con `ml-auto`, que
          le ganaba al `justify-center` del contenedor y lo pegaba a la derecha. */}
      <div
        className={cn(
          "flex px-3 py-4",
          collapsed ? "flex-col items-center gap-3 px-2" : "items-center gap-2",
        )}
      >
        {collapsed ? <LogoMark className="text-ink" size={22} /> : <Logo className="min-w-0" />}
        <button
          onClick={onToggle}
          aria-expanded={!collapsed}
          aria-label={collapsed ? "Expandir la navegación" : "Colapsar la navegación"}
          title={collapsed ? "Expandir" : "Colapsar"}
          className={cn(
            "text-ink-3 hover:bg-surface-2 hover:text-ink grid shrink-0 place-items-center",
            // 32×32: con `p-1.5` sobre un icono de 16 el blanco quedaba en 28.
            "h-8 w-8 rounded-md transition-colors",
            !collapsed && "ml-auto",
          )}
        >
          <SidebarSimple size={16} />
        </button>
      </div>

      <nav className={cn("flex flex-1 flex-col gap-0.5 pb-4", collapsed ? "px-2" : "px-3")}>
        <Nav collapsed={collapsed} />
      </nav>

      <HealthChip compact={collapsed} />

      <div className={cn("border-line border-t", collapsed ? "p-2" : "p-3")}>
        <AccountMenu compact={collapsed} />
      </div>
    </aside>
  );
}

/**
 * Navegación móvil: barra inferior de pestañas. Sustituye a la fila de píldoras
 * con scroll horizontal, que se apelotonaba a la izquierda y dejaba el resto del
 * ancho vacío.
 */
export function MobileTabs() {
  return (
    <nav
      aria-label="Navegación principal"
      className="border-line bg-surface flex flex-none border-t lg:hidden"
      style={{ paddingBottom: "env(safe-area-inset-bottom)" }}
    >
      {NAV_LINKS.map((l) => (
        <NavLink key={l.href} href={l.href} icon={l.icon} tab>
          {l.short}
        </NavLink>
      ))}
    </nav>
  );
}
