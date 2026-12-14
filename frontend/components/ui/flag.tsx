import { hasFlag } from "country-flag-icons";

const display =
  typeof Intl !== "undefined" && "DisplayNames" in Intl
    ? new Intl.DisplayNames(["es"], { type: "region" })
    : null;

export function countryName(iso: string): string {
  if (!iso || iso === "-") return "—";
  try {
    return display?.of(iso.toUpperCase()) ?? iso;
  } catch {
    return iso;
  }
}

/** Bandera ISO-2 desde `public/flags/`. Ver Frontend.md §12.2.
 *  `alt` solo si la bandera es el único portador del origen. */
export function Flag({
  iso,
  className,
  alt = "",
}: {
  iso: string;
  className?: string;
  alt?: string;
}) {
  const code = (iso ?? "").toUpperCase();
  if (!hasFlag(code)) {
    return <span className="text-ink-3 font-mono text-xs">{iso || "—"}</span>;
  }
  return (
    // eslint-disable-next-line @next/next/no-img-element
    <img
      src={`/flags/${code}.svg`}
      alt={alt}
      aria-hidden={alt ? undefined : true}
      width={18}
      height={12}
      loading="lazy"
      decoding="async"
      className={className ?? "h-3 w-4 shrink-0 rounded-xs"}
    />
  );
}
