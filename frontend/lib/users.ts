import type { Prisma, User } from "@prisma/client";
import { cached } from "@/lib/cache";
import { serverThresholds } from "@/lib/health-server";
import { prisma } from "@/lib/prisma";
import { likeLiteral } from "@/lib/utils";
import type { UserProfile, UsersList, UsersStats } from "@/lib/api";

export type RiskBand = "allow" | "step_up" | "block";

const BANDS: readonly string[] = ["allow", "step_up", "block"];

/** Banda con los umbrales de `/health`: el filtro no puede contradecir a la insignia. */
export async function riskRange(
  band: string | null | undefined,
): Promise<Prisma.FloatFilter | null> {
  if (!band || !BANDS.includes(band)) return null;
  const t = await serverThresholds();
  if (band === "allow") return { lt: t.step_up };
  if (band === "step_up") return { gte: t.step_up, lt: t.block };
  return { gte: t.block };
}

const STATS_TTL_MS = 60_000;

/** Mapea una fila Prisma (camelCase) al contrato snake_case que ya consume el frontend. */
export function serializeUser(u: User): UserProfile {
  return {
    user_id: u.userId,
    n_logins: u.nLogins,
    countries: u.countries,
    home_country: u.homeCountry,
    n_countries: u.nCountries,
    devices: u.devices,
    failed_rate: u.failedRate,
    attack_ip_rate: u.attackIpRate,
    is_ato: u.isAto,
    avg_rtt_ms: u.avgRttMs,
    risk_max: u.riskMax,
    risk_mean: u.riskMean,
    recent: (u.recent as unknown as UserProfile["recent"]) ?? [],
    shap: (u.shap as unknown as UserProfile["shap"]) ?? null,
  };
}

/** Agregados de TODA la tabla (no del filtro): alimentan los KPI. Memoizados: 50 000 filas. */
/** Fichas de varias cuentas de una vez, para no ir al servidor fila por fila. */
export async function getUsersByIds(userIds: string[]): Promise<UserProfile[]> {
  if (userIds.length === 0) return [];
  const rows = await prisma.user.findMany({ where: { userId: { in: userIds } } });
  return rows.map(serializeUser);
}

export function usersStats(): Promise<UsersStats> {
  return cached("users:stats", STATS_TTL_MS, async () => {
    const [totals, ato] = await prisma.$transaction([
      prisma.user.aggregate({ _sum: { nLogins: true }, _avg: { riskMean: true }, _count: true }),
      prisma.user.count({ where: { isAto: true } }),
    ]);
    return {
      users: totals._count,
      events: totals._sum.nLogins ?? 0,
      avgRisk: totals._avg.riskMean ?? 0,
      ato,
    };
  });
}

export interface ListUsersParams {
  q?: string;
  risk?: RiskBand | "all" | null;
  ato?: boolean;
  page?: number;
  pageSize?: number;
}

/** Página de cuentas. La comparten el Route Handler y el Server Component. */
export async function listUsers(params: ListUsersParams = {}): Promise<UsersList> {
  const page = Math.max(1, Math.floor(params.page ?? 1));
  const pageSize = Math.min(100, Math.max(1, Math.floor(params.pageSize ?? 25)));

  const where: Prisma.UserWhereInput = {};
  const range = await riskRange(params.risk);
  if (range) where.riskMax = range;
  if (params.ato) where.isAto = true;

  // Triage: ocultar solo a los usuarios con reporte RESUELTO (ya decididos). Los que están
  // «En análisis» siguen en la lista para resolverlos desde el detalle del usuario (más contexto).
  const reported = await prisma.report.findMany({
    where: { status: "resolved" },
    select: { userId: true },
  });
  const userIdFilter: Prisma.StringFilter = {};
  if (params.q) {
    userIdFilter.contains = likeLiteral(params.q);
    userIdFilter.mode = "insensitive";
  }
  if (reported.length) userIdFilter.notIn = reported.map((r) => r.userId);
  if (Object.keys(userIdFilter).length) where.userId = userIdFilter;

  const [count, rows, stats] = await Promise.all([
    prisma.user.count({ where }),
    prisma.user.findMany({
      where,
      // triage: mayor riesgo primero
      orderBy: [{ riskMax: "desc" }, { id: "desc" }],
      skip: (page - 1) * pageSize,
      take: pageSize,
    }),
    usersStats(),
  ]);

  return {
    count,
    page,
    pageSize,
    totalPages: Math.max(1, Math.ceil(count / pageSize)),
    users: rows.map(serializeUser),
    stats,
  };
}
