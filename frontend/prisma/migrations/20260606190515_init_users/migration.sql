-- CreateTable
CREATE TABLE "users" (
    "id" SERIAL NOT NULL,
    "user_id" TEXT NOT NULL,
    "n_logins" INTEGER NOT NULL,
    "countries" TEXT[],
    "n_countries" INTEGER NOT NULL,
    "devices" TEXT[],
    "failed_rate" DOUBLE PRECISION NOT NULL,
    "attack_ip_rate" DOUBLE PRECISION NOT NULL,
    "is_ato" BOOLEAN NOT NULL,
    "avg_rtt_ms" DOUBLE PRECISION,
    "risk_max" DOUBLE PRECISION NOT NULL,
    "risk_mean" DOUBLE PRECISION NOT NULL,
    "recent" JSONB NOT NULL,
    "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "users_pkey" PRIMARY KEY ("id")
);

-- CreateIndex
CREATE UNIQUE INDEX "users_user_id_key" ON "users"("user_id");

-- CreateIndex
CREATE INDEX "users_risk_max_idx" ON "users"("risk_max");

-- CreateIndex
CREATE INDEX "users_is_ato_idx" ON "users"("is_ato");
