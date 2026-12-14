-- País habitual del usuario (modal); el resto de countries son accesos desde otros países.
ALTER TABLE "users" ADD COLUMN "home_country" TEXT;
