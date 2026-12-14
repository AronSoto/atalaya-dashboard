"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";

/* Atajos 1-5 del sidebar */
export function useNavShortcuts(routes: string[]): void {
  const router = useRouter();

  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.metaKey || e.ctrlKey || e.altKey) return;

      // No secuestrar el teclado mientras se escribe.
      const el = document.activeElement as HTMLElement | null;
      if (el) {
        const tag = el.tagName;
        if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || el.isContentEditable) {
          return;
        }
      }
      // Ni mientras hay un diálogo abierto.
      if (document.querySelector('[role="dialog"]')) return;

      const idx = Number(e.key) - 1;
      if (!Number.isInteger(idx) || idx < 0 || idx >= routes.length) return;
      e.preventDefault();
      router.push(routes[idx]);
    }

    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [routes, router]);
}
