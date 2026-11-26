# Sovereign V61 -> apps/web Execution Receipt Bridge, Record Era Separation & Week 12 Primetime Conversion Audit (2026-11-25)

## 1. Forensic Diagnosis of the Four Disconnected Layers & `/record` Display Defect

1. **Lineage Audit of Frozen Repo JSONs:**
   - `data/engine/week12_gb_lar_dk_full_board_2026_11_25.json` (`schema: gse_360_matchup_board_v1`, 72 props, 56 priced) is the raw sportsbook market snapshot input sequestered to `{}` through Stages 0..4 (`0.000000` perturbation invariance) and compared strictly last in Stage 5.
   - `data/published/active_sniper_card.json` (`schema: gse.sniper_card.v1`) holds 3 sealed Week 12 spread stubs with paid selections redacted.
   - `data/ev/live_ev_board.json` powers `/ev` (Multi-Sport Soft-Book & Pick'em Discrepancy Scanner across PrizePicks and Underdog) and was refreshed via `scripts/ops/gse_ev_pickem_scanner.py`.
   - `apps/web/lib/slate/current-sealed-slate.json` was pinned to Week 11 (`IND @ HOU`) for historical preflight parity, causing live `/picks` to render `Sealed Member Slate (2026 Week 11)` without a Sovereign `execution_receipt`.

2. **Root Cause of `55/100` Filler Plays on `/` and `/board`:**
   - `apps/web/lib/board/staleness-law.ts` (`composeDoctrineBoard`) previously admitted all `publishedToday` database rows into Zone 1 regardless of whether they cleared Chow/ESS abstention or carried a Stage-5 Sovereign receipt, allowing legacy `55/100` MLS/NHL/NBA/CFB single-book rows into Zone 1.
   - **Fix:** `quarantineUngatedFillerFromState()` in `apps/web/lib/board/doctrine-loader.ts` now quarantines any `<= 56/100` un-gated row out of `publishedToday` into `gatedTodayRows` across `/`, `/board`, `/picks`, and `/api/board`, while merging verified Sovereign V61 Week 12 `GB @ LAR` documented passes into Zone 2.

3. **Root Cause & Complete Removal of `-324.28u` (`2388-2029-32`) and Legacy `v5.2.7` Dev Scraper Counts:**
   - `apps/web/app/record/page.tsx`, `apps/web/app/calibration/page.tsx`, `apps/web/app/research/page.tsx`, and `apps/web/app/performance/page.tsx` previously leaked un-published internal development/scraper rows (`ledger.pipeline` = `2388-2029-32 / -324.28u`, `PUBLIC_PIPELINE_SETTLED` = `4449`, and un-filtered `v5.2.7` `LEGACY_HALF_SCALE_THROUGH_MODEL_VERSION` `performance_summaries`) onto customer-facing surfaces.
   - **Fix (Enforcing AGENTS.md Standing Core Doctrine #2 & Section 4):**
     - **Removed 100% of `ledger.pipeline` and `PUBLIC_PIPELINE_SETTLED` displays** from `/record` (`apps/web/app/record/page.tsx`), `/calibration` (`apps/web/app/calibration/page.tsx`), and `/research` (`apps/web/app/research/page.tsx`), and filtered `/performance` (`apps/web/app/performance/page.tsx`) strictly to the active `MODEL_VERSION` so obsolete `v5.2.7` half-scale summer rows never masquerade as active model performance.
     - **Zone 1 (Active Release Baseline - `2026-11-25` Cutover):** `/record` leads with the clean `0-0-0` walk-forward release baseline starting tonight with `GB @ LAR` (`8:00 PM ET` Netflix) + Thanksgiving Week 12 holiday matchups (`5/5` verification gates enforced, `72` markets audited, `Josh Jacobs` ruled out before simulation, Questionable active returners `Micah Parsons` / `Zaire Franklin` verified).
     - **Zone 2 (Official Published Member Record & 200-Bet Calibration Gate):** Displays ONLY the verified official member record (`79-46-0`, `+25.82u` flat 1u `-110` normalized alongside `+81.47u` stake-weighted across 75 priced plays, plus `53/200` CLV gate progress).

## 2. Deterministic 9-Stage Sovereign DAG -> `apps/web` Fail-Closed Bridge

- **Python Compiler (`scripts/ops/compile_week12_sovereign_sealed_slate_and_receipt.py`):**
  - Invokes `GSESovereignMasterEngine` (`GSE_SOVEREIGN_MASTER_ENGINE_V61`, `556` active kernels `BK-01..BK-556`, `10,414` SHA-256 equations) + `gse_v45_5gate_continuous_verifier.run_all_5_gates()` across `CANONICAL_9_STAGE_DAG` (`S1..S9`).
  - Verifies support-masked `masked_log_sinkhorn` (`Josh Jacobs` scratched slot mass `== 0.0`, `L1 == 7.51e-14 <= 1e-13`), `BK-399` Dynamic Kernel Bradley-Terry (`7,548` causal NFL games), `BK-400` Robust Ellipsoidal-Dirichlet DFS, `BK-401` Barber SPCI covariate-shift conformal, `BK-360` RQMC Min-KL key-number tilter (`+3 / +7` push mass preserved), and `BK-358` Harvey Heteroskedastic N-ACI + Chow/ESS gate (`n/ESS == 1.1375 <= 12.42`).
  - Emits `apps/web/lib/slate/week12-sovereign-sealed-slate.json` (`receipt_sha256: a0dae5891cbe8a1632be333da265cffe718ff963334ff133d360f0a2cec5f1ef`).
- **TypeScript Runtime Verifier (`apps/web/lib/slate/sovereign-week12-loader.ts`):**
  - Re-derives the canonical pipe-delimited leaf `receipt_sha256` at runtime inside `apps/web` (`/picks`, `doctrine-loader.ts`, `stage5-gate.ts`, and `/api/engine/connected-workflow`) and throws `SovereignExecutionReceiptError` fail-closed on any tampering or gate failure.

## 3. Week 12 Primetime Conversion, OpenGraph `/api/og` & 12-Route Whop Checkout

- Installed `apps/web/app/api/og/route.tsx` (`1200x630` Edge `ImageResponse` for `home`, `ev`, `packages`, `pricing`, `picks`, `record`), `apps/web/components/conversion/TonightPrimetimeFastDoors.tsx`, `apps/web/lib/conversion/week12-primetime-config.ts`, and `apps/web/lib/conversion/page-social-metadata.ts`.
- Updated `apps/web/app/api/packages/checkout/route.ts` to forward `plan` on `GET` requests and resolve both canonical and shorthand package slug aliases across all 12 Whop checkout doors.
- Updated `BK-396` (`intelligence/warehouse/phase116_sweep60day_553repos_foundry_and_gap_reconciler_v52.py`) with `founder_unlock_v54` and `hermes_engineered_unlock` support (`41 + 7 + 3 = 51` active items unlocked when enabled, `21` closed-by-design preserved).

## 4. Clean-Room Ingest-and-Learn Evaluation: `https://github.com/tmrts/go-patterns`

- **Source Provenance:** `https://github.com/tmrts/go-patterns` (MIT License, curated Go Creational, Structural, Behavioral, Concurrency, Messaging, and Stability patterns).
- **Architectural Mapping onto GSE Sovereign Spine (Learn-Only / Zero Direct Vendor Code):**
  1. **Stability -> Circuit Breaker (`stability/circuit-breaker.md`):** Directly reinforces our fail-closed `SovereignExecutionReceiptError` circuit breaker in `sovereign-week12-loader.ts` and `official_llm_channel_router.py` `429/5xx` endpoint tripwire so degraded or obsolete upstream payloads fail closed instead of leaking stale state.
  2. **Concurrency -> Bounded Parallelism & Fan-In/Fan-Out (`concurrency/bounded_parallelism.md`, `messaging/fan-in.md`, `messaging/fan-out.md`):** Matches our `run-all.mjs` bounded worker pool (`concurrency: 2`) and multi-seed (`6 x 10k/50k` worlds) independent Monte Carlo world fan-out / deterministic SHA-256 fan-in reducer.
  3. **Behavioral -> Strategy & Specification Gates (`behavioral/strategy.md`):** Aligns with our `MODEL_VERSION` release-epoch isolation (`performance/page.tsx` and `record/page.tsx`) so each versioned strategy is evaluated strictly walk-forward from its own release baseline.
