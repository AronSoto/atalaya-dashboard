-- Piloto simulado del cuestionario: se guarda aparte del ISA oficial.
ALTER TABLE "survey_responses" ADD COLUMN "simulated" BOOLEAN NOT NULL DEFAULT false;
