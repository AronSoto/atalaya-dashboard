import { NextResponse, type NextRequest } from "next/server";
import { SESSION_COOKIE, verifySession } from "@/lib/auth";

/** Sin sesión válida, ni las páginas del panel ni `/api/*` devuelven datos de cuentas. */
export async function middleware(request: NextRequest) {
  const secret = process.env.SECRET_KEY;
  const cookie = request.cookies.get(SESSION_COOKIE)?.value;
  if (secret && (await verifySession(cookie, secret))) return NextResponse.next();

  if (request.nextUrl.pathname.startsWith("/api/")) {
    return NextResponse.json({ detail: "Sesión requerida" }, { status: 401 });
  }
  const login = new URL("/login", request.url);
  if (cookie) login.searchParams.set("expired", "1");
  return NextResponse.redirect(login);
}

export const config = {
  matcher: ["/dashboard/:path*", "/api/((?!session).*)"],
};
