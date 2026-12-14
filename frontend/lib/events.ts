import type { Prisma, LoginEvent as LoginEventRow } from "@prisma/client";
import { cached } from "@/lib/cache";
import { prisma } from "@/lib/prisma";
import { riskRange, type RiskBand } from "@/lib/users";
import type { AccessEvent, AccessEventsResult } from "@/lib/api";

const SPAN_TTL_MS = 60_000;

/** Fila Prisma → contrato que consume la consola. La fecha viaja en ISO. */
export function serializeEvent(e: LoginEventRow): AccessEvent {
  return {
    id: e.id,
    user_id: e.userId,
    time: e.time.toISOString(),
    country: e.country,
    device: e.device,
    success: e.success,
    risk: e.risk,
  };
}

/** Volumen y rango temporal del dataset. Barre las 209 959 filas y solo cambia al resembrar. */
function eventsSpan(): Promise<AccessEventsResult["stats"]> {
  return cached("events:span", SPAN_TTL_MS, async () => {
    const span = await prisma.loginEvent.aggregate({
      _count: true,
      _min: { time: true },
      _max: { time: true },
    });
    return {
      total: span._count,
      from: span._min.time?.toISOString() ?? null,
      to: span._max.time?.toISOString() ?? null,
    };
  });
}

export interface ListAccessEventsParams {
  limit?: number;
  risk?: RiskBand | "all" | null;
  userId?: string;
}

export async function listAccessEvents(
  params: ListAccessEventsParams = {},
): Promise<AccessEventsResult> {
  const limit = Math.min(100, Math.max(1, Math.floor(params.limit ?? 12)));

  const where: Prisma.LoginEventWhereInput = {};
  const range = await riskRange(params.risk);
  if (range) where.risk = range;
  if (params.userId) where.userId = params.userId;

  const [rows, stats] = await Promise.all([
    prisma.loginEvent.findMany({ where, orderBy: { time: "desc" }, take: limit }),
    eventsSpan(),
  ]);

  return { events: rows.map(serializeEvent), stats };
}
