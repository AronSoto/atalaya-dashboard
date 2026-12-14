-- Un único reporte por cuenta (user_id).
-- 1) Deduplicar: conservar el reporte más reciente (mayor id) por user_id, borrar el resto.
DELETE FROM "reports" a USING "reports" b
WHERE a."user_id" = b."user_id" AND a."id" < b."id";

-- 2) Reemplazar el índice no-único por uno único.
DROP INDEX IF EXISTS "reports_user_id_idx";
CREATE UNIQUE INDEX "reports_user_id_key" ON "reports"("user_id");
