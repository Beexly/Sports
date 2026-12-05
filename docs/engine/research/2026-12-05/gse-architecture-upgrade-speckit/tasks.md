# GSE Architecture Upgrade Task List (`tasks.md`)

## Phase 1: Spec-Kit & Additive Prisma Schema
- [x] T001 Create Spec-Kit specification, plan, and task tracker (`spec.md`, `plan.md`, `tasks.md`) per `FR-001..FR-016`
- [x] T002 Add `SourceIngestCursor`, `SlateEpisodicSummary`, and `LeaderboardSortedEntry` models to `packages/db/prisma/schema.prisma` (`FR-001`, `FR-009`, `FR-011`)
- [x] T003 Create zero-drift, quoted-identifier SQL migration `20261205020000_add_ingest_cursors_dreaming_and_sorted_leaderboards/migration.sql` and verify against Docker Postgres 15 (`FR-016`, `SC-001`)

## Phase 2: Workstream 1 (Change-Hash Ingestion, Slice Extraction & Triage)
- [x] T004 Implement TypeScript Three-Tier Change-Hash Gate in `packages/ingestion-pipeline/src/change-hash-gate.ts` and export from `index.ts` (`FR-001`)
- [x] T005 Implement Python `intelligence/streaming/intake_change_hash_gate.py` integrating SHA-256 cursor + Cole-Vishkin LCP dedup + triage (`FR-001`, `FR-002`)
- [x] T006 Implement `apps/web/lib/ingestion/targeted-slice-extractor.ts` (`< 50%` context utilization) and slice extraction in `scripts/ops/cloudflare_or_crawl4ai_scraper.py` (`FR-002`)
- [x] T007 Implement `apps/web/lib/ingestion/news-triage-gate.ts` (`FIRE_UPDATE | LOG_ONLY | IGNORE`) with deterministic rules + `callInternalLlm` fast path (`FR-003`)
- [x] T008 Wire change-hash gates into `process-sport.ts`, `wire-store.ts`, `injuries.ts`, `snap-counts.ts`, `depth-charts.ts`, `gse_ev_pickem_scanner.py`, and `refresh_live_dk_odds_and_props.py` (`FR-001`, `FR-003`)
- [x] T009 Implement `scripts/ops/benchmark_change_hash_ingestion_cycle.py` and unit/benchmark tests verifying measured call/token/DB reduction (`FR-004`, `SC-002`)

## Phase 3: Workstream 2 (Deterministic Scorers, Judge & Dreaming)
- [x] T010 Implement `apps/web/lib/scorers/calibration-record-scorer.ts` (200-bet lock, Murphy Brier, Tuesday 04:00 CT hash check, zero public hex leak) (`FR-005`)
- [x] T011 Implement `apps/web/lib/scorers/dfs-lineup-schema-scorer.ts` (cap feasibility, Stage-0 exclusions, QB1 parity, snap/lineup/TD schema & freshness) (`FR-006`)
- [x] T012 Implement `apps/web/lib/scorers/partner-routing-scorer.ts` (17-operator audit, dark-launch check, promo URL/geo/FTC check, `GET /go/[slug]` route verification) (`FR-007`)
- [x] T013 Implement `apps/web/lib/scorers/writeup-judge-scorer.ts` + CLI runner `scripts/scorers/run-deterministic-scorers.ts` and fix `--` at `coach-writeup-engine.ts:874` (`FR-008`, `SC-003`)
- [x] T014 Implement `apps/web/lib/dreaming/post-slate-consolidation.ts`, cron `/api/cron/post-slate-dreaming/route.ts`, and `scripts/ops/run-post-slate-dreaming.ts` preserving sealed baseline immutability (`FR-009`, `SC-004`)

## Phase 4: Workstream 3 (Content Studio & Sorted-Set Leaderboard Cache)
- [x] T015 Implement `apps/web/lib/content-studio/pipeline.ts` and `scripts/ops/run-content-studio-pipeline.ts` with FIELD dark-mode specs and WS2 scorer lock (`FR-010`)
- [x] T016 Update `apps/web/lib/studio/build-assets.ts` to block `--`, raw 64-hex hashes, and AI fluff (`FR-010`)
- [x] T017 Implement `apps/web/lib/cache/sorted-set-leaderboard.ts` (Valkey/Redis `ioredis` `ZSET` primary + indexed Postgres `LeaderboardSortedEntry` + sleep-safe L1 fallback) (`FR-011`, `SC-005`)
- [x] T018 Wire `SortedSetLeaderboardCache` into `apps/web/app/api/ev/route.ts`, `apps/web/app/api/props/nba/route.ts`, and `apps/web/app/api/leaderboards/[board]/route.ts` (`FR-012`)

## Phase 5: Workstream 4 (Kill-Switches & CI Governance)
- [x] T019 Implement `scripts/ops/runtime_kill_switch.py` and `apps/web/lib/ops/runtime-kill-switch.ts` and wire into unattended Python ops runners and TS cron routes (`FR-013`)
- [x] T020 Add `maxDuration` to `engine-dfs-slate`, `watch-scheduler`, and `watch-warm` cron routes (`FR-013`)
- [x] T021 Harden `.github/workflows/*.yml` with `timeout-minutes`, `concurrency`, kill-switches, spend/turn caps, Neon sleep guards, and `--dry-run` fix (`FR-014`)
- [x] T022 Implement `scripts/guardrails/gse-deterministic-scorers-guard.mjs` and `scripts/guardrails/workflow-killswitch-governance-guard.mjs`, register in `run-all.mjs`, and add live-DB scorer step to `.github/workflows/ci.yml` (`FR-015`, `SC-006`)

## Phase 6: Final Verification & Convergence
- [x] T023 Regenerate AI call-site inventory, run live Docker Postgres + Valkey integration proofs, typecheck, lint, guardrails, Vitest, and Pytest (`SC-001..SC-006`)
- [x] T024 Execute Spec-Kit `converge` audit verifying 0 `missing`/`partial`/`contradicts`/`unrequested` gaps before commit/PR
