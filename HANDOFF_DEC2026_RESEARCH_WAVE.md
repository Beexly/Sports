# December 2026 Research Implementation Wave - Handoff

Branch: `feat/dec2026-research-sweep-implementation` (stacked cleanly on `origin/main` at `4013c0d56`, PR #1373).

## Commits Landed on Branch

1. `6c490a2c4` - `feat(ws1): audit stadium azimuth registry and pin Exp A weather/FG physics`
2. `502100d45` - `feat(ws2): add Dynamical Icechunk 2.0 and open-access PARDIG-NRT weather stores`
3. `bd8027f9a` - `feat(ws3): add Pooled Normalized-GCACI, SARC-CP sweep, and ACI/Kelly wall`
4. `3c61e368a` - `feat(ws4): add non-market resolution engine, BOCPD/Sinkhorn props, and QB drag`
5. `a31084247` - `feat(ws5): extend 8x8 empirical residual copula with DST/cross pairs, dilution, and late-swap`
6. `3f3c45fd2` - `docs(handoff): document December 2026 Research Wave (WS1-WS5) metrics and open PR instructions`
7. `4109c2400` - `feat(research-wave): finalize WS1-WS5 parity, GRAPA backfill & cloud weather smoke tests`
8. `9d4b4d757` - `fix(research-wave): resolve refuter & Codacy findings, add unit tests, rebuild snapshots`
9. `fcc91f4bf` - `fix(dfs-test,docs): clean Bandit B106 kwargs, match ws3 coverage & update handoff counts`
10. `90d772d08` - `test(dfs): resolve Codacy Bandit B106 false positive on synthetic complete_pass col`

Followed by the final parity reconciliation commit (`docs(wave1): reconcile PR #1373 handoff parity and align Exp A v2 emitter`).

## Walk-Forward Metrics (2022-2025 Disjoint OOS, Zero Market Inputs)

Selection fits ran strictly on `2019-2021` (with `2018` PBP/injury warmup) and were validated against disjoint `2022-2025` via `assert_disjoint` and `assert_zero_market_columns`.

### WS4 - Non-Market Resolution Model (`data/calibration/ws4_resolution_eval_2022_2025.json` & `ws4_walkforward_params_2019_2021.json`)

Evaluated across `2022-2025` NFL games using Passing/Rushing weighted Ridge (`alpha=20.0`), Kalman state-space ratings (`Q=0.005`, `R=0.015`, `margin_logit_scale=0.075593`, `hfa_pts=1.56`, `static_bye_boost=0.0`, `wc_night_oof_enabled=false`), PFF snap-weighted injury deltas, strictly causal per-team Friday `P(miss)` with team-honesty EB shrinkage (`k=25`), causal empirical-GRAPA e-process weighting (`_grapa_lambda`: `0.85` warm prior, `clip(mu / max(1e-4, var + mu^2), 0.0, 0.90)` after 25 games), and direct QB starter-vs-backup EPA/DB gap (`-0.08` prior when `< 100` dropbacks):

- **Regular-Season Exact Benchmark (`n = 1,087` vs Exp B `0.23986`):**
  - Pre-backfill (`[2024, 2025]` injury CSVs): `raw_brier = 0.231481`, `reliability = 0.001891`, `resolution = 0.016845`, `log_loss = 0.654193`, `delta_brier_vs_expB = -0.008379`, `e_process_vs_expB = 5.328`.
  - Post-backfill (`2018` PBP warmup + `[2018..2025]` injury CSVs + causal GRAPA): `raw_brier = 0.231586`, `reliability = 0.0013` (`0.001300`), `resolution = 0.016081` (vs Exp B `0.00981`), `uncertainty = 0.247926`, `log_loss = 0.654744`, `delta_brier_vs_expB = -0.008274`, `e_process_vs_expB = 4.873`.
  - Post-online-recalibration check (`n = 1,087`): `raw_brier = 0.232966`, `delta_brier_post_recal_vs_pre = +0.00138`, `e_process_post_recal_vs_pre = 0.925` (`< 20` threshold), `recalibration_gate_verdict = "BYPASSED"`.
- **All Non-Tie `2022-2025` Games (`n = 1,136`):**
  - Pre-recalibration: `raw_brier = 0.231616`, `reliability = 0.00227`, `resolution = 0.016474`, `uncertainty = 0.247117`, `log_loss = 0.65537`, `delta_brier_vs_expB = -0.008244`, `e_process_vs_expB = 4.827`.
  - Post-online-recalibration check: `raw_brier = 0.232625`, `e_process_post_recal_vs_pre = 0.874` (`< 20` threshold), `recalibration_gate_verdict = "BYPASSED"`.
- **Walk-Forward `2019-2021` Prop/Drag Selection Parameters (`ws4_walkforward_params_2019_2021.json`):**
  - `bocpd`: `beta_0 = -3.2`, `beta_1 = 1.0`, `beta_2 = 1.5`, `bocpd_oof_mse = 0.02844`.
  - `tprr_eb`: `k_0 = 60.0`, `n_wr_pairs = 930`, `tprr_stability_mse = 0.00653` (`mu_tprr`: WR `0.188`, TE `0.181`, RB `0.193`).
  - `qb_missing_weapons_drag`: `lambda_sat = 0.109313` (`skill_transitions_n = 277`), `ol_delta_p_press_slope = 0.003172` (`ol_drag_status = VERIFIED_2019_2021`, `ol_transitions_n = 627`).
  - `resolution_model`: `ridge_alpha = 20.0`, `kalman_q = 0.005`, `kalman_r = 0.015`, `margin_logit_scale = 0.075593`, `hfa_pts = 1.56`, `static_bye_boost = 0.0`, `wc_night_oof_enabled = false`, `selection_brier = 0.234322`.
  - Wired into `scripts/ops/build_nfl_analytics_snapshots.py` (zero `vegas_adj` / `impliedTotal` inside `model_proj`) and regenerated all 6 pure 7-bit ASCII Week 13 JSON snapshots (`744,614` bytes total).

### WS3 - Small-Sample Conformal / ACI Pooling (`data/calibration/ws3_pooled_gcaci_eval_2022_2025.json`)

Selection ran on `2019-2021` (`n = 821`: `sarc_best_kappa = 25`, `gcaci_best_gamma = 0.05`, `hg_crc_n_min = 30`) and evaluated across `1,139` disjoint `2022-2025` games:

| Stratum | `n` | Legacy `kappa=200` Coverage | `pooled_normalized_gcaci` Coverage | Legacy Half-Width | Pooled Half-Width |
|---|---|---|---|---|---|
| `global` | `1,139` | `0.8999` | `0.8982` | `22.945` | `22.607` |
| `outdoor` | `777` | `0.9009` | `0.9022` | `22.901` | `22.93` |
| `wind_10_14` | `145` | `0.9103` | `0.9103` | `22.792` | `22.767` |
| `wind_15+` | `65` | `0.9538` | `0.9385` | `22.599` | `22.446` |
| `wind_10+` | `210` | `0.9238` | `0.919` | `22.732` | `22.668` |

- `pruned_windy_games_routed_to_outdoor = 0` on `2022-2025` eval (`62` on `2019-2021` selection grid).
- E-process gate checks (`e_process_gate_checks`): `wave3_observed_verdict = "BYPASSED"` (`E = 0.88`, `dBrier = +0.00007`), `wave3_observed_E0_88_dBrier_p00007_promote = false`.
- Architectural wall verified in Python AST + Vitest (`kelly-aci-wall.test.ts`): ACI interval widths are never passed into any Kelly sizing denominator.

### WS1 & WS2 Summary (`stadium_table.csv`, `expA_results.json`, Cloud Weather Stores)

- `data/weather/stadium_table.csv`: `30` venue rows (`31` CSV lines including header; shared `METLIFE` `NYG/NYJ` and `SOFI` `LAR/LAC`; `BUF` carries aliases `BUF_1973;BUF_2026`), `24 VERIFIED` (`21` with `crosswind_enabled=true` including retractable `ARI`/`DAL` gated on `roofOpen=true`; `3` fixed/translucent domes `LV`/`MIN`/`NO` with `crosswind_enabled=false` and verified Superdome `NO` lon `-90.0812` rejecting `-90.811111`), and `6 UNVERIFIED` (`ATL`, `BUF`, `DET`, `HOU` `Reliant Stadium`/`NRG Stadium`, `IND`, `SOFI`, all `crosswind_enabled=false`).
- Exp A FG fit (`scripts/research/fit_expA_weather_fg.py` -> `data/engine/expA_results.json`, schema `dec2026_expA_weather_fg_v2`): pinned golden `intercept = 6.641419` (`selection_2019_2021_intercept = 6.645596`), `golden_50yd_calm_dry = 0.704`, `golden_50yd_0mph_dry = 0.704`, `golden_50yd_30mph_dry = 0.580888`, `selection_metrics` (`n_attempts = 3,109`, `brier = 0.117064`, `log_loss = 0.371902`), `disjoint_eval_metrics` (`n_attempts = 4,518`, `brier = 0.114423`, `log_loss = 0.366283`).
- `intelligence/weather/dynamical_icechunk_store.py`, `pardig_nrt_store.py`, `requirements-weather.txt`: pinned `icechunk==2.4.1`, `obstore==0.12.1`, `zarr==3.4.2`, `pyproj==3.8.0`, `xarray==2026.7.0`.
- Live cloud weather smoke test (`scripts/smoke_test_weather_stores.py`):
  - AWS Dynamical `noaa-hrrr-analysis/v0.2.0.icechunk`: opened in `2.963s`, sliced at Paycor Stadium (`CIN`, `39.0954645, -84.5160488`) in `1.922s`, `pyproj` CF-LCC parity `6.38e-10` m (`6.382968334790002e-10`), `temp_c = 14.312`, `wind_mph = 1.626`, `precip_mm_h = 0.0`.
  - AWS Dynamical `noaa-gefs-forecast-35-day/v0.2.0.icechunk`: opened in `2.093s`, sliced across `31` ensemble members in `1.11s` (`p10 = 2.438`, `p25 = 3.112`, `p50 = 3.657`, `p75 = 4.077`, `p90 = 4.702` mph).
  - PARDIG-NRT (`pardig_1`): verified `PardigLeakageError` blocks `pre_kickoff`, pre-game+2h windows, and future `run_stamp` values; public `predictions.zarr/zarr.json` confirmed live (`HTTP 200`, `zarr_format = 3`, `latitude, longitude, precipitation, time`) in `0.19s` via OS-verified TLS (`ssl.create_default_context()`).

### WS5 - Empirical 8x8 Residual Copula & Correlation Laws (`data/engine/expC_copula_8x8_residuals.json`)

Fitted on `3,790` team-games (`2019-2025`, zero market inputs, trailing-4-game causal residuals, excluding opponent non-offensive TDs via `eff_pa = max(0.0, opp_pts - 6.0 * non_off_tds[(gid, opp)])` before `_dk_pa_bonus`) across slots `QB, WR1, WR2, TE1, RB1, OppWR1, DST, OppDST`; matrix is strictly positive-definite (`min_eigenvalue_before_spd = min_eigenvalue_after_spd = 0.547345`) while preserving the 6 verified core correlations (`QB_WR1 = 0.274`, `QB_WR2 = 0.236`, `QB_TE1 = 0.178`, `QB_RB1 = 0.054`, `QB_OppWR1 = 0.068`, `WR1_WR2 = 0.02`):

- `RB1_SameDST`: `+0.0728`
- `DST_OppQB`: `-0.31`
- `DST_OppWR1`: `-0.1442`
- `DST_OppRB1` / `RB1_OppDST`: `-0.1934`
- `TE1_WR1`: `-0.0268`
- `RB1_WR1`: `-0.0239`
- `RB1_TE1`: `-0.02`
- `WR1_SameDST`: `-0.0775`
- `DST_OppDST`: `-0.1347`

Implemented in `packages/prediction-engine/src/dfs/stack-copula.ts` (`STACK_COPULA_MIN_EIGENVALUE = 0.547345`), pinning `WAVE3_COPULA_OOS_BENCHMARK` (`0.1011` Gaussian vs `0.1002` vine vs `0.0947` Student-t; primary Gaussian), mandatory `1.13x` GPP-only Q5 upper-tail uplift guard (cash stays `1.0x`), flat `0.513` `DFS_QB_WR1_CORRELATION_LAW`, `reconcileTotalToResidualCorr`, `dilutedGppPayout` (conserving exact `-rake` ROI), 9-unique-slot `FLEX`-aware `sampleExposureBandedField` (`DST`/`TE` scarcity priority), and `conditionalLateSwapClamped` (`variance = 0.0` on locked slots).

## Verification Summary & Resolved Prerequisites

- `python scripts/smoke_test_weather_stores.py` -> PASS (`EXIT_CODE=0`)
- `ruff check` on all PR-modified Python modules, `scripts/ops/build_nfl_analytics_snapshots.py`, `offline_replay`, `scripts/research/fit_expA_weather_fg.py`, `tests/dfs/test_ws5_expc_copula.py`, `tests/models/test_ws4_situational_props_and_resolution.py` -> PASS (`All checks passed!`)
- `pytest` Wave 1 + WS1 streaming suite (`tests/streaming/test_ws1_intake_change_hash_gate.py`, `tests/weather/test_ws2_weather_stores.py`, `tests/calibration/test_ws3_pooled_gcaci_and_kelly_wall.py`, `tests/models/test_ws4_situational_props_and_resolution.py`, `tests/dfs/test_ws5_expc_copula.py`, `tests/unit/test_nfl_analytics_snapshots.py`) -> PASS (`28 passed`)
- `pytest` Root Spine & Intel-Plus -> PASS (`24 passed, 1 skipped`)
- `vitest` (`packages/prediction-engine`: `20 files / 93 tests`; `@sports/web test:brand-safety`: `19 files / 5,362 tests`; `@sports/web test:cockpit`: `23 files / 261 tests`) -> PASS
- `tsc --noEmit` (`packages/prediction-engine` & `apps/web`), `node scripts/trust-gate.mjs` (`5,039` files), `node apps/mobile/scripts/lint-rules.js` (`48` files, `0` violations), `python scripts/guardrails/connected-workflow-dossier-guard.py` -> PASS
- **Resolved Local & Production Prerequisites:**
  1. Additive Neon Prisma migration `20261205020000_add_ingest_cursors_dreaming_and_sorted_leaderboards` applied cleanly on `main` and Vercel production deployment `dpl_3YFD3UWdNyxsBWTYSFDWLtGobcod` confirmed `READY` on `https://www.galaxysportsedge.com`.
  2. Official `nflverse-data` `play_by_play_2018.csv.gz` (`18,408,874` bytes) and `injuries_2018..2023.csv` downloaded locally (`data/nflverse/.gitignore` keeps raw injury CSVs untracked).
  3. Weather packages (`icechunk==2.4.1`, `obstore==0.12.1`, `zarr==3.4.2`, `pyproj==3.8.0`, `xarray==2026.7.0`) installed in Python 3.13 and pinned in `intelligence/weather/requirements-weather.txt`.
  4. GitHub CI status: `Test, type-check, lint, Prisma`, `Build`, `Codacy Static Code Analysis`, `All guardrails`, `Trust gate`, `Brand safety`, `Analyze (javascript-typescript)`, `CodeQL`, `pytest (Python 3.11)`, `pytest (Root Spine & Intel-Plus)`, and `epistemic-gate` Step 7 (`Run Epistemic Walk-Forward Calibration Gate`) all completed `success`. `epistemic-gate` Step 8 (`Run Full Pytest Suite`) inherits `origin/main` (`4013c0d56`, run `47498099331`: `130 failed, 2641 passed, 10 errors`) due to untracked runner parquets (`data/nflverse/pbp/w11_w12_live/games.parquet`), improving on PR #1373 to `129 failed, 2657 passed, 10 errors` (+16 passing tests, zero regressions).
