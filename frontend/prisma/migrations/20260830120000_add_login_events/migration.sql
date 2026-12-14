-- CreateTable
CREATE TABLE "login_events" (
    "id" SERIAL NOT NULL,
    "user_id" TEXT NOT NULL,
    "time" TIMESTAMP(3) NOT NULL,
    "country" TEXT,
    "device" TEXT,
    "success" BOOLEAN NOT NULL,
    "risk" DOUBLE PRECISION NOT NULL,

    CONSTRAINT "login_events_pkey" PRIMARY KEY ("id")
);

-- CreateIndex
CREATE INDEX "login_events_time_idx" ON "login_events"("time" DESC);
CREATE INDEX "login_events_user_id_idx" ON "login_events"("user_id");
CREATE INDEX "login_events_risk_idx" ON "login_events"("risk" DESC);

-- AddForeignKey
ALTER TABLE "login_events" ADD CONSTRAINT "login_events_user_id_fkey"
    FOREIGN KEY ("user_id") REFERENCES "users"("user_id") ON DELETE CASCADE ON UPDATE CASCADE;

-- Backfill desde el JSONB ya sembrado.
-- El filtro por patrón ISO descarta cualquier `time` que pandas haya serializado
-- como NaT o vacío: un cast fallido abortaría la migración entera.
INSERT INTO "login_events" ("user_id", "time", "country", "device", "success", "risk")
SELECT
    u."user_id",
    (e->>'time')::timestamp,
    NULLIF(e->>'country', ''),
    NULLIF(e->>'device', ''),
    COALESCE((e->>'success')::boolean, false),
    COALESCE((e->>'risk')::double precision, 0)
FROM "users" u
CROSS JOIN LATERAL jsonb_array_elements(u."recent") AS e
WHERE e->>'time' ~ '^\d{4}-\d{2}-\d{2}'
  AND e->>'risk' IS NOT NULL;
