/** Store de reportes — Postgres (Prisma).
 *
 *   POST /api/reports   crea un reporte desde la máquina de estados (acción del analista).
 *   GET  /api/reports   cola de Reportes: filtro por estado, búsqueda, paginación + stats.
 */
import { NextResponse } from "next/server";
import type { Prisma } from "@prisma/client";
import { prisma } from "@/lib/prisma";
import {
  isDecision,
  isReportAction,
  listReports,
  serializeReport,
  type ListReportsParams,
} from "@/lib/reports";

export const dynamic = "force-dynamic";

function intParam(value: string | null, fallback: number): number {
  const n = Number(value);
  return Number.isFinite(n) && n > 0 ? Math.floor(n) : fallback;
}

export async function POST(request: Request) {
  let body: Record<string, unknown>;
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ detail: "JSON inválido" }, { status: 400 });
  }

  const { userId, riskScore, decision, action, reason, country, notes, shap } = body;

  if (typeof userId !== "string" || !userId.trim()) {
    return NextResponse.json({ detail: "userId requerido" }, { status: 400 });
  }
  if (
    typeof riskScore !== "number" ||
    !Number.isFinite(riskScore) ||
    riskScore < 0 ||
    riskScore > 1
  ) {
    return NextResponse.json(
      { detail: "riskScore numérico entre 0 y 1 requerido" },
      { status: 400 },
    );
  }
  if (!isDecision(decision)) {
    return NextResponse.json({ detail: "decision inválida" }, { status: 400 });
  }
  // action es OPCIONAL: ausente => «En análisis»; presente => «Resuelto».
  if (action !== undefined && action !== null && !isReportAction(action)) {
    return NextResponse.json({ detail: "action inválida" }, { status: 400 });
  }

  const hasAction = isReportAction(action);
  const status = hasAction ? "resolved" : "investigating";

  try {
    // Idempotente por cuenta: si ya hay un reporte para este userId, se reanuda (no se duplica).
    const existing = await prisma.report.findUnique({ where: { userId } });
    if (existing) {
      return NextResponse.json(serializeReport(existing), { status: 200 });
    }

    // Se crea y luego se sella el code legible derivado del id (único y estable).
    const created = await prisma.report.create({
      data: {
        userId,
        riskScore,
        decision,
        action: hasAction ? action : null,
        status,
        reason: typeof reason === "string" ? reason : null,
        country: typeof country === "string" ? country : null,
        notes: typeof notes === "string" ? notes : null,
        shap: shap && typeof shap === "object" ? (shap as Prisma.InputJsonValue) : undefined,
        resolvedAt: hasAction ? new Date() : null,
      },
    });
    const sealed = await prisma.report.update({
      where: { id: created.id },
      data: { code: `ATO-${3000 + created.id}` },
    });
    return NextResponse.json(serializeReport(sealed), { status: 201 });
  } catch (err) {
    // Carrera: otro request creó el reporte primero (violación de unicidad) → devolvemos el existente.
    if (err && typeof err === "object" && "code" in err && err.code === "P2002") {
      const existing = await prisma.report.findUnique({ where: { userId } });
      if (existing) return NextResponse.json(serializeReport(existing), { status: 200 });
    }
    console.error("[POST /api/reports] error", err);
    return NextResponse.json({ detail: "No se pudo crear el reporte." }, { status: 503 });
  }
}

export async function GET(request: Request) {
  const { searchParams } = new URL(request.url);

  try {
    const body = await listReports({
      status: searchParams.get("status") as ListReportsParams["status"],
      userId: searchParams.get("userId"),
      q: searchParams.get("q")?.trim(),
      page: intParam(searchParams.get("page"), 1),
      pageSize: intParam(searchParams.get("pageSize"), 20),
    });
    return NextResponse.json(body);
  } catch (err) {
    console.error("[GET /api/reports] error", err);
    return NextResponse.json(
      { detail: "No se pudo consultar la cola de reportes." },
      { status: 503 },
    );
  }
}
