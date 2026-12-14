"use client";

import { useEffect, useState } from "react";
import { MobileHeader } from "@/components/dashboard/mobile-header";
import { MobileTabs, Sidebar } from "@/components/dashboard/sidebar";

const KEY = "atalaya:sidebar-collapsed";

/**
 * Estructura del dashboard. Es cliente porque el rail se colapsa y la
 * preferencia se recuerda entre sesiones.
 */
export function Shell({ children }: { children: React.ReactNode }) {
  // Arranca expandido y se corrige tras leer localStorage: leerlo durante el
  // render rompería la hidratación (el servidor no tiene ese valor).
  const [collapsed, setCollapsed] = useState(false);

  useEffect(() => {
    setCollapsed(localStorage.getItem(KEY) === "1");
  }, []);

  function toggle() {
    setCollapsed((c) => {
      const next = !c;
      try {
        localStorage.setItem(KEY, next ? "1" : "0");
      } catch {
        // Modo privado o almacenamiento bloqueado: el colapso sigue funcionando,
        // solo que no se recuerda.
      }
      return next;
    });
  }

  return (
    <div
      className="bg-canvas fixed inset-0 grid grid-cols-1 lg:grid-cols-[var(--rail)_1fr]"
      style={{ ["--rail" as string]: collapsed ? "60px" : "236px" }}
    >
      <Sidebar collapsed={collapsed} onToggle={toggle} />
      <div className="flex min-w-0 flex-col overflow-hidden">
        <MobileHeader />
        <div data-app-scroll className="relative flex-1 overflow-x-hidden overflow-y-auto">
          <main className="mx-auto max-w-[1280px] px-5 py-7 lg:px-8 lg:py-9">{children}</main>
        </div>
        <MobileTabs />
      </div>
    </div>
  );
}
