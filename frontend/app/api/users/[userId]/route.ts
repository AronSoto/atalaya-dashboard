/** GET /api/users/{userId} — hoja de vida de un usuario (404 si no existe). */
import { NextResponse } from "next/server";
import { prisma } from "@/lib/prisma";
import { serializeUser } from "@/lib/users";

export const dynamic = "force-dynamic";

export async function GET(_request: Request, { params }: { params: Promise<{ userId: string }> }) {
  const { userId } = await params;

  try {
    const user = await prisma.user.findUnique({ where: { userId } });
    if (!user) {
      return NextResponse.json({ detail: "Usuario no encontrado" }, { status: 404 });
    }
    return NextResponse.json(serializeUser(user));
  } catch (err) {
    console.error("[/api/users/:id] error", err);
    return NextResponse.json({ detail: "No se pudo consultar la base de datos." }, { status: 503 });
  }
}
