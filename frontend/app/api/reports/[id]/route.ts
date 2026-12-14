/** PATCH /api/reports/{id} — actualiza la acción y/o el estado de un reporte (404 si no existe). */
import { NextResponse } from "next/server";
import type { Prisma } from "@prisma/client";
import { prisma } from "@/lib/prisma";
import { isReportAction, isReportStatus, serializeReport } from "@/lib/reports";

export const dynamic = "force-dynamic";

export async function PATCH(request: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const reportId = Number(id);
  if (!Number.isInteger(reportId)) {
    return NextResponse.json({ detail: "id inválido" }, { status: 400 });
  }

  let body: Record<string, unknown>;
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ detail: "JSON inválido" }, { status: 400 });
  }

  const { action, status } = body;
  if (action !== undefined && !isReportAction(action)) {
    return NextResponse.json({ detail: "action inválida" }, { status: 400 });
  }
  if (status !== undefined && !isReportStatus(status)) {
    return NextResponse.json({ detail: "status inválido" }, { status: 400 });
  }

  try {
    const existing = await prisma.report.findUnique({ where: { id: reportId } });
    if (!existing) {
      return NextResponse.json({ detail: "Reporte no encontrado" }, { status: 404 });
    }

    const data: Prisma.ReportUpdateInput = {};
    let nextStatus = existing.status;
    if (isReportAction(action)) {
      data.action = action;
      nextStatus = "resolved"; // elegir una acción resuelve el reporte
    }
    if (isReportStatus(status)) {
      nextStatus = status; // un status explícito tiene prioridad (p. ej. reabrir → investigating)
    }
    data.status = nextStatus;
    // Al reabrir se borra la acción: si no, el reporte queda «En análisis» anunciando
    // una decisión que ya no está tomada, y la cola la muestra en su columna.
    if (nextStatus !== "resolved" && !isReportAction(action)) data.action = null;
    if (nextStatus === "resolved" && !existing.resolvedAt) data.resolvedAt = new Date();
    if (nextStatus !== "resolved" && existing.resolvedAt) data.resolvedAt = null;

    const updated = await prisma.report.update({ where: { id: reportId }, data });
    return NextResponse.json(serializeReport(updated));
  } catch (err) {
    console.error("[PATCH /api/reports/:id] error", err);
    return NextResponse.json({ detail: "No se pudo actualizar el reporte." }, { status: 503 });
  }
}
