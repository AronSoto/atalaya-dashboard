/** Pruebas de los Route Handlers de Next: la persistencia PostgreSQL que la tesis promete.
 *
 *  Prisma se sustituye por un doble en memoria; lo que se ejerce aquí es el contrato HTTP
 *  (validación, códigos de estado, forma de la respuesta), no el motor de base de datos.
 */
import { beforeEach, describe, expect, it, vi } from "vitest";

interface UserRow {
  userId: string;
  nLogins: number;
  countries: string[];
  homeCountry: string | null;
  nCountries: number;
  devices: string[];
  failedRate: number;
  attackIpRate: number;
  isAto: boolean;
  avgRttMs: number | null;
  riskMax: number;
  riskMean: number;
  recent: unknown[];
  shap: unknown;
}

interface ReportRow {
  id: number;
  code: string | null;
  userId: string;
  riskScore: number;
  decision: string;
  action: string | null;
  status: string;
  reason: string | null;
  country: string | null;
  notes: string | null;
  createdAt: Date;
  updatedAt: Date;
  resolvedAt: Date | null;
}

const users: UserRow[] = [];
const reports: ReportRow[] = [];

function makeUser(over: Partial<UserRow> = {}): UserRow {
  return {
    userId: "u-1",
    nLogins: 10,
    countries: ["PE"],
    homeCountry: "PE",
    nCountries: 1,
    devices: ["mobile"],
    failedRate: 0.1,
    attackIpRate: 0,
    isAto: false,
    avgRttMs: 50,
    riskMax: 0.2,
    riskMean: 0.1,
    recent: [],
    shap: null,
    ...over,
  };
}

vi.mock("@/lib/prisma", () => {
  const user = {
    count: vi.fn(async ({ where }: { where?: { isAto?: boolean } } = {}) =>
      where?.isAto ? users.filter((u) => u.isAto).length : users.length,
    ),
    findMany: vi.fn(async () => users),
    findUnique: vi.fn(
      async ({ where }: { where: { userId: string } }) =>
        users.find((u) => u.userId === where.userId) ?? null,
    ),
    aggregate: vi.fn(async () => ({
      _sum: { nLogins: users.reduce((a, u) => a + u.nLogins, 0) },
      _avg: { riskMean: users.reduce((a, u) => a + u.riskMean, 0) / (users.length || 1) },
      _count: users.length,
    })),
  };
  const report = {
    count: vi.fn(async ({ where }: { where?: { status?: string } } = {}) =>
      where?.status ? reports.filter((r) => r.status === where.status).length : reports.length,
    ),
    findMany: vi.fn(async ({ where }: { where?: { status?: string } } = {}) =>
      where?.status ? reports.filter((r) => r.status === where.status) : reports,
    ),
    findUnique: vi.fn(
      async ({ where }: { where: { userId?: string; id?: number } }) =>
        reports.find((r) => (where.id != null ? r.id === where.id : r.userId === where.userId)) ??
        null,
    ),
    create: vi.fn(async ({ data }: { data: Partial<ReportRow> }) => {
      const row: ReportRow = {
        id: reports.length + 1,
        code: null,
        userId: "",
        riskScore: 0,
        decision: "allow",
        action: null,
        status: "investigating",
        reason: null,
        country: null,
        notes: null,
        createdAt: new Date(),
        updatedAt: new Date(),
        resolvedAt: null,
        ...data,
      };
      reports.push(row);
      return row;
    }),
    update: vi.fn(async ({ where, data }: { where: { id: number }; data: Partial<ReportRow> }) => {
      const row = reports.find((r) => r.id === where.id)!;
      Object.assign(row, data);
      return row;
    }),
  };
  return {
    prisma: {
      user,
      report,
      $transaction: (ops: Promise<unknown>[]) => Promise.all(ops),
    },
  };
});

const usersRoute = await import("@/app/api/users/route");
const reportsRoute = await import("@/app/api/reports/route");
const reportRoute = await import("@/app/api/reports/[id]/route");

beforeEach(() => {
  users.length = 0;
  reports.length = 0;
});

function req(url: string, init?: RequestInit) {
  return new Request(`http://localhost${url}`, init);
}

describe("GET /api/users", () => {
  it("devuelve la página y los agregados para los KPI", async () => {
    users.push(makeUser({ userId: "u-1", nLogins: 4, riskMean: 0.2 }));
    users.push(makeUser({ userId: "u-2", nLogins: 6, riskMean: 0.4, isAto: true }));

    const body = await (await usersRoute.GET(req("/api/users"))).json();

    expect(body.users).toHaveLength(2);
    expect(body.page).toBe(1);
    expect(body.stats).toEqual({
      users: 2,
      events: 10,
      avgRisk: expect.closeTo(0.3, 6),
      ato: 1,
    });
  });

  it("acota el pageSize a 100", async () => {
    const body = await (await usersRoute.GET(req("/api/users?pageSize=5000"))).json();
    expect(body.pageSize).toBe(100);
  });

  it("responde 503 si la base no está disponible", async () => {
    const { prisma } = await import("@/lib/prisma");
    vi.mocked(prisma.user.findMany).mockRejectedValueOnce(new Error("db down"));

    const res = await usersRoute.GET(req("/api/users"));
    expect(res.status).toBe(503);
    await expect(res.json()).resolves.toHaveProperty("detail");
  });
});

