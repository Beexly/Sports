# Wave AA Audit: GSE-Omega v3.0 Full State-Space, Graph-Laplacian Resistance & 4-Family Logit GRPO-LOO

- **Causal Spine Coverage**: `7548` rows (`1999-2026`, REG+POST) with `12` orthogonal core features (`elo_diff`, `ts_diff`, `kalman_margin`, `mom_diff`, `lap_diff`, `r_eff`, `mackay_mod_ts`, `qb_epa_diff`, `qb_pass_epa_diff`, `qb_rush_epa_diff`, `qb_sack_epa_diff`, `qb_qbr_diff`) + orthogonalized `rd_roster_qb_synergy`
- **Additive LanceDB Mind Index**: `20260` docs (`native_lancedb=True`)
- **Total Matrix Equations**: `10057` (`EQ-WAA-001`..`EQ-WAA-006`, `matrix_sha256` updated)

## Real Local Zero-Peek REG+POST Benchmarks (Zero Market Lines)
- **Inner Dev (`2016-2021`, n=6125)**: `v2_baseline=0.21787` -> `pruned_12=0.21810` -> `spliced=0.21778` (`L2_base=95.0`)
- **Full 10-Season OOS (`2016-2025`, n=2751)**: `v2=0.6470 / brier=0.21851` vs `v3_master=0.6518 / brier=0.21804` (`DM z=-1.493`, `p_one=0.0678`, `cox_slope=1.09199`, `ece=0.03047`, `coherence=100.0%`)
- **Blind Unseen (`2022-2025`, n=1136)**: `v2=0.6461 / brier=0.21941` vs `v3_master=0.6488 / brier=0.21862`
- **Holdout `2026` (n=161)**: `v2=0.6398 / brier=0.21505` vs `v3_master=0.6149 / brier=0.21537`
- **Margin ACI Coverage (`2016-2025`)**: `80%=0.7997`, `90%=0.9`, `MAE=10.076 pts`, `RMSE=12.988 pts`
