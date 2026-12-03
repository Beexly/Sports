-- Wave 5 NBA Sovereign V1 Tables (strictly additive, re-appliable IF NOT EXISTS)
-- Target models: NbaPlayer, NbaPlayerGameLog, NbaInjurySnapshot, NbaRefereeAssignment,
--                NbaLineupSheafAudit, NbaPlayerPropSnapshot, NbaSealedSlatePacket.
-- Zero mutations to existing NFL models/tables.

-- CreateTable
CREATE TABLE IF NOT EXISTS "nba_players" (
    "id" TEXT NOT NULL,
    "canonicalKey" TEXT NOT NULL,
    "fullName" TEXT NOT NULL,
    "espnId" TEXT,
    "pbpStatsId" TEXT,
    "bbrId" TEXT,
    "teamAbbr" VARCHAR(8),
    "position" VARCHAR(16),
    "starterRoleScore" DOUBLE PRECISION NOT NULL DEFAULT 0,
    "active" BOOLEAN NOT NULL DEFAULT true,
    "sourceId" TEXT NOT NULL DEFAULT 'espn_nba',
    "rightsSnapshot" JSONB,
    "fetchedAt" TIMESTAMP(3),
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" TIMESTAMP(3) NOT NULL,

    CONSTRAINT "nba_players_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE IF NOT EXISTS "nba_player_game_logs" (
    "id" TEXT NOT NULL,
    "playerId" TEXT NOT NULL,
    "gameId" TEXT NOT NULL,
    "gameDate" VARCHAR(10) NOT NULL,
    "season" INTEGER NOT NULL,
    "seasonType" VARCHAR(16) NOT NULL DEFAULT 'REG',
    "teamAbbr" VARCHAR(8) NOT NULL,
    "opponentAbbr" VARCHAR(8) NOT NULL,
    "isHome" BOOLEAN NOT NULL DEFAULT false,
    "minutes" DOUBLE PRECISION,
    "points" INTEGER,
    "rebounds" INTEGER,
    "assists" INTEGER,
    "threesMade" INTEGER,
    "steals" INTEGER,
    "blocks" INTEGER,
    "turnovers" INTEGER,
    "fga" INTEGER,
    "fgm" INTEGER,
    "fta" INTEGER,
    "ftm" INTEGER,
    "usageRate" DOUBLE PRECISION,
    "plusMinus" DOUBLE PRECISION,
    "sourceId" TEXT NOT NULL DEFAULT 'espn_nba',
    "rightsSnapshot" JSONB,
    "fetchedAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "nba_player_game_logs_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE IF NOT EXISTS "nba_injury_snapshots" (
    "id" TEXT NOT NULL,
    "playerId" TEXT,
    "slateDate" VARCHAR(10) NOT NULL,
    "teamAbbr" VARCHAR(8) NOT NULL,
    "playerName" TEXT NOT NULL,
    "canonicalName" TEXT NOT NULL,
    "canonicalStatus" VARCHAR(32) NOT NULL,
    "rawStatus" TEXT,
    "reason" TEXT,
    "availabilityScore" DOUBLE PRECISION NOT NULL,
    "starterRoleScore" DOUBLE PRECISION NOT NULL,
    "bookPulledFlag" BOOLEAN NOT NULL DEFAULT false,
    "sourceSystem" VARCHAR(64) NOT NULL DEFAULT 'nba_official_injury_pdf',
    "reportTimestampUtc" TIMESTAMP(3),
    "rightsSnapshot" JSONB,
    "fetchedAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "nba_injury_snapshots_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE IF NOT EXISTS "nba_referee_assignments" (
    "id" TEXT NOT NULL,
    "slateDate" VARCHAR(10) NOT NULL,
    "gameId" TEXT NOT NULL,
    "awayTeam" VARCHAR(8) NOT NULL,
    "homeTeam" VARCHAR(8) NOT NULL,
    "crewChief" TEXT,
    "referee" TEXT,
    "umpire" TEXT,
    "replayCenter" JSONB,
    "status" VARCHAR(48) NOT NULL DEFAULT 'ASSIGNED',
    "pfPer48Prior" DOUBLE PRECISION,
    "ftaPer48Prior" DOUBLE PRECISION,
    "pacePer48Prior" DOUBLE PRECISION,
    "totalPtsDeltaPrior" DOUBLE PRECISION,
    "causalityRule" VARCHAR(48) NOT NULL DEFAULT 'strict_lt_game_date',
    "sourceSystem" VARCHAR(64) NOT NULL DEFAULT 'official_referees',
    "fetchedAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "nba_referee_assignments_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE IF NOT EXISTS "nba_lineup_sheaf_audits" (
    "id" TEXT NOT NULL,
    "slateDate" VARCHAR(10) NOT NULL,
    "gameId" TEXT,
    "teamAbbr" VARCHAR(8),
    "windowSlot" VARCHAR(32) NOT NULL,
    "gatePassed" BOOLEAN NOT NULL,
    "t30mConfirmed" BOOLEAN NOT NULL DEFAULT false,
    "scratchedCount" INTEGER NOT NULL DEFAULT 0,
    "doubtfulCount" INTEGER NOT NULL DEFAULT 0,
    "bookPulledCount" INTEGER NOT NULL DEFAULT 0,
    "questionableReturnersCount" INTEGER NOT NULL DEFAULT 0,
    "contradictionCount" INTEGER NOT NULL DEFAULT 0,
    "sheafResidual" DOUBLE PRECISION NOT NULL DEFAULT 0,
    "confirmedStartersJson" JSONB,
    "excludedPlayersJson" JSONB,
    "auditPayloadJson" JSONB NOT NULL,
    "stage0ReceiptSha256" VARCHAR(64) NOT NULL,
    "auditedAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "nba_lineup_sheaf_audits_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE IF NOT EXISTS "nba_player_prop_snapshots" (
    "id" TEXT NOT NULL,
    "playerId" TEXT,
    "slateDate" VARCHAR(10) NOT NULL,
    "gameId" TEXT NOT NULL,
    "matchup" VARCHAR(24) NOT NULL,
    "playerName" TEXT NOT NULL,
    "canonicalName" TEXT NOT NULL,
    "teamAbbr" VARCHAR(8),
    "propFamily" VARCHAR(24) NOT NULL,
    "period" VARCHAR(16) NOT NULL DEFAULT 'FULL',
    "side" VARCHAR(16) NOT NULL,
    "line" DOUBLE PRECISION NOT NULL,
    "bookmaker" VARCHAR(32) NOT NULL,
    "americanOdds" INTEGER,
    "oppAmericanOdds" INTEGER,
    "twoSidedVerified" BOOLEAN NOT NULL DEFAULT false,
    "pMarketFair" DOUBLE PRECISION,
    "marketBreakeven" DOUBLE PRECISION,
    "pModel" DOUBLE PRECISION,
    "pLow90" DOUBLE PRECISION,
    "pHigh90" DOUBLE PRECISION,
    "edge" DOUBLE PRECISION,
    "convictionScore" INTEGER,
    "qualificationTier" VARCHAR(32),
    "decision" VARCHAR(32) NOT NULL DEFAULT 'PASS',
    "capturedAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "nba_player_prop_snapshots_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE IF NOT EXISTS "nba_sealed_slate_packets" (
    "id" TEXT NOT NULL,
    "slateDate" VARCHAR(10) NOT NULL,
    "windowSlot" VARCHAR(32) NOT NULL,
    "lockVersion" VARCHAR(16) NOT NULL,
    "status" VARCHAR(24) NOT NULL DEFAULT 'SEALED',
    "readinessTier" VARCHAR(64) NOT NULL DEFAULT 'TIER_B_ENVIRONMENT_INTEL_AND_PAPER_LEARNING',
    "publishOfficialPicksAllowed" BOOLEAN NOT NULL DEFAULT false,
    "paperLedgerOnly" BOOLEAN NOT NULL DEFAULT true,
    "payloadJson" JSONB NOT NULL,
    "proseJson" JSONB,
    "dfsJson" JSONB,
    "sha256Receipt" VARCHAR(64) NOT NULL,
    "stage0ReceiptSha256" VARCHAR(64),
    "governedSignature" TEXT,
    "r2ObjectKey" VARCHAR(256),
    "sealedAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" TIMESTAMP(3) NOT NULL,

    CONSTRAINT "nba_sealed_slate_packets_pkey" PRIMARY KEY ("id")
);

-- CreateIndex
CREATE UNIQUE INDEX IF NOT EXISTS "nba_players_canonicalKey_key" ON "nba_players"("canonicalKey");
CREATE UNIQUE INDEX IF NOT EXISTS "nba_players_espnId_key" ON "nba_players"("espnId");
CREATE INDEX IF NOT EXISTS "nba_players_teamAbbr_idx" ON "nba_players"("teamAbbr");
CREATE INDEX IF NOT EXISTS "nba_players_position_idx" ON "nba_players"("position");

CREATE INDEX IF NOT EXISTS "nba_player_game_logs_gameDate_teamAbbr_idx" ON "nba_player_game_logs"("gameDate", "teamAbbr");
CREATE INDEX IF NOT EXISTS "nba_player_game_logs_season_seasonType_idx" ON "nba_player_game_logs"("season", "seasonType");
CREATE UNIQUE INDEX IF NOT EXISTS "nba_player_game_logs_playerId_gameId_key" ON "nba_player_game_logs"("playerId", "gameId");

CREATE INDEX IF NOT EXISTS "nba_injury_snapshots_slateDate_teamAbbr_idx" ON "nba_injury_snapshots"("slateDate", "teamAbbr");
CREATE INDEX IF NOT EXISTS "nba_injury_snapshots_canonicalStatus_slateDate_idx" ON "nba_injury_snapshots"("canonicalStatus", "slateDate");
CREATE INDEX IF NOT EXISTS "nba_injury_snapshots_playerId_idx" ON "nba_injury_snapshots"("playerId");
CREATE UNIQUE INDEX IF NOT EXISTS "nba_injury_snapshots_slateDate_teamAbbr_canonicalName_sourc_key" ON "nba_injury_snapshots"("slateDate", "teamAbbr", "canonicalName", "sourceSystem");

CREATE INDEX IF NOT EXISTS "nba_referee_assignments_slateDate_status_idx" ON "nba_referee_assignments"("slateDate", "status");
CREATE INDEX IF NOT EXISTS "nba_referee_assignments_gameId_idx" ON "nba_referee_assignments"("gameId");
CREATE UNIQUE INDEX IF NOT EXISTS "nba_referee_assignments_slateDate_awayTeam_homeTeam_key" ON "nba_referee_assignments"("slateDate", "awayTeam", "homeTeam");

CREATE INDEX IF NOT EXISTS "nba_lineup_sheaf_audits_slateDate_gatePassed_idx" ON "nba_lineup_sheaf_audits"("slateDate", "gatePassed");
CREATE INDEX IF NOT EXISTS "nba_lineup_sheaf_audits_gameId_idx" ON "nba_lineup_sheaf_audits"("gameId");
CREATE UNIQUE INDEX IF NOT EXISTS "nba_lineup_sheaf_audits_slateDate_windowSlot_stage0ReceiptS_key" ON "nba_lineup_sheaf_audits"("slateDate", "windowSlot", "stage0ReceiptSha256");

CREATE INDEX IF NOT EXISTS "nba_player_prop_snapshots_slateDate_gameId_propFamily_idx" ON "nba_player_prop_snapshots"("slateDate", "gameId", "propFamily");
CREATE INDEX IF NOT EXISTS "nba_player_prop_snapshots_canonicalName_slateDate_idx" ON "nba_player_prop_snapshots"("canonicalName", "slateDate");
CREATE INDEX IF NOT EXISTS "nba_player_prop_snapshots_bookmaker_capturedAt_idx" ON "nba_player_prop_snapshots"("bookmaker", "capturedAt");
CREATE INDEX IF NOT EXISTS "nba_player_prop_snapshots_playerId_idx" ON "nba_player_prop_snapshots"("playerId");

CREATE INDEX IF NOT EXISTS "nba_sealed_slate_packets_slateDate_status_sealedAt_idx" ON "nba_sealed_slate_packets"("slateDate", "status", "sealedAt");
CREATE UNIQUE INDEX IF NOT EXISTS "nba_sealed_slate_packets_slateDate_windowSlot_lockVersion_key" ON "nba_sealed_slate_packets"("slateDate", "windowSlot", "lockVersion");

-- AddForeignKey (re-appliable guard)
ALTER TABLE "nba_player_game_logs" DROP CONSTRAINT IF EXISTS "nba_player_game_logs_playerId_fkey";
ALTER TABLE "nba_player_game_logs" ADD CONSTRAINT "nba_player_game_logs_playerId_fkey" FOREIGN KEY ("playerId") REFERENCES "nba_players"("id") ON DELETE CASCADE ON UPDATE CASCADE;

ALTER TABLE "nba_injury_snapshots" DROP CONSTRAINT IF EXISTS "nba_injury_snapshots_playerId_fkey";
ALTER TABLE "nba_injury_snapshots" ADD CONSTRAINT "nba_injury_snapshots_playerId_fkey" FOREIGN KEY ("playerId") REFERENCES "nba_players"("id") ON DELETE SET NULL ON UPDATE CASCADE;

ALTER TABLE "nba_player_prop_snapshots" DROP CONSTRAINT IF EXISTS "nba_player_prop_snapshots_playerId_fkey";
ALTER TABLE "nba_player_prop_snapshots" ADD CONSTRAINT "nba_player_prop_snapshots_playerId_fkey" FOREIGN KEY ("playerId") REFERENCES "nba_players"("id") ON DELETE SET NULL ON UPDATE CASCADE;
