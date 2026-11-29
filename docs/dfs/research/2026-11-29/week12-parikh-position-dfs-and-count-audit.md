# Week 12 Parikh Per-Position DFS Features, Count Constitution & D/ST Tier Audit

- Generated UTC: `2026-11-29T09:57:14.884587+00:00`
- Season / Target Week: `2026` Week `12`
- Protocol: `walk_forward` (`train_time_idx < val_time_idx`, zero full-panel leakage)
- Era Field: `2024-2026_dynamic_kickoff_modern_nfl`
- Refit Cadence: `weekly_tuesday_post_mnf_walk_forward`
- Calibration Digest SHA-256: `054f6dc826be56431fe6ec339d25b3d9ee11e4771e731e33128a0cbee30794f3`

## 1. Item H & Item R: Strict Per-Position Features & Expanding-Window Walk-Forward (2026 W2-W11)

| Position | Distinct Features Retained | Optimal k_KNN | Ridge lambda_1SE | W2-W11 Weekly Wins vs Shared 4-Feat | Block F-Stat (p-value) | Max VIF After |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `QB` | 9 | 100 | 199.5262 | 7/10 | 24.2526 (1.32e-47) | 4.5593 |
| `RB` | 7 | 100 | 199.5262 | 4/10 | 159.8449 (4.42e-274) | 5.0206 |
| `WR` | 7 | 40 | 199.5262 | 6/10 | 210.9083 (0) | 9.108 |
| `TE` | 7 | 80 | 199.5262 | 9/10 | 104.0213 (6.8e-159) | 8.4725 |
| `K` | 9 | 200 | 199.5262 | 4/10 | 1.7997 (0.0647) | 2.6646 |
| `DST` | 8 | 80 | 199.5262 | 7/10 | 6.1574 (9.78e-08) | 6.1845 |

### Walk-Forward Anti-Leakage Verification
- Expanding `< time_idx` league, position, and opponent-allowed baselines (`_strict_expanding_prior_time_mean`).
- In-fold feature screening (`_screen_features_strictly_in_fold`), `StandardScaler`, and chronological expanding-window CV (`_select_ridge_lambda_1se_expanding_cv`, `train_time_idx < val_time_idx`, never `week % 5`) inside every walk-forward step `< w`.
- Parikh `(f1 - f2) - (f3 - f4)` constant collapse replaced with centered `f2 = f1 - pos_prior_mean` and `f4 = f3 - league_allowed_prior_mean` (`Var_p > 0` verified).

## 2. Item S: Count-Model Exposure Offsets, Lindsey 7-Parameter Family & Parikh Eq. 2.1 Flooring

| Market | Selected Family | Exposure Offset | Var / E[Y] | NB2 alpha_hat | OOS NB2 LogLik | OOS Poisson LogLik |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `QB_pass_attempts` | `NB2` | `log(offense_snaps)` | 4.3444 | 0.023571 | -3.08139 | -3.07546 |
| `RB_rush_carries` | `NB2` | `log(offense_snaps)` | 6.4162 | 0.140879 | -2.41602 | -2.53984 |
| `WR_targets` | `NB2` | `log(offense_snaps)` | 3.2914 | 0.05992 | -2.03444 | -2.05534 |
| `TE_targets` | `NB2` | `log(offense_snaps)` | 2.6065 | 0.041575 | -1.94646 | -1.97921 |
| `SKILL_receptions` | `NB2` | `log(offense_snaps)` | 2.4664 | 0.079018 | -1.63591 | -1.65354 |
| `SKILL_total_tds` | `NB2` | `log(offense_snaps)` | 1.117 | 0.094002 | -0.53489 | -0.53526 |

- Lindsey 7-parameter flexible exponential family vs 2-parameter Gamma/Normal OOS delta:
  - `WR_receiving_yards`: `flexible_vs_parametric_delta = -0.003633` (`best_2param = Gamma`)
  - `SKILL_ppr_fantasy_points`: `flexible_vs_parametric_delta = 0.03214` (`best_2param = Gamma`)
- Parikh Eq. 2.1 per-component `floor()` audit (`294 pass yds, 2 pass TD, 2 INT, 37 rush yds, 1 rush TD, 1 FL`):
  - Exact ESPN floored points: `22` vs unfloored `23.46` (upward drift `1.46`).

## 3. Item Z: Substitute Target Validation, Bidirectional S3P Patterns & Real Week 12 PBP D/ST Tiers

