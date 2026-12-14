/** GET /api/users — búsqueda, banda de riesgo y scroll infinito. Consulta en `lib/users.ts`. */
import { NextResponse } from "next/server";
import { listUsers, type RiskBand } from "@/lib/users";

export const dynamic = "force-dynamic";

function intParam(value: string | null, fallback: number): number {
  const n = Number(value);
  return Number.isFinite(n) && n > 0 ? Math.floor(n) : fallback;
}

export async function GET(request: Request) {
  const { searchParams } = new URL(request.url);

  try {
    const body = await listUsers({
      q: searchParams.get("q")?.trim(),
      risk: searchParams.get("risk") as RiskBand | "all" | null,
      ato: searchParams.get("ato") === "true",
      page: intParam(searchParams.get("page"), 1),
      pageSize: intParam(searchParams.get("pageSize"), 25),
    });
    return NextResponse.json(body);
  } catch (err) {
    console.error("[/api/users] error", err);
    return NextResponse.json(
      { detail: "No se pudo consultar la base de datos. ¿Está Postgres arriba y sembrado?" },
      { status: 503 },
    );
  }
}
