-- SHAP del login de mayor riesgo por usuario (coherente con risk_max). Nullable.
ALTER TABLE "users" ADD COLUMN "shap" JSONB;
