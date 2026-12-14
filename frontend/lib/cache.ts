/** Memo con caducidad para agregados de tabla entera. Ver Frontend.md §12.4. */
// Guarda la promesa, no el valor: fusiona las llamadas simultáneas.
const store = new Map<string, { at: number; value: Promise<unknown> }>();

// Cada prueba siembra su propia base.
const enabled = process.env.NODE_ENV !== "test";

export function cached<T>(key: string, ttlMs: number, load: () => Promise<T>): Promise<T> {
  if (!enabled) return load();

  const hit = store.get(key);
  if (hit && Date.now() - hit.at < ttlMs) return hit.value as Promise<T>;

  const value = load().catch((err) => {
    store.delete(key);
    throw err;
  });
  store.set(key, { at: Date.now(), value });
  return value;
}
