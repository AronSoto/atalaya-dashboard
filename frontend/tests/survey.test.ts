/** Pruebas del instrumento del Anexo 2: ISA, alfa de Cronbach y el Route Handler. */
import { beforeEach, describe, expect, it, vi } from "vitest";
import {
  DIMENSIONS,
  ITEM_KEYS,
  N_ITEMS,
  QUESTIONS,
  computeIsa,
  cronbachAlpha,
  statsByDimension,
  summarize,
} from "@/lib/survey";

const rows: Record<string, unknown>[] = [];

vi.mock("@/lib/prisma", () => ({
  prisma: {
    surveyResponse: {
      create: vi.fn(async ({ data }: { data: Record<string, unknown> }) => {
        const row = { id: `id-${rows.length + 1}`, createdAt: new Date("2026-08-15"), ...data };
        rows.push(row);
        return row;
      }),
      findMany: vi.fn(async () => rows),
      findFirst: vi.fn(
        async ({ where }: { where: { respondent: string; simulated: boolean } }) =>
          rows.find(
            (r) => r.respondent === where.respondent && Boolean(r.simulated) === where.simulated,
          ) ?? null,
      ),
    },
  },
}));

const { GET, POST } = await import("@/app/api/survey/route");

function answersOf(value: number) {
  return Object.fromEntries(ITEM_KEYS.map((k) => [k, value]));
}

