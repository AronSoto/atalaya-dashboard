/** GET /api/events — accesos del RBA puntuados. Consulta en `lib/events.ts`. */
import { NextResponse } from "next/server";
import { listAccessEvents } from "@/lib/events";
import type { RiskBand } from "@/lib/users";

export const dynamic = "force-dynamic";

export async function GET(request: Request) {
  const { searchParams } = new URL(request.url);
  const parsed = Number(searchParams.get("limit"));

  try {
    const body = await listAccessEvents({
      limit: Number.isFinite(parsed) && parsed > 0 ? Math.floor(parsed) : 12,
      risk: searchParams.get("risk") as RiskBand | "all" | null,
      userId: searchParams.get("userId")?.trim(),
    });
    return NextResponse.json(body);
  } catch (err) {
    console.error("[/api/events] error", err);
    return NextResponse.json(
      { detail: "No se pudieron leer los accesos. ¿Está Postgres arriba y migrado?" },
      { status: 503 },
    );
  }
}
