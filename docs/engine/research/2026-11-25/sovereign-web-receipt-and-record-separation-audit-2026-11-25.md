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

3. **Root Cause of `-324.28u` (`2388-2029-32`) Hero Display on `/record`:**
   - `apps/web/app/record/page.tsx` previously rendered `ledger.pipeline` (all 4,449 raw rows in `pick_settlement_events` since July 2026, including `isPublished = false` background scraper tests, summer MLB bootstrap runs, `-1020` NBA moneyline scrapes, and `-36.5` college basketball scrapes) as four 4xl hero cards above the fold.
   - **Fix (Enforcing AGENTS.md Section 4):** `/record` (`apps/web/app/record/page.tsx`) and `/calibration` (`apps/web/app/calibration/page.tsx`) now cleanly lead with:
     - **Zone 1 (Active Sniper 5 Turnaround Era):** Pre-kickoff SHA-256 `execution_receipt` commitments (`Week 12 Holiday Slate`, `5/5` verification gates enforced, `72` markets audited, `Josh Jacobs` ruled out before simulation and Questionable active returners `Micah Parsons` / `Zaire Franklin` verified).
     - **Zone 2 (Official Published Premium Record & 200-Bet Calibration Gate):** `79-46-0` settled counts showing both flat 1u `-110` normalized units (`+25.82u`) and stake-weighted units (`+81.47u` across 75 priced plays) side by side, plus `53/200` CLV gate progress.
     - **Zone 3 (Collapsed `<details>` Pre-Turnaround & Un-Published Dev Pipeline Archive):** Preserves full read-only database auditability without presenting un-published background scraper rows as official member releases.

## 2. Deterministic 9-Stage Sovereign DAG -> `apps/web` Fail-Closed Bridge

- **Python Compiler (`scripts/ops/compile_week12_sovereign_sealed_slate_and_receipt.py`):**
  - Invokes `GSESovereignMasterEngine` (`GSE_SOVEREIGN_MASTER_ENGINE_V61`, `556` active kernels `BK-01..BK-556`, `10,414` SHA-256 equations) + `gse_v45_5gate_continuous_verifier.run_all_5_gates()` across `CANONICAL_9_STAGE_DAG` (`S1..S9`).
  - Verifies support-masked `masked_log_sinkhorn` (`Josh Jacobs` scratched slot mass `== 0.0`, `L1 == 7.51e-14 <= 1e-13`), `BK-399` Dynamic Kernel Bradley-Terry (`7,548` causal NFL games), `BK-400` Robust Ellipsoidal-Dirichlet DFS, `BK-401` Barber SPCI covariate-shift conformal, `BK-360` RQMC Min-KL key-number tilter (`+3 / +7` push mass preserved), and `BK-358` Harvey Heteroskedastic N-ACI + Chow/ESS gate (`n/ESS == 1.1375 <= 12.42`).
  - Emits `apps/web/lib/slate/week12-sovereign-sealed-slate.json` (`receipt_sha256: a0dae5891cbe8a1632be333da265cffe718ff963334ff133d360f0a2cec5f1ef`).
- **TypeScript Runtime Verifier (`apps/web/lib/slate/sovereign-week12-loader.ts`):**
  - Re-derives the canonical pipe-delimited leaf `receipt_sha256` at runtime inside `apps/web` (`/picks`, `doctrine-loader.ts`, `stage5-gate.ts`, and `/api/engine/connected-workflow`) and throws `SovereignExecutionReceiptError` fail-closed on any tampering or gate failure.

## 3. Week 12 Primetime Conversion, OpenGraph `/api/og` & 9-Route Whop Checkout

- Installed `apps/web/app/api/og/route.tsx` (`1200x630` Edge `ImageResponse` for `home`, `ev`, `packages`, `pricing`, `picks`, `record`), `apps/web/components/conversion/TonightPrimetimeFastDoors.tsx`, `apps/web/lib/conversion/week12-primetime-config.ts`, and `apps/web/lib/conversion/page-social-metadata.ts`.
- Updated `apps/web/app/api/packages/checkout/route.ts` to forward `plan` on `GET` requests and resolve `gse-pro-founding`, `gse-elite`, and `gse-pro-rest-of-season` aliases so all 9 Whop checkout targets resolve cleanly.
- Updated `BK-396` (`intelligence/warehouse/phase116_sweep60day_553repos_foundry_and_gap_reconciler_v52.py`) with `founder_unlock_v54` and `hermes_engineered_unlock` support (`41 + 7 + 3 = 51` active items unlocked when enabled, `21` closed-by-design preserved).
