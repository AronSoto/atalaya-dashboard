-- `action` puede ser NULL mientras el reporte está «En análisis» (aún sin acción del analista).
ALTER TABLE "reports" ALTER COLUMN "action" DROP NOT NULL;
-- El estado por defecto pasa a «investigating» (en análisis); se quita el estado «open».
ALTER TABLE "reports" ALTER COLUMN "status" SET DEFAULT 'investigating';
