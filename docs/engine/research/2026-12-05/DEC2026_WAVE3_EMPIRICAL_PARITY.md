# December 2026 Wave 3 Empirical Parity & Phase 2-4 Audit

Date: 2026-12-05
Branch: `feat/dec2026-research-sweep-implementation` (PR #1373)

## 1. WS4 Walk-Forward Resolution Audit (Zero-Market Features)

Evaluation compares pre-backfill runs (`injury_csv_seasons_present = [2024, 2025]`) against the full backfill refit (`warmup = [2018]`, `selection = [2019, 2020, 2021]`, `eval = [2022, 2023, 2024, 2025]`, `injury_csv_seasons_present = [2018..2025]`) using causal empirical-GRAPA weighting.

### Regular-Season Exact Intersected Benchmark (`n = 1,087` vs Exp B `0.23986`)

| Variant | Raw Brier | Reliability | Resolution | Log-Loss | Delta Brier vs Exp B | E-Process vs Exp B |
|---|---|---|---|---|---|---|
| Pre-Backfill (`[2024, 2025]` CSVs) | `0.231481` | `0.001891` | `0.016845` | `0.654193` | `-0.008379` | `5.328` |
| Post-Backfill (`2018` PBP + `[2018..2025]` CSVs + GRAPA) | `0.231586` | `0.001300` | `0.016081` | `0.654744` | `-0.008274` | `4.873` |

- **Post-Online-Recalibration Check:** `raw_brier=0.232966`, `delta_brier_post_recal_vs_pre=+0.00138`, `e_process_post_recal_vs_pre=0.925` (`< 20` threshold). Recalibration gate verdict remains `BYPASSED`, preserving zero out-of-sample degradation.
- **All Non-Tie Games (`n = 1,136`):** Pre-recal `raw_brier=0.231616`, `reliability=0.00227`, `resolution=0.016474`, `log_loss=0.65537`, `delta_brier_vs_expB=-0.008244`, `e_process_vs_expB=4.827`.
- **Walk-Forward Fit Parameters (`2019-2021`):** `lambda_sat=0.109313` (`skill_transitions_n=277`), `ol_delta_p_press_slope=0.003172` (`ol_drag_status=VERIFIED_2019_2021`, `ol_transitions_n=627`), `ridge_alpha=20.0`, `selection_brier=0.234322`.

## 2. WS3 Pooled GCACI Coverage & Kelly Firewall

- Overall 90% empirical coverage on `2022-2025` (`data/calibration/ws3_pooled_gcaci_eval_2022_2025.json` `pooled_normalized_gcaci`): `global` (`n=1,139`) `0.8982` (`coverage_err=0.0018`), `outdoor` (`n=777`) `0.9022`, `wind_10_14` (`n=145`) `0.9103`, `wind_15+` (`n=65`) `0.9385`, and `wind_10+` (`n=210`) `0.919` (`pruned_windy_games_routed_to_outdoor=0`), with strict architectural isolation preventing ACI interval widths from entering any Kelly sizing denominator.

## 3. WS5 DFS Stack Copula & Correlation Laws

- **Out-of-Sample Model Selection:** Gaussian copula wins joint log-score (`0.1011` vs vine `0.1002` vs Student-t `0.0947`) and remains primary.
- **Tail Dependence & Stack Laws:** Mandatory `1.13x` GPP upper-tail uplift remains enforced (fail-closed unless explicitly opted out via `allowUnupliftedGpp`), alongside flat `0.513` QB-WR1 correlation scaling.
- **Updated 8x8 Residual Matrix (`scripts/research/expC_copula.py`):** Excluding opponent non-offensive TDs before calculating DK DST PA bonuses (`n_team_games=3790`) yields `min_eig_spd=0.547345` across `QB, WR1, WR2, TE1, RB1, OppWR1, DST, OppDST`, synced into `packages/prediction-engine/src/dfs/stack-copula.ts` with 9-unique-slot `FLEX`-aware lineup generation.

## 4. Phase 4 Live Cloud Weather Verification (`scripts/smoke_test_weather_stores.py`)

- **AWS Dynamical `noaa-hrrr-analysis/v0.2.0.icechunk`:** Opened in `2.565s`, sliced at Paycor Stadium (`CIN`, `39.0954645, -84.5160488`) in `1.738s`; CF-derived `pyproj` LCC matches `wgs84_to_hrrr_lcc` within `6.38e-10` meters (`temp_c=14.312`, `wind_mph=1.626`, `precip_mm_h=0.0`).
- **AWS Dynamical `noaa-gefs-forecast-35-day/v0.2.0.icechunk`:** Opened in `1.98s`, sliced in `1.058s` across all `31` ensemble members (`p10=2.438`, `p25=3.112`, `p50=3.657`, `p75=4.077`, `p90=4.702` mph).
- **PARDIG-NRT (`pardig_1`):** Verified `PardigLeakageError` blocks `pre_kickoff`, pre-game+2h windows, and future `run_stamp` values; public `predictions.zarr/zarr.json` confirmed live (`HTTP 200`, `zarr_format=3`, `latitude`, `longitude`, `precipitation`, `time`) in `0.123s` via standard OS-verified TLS.
