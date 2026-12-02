# Wave 4-5 Walk-Forward OOS Ablation & Fail-Revert Ledger (2026-12-02)

Generated: `2026-12-01 23:54:49 CST`
OOS Parquet SHA-256: `6c7ae19526765ba61915e77848e56aa97271929d336d13fc5bfc12f819403012` (`2913` rows, `bookmaker_features_count=0`)
Canonical Champion: `shadow4_logit_equal` (`2018-2026 Brier=0.216947`, `2022-2026 Brier=0.216659`)

## 5-Seed Walk-Forward Ablation Results (`seeds: 42, 137, 256, 777, 2026`)
| Candidate / Baseline | OOS Brier | Delta vs `shadow4` | Seeds Passed | Verdict |
|---|---:|---:|---:|---|
| `baseline_p_v21` | 0.218120 | +0.001174 | 0/5 | **FAIL_REVERT** |
| `baseline_p_v55` | 0.217224 | +0.000277 | 0/5 | **FAIL_REVERT** |
| `cand_rest_logit_ridge` | 0.216939 | -0.000008 | 0/5 | **FAIL_REVERT** |
| `cand_outdoor_aero_wind_logit` | 0.216994 | +0.000047 | 0/5 | **FAIL_REVERT** |
| `cand_hierarchical_slice_shrink` | 0.217143 | +0.000196 | 0/5 | **FAIL_REVERT** |
| `cand_venn_abers_minimax` | 0.218052 | +0.001105 | 0/5 | **FAIL_REVERT** |
| `cand_simplex_logit_opt` | 0.216947 | +0.000000 | 0/5 | **FAIL_REVERT** |

## Grouping-Loss & Slice Calibration Audit (`shadow4_logit_equal`, `2018-2026`)
| Slice | N | Brier | 10-Bin ECE | Signed Bias (`y - p`) |
|---|---:|---:|---:|---:|
| `global_2018_2026` | 2381 | 0.216947 | 0.031344 | -0.004012 |
| `recent_2022_2026` | 1298 | 0.216659 | 0.038244 | -0.000537 |
| `dome` | 709 | 0.217562 | 0.055795 | -0.038720 |
| `outdoor` | 1672 | 0.216686 | 0.030832 | +0.010705 |
| `early_season_wk1_6` | 828 | 0.227911 | 0.041354 | -0.027241 |
| `late_season_wk12_plus` | 919 | 0.212248 | 0.036271 | +0.004410 |
| `home_favored_proj` | 1444 | 0.210224 | 0.029445 | -0.003577 |
| `home_dog_proj` | 937 | 0.227307 | 0.038931 | -0.004683 |

## Omega v5.6 Conformal, Copula, SAVI Drift & Fail-Closed Probes
- `NexCP (rho=0.995, alpha=0.20)`: quantile `0.588415`, ESS `397.81`
- `Student-t SGP (nu=5.0)`: `p_t=0.25565` vs `p_gauss=0.2561` vs `p_indep=0.16588`, tail dependence `0.182134`
- `SAVI` clean `2022-2026`: `wealth_max=1.043434`, `alarm_triggered=False`
- `SAVI` +0.14 drift probe: `wealth_max=3.241131668110471e+24`, `alarm_triggered=True`, `alarm_index=121`
- Fail-closed guards (`BitemporalLeakageError`, `DataGapError`, zero-bookmaker ban): `all_fail_closed_ok=True`

## Week 11 & Week 12 Pre-Kickoff Holdout Audit
- Week 11 sealed dossiers found locally: **0** (Zero sealed Week 11 JSON dossiers present in data/engine/; holdout audit covers Week 12 sealed dossiers + XLSX + nflreadpy settled scores.)
- Week 12 sealed dossiers audited vs `nflreadpy` settled scores: **16** games, ML accuracy **11/16**, mean ML Brier `0.202723`, unfiltered model spread lean `7/15`
- MNF `CAR @ TB` settled final: `{'away_score': 38, 'home_score': 20, 'home_margin': -18, 'total_points': 58, 'home_win': 0.0}`
