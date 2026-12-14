"use client";

import { useEffect, useRef } from "react";
import type { AnimationItem } from "lottie-web";
import { cn } from "@/lib/utils";

const SRC = "/lottie/cubes-loader.json";
/** La animación dura 216 fotogramas; el 108 es el centro del ciclo. */
const STILL_FRAME = 108;

/** El build ligero basta: la animación no usa expresiones (46 KB gz frente a 75). */
const player = () => import("lottie-web/build/player/lottie_light");

/**
 * Trae reproductor y animación antes de que hagan falta. Un cargador que
 * aparece medio segundo tarde no tapa la espera: la subraya.
 */
export function preloadCubes() {
  void player();
  void fetch(SRC, { priority: "low" } as RequestInit).catch(() => {});
}

/** Cubos isométricos en bucle. Solo dibuja: quien lo use pone el texto de estado. */
export function LoaderCubes({ size = 112, className }: { size?: number; className?: string }) {
  const host = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let anim: AnimationItem | null = null;
    let cancelled = false;

    player().then(({ default: lottie }) => {
      if (cancelled || !host.current) return;
      const quieto = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      anim = lottie.loadAnimation({
        container: host.current,
        renderer: "svg",
        loop: !quieto,
        autoplay: !quieto,
        path: SRC,
        rendererSettings: {
          // Medido sobre los 216 fotogramas: el dibujo nunca sale de un cuadro
          // de 125 px centrado en (128,128), dentro de un lienzo de 256. Sin
          // recortar, la mitad de la caja es aire y los cubos salen diminutos.
          viewBoxSize: "60 60 136 136",
        },
      });
      // Con movimiento reducido no se quita el dibujo, se congela a mitad del
      // ciclo: ahí los cubos se leen como cubos y el hueco no queda vacío.
      if (quieto) {
        const a = anim;
        a.addEventListener("DOMLoaded", () => a.goToAndStop(STILL_FRAME, true));
      }
    });

    return () => {
      cancelled = true;
      anim?.destroy();
    };
  }, []);

  return (
    <div
      ref={host}
      aria-hidden
      style={{ width: size, height: size }}
      className={cn("shrink-0", className)}
    />
  );
}
