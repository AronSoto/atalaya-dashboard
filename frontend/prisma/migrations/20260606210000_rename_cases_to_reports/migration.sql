-- Renombra la tabla `cases` -> `reports` (y la columna case_code -> code).
-- Se hace con ALTER ... RENAME para PRESERVAR los datos existentes.
ALTER TABLE "cases" RENAME TO "reports";
ALTER TABLE "reports" RENAME COLUMN "case_code" TO "code";
ALTER TABLE "reports" RENAME CONSTRAINT "cases_pkey" TO "reports_pkey";
ALTER INDEX "cases_case_code_key" RENAME TO "reports_code_key";
ALTER INDEX "cases_status_idx" RENAME TO "reports_status_idx";
ALTER INDEX "cases_created_at_idx" RENAME TO "reports_created_at_idx";
ALTER INDEX "cases_user_id_idx" RENAME TO "reports_user_id_idx";
