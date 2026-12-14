-- CreateTable
CREATE TABLE "survey_responses" (
    "id" TEXT NOT NULL,
    "respondent" TEXT NOT NULL,
    "q1" INTEGER NOT NULL,
    "q2" INTEGER NOT NULL,
    "q3" INTEGER NOT NULL,
    "q4" INTEGER NOT NULL,
    "q5" INTEGER NOT NULL,
    "q6" INTEGER NOT NULL,
    "q7" INTEGER NOT NULL,
    "q8" INTEGER NOT NULL,
    "q9" INTEGER NOT NULL,
    "q10" INTEGER NOT NULL,
    "q11" INTEGER NOT NULL,
    "q12" INTEGER NOT NULL,
    "q13" INTEGER NOT NULL,
    "q14" INTEGER NOT NULL,
    "q15" INTEGER NOT NULL,
    "q16" INTEGER NOT NULL,
    "q17" INTEGER NOT NULL,
    "q18" INTEGER NOT NULL,
    "q19" INTEGER NOT NULL,
    "open1" TEXT,
    "open2" TEXT,
    "open3" TEXT,
    "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "survey_responses_pkey" PRIMARY KEY ("id")
);

-- CreateIndex
CREATE INDEX "survey_responses_created_at_idx" ON "survey_responses"("created_at");
