import { PrismaClient } from "@prisma/client";
import { createReadStream, existsSync, readFileSync } from "node:fs";
import { createInterface } from "node:readline";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO = path.resolve(__dirname, "../..");
const JSONL =
  process.env.USERS_JSONL ??
  path.join(REPO, "research", "data", "processed", "users_dataset.jsonl");

const PILOT_CSV =
  process.env.SURVEY_PILOT_CSV ??
  path.join(REPO, "research", "docs", "experiments", "2026-09-26-encuesta-piloto-simulado.csv");

const BATCH = 2000;
const prisma = new PrismaClient();

function toRow(p) {
  return {
    userId: String(p.user_id),
    nLogins: p.n_logins,
    countries: p.countries ?? [],
    homeCountry: p.home_country ?? null,
    nCountries: p.n_countries,
    devices: p.devices ?? [],
    failedRate: p.failed_rate,
    attackIpRate: p.attack_ip_rate,
    isAto: Boolean(p.is_ato),
    avgRttMs: p.avg_rtt_ms ?? null,
    riskMax: p.risk_max,
    riskMean: p.risk_mean,
    recent: p.recent ?? [],
    shap: p.shap ?? null,
  };
}

async function flush(batch) {
  if (batch.length === 0) return 0;
  const res = await prisma.user.createMany({ data: batch, skipDuplicates: true });
  return res.count;
}

async function main() {
  if (!existsSync(JSONL)) {
    console.error(`[seed] no existe el JSONL: ${JSONL}`);
    console.error("[seed] genera primero: python research/ml/export_users_dataset.py --csv ...");
    process.exit(1);
  }

  console.log(`[seed] origen: ${JSONL}`);
  const deleted = await prisma.user.deleteMany();
  console.log(`[seed] tabla users reiniciada (${deleted.count} filas eliminadas)`);

  const rl = createInterface({
    input: createReadStream(JSONL, { encoding: "utf-8" }),
    crlfDelay: Infinity,
  });

  let batch = [];
  let total = 0;
  for await (const line of rl) {
    const trimmed = line.trim();
    if (!trimmed) continue;
    batch.push(toRow(JSON.parse(trimmed)));
    if (batch.length >= BATCH) {
      total += await flush(batch);
      batch = [];
      process.stdout.write(`\r[seed] insertados ${total.toLocaleString()}…`);
    }
  }
  total += await flush(batch);
  process.stdout.write(`\r[seed] insertados ${total.toLocaleString()}\n`);

  const count = await prisma.user.count();
  console.log(`[seed] tabla users tiene ahora ${count.toLocaleString()} filas`);

  // `login_events` cuelga de users con ON DELETE CASCADE, así que el deleteMany de
  // arriba la vació. Se rehidrata desde el mismo JSONB recién sembrado.
  const events = await prisma.$executeRawUnsafe(`
    INSERT INTO "login_events" ("user_id", "time", "country", "device", "success", "risk")
    SELECT u."user_id",
           (e->>'time')::timestamp,
           NULLIF(e->>'country', ''),
           NULLIF(e->>'device', ''),
           COALESCE((e->>'success')::boolean, false),
           COALESCE((e->>'risk')::double precision, 0)
    FROM "users" u
    CROSS JOIN LATERAL jsonb_array_elements(u."recent") AS e
    WHERE e->>'time' ~ '^\\d{4}-\\d{2}-\\d{2}'
      AND e->>'risk' IS NOT NULL
  `);
  console.log(`[seed] tabla login_events rehidratada (${events.toLocaleString()} accesos)`);

  await seedSurveyPilot();
}

/** CSV con comillas dobles: las respuestas abiertas llevan comas. */
function parseCsv(text) {
  const rows = [];
  let row = [];
  let cell = "";
  let quoted = false;
  for (let i = 0; i < text.length; i += 1) {
    const ch = text[i];
    if (quoted) {
      if (ch === '"' && text[i + 1] === '"') {
        cell += '"';
        i += 1;
      } else if (ch === '"') quoted = false;
      else cell += ch;
    } else if (ch === '"') quoted = true;
    else if (ch === ",") {
      row.push(cell);
      cell = "";
    } else if (ch === "\n" || ch === "\r") {
      if (ch === "\r" && text[i + 1] === "\n") i += 1;
      row.push(cell);
      cell = "";
      if (row.some((c) => c !== "")) rows.push(row);
      row = [];
    } else cell += ch;
  }
  if (cell || row.length) rows.push([...row, cell]);
  const [header, ...body] = rows;
  return body.map((r) => Object.fromEntries(header.map((h, j) => [h, r[j] ?? ""])));
}

/** Piloto simulado del cuestionario: se reemplaza entero y nunca toca las respuestas reales. */
async function seedSurveyPilot() {
  if (!existsSync(PILOT_CSV)) {
    console.log(`[seed] sin CSV del piloto (${PILOT_CSV}): se omite`);
    return;
  }
  const rows = parseCsv(readFileSync(PILOT_CSV, "utf-8"));
  await prisma.surveyResponse.deleteMany({ where: { simulated: true } });
  const data = rows.map((r) => ({
    respondent: r.respondent,
    simulated: true,
    ...Object.fromEntries(
      Array.from({ length: 19 }, (_, i) => [`q${i + 1}`, Number(r[`q${i + 1}`])]),
    ),
    open1: r.open1 || null,
    open2: r.open2 || null,
    open3: r.open3 || null,
  }));
  const res = await prisma.surveyResponse.createMany({ data });
  console.log(`[seed] piloto simulado de la encuesta: ${res.count} respuestas (simulated = true)`);
}

main()
  .catch((e) => {
    console.error(e);
    process.exit(1);
  })
  .finally(async () => {
    await prisma.$disconnect();
  });
