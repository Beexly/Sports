# December 2026 Research Implementation Wave - Handoff

Branch: `feat/dec2026-research-sweep-implementation` (stacked cleanly on `origin/main` at `4013c0d56`, post PR #1370 and PR #1372).

## Commits Landed on Branch

1. `6c490a2c4` - `feat(ws1): audit stadium azimuth registry and pin Exp A weather/FG physics`
2. `502100d45` - `feat(ws2): add Dynamical Icechunk 2.0 and open-access PARDIG-NRT weather stores`
3. `bd8027f9a` - `feat(ws3): add Pooled Normalized-GCACI, SARC-CP sweep, and ACI/Kelly wall`
4. `3c61e368a` - `feat(ws4): add non-market resolution engine, BOCPD/Sinkhorn props, and QB drag`
5. `a31084247` - `feat(ws5): extend 8x8 empirical residual copula with DST/cross pairs, dilution, and late-swap`

## Walk-Forward Metrics (2022-2025 Disjoint OOS, Zero Market Inputs)

Selection fits ran strictly on `2019-2021` and were checked against `2022-2025` via `assert_disjoint`.

### WS4 - Non-Market Resolution Model (`data/calibration/ws4_resolution_eval_2022_2025.json`)

Evaluated across `1,136` disjoint `2022-2025` NFL games using Passing/Rushing weighted Ridge (`alpha=20.0`), Kalman state-space ratings (`Q=0.005, R=0.015, HFA=1.56, static_bye_boost=0.0, wc_night_oof_enabled=false`), PFF snap-weighted injury deltas, Friday `P(miss)` with team-honesty EB shrinkage (`k=25`), and direct QB starter-vs-backup EPA/DB gap (`-0.08` prior when `< 100` dropbacks):

| Metric | Value | Baseline (`0.23986`) / Gate |
|---|---|---|
| Raw Brier (`2022-2025`) | `0.232904` | `-0.006956` delta (beat baseline) |
| Reliability | `0.002930` | Well-calibrated (`< 0.003`) |
| Resolution | `0.016002` | Sharp separation |
| Uncertainty | `0.247117` | Climatological game variance |
| Log-Loss | `0.657803` | Strictly non-market |
| Sequential E-process (`E >= 20` & `dBrier <= -0.0005`) | `900.821` | `passes_recalibration_gate: true` |

Walk-forward `2019-2021` prop/drag fits (`data/calibration/ws4_walkforward_params_2019_2021.json`):
- BOCPD hazard betas on snap share: `beta_0 = -3.2`, `beta_1 = 1.0`, `beta_2 = 1.5` (`oof_mse = 0.027744`).
- Empirical-Bayes TPRR shrinkage denominator: `k_0 = 60.0` (`n_wr_pairs = 703`, `stability_mse = 0.006391`).
- Skill bracket saturation (`W_vac > 0.35`): `lambda_sat = 1.5` (`skill_transitions_n = 201`).
- OL pressure-interaction slope: `ol_delta_p_press_slope = 0.002797` (`VERIFIED_2019_2021`, `ol_transitions_n = 485`).
- Wired cleanly into `scripts/ops/build_nfl_analytics_snapshots.py` (removed `vegas_adj = impliedTotal / 22.5` from `model_proj`) and regenerated Week 13 snapshots (`744,122` bytes total).

### WS3 - Small-Sample Conformal / ACI Pooling (`data/calibration/ws3_pooled_gcaci_eval_2022_2025.json`)

Evaluated across `1,139` disjoint `2022-2025` games (`2019-2021` selection: `best_kappa = 50`, `best_gamma = 0.03`, `HG-CRC N_min = 30`):

| Stratum | `n` | Legacy `kappa=200` Coverage | `Pooled Normalized-GCACI` Coverage | Legacy Half-Width | Pooled Half-Width |
|---|---|---|---|---|---|
| `global` | `1,139` | `0.9034` | `0.8973` | `22.992` | `22.763` |
| `outdoor` | `777` | `0.9048` | `0.8983` | `22.945` | `22.997` |
| `wind_10_14` | `145` | `0.9103` | `0.9034` | `22.807` | `22.828` |
| `wind_15+` | `65` | `0.9538` | `0.9385` | `22.553` | `22.532` |

Architectural wall verified in Python AST + Vitest (`kelly-aci-wall.test.ts`): ACI interval widths are never passed into any Kelly sizing denominator.

### WS1 & WS2 Summary

- `data/weather/stadium_table.csv` (33 rows, 32 teams with `BUF_1973` vs `BUF_2026`, `ATL 90.0` `UNVERIFIED`, `HOU Reliant Stadium / NRG Stadium` `UNVERIFIED`, 10 `VERIFIED` open/retractable venues with `ARI` gated on `roofOpen`, 11 `PARTIAL` gated OFF, 4 `DOME_INACTIVE` with verified Superdome longitude `-90.0812` rejecting `-90.811111`).
- Exp A FG fit (`scripts/research/fit_expA_weather_fg.py` -> `data/engine/expA_results.json`): `intercept = 6.645596`, golden `fgMakeProb(50, 0, false) = 0.704870` (eval `2022-2025`: `brier = 0.114423`, `log_loss = 0.366283`).
- `intelligence/weather/dynamical_icechunk_store.py` & `pardig_nrt_store.py`: Icechunk 2.0 `s3_storage` with exact timeouts/retries, HRRR LCC projection, unit conversions (`*3600`, `*2.236936`, `*1000`, `lon % 360`), GEFS NaN masks, and `PardigLeakageError` pre-kickoff wall.

### WS5 - Newly Measured 8x8 Empirical Residual Correlations (`data/engine/expC_copula_8x8_residuals.json`)

Fitted on `3,790` team-games (`2019-2025`, zero market inputs, trailing-4-game causal residuals); matrix is naturally strictly positive-definite (`min_eigenvalue = 0.539985` before and after SPD check) while preserving the 6 verified core correlations (`QB-WR1 0.274`, `QB-WR2 0.236`, `QB-TE1 0.178`, `QB-RB1 0.054`, `QB-OppWR1 0.068`, `WR1-WR2 0.020`):

- `RB1_SameDST`: `+0.0748`
- `DST_OppQB`: `-0.3045`
- `DST_OppWR1`: `-0.1396`
- `DST_OppRB1` / `RB1_OppDST`: `-0.1895`
- `TE1_WR1`: `-0.0268`
- `RB1_WR1`: `-0.0239`
- `RB1_TE1`: `-0.0200`
- `WR1_SameDST`: `-0.0770`
- `DST_OppDST`: `-0.1871`

Implemented in `packages/prediction-engine/src/dfs/stack-copula.ts` with `1.13x` GPP-only Q5 uplift (cash stays `1.0x`), `reconcileTotalToResidualCorr`, `dilutedGppPayout` (conserving exact `-rake` ROI), `sampleExposureBandedField` (`DST`/`TE` scarcity priority), and `conditionalLateSwapClamped` (`variance = 0.0` on locked slots).

## Verification Summary (Post-Final Edit)

- `pytest` (26 passed across `tests/weather/`, `tests/calibration/`, `tests/models/test_ws4_situational_props_and_resolution.py`, `tests/dfs/`, `tests/unit/test_nfl_analytics_snapshots.py`, `tests/streaming/test_ws1_intake_change_hash_gate.py`). Note: unrelated legacy test collection inside `tests/models/` failed when run un-filtered due to missing optional `quantile_forest` and untracked `engine.kernels`.
- `vitest` (`packages/prediction-engine`: 6 files / 29 passed; `apps/web`: 6 files / 456 passed).
- `ruff check`, `eslint --max-warnings=0`, `tsc --noEmit` (`packages/prediction-engine` & `apps/web`), `node scripts/trust-gate.mjs` (`5,039` files), `python scripts/guardrails/connected-workflow-dossier-guard.py`: all passed.

## Blocked / Missing Local Items & PR #1372 / Vercel Deploy Note

1. **Historical 2018 PBP & 2019-2023 injury CSVs**: Local disk holds `pbp_2019.csv.gz` through `pbp_2025.csv.gz` (`pbp_2018` absent) and `injuries_2024..2026.csv` (`2019-2023` injury CSVs absent). All 2019-2021 walk-forward fits and `expC_copula.py` ran cleanly across `2019-2025` using local snap counts (`2019-2025`) and rosters (`2019-2025`).
2. **Optional Weather Store Python Packages**: `icechunk`, `obstore`, `zarr`, and `pyproj` are not installed in Python 3.13 locally; WS2 provides a pure-math spherical HRRR LCC fallback and injected-module tests. Live cloud weather fetches require installing `icechunk>=2.0`, `obstore`, `zarr`, and `pyproj`.
3. **PR #1372 Merged + Pre-existing Vercel Migration Block**: PR #1372 merged to `main` (`4013c0d56`). `npx vercel inspect dpl_5JYL7RCDVFUYA1auG1jgLxwqBCKu --logs` showed Vercel failed closed on `scripts/deploy/migrate-if-configured.mjs` because PR #1369 (`188152ae7`) left `20261205020000_add_ingest_cursors_dreaming_and_sorted_leaderboards` unapplied on live Neon (`repo=13 applied=65`) and `DIRECT_URL` unreachable during the Neon Sleep Window (`02:30-06:30 CT`). Apply the pending PR #1369 migration and redeploy Vercel after `06:30 CT`.

## Command to Open PR

```bash
git push -u origin feat/dec2026-research-sweep-implementation
gh pr create --base main --head feat/dec2026-research-sweep-implementation \
  --title "feat(research): December 2026 primary-source research wave (WS1-WS5)" \
  --body-file HANDOFF_DEC2026_RESEARCH_WAVE.md
```


---

## December 5, 2026 Finalization Addendum (Phases 2-4 Verification)

- **Branch & PR:** `feat/dec2026-research-sweep-implementation` ([PR #1373](https://github.com/Beexly/Sports/pull/1373))
- **Phase 1 Production Prerequisite Verified (`main`):** Additive Neon Prisma migration `20261205020000_add_ingest_cursors_dreaming_and_sorted_leaderboards` applied cleanly and live production deployment `dpl_3YFD3UWdNyxsBWTYSFDWLtGobcod` confirmed Ready on `https://www.galaxysportsedge.com`.
- **Phase 2 (WS4 GRAPA + WS5 Copula Sync):**
  - Replaced heuristic bet sizing in `scripts/ops/run_ws4_walkforward_eval.py` with causal empirical-GRAPA (`_grapa_lambda`: `0.85` warm prior, `clip(mu / max(1e-4, var + mu^2), 0.0, 0.90)` after 25 games).
  - Rebuilt Week 13 `apps/web/lib/nfl-analytics/*.json` snapshots (`build_nfl_analytics_snapshots.py`).
  - Updated `scripts/research/expC_copula.py` (`--pbp-dir`, `--roster-dir`, `--out` CLI/env overrides + exclusion of opponent non-offensive TDs `eff_pa = max(0.0, opp_pts - 6.0 * non_off_tds[(gid, opp)])` before `_dk_pa_bonus`) yielding `data/engine/expC_copula_8x8_residuals.json` (`n_team_games=3790`, `min_eig_spd=0.547345`).
  - Synced `packages/prediction-engine/src/dfs/stack-copula.ts` with the updated 8x8 matrix (`STACK_COPULA_MIN_EIGENVALUE=0.547345`), Wave 3 out-of-sample copula benchmark (`0.1011` Gaussian vs `0.1002` vine vs `0.0947` Student-t), mandatory `1.13x` GPP tail uplift guard, flat `0.513` QB-WR1 correlation law, and 9-unique-slot `FLEX`-aware DK Classic sampler.
- **Phase 3 (`2018-2023` Injury + `2018` PBP Backfill Refit):**
  - Downloaded official `nflverse-data` `play_by_play_2018.csv.gz` (`18,408,874` bytes) and `injuries_2018..2023.csv` (`data/nflverse/.gitignore` updated; raw CSVs remain untracked).
  - Strictly disjoint `2022-2025` regular-season eval (`n=1,087` vs Exp B `0.23986`): pre-backfill `raw_brier=0.231481`, `reliability=0.001891`, `resolution=0.016845`, `e_process_vs_expB=5.328` -> post-backfill (`2018` warmup + `2018-2025` injury CSVs): `raw_brier=0.231586`, `reliability=0.0013` (tighter calibration), `resolution=0.016081` (vs Exp B `0.00981`), `delta_brier_vs_expB=-0.008274`, `e_process_vs_expB=4.873`. Online recalibration remained `BYPASSED` (`post_online_recalibration=0.232966`, `e_process_post_recal_vs_pre=0.925 < 20`). Non-tie (`n=1,136`): `raw_brier=0.231616`, `reliability=0.00227`, `resolution=0.016474`.
- **Phase 4 (Live Cloud Weather Stores & Dependency Pins):**
  - Pinned verified Python 3.13 packages in `intelligence/weather/requirements-weather.txt` (`icechunk==2.4.1`, `obstore==0.12.1`, `zarr==3.4.2`, `pyproj==3.8.0`, `xarray==2026.7.0`).
  - Added `scripts/smoke_test_weather_stores.py` verifying live AWS Dynamical Icechunk 2.0 reads at Paycor Stadium (`CIN`): HRRR (`2.565s` open / `1.738s` slice, `lcc_diff_m=6.38e-10`), GEFS 35-day 31-member ensemble (`1.98s` open / `1.058s` slice, ordered `p10-p90` wind bands `2.438..4.702` mph), `PardigLeakageError` enforcement, and public PARDIG-NRT Zarr v3 metadata (`HTTP 200`, `zarr_format=3`) over verified TLS.
- **Full Wave 1 Gate Matrix (All Exit Code 0):**
  - `python scripts/smoke_test_weather_stores.py` -> PASS
  - `ruff check` (all Wave 1 Python modules, `scripts/ops/build_nfl_analytics_snapshots.py`, `offline_replay`, WS2-WS5 + snapshot tests) -> PASS
  - `pytest` (`28 passed in ~1.6s`: WS1 streaming hash gate + WS2 weather + WS3 pooled GCACI/Kelly + WS4 GRAPA/resolution + WS5 `non_off_tds` copula + Week 13 snapshots) -> PASS
  - `vitest` (`20 files / 93 tests`: `packages/prediction-engine/src/weather`, `packages/prediction-engine/src/dfs`, `edge-lab/features`, `kelly-aci-wall`, `stadium-registry`) + `tsc --noEmit -p packages/prediction-engine/tsconfig.json` -> PASS
  - `node scripts/trust-gate.mjs`, `node apps/mobile/scripts/lint-rules.js` (`48` files, `0` violations), `python scripts/guardrails/connected-workflow-dossier-guard.py` -> PASS