- `effective_drive`: `n_pos=1631`, `n_neg=1675`, `P(score|pos)=0.717351` vs `P(score|neg)=0.064478`, `chi2=1485.3581` (`p=0.0`), `validated=True`
- `quality_redzone_trip`: `n_pos=385`, `n_neg=783`, `P(score|pos)=0.716883` vs `P(score|neg)=0.598978`, `chi2=15.5322` (`p=8.111345861074748e-05`), `validated=True`
- Week 11 identical-game `substitute_target_delta`: `n=26`, substitute MAE `8.1286` vs direct control MAE `7.9827` (`improvement=-0.1459`).
- Bidirectional Takeuchi S3P patterns: `80` positive (`scoring`) and `75` negative (`not_scoring`) patterns reported.

### Real 2026 W1-W11 PBP Matchup-Driven Week 12 D/ST Tier Projections (Top 12)

| D/ST | Opp | Game ID | Exp PA | Exp YA | Exp Sacks | Matchup TO Rate | Parikh 8-PA+9-YA Pts | DK Tier Pts |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `MIN D/ST` | `ATL` | `2026_12_ATL_MIN` | 13.14 | 277.76 | 3.33 | 0.04173 | 12.5979 | 12.4052 |
| `NE D/ST` | `LAC` | `2026_12_NE_LAC` | 18.43 | 299.7 | 4.57 | 0.02605 | 10.4059 | 10.2438 |
| `CIN D/ST` | `NO` | `2026_12_NO_CIN` | 19.14 | 330.89 | 3.143 | 0.02818 | 8.5348 | 9.1048 |
| `NYG D/ST` | `IND` | `2026_12_NYG_IND` | 18.6 | 260.24 | 2.122 | 0.03368 | 9.7594 | 8.787 |
| `SF D/ST` | `SEA` | `2026_12_SEA_SF` | 19.01 | 312.65 | 1.574 | 0.03323 | 8.5468 | 8.6556 |
| `JAX D/ST` | `TEN` | `2026_12_TEN_JAX` | 13.38 | 268.52 | 1.439 | 0.02693 | 8.9219 | 8.5254 |
| `NYJ D/ST` | `MIA` | `2026_12_NYJ_MIA` | 18.01 | 269.46 | 3.554 | 0.01714 | 8.622 | 7.857 |
| `TB D/ST` | `CAR` | `2026_12_CAR_TB` | 22.11 | 327.27 | 2.291 | 0.02853 | 7.4106 | 7.7326 |
| `LV D/ST` | `CLE` | `2026_12_LV_CLE` | 25.02 | 364.77 | 3.69 | 0.0264 | 6.4247 | 7.7033 |
| `HOU D/ST` | `BAL` | `2026_12_BAL_HOU` | 20.27 | 331.01 | 3.619 | 0.01901 | 7.177 | 7.687 |
| `DEN D/ST` | `PIT` | `2026_12_DEN_PIT` | 20.28 | 335.24 | 3.576 | 0.0129 | 6.8637 | 7.4874 |
| `GB D/ST` | `LA` | `2026_12_GB_LA` | 24.55 | 375.33 | 1.676 | 0.03632 | 5.8296 | 7.4427 |

## 4. Delivery 23 #4: Bergman Expected-Max Showdown & Newell MMIP vs EFPIP Contest Objectives

- **Bergman et al. (`2112.07002v1`) 2-Entry Showdown (`2026_12_GB_LA`, 50-NN PSD Covariance)**:
  - Bergman 2-entry `E[max(Z1, Z2)] = 128.69246` (`corr_12 = 0.79352`) vs naive `EFPIP + 1-swap` `E[max(Z1, Z2)] = 126.96621` (`corr_12 = 0.94281`, gain `+1.72625`).
  - Uncorrelated diagonal-Sigma makespan check: `bergman_diag_expected_max = 128.46112` vs `efpip_diag_expected_max = 127.22829`.
- **Newell (2017) Classic `MMIP` (Fine-Tail `z=4.26489`, step `0.00001`, 61-Partition SD) vs `EFPIP` (Double-Up)**:
  - `EFPIP` (Double-Up Cash): `mu = 157.2352`, `sigma_pwl = 26.9759`, `double_up_cash_prob = 0.53324`, `expected_gpp_payout = 4.0733`.
  - `MMIP` (Tiered GPP): `mu = 152.4305`, `sigma_pwl = 32.7511`, `double_up_cash_prob = 0.46891`, `expected_gpp_payout = 19.6869`.