function post(body: Record<string, unknown>) {
  return POST(
    new Request("http://localhost/api/survey", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  );
}

beforeEach(() => {
  rows.length = 0;
});

describe("instrumento", () => {
  it("tiene los 19 ítems del Anexo 2 y la agrupación de la matriz", () => {
    expect(QUESTIONS).toHaveLength(N_ITEMS);
    expect(DIMENSIONS.flatMap((d) => d.items)).toEqual(
      Array.from({ length: N_ITEMS }, (_, i) => i + 1),
    );
    expect(DIMENSIONS.map((d) => d.items.length)).toEqual([2, 3, 3, 2, 3, 6]);
  });
});

describe("ISA", () => {
  it("todo 5 da 100", () => {
    expect(computeIsa([Array(N_ITEMS).fill(5)])).toBe(100);
  });

  it("todo 1 da 20", () => {
    expect(computeIsa([Array(N_ITEMS).fill(1)])).toBe(20);
  });

  it("promedia sobre n = ítems × encuestados", () => {
    const isa = computeIsa([Array(N_ITEMS).fill(5), Array(N_ITEMS).fill(1)]);
    expect(isa).toBe(60);
  });
});

describe("alfa de Cronbach", () => {
  it("no está definido con una sola respuesta", () => {
    expect(cronbachAlpha([Array(N_ITEMS).fill(4)])).toBeNull();
  });

  it("es null si no hay varianza total", () => {
    expect(cronbachAlpha([Array(N_ITEMS).fill(3), Array(N_ITEMS).fill(3)])).toBeNull();
  });

  it("es alto cuando los ítems covarían", () => {
    const responses = [1, 2, 3, 4, 5].map((v) => Array(N_ITEMS).fill(v));
    const alpha = cronbachAlpha(responses);
    expect(alpha).not.toBeNull();
    expect(alpha!).toBeGreaterThan(0.7);
  });

  /** Paridad con research/ml/survey_stats.py::cronbach_alpha, que analiza la tesis.
   *  El mismo fixture y la misma constante están en research/tests/test_survey_stats.py:
   *  si una implementación se desvía, falla una de las dos suites. */
  it("coincide con el cálculo de Python sobre el mismo conjunto", () => {
    const responses = Array.from({ length: 12 }, (_, i) =>
      Array.from({ length: N_ITEMS }, (_, j) => Math.min(5, 2 + (i % 4) + (j % 2))),
    );
    expect(cronbachAlpha(responses)!).toBeCloseTo(0.9972278691554242, 12);
    expect(computeIsa(responses)).toBeCloseTo(77.10526315789473, 10);
  });
});

describe("estadísticos por dimensión", () => {
  it("promedia solo los ítems de cada dimensión", () => {
    const response = Array.from({ length: N_ITEMS }, (_, i) => (i < 2 ? 5 : 1));
    const stats = statsByDimension([response]);
    expect(stats.d1.media).toBe(5);
    expect(stats.d2.media).toBe(1);
    expect(stats.d6.n_items).toBe(6);
  });
});

describe("POST /api/survey", () => {
  it("registra una respuesta completa", async () => {
    const res = await post({ respondent: "ADM-01", ...answersOf(4) });
    expect(res.status).toBe(201);
    expect(rows).toHaveLength(1);
    expect(rows[0].q19).toBe(4);
  });

  it("rechaza si falta un ítem", async () => {
    const body: Record<string, unknown> = { respondent: "ADM-01", ...answersOf(4) };
    delete body.q7;
    const res = await post(body);
    expect(res.status).toBe(400);
    await expect(res.json()).resolves.toMatchObject({ detail: expect.stringContaining("q7") });
    expect(rows).toHaveLength(0);
  });

  it("rechaza un valor fuera de la escala 1-5", async () => {
    const res = await post({ respondent: "ADM-01", ...answersOf(4), q3: 7 });
    expect(res.status).toBe(400);
    expect(rows).toHaveLength(0);
  });

  it("exige el identificador correlativo", async () => {
    const res = await post({ respondent: "   ", ...answersOf(4) });
    expect(res.status).toBe(400);
  });

  it("rechaza un identificador que ya respondió", async () => {
    await post({ respondent: "EV-01", ...answersOf(4) });
    const res = await post({ respondent: "EV-01", ...answersOf(2) });
    expect(res.status).toBe(409);
    await expect(res.json()).resolves.toMatchObject({ detail: expect.stringContaining("EV-01") });
    expect(rows).toHaveLength(1);
  });
});

describe("GET /api/survey", () => {
  it("devuelve n, isa, porDimension y alfaCronbach", async () => {
    await post({ respondent: "ADM-01", ...answersOf(5) });
    await post({ respondent: "ADM-02", ...answersOf(1) });

    const body = await (await GET(new Request("http://localhost/api/survey"))).json();
    expect(body.n).toBe(2);
    expect(body.isa).toBeCloseTo(60, 6);
    expect(Object.keys(body.porDimension)).toEqual(["d1", "d2", "d3", "d4", "d5", "d6"]);
    expect(body.porDimension.d1.media).toBe(3);
    expect(body.alfaCronbach).not.toBeNull();
  });

  it("responde vacío sin respuestas", () => {
    expect(summarize([])).toEqual({ n: 0, isa: null, porDimension: null, alfaCronbach: null });
  });

  it("exporta CSV con una fila por respuesta", async () => {
    await post({ respondent: "ADM-01", ...answersOf(5), open1: "texto, con coma" });

    const res = await GET(new Request("http://localhost/api/survey?format=csv"));
    expect(res.headers.get("Content-Type")).toContain("text/csv");
    const lines = (await res.text()).trim().split("\n");
    expect(lines).toHaveLength(2);
    expect(lines[0]).toContain("q19");
    expect(lines[1]).toContain('"texto, con coma"');
    expect(lines[1].endsWith("95,100.00")).toBe(true); // total 19×5 e ISA individual
  });

  it("separa el piloto simulado: no entra al ISA oficial", async () => {
    await post({ respondent: "ADM-01", ...answersOf(2) });
    rows.push({
      id: "sim-1",
      respondent: "SIM-01",
      simulated: true,
      createdAt: new Date("2026-09-26"),
      ...answersOf(5),
    });

    const body = await (await GET(new Request("http://localhost/api/survey"))).json();
    expect(body.n).toBe(1);
    expect(body.isa).toBeCloseTo(40, 6);
    expect(body.pilot.n).toBe(1);
    expect(body.pilot.isa).toBeCloseTo(100, 6);

    const csv = await (
      await GET(new Request("http://localhost/api/survey?format=csv&source=simulated"))
    ).text();
    const lines = csv.trim().split("\n");
    expect(lines).toHaveLength(2);
    expect(lines[1]).toContain("SIM-01,true");
  });
});
