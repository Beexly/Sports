# GSE Production Agent Architecture & Workflow Upgrade Implementation Plan

## 1. Architecture & Layer Ownership
- **Database Schema (`packages/db/prisma/`):**
  - Strictly additive models: `SourceIngestCursor` (`source_ingest_cursors`), `SlateEpisodicSummary` (`slate_episodic_summaries`), `LeaderboardSortedEntry` (`leaderboard_sorted_entries`).
  - Double-quoted camelCase DDL identifiers in SQL migration so `sql-identifier-case.mjs` passes with 0 violations.
- **Workstream 1 (`packages/ingestion-pipeline/`, `apps/web/lib/ingestion/`, `intelligence/streaming/`, `scripts/ops/`):**
  - Core engine: `packages/ingestion-pipeline/src/change-hash-gate.ts` (exported from `src/index.ts`) + Python `intelligence/streaming/intake_change_hash_gate.py`.
  - Slice extractor: `apps/web/lib/ingestion/targeted-slice-extractor.ts` + Python `scripts/ops/cloudflare_or_crawl4ai_scraper.py` slice helper.
  - Decision triage: `apps/web/lib/ingestion/news-triage-gate.ts` routing ambiguous `TIER_2_MATERIAL_CHANGE` slices only through `callInternalLlm` (`@/lib/claude-api/internal-llm`, NEVER raw vendor SDKs).
  - Call-site inventory regenerated via `node scripts/ai/build-call-site-inventory.mjs`.
- **Workstream 2 (`apps/web/lib/scorers/`, `apps/web/lib/dreaming/`, `scripts/ops/`, `scripts/scorers/`):**
  - Structural separation invariant: `apps/web/lib/scorers/*` stays outside `packages/*` and `workers/*`; partner scorer inspects `apps/web/config/affiliates.ts`, `apps/web/lib/affiliate/affiliates.ts`, and `apps/web/app/go/[slug]/route.ts` without cross-boundary imports into engine packages.
  - Scorers:
    1. `apps/web/lib/scorers/calibration-record-scorer.ts`
    2. `apps/web/lib/scorers/dfs-lineup-schema-scorer.ts`
    3. `apps/web/lib/scorers/partner-routing-scorer.ts`
    4. `apps/web/lib/scorers/writeup-judge-scorer.ts`
  - Dreaming consolidation: `apps/web/lib/dreaming/post-slate-consolidation.ts`, `apps/web/app/api/cron/post-slate-dreaming/route.ts`, `scripts/ops/run-post-slate-dreaming.ts`.
- **Workstream 3 (`apps/web/lib/content-studio/`, `apps/web/lib/cache/`, `apps/web/app/api/leaderboards/`):**
  - Brand-locked Content Studio: `apps/web/lib/content-studio/pipeline.ts` + `scripts/ops/run-content-studio-pipeline.ts` + minor extension to `apps/web/lib/studio/build-assets.ts`.
  - Sorted-set cache: `apps/web/lib/cache/sorted-set-leaderboard.ts` supporting `ioredis` (`VALKEY_URL` / `REDIS_URL`) ZSETs with automatic indexed Postgres (`LeaderboardSortedEntry`) + sleep-safe L1 fallback, wired into `/api/ev`, `/api/props/nba`, and `/api/leaderboards/[board]`.
- **Workstream 4 (`.github/workflows/`, `scripts/ops/runtime_kill_switch.py`, `apps/web/lib/ops/runtime-kill-switch.ts`, `scripts/guardrails/`):**
  - Runtime kill-switches on TS crons (`maxDuration` added to all remaining 3 cron routes) + Python ops scripts + unattended GH Actions workflows (`timeout-minutes`, `concurrency`, spend/turn caps, kill switches, Neon sleep guards).
  - CI guardrails: `scripts/guardrails/gse-deterministic-scorers-guard.mjs`, `scripts/guardrails/workflow-killswitch-governance-guard.mjs`, registered in `scripts/guardrails/run-all.mjs`, plus live-DB scorer step in `.github/workflows/ci.yml`.

## 2. Verification Strategy
1. Live Docker `postgres:15-alpine` for `prisma migrate deploy`, `prisma migrate diff --exit-code`, `scripts/scorers/run-deterministic-scorers.ts --verify-db`, and `scripts/ops/run-post-slate-dreaming.ts`.
2. Live Docker `valkey/valkey:8-alpine` (or `redis:7-alpine`) for real `ZADD`/`ZREVRANGE` tests alongside Postgres fallback tests.
3. Real snapshot replay benchmark (`scripts/ops/benchmark_change_hash_ingestion_cycle.py`) writing verified metrics JSON.
4. Full repo checks: `npm run ai:call-sites:check`, `npm run typecheck`, `npm run lint`, `npm run guardrails`, `trust-gate.mjs`, `lint-rules.js`, `connected-workflow-dossier-guard.py`, Vitest, and Pytest.
