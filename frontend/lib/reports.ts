/** Lógica compartida del store de reportes (Postgres vía Prisma, lado servidor).
 *
 * Ciclo de vida: «investigating» (En análisis, creado al iniciar el análisis, sin acción) →
 * «resolved» (Resuelto, cuando el analista elige una acción).
 */
import type { Prisma, Report } from "@prisma/client";
import { prisma } from "@/lib/prisma";
import { likeLiteral } from "@/lib/utils";
import type {
  Decision,
  ReportAction,
  ReportDTO,
  ReportsList,
  ReportStats,
  ReportStatus,
  UserShap,
} from "@/lib/api";

export const REPORT_ACTIONS: ReportAction[] = ["notify", "partial", "total", "false_positive"];
export const REPORT_STATUSES: ReportStatus[] = ["open", "investigating", "resolved"];

export function isReportAction(v: unknown): v is ReportAction {
  return typeof v === "string" && (REPORT_ACTIONS as string[]).includes(v);
}

export function isReportStatus(v: unknown): v is ReportStatus {
  return typeof v === "string" && (REPORT_STATUSES as string[]).includes(v);
}

export function isDecision(v: unknown): v is Decision {
  return v === "allow" || v === "step_up" || v === "block";
}

export function serializeReport(r: Report): ReportDTO {
  return {
    id: r.id,
    code: r.code ?? `ATO-${3000 + r.id}`,
    userId: r.userId,
    riskScore: r.riskScore,
    decision: r.decision as Decision,
    action: (r.action as ReportAction | null) ?? null,
    status: r.status as ReportStatus,
    reason: r.reason,
    shap: (r.shap as unknown as UserShap | null) ?? null,
    country: r.country,
    notes: r.notes,
    createdAt: r.createdAt.toISOString(),
    updatedAt: r.updatedAt.toISOString(),
    resolvedAt: r.resolvedAt ? r.resolvedAt.toISOString() : null,
  };
}

export interface ListReportsParams {
  status?: ReportStatus | "all" | null;
  userId?: string | null;
  q?: string;
  page?: number;
  pageSize?: number;
}

/** Cola de reportes. La comparten el Route Handler y el Server Component. */
export async function listReports(params: ListReportsParams = {}): Promise<ReportsList> {
  const page = Math.max(1, Math.floor(params.page ?? 1));
  const pageSize = Math.min(100, Math.max(1, Math.floor(params.pageSize ?? 20)));

  const where: Prisma.ReportWhereInput = {};
  if (params.status && params.status !== "all" && isReportStatus(params.status)) {
    where.status = params.status;
  }
  if (params.userId) where.userId = params.userId; // exacta: reanudar el reporte de un usuario
  if (params.q) {
    const q = likeLiteral(params.q);
    where.OR = [
      { code: { contains: q, mode: "insensitive" } },
      { userId: { contains: q, mode: "insensitive" } },
    ];
  }

  const [count, rows, stats] = await Promise.all([
    prisma.report.count({ where }),
    prisma.report.findMany({
      where,
      orderBy: [{ createdAt: "desc" }],
      skip: (page - 1) * pageSize,
      take: pageSize,
    }),
    reportStats(),
  ]);

  return {
    count,
    page,
    pageSize,
    totalPages: Math.max(1, Math.ceil(count / pageSize)),
    reports: rows.map(serializeReport),
    stats,
  };
}

/** Sin memo: cambian al resolver un caso. */
export async function reportStats(): Promise<ReportStats> {
  const [total, open, investigating, resolved] = await prisma.$transaction([
    prisma.report.count(),
    prisma.report.count({ where: { status: "open" } }),
    prisma.report.count({ where: { status: "investigating" } }),
    prisma.report.count({ where: { status: "resolved" } }),
  ]);
  return { total, open, investigating, resolved };
}
