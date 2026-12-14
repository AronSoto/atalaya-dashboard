"use client";

/** Fecha en la zona del analista, para paneles renderizados en servidor.
 *  Solo marcas de la operación: las del RBA son UTC y se pintan tal cual. */
const SHORT: Intl.DateTimeFormatOptions = {
  day: "2-digit",
  month: "short",
  hour: "2-digit",
  minute: "2-digit",
  hour12: false,
};

const FULL: Intl.DateTimeFormatOptions = { dateStyle: "medium", timeStyle: "short" };

const TIME: Intl.DateTimeFormatOptions = {
  hour: "2-digit",
  minute: "2-digit",
  second: "2-digit",
  hour12: false,
};

const FORMATS = { short: SHORT, full: FULL, time: TIME } as const;

export function LocalTime({
  iso,
  format = "short",
}: {
  iso: string;
  format?: keyof typeof FORMATS;
}) {
  return (
    <time dateTime={iso} suppressHydrationWarning>
      {new Date(iso).toLocaleString("es-PE", FORMATS[format])}
    </time>
  );
}
