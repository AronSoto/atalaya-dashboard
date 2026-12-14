/** POST guarda el JWT del login en una cookie httpOnly (la valida `middleware.ts`); DELETE la borra. */
import { NextResponse } from "next/server";
import { SESSION_COOKIE, verifySession } from "@/lib/auth";

const FALLBACK_MAX_AGE_S = 8 * 60 * 60;

export async function POST(request: Request) {
  const secret = process.env.SECRET_KEY;
  if (!secret) {
    return NextResponse.json(
      { detail: "Falta SECRET_KEY en el entorno del frontend: no se puede validar la sesión." },
      { status: 500 },
    );
  }

  let token: unknown;
  try {
    ({ token } = (await request.json()) as { token?: unknown });
  } catch {
    return NextResponse.json({ detail: "JSON inválido" }, { status: 400 });
  }
  if (typeof token !== "string" || !(await verifySession(token, secret))) {
    // Suele ser una SECRET_KEY distinta de la del backend.
    return NextResponse.json(
      {
        detail:
          "El token no es válido para esta consola: revisa que SECRET_KEY coincida con la del backend.",
      },
      { status: 401 },
    );
  }

  const exp = Number(
    JSON.parse(atob(token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/"))).exp,
  );
  const maxAge = Number.isFinite(exp)
    ? Math.max(0, Math.floor(exp - Date.now() / 1000))
    : FALLBACK_MAX_AGE_S;
  const res = NextResponse.json({ ok: true });
  res.cookies.set(SESSION_COOKIE, token, {
    httpOnly: true,
    sameSite: "lax",
    secure: new URL(request.url).protocol === "https:",
    path: "/",
    maxAge,
  });
  return res;
}

export function DELETE() {
  const res = NextResponse.json({ ok: true });
  res.cookies.delete(SESSION_COOKIE);
  return res;
}
