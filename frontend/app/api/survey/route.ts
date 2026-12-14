/** Cuestionario de satisfacción del Anexo 2 — fuente del ISA (D6).
 *
 *   POST /api/survey              registra una respuesta real (19 ítems Likert + 3 abiertas).
 *   GET  /api/survey              { n, isa, porDimension, alfaCronbach, pilot }; el piloto va aparte.
 *   GET  /api/survey?format=csv   respuestas crudas; `source=real|simulated|all` (real por defecto).
 */
import { NextResponse } from "next/server";
import { prisma } from "@/lib/prisma";
import { ITEM_KEYS, MAX_SCORE, N_ITEMS, summarize, type ItemKey } from "@/lib/survey";

export const dynamic = "force-dynamic";

const OPEN_KEYS = ["open1", "open2", "open3"] as const;

function readItems(body: Record<string, unknown>): number[] | { error: string } {
  const values: number[] = [];
  for (const key of ITEM_KEYS) {
    const raw = body[key];
    if (!Number.isInteger(raw)) {
      return { error: `El ítem ${key} es obligatorio y debe ser un entero.` };
    }
    const n = raw as number;
    if (n < 1 || n > MAX_SCORE) {
      return { error: `El ítem ${key} debe estar entre 1 y ${MAX_SCORE}.` };
    }
    values.push(n);
  }
  return values;
}

function readOpen(body: Record<string, unknown>, key: string): string | null {
  const raw = body[key];
  if (typeof raw !== "string") return null;
  const trimmed = raw.trim();
  return trimmed ? trimmed.slice(0, 4000) : null;
}

export async function POST(request: Request) {
  let body: Record<string, unknown>;
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ detail: "JSON inválido" }, { status: 400 });
  }

  const items = readItems(body);
  if (!Array.isArray(items)) {
    return NextResponse.json({ detail: items.error }, { status: 400 });
  }

  const respondent = typeof body.respondent === "string" ? body.respondent.trim() : "";
  if (!respondent) {
    return NextResponse.json(
      { detail: "respondent requerido (identificador correlativo)." },
      { status: 400 },
    );
  }

  const data = Object.fromEntries(ITEM_KEYS.map((k, i) => [k, items[i]])) as Record<
    ItemKey,
    number
  >;

  try {
    // Un identificador repetido contaría dos veces a una persona en el ISA y el alfa.
    const repeated = await prisma.surveyResponse.findFirst({
      where: { respondent: respondent.slice(0, 120), simulated: false },
      select: { id: true },
    });
    if (repeated) {
      return NextResponse.json(
        { detail: `El identificador ${respondent} ya tiene una respuesta registrada.` },
        { status: 409 },
      );
    }
    const created = await prisma.surveyResponse.create({
      data: {
        respondent: respondent.slice(0, 120),
        ...data,
        open1: readOpen(body, "open1"),
        open2: readOpen(body, "open2"),
        open3: readOpen(body, "open3"),
      },
    });
    return NextResponse.json({ id: created.id, createdAt: created.createdAt }, { status: 201 });
  } catch (err) {
    console.error("[POST /api/survey] error", err);
    return NextResponse.json({ detail: "No se pudo registrar la respuesta." }, { status: 503 });
  }
}

export async function GET(request: Request) {
  const params = new URL(request.url).searchParams;
  const format = params.get("format");

  try {
    const all = await prisma.surveyResponse.findMany({ orderBy: { createdAt: "asc" } });
    const real = all.filter((r) => !r.simulated);
    const pilot = all.filter((r) => r.simulated);

    if (format === "csv") {
      const source = params.get("source");
      const rows = source === "simulated" ? pilot : source === "all" ? all : real;
      const header = [
        "id",
        "respondent",
        "simulated",
        "created_at",
        ...ITEM_KEYS,
        ...OPEN_KEYS,
        "total",
        "isa_individual",
      ];
      const lines = rows.map((r) => {
        const items = ITEM_KEYS.map((k) => r[k]);
        const total = items.reduce((a, b) => a + b, 0);
        const cells = [
          r.id,
          r.respondent,
          r.simulated ? "true" : "false",
          r.createdAt.toISOString(),
          ...items,
          ...OPEN_KEYS.map((k) => r[k] ?? ""),
          total,
          ((total / (N_ITEMS * MAX_SCORE)) * 100).toFixed(2),
        ];
        return cells.map(csvCell).join(",");
      });
      return new NextResponse([header.join(","), ...lines].join("\n"), {
        headers: {
          "Content-Type": "text/csv; charset=utf-8",
          "Content-Disposition": 'attachment; filename="survey_responses.csv"',
        },
      });
    }

    const matrix = (rows: typeof all) => rows.map((r) => ITEM_KEYS.map((k) => r[k]));
    return NextResponse.json({ ...summarize(matrix(real)), pilot: summarize(matrix(pilot)) });
  } catch (err) {
    console.error("[GET /api/survey] error", err);
    return NextResponse.json({ detail: "No se pudo consultar la encuesta." }, { status: 503 });
  }
}

function csvCell(value: unknown): string {
  const text = String(value ?? "");
  return /[",\n]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
}
