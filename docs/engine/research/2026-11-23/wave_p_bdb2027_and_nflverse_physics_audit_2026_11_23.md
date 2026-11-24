# Wave P: NFL Big Data Bowl 2022-2027, Combine-Transfer & nflverse Physics Audit (2026-11-23)

- **Catalog Coverage:** `41` unique URLs deduplicated cleanly from `53` submitted tokens (`11` repeated URLs logged). `CC-BY-NC-4.0` BDB 2027 competition weights & `GPL-3.0` (`nflverse-pfr`) strictly isolated (`production_allowed: false`).
- **Equation Matrix:** `total_equations = 9983` (`EQ-WP-STRAIN-001` .. `EQ-WP-TRENCH-DYAD-007`).

## 1. Local Combine-to-NFL Empirical Transfer (`combine_2000_2026` x `kaggle_bdb2027_public_enrichment`, n=1265)
- `speed_score` -> `fantasy_ppr` (`n=868`): Spearman rho=`+0.07554`, p=`0.02605`, BH q=`0.02605`, sig=`True`
- `tee_rel` -> `fantasy_ppr` (`n=868`): Spearman rho=`+0.28845`, p=`4.284e-18`, BH q=`0`, sig=`True`
- `sayers_w` -> `off_snap_pct` (`n=946`): Spearman rho=`+0.17509`, p=`5.953e-08`, BH q=`0`, sig=`True`
- `tee_abs` -> `targets` (`n=868`): Spearman rho=`-0.24837`, p=`1.14e-13`, BH q=`0`, sig=`True`

## 2. Real `nfl4th` (113,156 Plays) & `Jopared` Draft-Capital Trench 9-Season OOS Ablation
- `nfl4th` recommendation agreement on 1,500 2016+ 4th downs: `0.766`
- Spread GLM Brier Base: `{'n': 2231, 'wins': 1097, 'losses': 1134, 'accuracy': 0.4917, 'brier': 0.25047, 'log_loss': 0.6941}` vs +Wave P (`f7_fourth_down_wpa_diff` + `f4_trench_draft_capital_diff`): `{'n': 2231, 'wins': 1094, 'losses': 1137, 'accuracy': 0.4904, 'brier': 0.25046, 'log_loss': 0.69407}` (delta `-0.000010`)
- Totals GLM Brier Base: `{'n': 2269, 'wins': 1183, 'losses': 1086, 'accuracy': 0.5214, 'brier': 0.24892, 'log_loss': 0.69099}` vs +Wave P: `{'n': 2269, 'wins': 1228, 'losses': 1041, 'accuracy': 0.5412, 'brier': 0.24836, 'log_loss': 0.68988}` (delta `-0.000560`)

## 3. Physics Kernel Verification
- `compute_pass_rush_strain`: `strain_rate = 6.061922 s^-1`, `peak_strain = 1.37931`
- `fit_sprint_exponential_kinematics`: recovered `v_max = 10.4 yd/s`, `tau = 1.25 s`, RMSE = `0.0 yd`
- `compute_combine_biomechanical_power` (205 lb WR, 4.38s 40yd, 37.5" vert): `Sayers = 7938.96 W`, `TEE_abs = 6394.73 J`, `eta = 0.8901`
