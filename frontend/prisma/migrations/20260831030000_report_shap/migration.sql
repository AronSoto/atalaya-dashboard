-- Las contribuciones SHAP del acceso que originó el caso, guardadas con el reporte.
-- Nullable a propósito: los reportes anteriores a esta migración no las tienen y la
-- consola lo dice en vez de inventarlas.
ALTER TABLE "reports" ADD COLUMN "shap" JSONB;
