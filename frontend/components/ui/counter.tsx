"use client";

import { useEffect, useRef, useState } from "react";
import { cn, formatNum } from "@/lib/utils";

/* Cifra con transición al cambiar de valor */
export function Counter({
  value,
  decimals = 0,
  suffix = "",
  className,
  duration = 700,
}: {
  value: number;
  decimals?: number;
  suffix?: string;
  className?: string;
  duration?: number;
}) {
  const [shown, setShown] = useState(value);
  const from = useRef(value);
  const frame = useRef<number | null>(null);

  useEffect(() => {
    const start = from.current;
    if (start === value) return;

    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduced) {
      from.current = value;
      setShown(value);
      return;
    }

    let t0: number | null = null;
    const step = (now: number) => {
      t0 ??= now;
      const p = Math.min(1, (now - t0) / duration);
      const eased = 1 - Math.pow(1 - p, 3);
      setShown(start + (value - start) * eased);
      if (p < 1) {
        frame.current = requestAnimationFrame(step);
      } else {
        from.current = value;
      }
    };
    frame.current = requestAnimationFrame(step);

    return () => {
      if (frame.current != null) cancelAnimationFrame(frame.current);
      from.current = value;
    };
  }, [value, duration]);

  // Mismo convenio que el resto de la consola (`lib/utils`): coma decimal.
  const text = formatNum(shown, decimals);

  return (
    <span className={cn("tabular-nums", className)}>
      {text}
      {suffix}
    </span>
  );
}
