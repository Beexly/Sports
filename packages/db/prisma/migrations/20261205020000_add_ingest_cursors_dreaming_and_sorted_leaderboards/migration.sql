-- GSE Agent Architecture & Workflow Upgrade Tables (WS1-WS3, strictly additive)
-- Zero mutations to existing tables. Every camelCase identifier is double-quoted.

-- CreateTable
CREATE TABLE IF NOT EXISTS "source_ingest_cursors" (
    "id" TEXT NOT NULL,
    "source" VARCHAR(96) NOT NULL,
    "entityId" VARCHAR(160) NOT NULL,
    "etag" TEXT,
    "lastModified" TEXT,
    "rawSha256" VARCHAR(64) NOT NULL,
    "sliceSha256" VARCHAR(64),
    "lastMaterialSha256" VARCHAR(64),
    "lastSliceJson" JSONB,
    "lastTier" VARCHAR(32) NOT NULL DEFAULT 'TIER_0_IDENTICAL',
    "hitCount" INTEGER NOT NULL DEFAULT 0,
    "checkedAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" TIMESTAMP(3) NOT NULL,

    CONSTRAINT "source_ingest_cursors_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE IF NOT EXISTS "slate_episodic_summaries" (
    "id" TEXT NOT NULL,
    "sport" VARCHAR(16) NOT NULL,
    "season" INTEGER NOT NULL,
    "week" INTEGER,
    "slateWindowKey" VARCHAR(96) NOT NULL,
    "sealedBaselineSha256" VARCHAR(64),
    "settledCount" INTEGER NOT NULL DEFAULT 0,
    "wins" INTEGER NOT NULL DEFAULT 0,
    "losses" INTEGER NOT NULL DEFAULT 0,
    "pushes" INTEGER NOT NULL DEFAULT 0,
    "brierScore" DOUBLE PRECISION,
    "eceScore" DOUBLE PRECISION,
    "clvMean" DOUBLE PRECISION,
    "calibrationMissesJson" JSONB NOT NULL,
    "injuryReallocationLessonsJson" JSONB NOT NULL,
    "venueWeatherAnomaliesJson" JSONB NOT NULL,
    "autopsyClassCountsJson" JSONB NOT NULL,
    "compactDigestText" TEXT NOT NULL,
    "sourceHash" VARCHAR(64) NOT NULL,
    "consolidatedAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" TIMESTAMP(3) NOT NULL,

    CONSTRAINT "slate_episodic_summaries_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE IF NOT EXISTS "leaderboard_sorted_entries" (
    "id" TEXT NOT NULL,
    "boardKey" VARCHAR(128) NOT NULL,
    "memberId" VARCHAR(160) NOT NULL,
    "score" DOUBLE PRECISION NOT NULL,
    "payloadJson" JSONB NOT NULL,
    "expiresAt" TIMESTAMP(3) NOT NULL,
    "updatedAt" TIMESTAMP(3) NOT NULL,

    CONSTRAINT "leaderboard_sorted_entries_pkey" PRIMARY KEY ("id")
);

-- CreateIndex
CREATE INDEX IF NOT EXISTS "source_ingest_cursors_source_checkedAt_idx" ON "source_ingest_cursors"("source", "checkedAt");

-- CreateIndex
CREATE UNIQUE INDEX IF NOT EXISTS "source_ingest_cursors_source_entityId_key" ON "source_ingest_cursors"("source", "entityId");

-- CreateIndex
CREATE INDEX IF NOT EXISTS "slate_episodic_summaries_sport_consolidatedAt_idx" ON "slate_episodic_summaries"("sport", "consolidatedAt");

-- CreateIndex
CREATE INDEX IF NOT EXISTS "slate_episodic_summaries_season_week_idx" ON "slate_episodic_summaries"("season", "week");

-- CreateIndex
CREATE UNIQUE INDEX IF NOT EXISTS "slate_episodic_summaries_sport_season_slateWindowKey_key" ON "slate_episodic_summaries"("sport", "season", "slateWindowKey");

-- CreateIndex
CREATE INDEX IF NOT EXISTS "leaderboard_sorted_entries_boardKey_expiresAt_score_idx" ON "leaderboard_sorted_entries"("boardKey", "expiresAt", "score" DESC);

-- CreateIndex
CREATE UNIQUE INDEX IF NOT EXISTS "leaderboard_sorted_entries_boardKey_memberId_key" ON "leaderboard_sorted_entries"("boardKey", "memberId");
