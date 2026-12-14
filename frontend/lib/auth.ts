/** Manejo mínimo del JWT en el cliente (prototipo de tesis).
 *  El token viaja a FastAPI en `Authorization`; la copia en cookie httpOnly protege las rutas de Next. */

const TOKEN_KEY = "ato_token";

/** Cookie httpOnly con el mismo JWT: la valida `middleware.ts` en `/dashboard` y `/api`. */
export const SESSION_COOKIE = "atalaya_session";

export function saveToken(token: string): void {
  if (typeof window !== "undefined") {
    window.localStorage.setItem(TOKEN_KEY, token);
  }
}

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_KEY);
}

export function clearToken(): void {
  if (typeof window !== "undefined") {
    window.localStorage.removeItem(TOKEN_KEY);
  }
}

const USER_KEY = "ato_user";

export function saveUser(username: string): void {
  if (typeof window !== "undefined") {
    window.localStorage.setItem(USER_KEY, username);
  }
}

export function getUser(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(USER_KEY);
}

export function clearUser(): void {
  if (typeof window !== "undefined") {
    window.localStorage.removeItem(USER_KEY);
  }
}

function base64UrlBytes(part: string): Uint8Array<ArrayBuffer> {
  const b64 = part.replace(/-/g, "+").replace(/_/g, "/");
  const padded = b64 + "=".repeat((4 - (b64.length % 4)) % 4);
  return Uint8Array.from(atob(padded), (c) => c.charCodeAt(0));
}

/** JWT HS256 de FastAPI: firma con `SECRET_KEY` y `exp` vigente. Corre en Edge y en Node. */
export async function verifySession(token: string | undefined, secret: string): Promise<boolean> {
  const parts = token?.split(".");
  if (!parts || parts.length !== 3) return false;
  try {
    const encoder = new TextEncoder();
    const key = await crypto.subtle.importKey(
      "raw",
      encoder.encode(secret),
      { name: "HMAC", hash: "SHA-256" },
      false,
      ["verify"],
    );
    const signed = encoder.encode(`${parts[0]}.${parts[1]}`);
    if (!(await crypto.subtle.verify("HMAC", key, base64UrlBytes(parts[2]), signed))) return false;
    const payload = JSON.parse(new TextDecoder().decode(base64UrlBytes(parts[1]))) as {
      exp?: number;
    };
    return typeof payload.exp === "number" && payload.exp * 1000 > Date.now();
  } catch {
    return false;
  }
}

/** Guarda el token en la cookie httpOnly; sin ella, `/dashboard` y `/api` devuelven al login. */
export async function openSession(token: string): Promise<void> {
  const res = await fetch("/api/session", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ token }),
  });
  if (!res.ok) {
    const body = (await res.json().catch(() => ({}))) as { detail?: string };
    throw new Error(body.detail ?? `No se pudo abrir la sesión (HTTP ${res.status}).`);
  }
}

export async function closeSession(): Promise<void> {
  await fetch("/api/session", { method: "DELETE" }).catch(() => null);
}
