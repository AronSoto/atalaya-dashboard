/** Latencia observada del backend, a partir del header `X-Response-Time` del middleware.
 *
 *  Es el indicador LP95 de D5 medido en vivo por el propio cliente, sobre las peticiones que
 *  la consola ya hace. No añade carga ni depende de una cifra escrita a mano en el código.
 */

const MAX_SAMPLES = 200;
const samples: number[] = [];

/** Registra la duración que el backend reporta. `X-Response-Time` viene como "12.3ms". */
export function recordLatency(header: string | null): void {
  if (!header) return;
  const ms = Number.parseFloat(header);
  if (!Number.isFinite(ms)) return;
  samples.push(ms);
  if (samples.length > MAX_SAMPLES) samples.shift();
}

export function latencyP95(): number | null {
  if (samples.length < 5) return null;
  const sorted = [...samples].sort((a, b) => a - b);
  const idx = Math.min(sorted.length - 1, Math.ceil(sorted.length * 0.95) - 1);
  return sorted[idx];
}

export function latencySampleCount(): number {
  return samples.length;
}
