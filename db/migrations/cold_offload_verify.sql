-- Cold-table retention verification & manual purge template (2026-12-02)
-- Target: Neon gse-postgres (summer-brook-99380762)
-- IMPORTANT: Run ONLY after verifying neon_cold_offload_receipt_2026_12_02.json
-- shows duckdb_row_parity_verified=true and remote_byte_parity_verified=true.

-- 1. Pre-purge inspection (read-only)
SELECT
  COUNT(*) AS odds_pre_oct_rows,
  pg_size_pretty(pg_total_relation_size('public.odds')) AS odds_total_size
FROM public.odds
WHERE "fetchedAt" < TIMESTAMPTZ '2026-10-01T00:00:00Z';

-- 2. Execute chunked purge strictly via verified manifest CLI (never raw unguarded DELETE):
-- python scripts/ops/archive_neon_cold_tables_to_parquet.py --table odds_pre_oct --purge --manifest docs/ops/neon_cold_offload_receipt_2026_12_02.json --confirm-purge <16-hex-prefix>

-- 3. Post-purge reclaim check
-- VACUUM (ANALYZE) public.odds;
-- SELECT pg_size_pretty(pg_total_relation_size('public.odds')) AS odds_post_purge_size;
