-- Wave 7 Step 13: Postgres 17 GIN, GiST, and BRIN Indexes for GSE Masters & Telemetry Tables
-- Safe idempotent DDL migration (CONCURRENTLY omitted inside transaction-safe IF NOT EXISTS guards).

-- 1. GIN index on JSONB factor breakdowns and corpus tags for fast key/path lookups
CREATE INDEX IF NOT EXISTS idx_picks_factor_breakdown_gin
    ON "picks" USING GIN ("factorBreakdown" jsonb_path_ops);

CREATE INDEX IF NOT EXISTS idx_corpus_equations_tags_gin
    ON "corpus_equations" USING GIN ("domain_tags");

-- 2. BRIN indexes on append-only chronological timestamp columns (minimal storage footprint)
CREATE INDEX IF NOT EXISTS idx_picks_created_at_brin
    ON "picks" USING BRIN ("createdAt") WITH (pages_per_range = 64);

CREATE INDEX IF NOT EXISTS idx_pick_signal_snapshots_created_brin
    ON "pick_signal_snapshots" USING BRIN ("createdAt") WITH (pages_per_range = 64);

CREATE INDEX IF NOT EXISTS idx_odds_snapshots_captured_brin
    ON "odds_snapshots" USING BRIN ("capturedAt") WITH (pages_per_range = 64);

-- 3. GiST index on temporal/validity range windows (as_of .. kickoff_utc / calibration windows)
CREATE INDEX IF NOT EXISTS idx_calibration_windows_tstzrange_gist
    ON "calibration_windows" USING GIST (tstzrange("valid_from", "valid_to", '[)'));
