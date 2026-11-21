# Wave 4: OpenTimestamps Proof API, As-Of Stadium Weather Bridge, Autonomy Hardening & Empirical Trials Ledger (2026-11-21)

## 1. Cryptographic Trustless Time & Public Read-Only Proof API

- Ported pure, zero-dependency OpenTimestamps (`.ots` v1) detached serialization/deserialization into `@sports/prediction-engine` (`packages/prediction-engine/src/ots-anchor.ts` and exported from `packages/prediction-engine/src/index.ts`), paired with Vitest suite `packages/prediction-engine/src/__tests__/ots-anchor.test.ts`.
- Exposed read-only public endpoint `GET /api/proof/ots/[digestHex]` (`apps/web/app/api/proof/ots/[digestHex]/route.ts` backed by `apps/web/lib/proof/ots-proof.ts`) returning raw upgradeable `.ots` bytes (`application/vnd.opentimestamps.ots`) or JSON inspection metadata (`?format=json`).
- Honest attestation contract: status reports `"bitcoin-attested"` strictly when `isBitcoinAttested(...)` confirms a Bitcoin block-header attestation; otherwise reports `"calendar-pending"`. Zero profitability or zero-knowledge claims.
- Added `ots-anchor` discovery link to `apps/web/lib/proof/machine-proof.ts` (`/llms.txt` + `/api/proof/ledger`) and formalized `GET /api/proof/ots/{digestHex}` in `apps/web/lib/proof/openapi-spec.ts` (`/api/proof/openapi.json`).

## 2. Zero-Duplication 32-Team Stadium Registry & PIT Weather Feature Bridge

- Created `packages/prediction-engine/src/edge-lab/stadium-registry.ts` composing the canonical 32-team geocoded coordinates (`STADIUM_COORDINATES`) with explicit roof posture (`fixed-dome`: `DET, LAC, LAR, LV, MIN, NO`; `retractable`: `ARI, ATL, DAL, HOU, IND`; `open-air`: remaining 21 venues) and conservative default-closed handling (`resolveAsOfStadiumSite` sets `isIndoor: true` for retractable venues unless `roofOpenConfirmedAsOf === true`).
- Created `packages/feature-store/src/weather-pit-bridge.ts` (`admitAsOfWeatherFeatureWrites`) enforcing strict bitemporal invariants before admitting weather features into `@sports/feature-store`:
  1. `decisionAsOfUtc <= kickoffUtc` (rejects post-kickoff freeze decisions with `future_leak`).
  2. For open-air games with available forecasts, `forecastIssuedUtc <= decisionAsOfUtc` (rejects future forecast lookahead with `future_leak`).
  3. Missing outdoor forecasts emit zero writes (`skippedReason: "weather_unavailable"`) rather than fabricating zeros.
  4. Commercial rights quarantine: Open-Meteo CC-BY-4.0 inputs stay `sourceRights: "rights_hold"` and `publicApiEligible: false`.

## 3. Autonomy Operating Kernel Structural Monitors

- Extended `apps/web/lib/autonomy/storefront-and-cloud-probe.ts` with `settledPackStillForSaleCount` scanning `LIVE_PACKAGE_CATALOG` for any finalized pack carrying a `FINAL` badge with `forSale !== false`.
- Extended `apps/web/lib/autonomy/operating-kernel.ts` with three deterministic, strictly owner-gated actions (`requiresOwner: true`, `autonomousSafe: false`):
  - `QUARANTINE_SETTLED_STOREFRONT_PACK` (`P0`, priority `1150`)
  - `REFRESH_STAGE0_ROSTER_ASOF` (`P1`, priority `870` when `stage0RosterAgeDays > 3`)
  - `REVIEW_EPISTEMIC_CALIBRATION_DRIFT` (`P2`, priority `380` when `epistemicCalibrationDriftDetected === true`, without relaxing empirical floors).

## 4. Cross-Platform Linux/CI Epistemic Gate Remediation

- **`scripts/ops/offload_to_gdrive_30tb_vault.py`:** Eliminated POSIX `Path.resolve()` contamination on Windows drive strings in `is_protected_path()` via `PureWindowsPath` matching before resolution and removed hardcoded user home literals in favor of `Path.home()`.
- **`intelligence/reasoning/live_cognitive_self_improvement_engine.py`:** Added pure-Python frontmatter/audit skill discovery fallback (`>= 150` verified skills) and trivial/sensitive turn classification fallbacks so `discover_fleet_skills_catalog()` and `run_jev_skill_select_and_merged_turn_routing()` pass identically on Linux CI runners without `jevkit`.
- **`scripts/ops/replay_weeks_1_to_8_trainer.py`:** Computed `week8_status` dynamically (`PRESENT_REAL_NFLVERSE_PBP` when Week 8 exists in parquet vs `ABSENT_FROM_SOURCE_PARQUET` otherwise), preserving the synthetic Week 1-7 anti-fabrication check via isolated `priors_out_path`.

## 5. Empirical Trials & 2019-2025 Baseline Ledger (INGEST-AND-LEARN / TESTED_NULL_HOLD)

### A. Move-37 W5-W8 EPA Complexity Negative Trials (Train 2019-2023, OOS Test 2024-2025)
- `W5` (Wasserstein play-mix distance to next opponent): OOS `R2 = -0.0088` vs `rolling-EPA(4)` baseline `0.0740` (`n_train = 2126, n_test = 839`, kill line `0.02`) -> `TESTED_NULL_HOLD` (0 live weight).
- `W6` (DFA exponent of offensive EPA sequence): OOS `R2 = -0.0035` vs season-to-date mean EPA baseline `0.0979` (`n_train = 2299, n_test = 912`, kill line `0.01`) -> `TESTED_NULL_HOLD`.
- `W7` (Levina-Bickel intrinsic dimension of play-call manifold): OOS `R2 = 0.0034` (`n_train = 2299, n_test = 912`, kill line `0.02`) -> `TESTED_NULL_HOLD`.
- `W8` (Permutation entropy of offensive EPA sequence): OOS `R2 = -0.0037` (`n_train = 2299, n_test = 912`, kill line `0.02`) -> `TESTED_NULL_HOLD`.

### B. 2019-2025 NFL Referee Crew & Rest-Differential Baselines (Archived Prior to Walk-Forward Totals Testing)
- **Referee crews (`20` crews with `n >= 30` games, 2019-2025):** max-min crew spread of `21.3` penalty yards/game (`Shawn Hochuli` `109.5` [`n = 109`], `Alex Kemp` `109.1` [`n = 112`], `Ronald Torbert` `108.7` [`n = 31`] vs `Bill Vinovich` `88.2` [`n = 111`], `Alan Eck` `90.9` [`n = 49`], `Brad Allen` `92.9` [`n = 109`]). Logged as an empirical totals/penalty hypothesis awaiting purged walk-forward validation.
- **Rest-day differential (`home_rest - away_rest`, `n = 6,984` games, 2019-2025):** empirical linear slope `+0.167` margin points per rest-day differential (`away +2+`: `+0.99` home margin [`n = 729`]; `-1..+1`: `+2.28` [`n = 5,617`]; `home +2..+4`: `+3.61` [`n = 277`]; `home +5+`: `+2.98` [`n = 361`]).