describe("POST /api/reports", () => {
  const payload = { userId: "u-9", riskScore: 0.82, decision: "block" };

  it("crea un reporte en análisis y le sella un código", async () => {
    const res = await reportsRoute.POST(
      req("/api/reports", { method: "POST", body: JSON.stringify(payload) }),
    );
    expect(res.status).toBe(201);
    const body = await res.json();
    expect(body.status).toBe("investigating");
    expect(body.code).toBe("ATO-3001");
    expect(body.action).toBeNull();
  });

  it("marca resuelto cuando llega una acción del analista", async () => {
    const res = await reportsRoute.POST(
      req("/api/reports", {
        method: "POST",
        body: JSON.stringify({ ...payload, action: "total" }),
      }),
    );
    const body = await res.json();
    expect(body.status).toBe("resolved");
    expect(body.resolvedAt).not.toBeNull();
  });

  it("es idempotente por usuario: no duplica el reporte", async () => {
    await reportsRoute.POST(req("/api/reports", { method: "POST", body: JSON.stringify(payload) }));
    const res = await reportsRoute.POST(
      req("/api/reports", { method: "POST", body: JSON.stringify(payload) }),
    );
    expect(res.status).toBe(200);
    expect(reports).toHaveLength(1);
  });

  it("rechaza una decisión inválida", async () => {
    const res = await reportsRoute.POST(
      req("/api/reports", {
        method: "POST",
        body: JSON.stringify({ ...payload, decision: "quemar-la-cuenta" }),
      }),
    );
    expect(res.status).toBe(400);
    expect(reports).toHaveLength(0);
  });

  it("rechaza un riskScore no numérico", async () => {
    const res = await reportsRoute.POST(
      req("/api/reports", {
        method: "POST",
        body: JSON.stringify({ ...payload, riskScore: "alto" }),
      }),
    );
    expect(res.status).toBe(400);
  });

  it("rechaza JSON malformado", async () => {
    const res = await reportsRoute.POST(req("/api/reports", { method: "POST", body: "{no-json" }));
    expect(res.status).toBe(400);
  });
});

describe("PATCH /api/reports/{id}", () => {
  async function crear(action?: string) {
    const res = await reportsRoute.POST(
      req("/api/reports", {
        method: "POST",
        body: JSON.stringify({ userId: "u-7", riskScore: 0.9, decision: "block", action }),
      }),
    );
    return res.json();
  }

  function patch(id: number, body: unknown) {
    return reportRoute.PATCH(
      req(`/api/reports/${id}`, { method: "PATCH", body: JSON.stringify(body) }),
      { params: Promise.resolve({ id: String(id) }) },
    );
  }

  it("una acción resuelve el reporte y le sella la fecha", async () => {
    const created = await crear();
    const body = await (await patch(created.id, { action: "total" })).json();
    expect(body.status).toBe("resolved");
    expect(body.action).toBe("total");
    expect(body.resolvedAt).not.toBeNull();
  });

  it("reabrir borra la acción, no solo el estado", async () => {
    const created = await crear("total");
    const body = await (await patch(created.id, { status: "investigating" })).json();
    expect(body.status).toBe("investigating");
    expect(body.resolvedAt).toBeNull();
    // El bug: quedaba «En análisis» anunciando una acción que ya no estaba tomada.
    expect(body.action).toBeNull();
  });

  it("responde 404 si el reporte no existe", async () => {
    expect((await patch(9999, { status: "investigating" })).status).toBe(404);
  });
});

describe("GET /api/reports", () => {
  it("devuelve la cola con sus estadísticas por estado", async () => {
    await reportsRoute.POST(
      req("/api/reports", {
        method: "POST",
        body: JSON.stringify({ userId: "u-1", riskScore: 0.9, decision: "block" }),
      }),
    );
    await reportsRoute.POST(
      req("/api/reports", {
        method: "POST",
        body: JSON.stringify({
          userId: "u-2",
          riskScore: 0.5,
          decision: "step_up",
          action: "notify",
        }),
      }),
    );

    const body = await (await reportsRoute.GET(req("/api/reports"))).json();
    expect(body.stats.total).toBe(2);
    expect(body.stats.investigating).toBe(1);
    expect(body.stats.resolved).toBe(1);
  });
});
