import { cn } from "@/lib/utils";

/** Trazado de la marca de Atalaya; la silueta encapuchada es el hueco del ojo. */
const MARK =
  "M23.67 5.42 L24.21 5.41 L24.46 5.74 L33.44 19.94 L47.31 41.35 L47.92 42.36 L47.92 42.53 L47.38 42.50 L37.15 39.96 L35.16 37.50 L33.64 36.14 L32.08 35.11 L25.19 31.08 L25.04 30.36 L24.28 29.05 L23.63 27.65 L23.36 26.83 L23.38 26.56 L23.55 26.51 L28.31 27.16 L31.02 27.39 L31.59 27.26 L32.16 26.75 L32.08 26.61 L31.75 26.50 L29.37 25.88 L27.81 25.35 L24.09 19.20 L23.88 18.99 L23.36 19.69 L18.10 28.47 L10.91 39.89 L9.35 40.37 L0.54 42.50 L0 42.50 L12.07 23.71ZM29.70 29.19 L26.91 30.08 L26.72 30.28 L27.08 30.54 L27.82 30.85 L28.31 30.88 L28.79 30.77 L29.46 30.38 L29.87 29.87 L30.07 29.21 L29.95 29.13Z";

export function LogoMark({ className, size = 28 }: { className?: string; size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 48 48"
      fill="none"
      className={cn("shrink-0", className)}
      aria-hidden="true"
    >
      <path d={MARK} fill="currentColor" fillRule="evenodd" />
    </svg>
  );
}

export function Logo({ className, showText = true }: { className?: string; showText?: boolean }) {
  return (
    <span className={cn("inline-flex min-w-0 items-center gap-2.5", className)}>
      <LogoMark className="text-ink" size={26} />
      {showText && (
        <span className="text-ink truncate text-base font-semibold tracking-[-0.03em]">
          Atalaya
        </span>
      )}
    </span>
  );
}
