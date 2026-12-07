# STATE.md - Galaxy Sports Edge (GSE) Current Operational State

Updated: 2026-12-07 UTC (Post-Overnight Waves 1-5 + Daytime Sprint Waves 6-10 + All 186 Skills Alignment & W1-W13 Film Room)

## 1. Repository & Visibility Status
- **Primary Repo:** `Beexly/Sports` (`visibility: PUBLIC`, privacy & 5-cron GCP cutover foundation ready on `main`; operator cutover pending per `docs/ops/PRIVACY-AND-CRON-MIGRATION-CHECKLIST-2026-12-06.md`).
- **Public Feed Repo:** `Beexly/gse-public-nfl-feed` (MIT, clean-room post-game tables only).
- **Public Feature Flags:** Unchanged (`LIVE_BOARD`, `PUBLISH_LEDGER`, `PUBLIC_PICKS_ENABLED`, `PERFORMANCE_STATS` untouched by automation).
- **Sacred Files:** Untouched (`data/nflverse/pbp_2026_w1_w10.parquet` clean; `data/nflverse/pbp_2026_w1_w11.parquet` and `brain/mind.jsonl` absent on Linux VM).

## 2. Verified Milestones on `main` (2026-12-07)
- **Overnight Waves 1-5 (`overnight-2026-12-07`, pre-push base `38ed98ef2`):**
  - Wave 1 (`6e8f2cbc6`, PR `#1388`): entitlement parity (`global-multisport-pro` -> `PRO`), pinned deterministic web test clocks, mobile lint, guardrails.
  - Wave 2 (`66a1c3943`): Pinnacle Arcadia 5-stage benchmark enrichment, DK Nash fallback parity, pre-sim role/QB tier propagation, Stage-5 banned-market purge.
  - Wave 3 Python (`98dea9756`): 13 lawful public adapters + circuit breakers + Polymarket read-only lock.
  - Wave 4 (`789b48ca4`, `804d55b90`): PyG `HeteroMatchupRedistributionGNN` (causal walk-forward `n=2160`, OOS gate `production_weight=0.0`) + BigQuery `galaxysportsedge` / `TimesFM` + BigFrames suite.
  - Wave 5 (`32e2db6ef`, `d48cf3d07`): SEO link audit threshold + PR `#1264` `ShadowSignal` batching + morning report & feed.
- **Wave 6 (`252588c8f`, `a2f3276a5`, `db0be8eba`):**
  - Cherry-picked Wave 3 TS clearance parity + PR `#1377` FIELD `/packages` accessibility onto `main`, closed PR `#1377`, removed `= {}` defaults in `/packages` and `/links` (`TS2344` Next `PageProps` fix).
- **Wave 7 (`44cfff980`):**
  - Added Pinnacle Arcadia `/matchups/{parentId}/markets/related/straight` prop fallback and dynamic `data/published/stage0_truth_active.json` + newest week scratch lookup across both `scripts/ops/gse_ev_pickem_scanner.py` and `apps/web/app/api/ev/route.ts`.
- **Wave 8 (`8b1d4b226`):**
  - Added `SF` (`Levi's Stadium`, `37.403, -121.9698`) across both `apps/web/lib/weather/game-weather.ts` and `apps/web/lib/weather/weathernext-adapter.ts` (`20/20` outdoor NFL venues) and rendered `"This Week's Outdoor Matchups"` via `loadActiveOutdoorMatchups()` on `/weather`.
- **Wave 9 (PR Burndown `#1253`, `#1219`, `#1220`):**
  - Closed PR `#1253` after landing `tests/test_run_monte_carlo.py` (`a874a05d4`, 21/21 pytest).
  - Closed PR `#1219` as superseded by `e12509bf8` + cross-cycle upsert hardening in `packages/ingestion-pipeline/src/gate-decision-sink.ts` (1708 passed in `@sports/ingestion-pipeline`).
  - Closed PR `#1220` after landing causal point-in-time walk-forward `tau_hat` swap (`4202514e8`, verified across tau contract/gate/coaching/Week-13/axis5 tests).
- **Wave 10 (Repo Privacy & 5-Cron GCP Migration Foundation):**
  - Salted Merkle v2 cross-language parity libraries (`apps/web/lib/packages/salted-merkle.ts` + `intelligence/verification/salted_merkle.py`), `scripts/ops/publish_member_card_to_neon.py`, and async Neon fail-closed loader `loadVerifiedMemberSniperCardAsync` in `apps/web/lib/packages/member-sniper-card-server.ts`.
  - 5-cron GCP `galaxysportsedge` (`us-central1`) Cloud Run + Cloud Scheduler migration IaC (`infra/gcp/cron-migration/jobs-manifest.json`, `deploy-5-cron-jobs.sh`) honoring `08:30-12:30 UTC` Neon sleep window.
- **All-186-Skills Alignment & 2026 W1-W13 Film Room (`wave0-wave1-registry-sync` + `all-skills-w2-w9-alignment`):**
  - Reconciled all **186 / 186** active skills (`175` indexed on-disk + `4` platform built-ins + `7` connected OAuth plugins) in `docs/engine/research/2026-12-07/ALL-186-SKILLS-ALIGNMENT-SCORECARD.json` and `.md` with `CONSTRAINTS.md` (`5386` brand assertions, `42` guardrails, zero weakened gates).
  - Built 2026 W1-W13 Every-Snap Contextual Film Room (`scripts/ops/build_season_w1_w13_every_snap_film_room.py`, `data/engine/snap_film_room_2026_w1_w13_master.json`) covering **192 completed games / 33,866 snaps / 32 teams** (`213` hidden DPI fouls / `3,324` yds, `96` wiped explosives / `2,384` yds, `247` `<=5y` vulture TDs, `1,366` garbage Q4 plays, `87` short-field gift TDs, `309` kneels, `246` failed 4th downs) + W12-W13 DFS & Betting Failure Autopsy.
  - Hardened money/analytics/security paths: `free-ingest-consensus.mjs` (`5` pass), dynamic `/llms.txt` (`+21.55u`), PostHog `cta_clicked` leaf tracking + restored `doctrine-board.tsx` `Link` import (`next build` exit `0`), removed pre-existing non-constant-time early return in `apps/web/lib/integrations/whop.ts` (`timingSafeEqual`, `14/14` Vitest), Semgrep (`0` findings across `221` rules), and formal **HARD PASS / DECLINE** on incremental inbound Snowflake expansion past the existing `$400` trial expiring `2026-12-26`.
  - Pre-push `Beexly/agent-bus` receipt staged at `outbox/from-antigravity/ALL-186-SKILLS-AND-W1-W13-FILM-ROOM-RECEIPT-2026-12-07.md`; Step 6 post-Wave-9 gate closure commits/pushes `Beexly/Sports` `main`, backfills the pushed `Sports` commit SHA into the `agent-bus` receipt, pushes `Beexly/agent-bus` `main`, and verifies live endpoints.
