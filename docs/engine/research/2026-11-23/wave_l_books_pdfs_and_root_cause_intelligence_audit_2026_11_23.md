# Wave L 10-Season Multi-Dataset, Books/PDFs Corpus & Root-Cause Empirical Weighting Audit (2026-11-23)

## 1. Root-Cause Diagnosis & Corpus/Warehouse Coverage
- **10-Season Warehouse:** 16 multi-season nflverse tables (`1,017,735` total rows, `2016-2026 W11`) + QBR + Officials + 4th-Downs + Combine.
- **Books / PDFs / ArXiv / GSN Ingested into Local LanceDB Hybrid Mind Store:** `223` non-personal PDFs extracted, `308` equations honestly verified, `13170` total documents indexed.
- **Causal Game Matrix (`2016-2026`):** `2802` regular-season games wired across all 8 intelligence families (zero future leakage).

## 2. 9-Season OOS Game Walk-Forward (`2018-2026` Expanding Window vs Closing Line)
- **Spread ATS Overall:** `{'n': 2231, 'wins': 1123, 'losses': 1108, 'accuracy': 0.5034, 'brier': 0.25118, 'log_loss': 0.69553}` | Tiers: `{'conf_ge_0.500': {'n': 2231, 'wins': 1123, 'losses': 1108, 'win_rate': 0.5034, 'net_units': -87.091, 'roi_at_110': -0.039}, 'conf_ge_0.525': {'n': 1211, 'wins': 613, 'losses': 598, 'win_rate': 0.5062, 'net_units': -40.727, 'roi_at_110': -0.0336}, 'conf_ge_0.540': {'n': 711, 'wins': 370, 'losses': 341, 'win_rate': 0.5204, 'net_units': -4.636, 'roi_at_110': -0.0065}, 'conf_ge_0.560': {'n': 338, 'wins': 177, 'losses': 161, 'win_rate': 0.5237, 'net_units': -0.091, 'roi_at_110': -0.0003}}`
- **Spread ATS Outdoor:** `{'n': 1553, 'wins': 794, 'losses': 759, 'accuracy': 0.5113, 'brier': 0.25048, 'log_loss': 0.69412}` | Tiers: `{'conf_ge_0.500': {'n': 1553, 'wins': 794, 'losses': 759, 'win_rate': 0.5113, 'net_units': -37.182, 'roi_at_110': -0.0239}, 'conf_ge_0.525': {'n': 747, 'wins': 383, 'losses': 364, 'win_rate': 0.5127, 'net_units': -15.818, 'roi_at_110': -0.0212}, 'conf_ge_0.540': {'n': 379, 'wins': 196, 'losses': 183, 'win_rate': 0.5172, 'net_units': -4.818, 'roi_at_110': -0.0127}, 'conf_ge_0.560': {'n': 141, 'wins': 74, 'losses': 67, 'win_rate': 0.5248, 'net_units': 0.273, 'roi_at_110': 0.0019}}`
- **Spread ATS Indoor/Dome:** `{'n': 678, 'wins': 329, 'losses': 349, 'accuracy': 0.4853, 'brier': 0.25277, 'log_loss': 0.69875}` | Tiers: `{'conf_ge_0.500': {'n': 678, 'wins': 329, 'losses': 349, 'win_rate': 0.4853, 'net_units': -49.909, 'roi_at_110': -0.0736}, 'conf_ge_0.525': {'n': 464, 'wins': 230, 'losses': 234, 'win_rate': 0.4957, 'net_units': -24.909, 'roi_at_110': -0.0537}, 'conf_ge_0.540': {'n': 332, 'wins': 174, 'losses': 158, 'win_rate': 0.5241, 'net_units': 0.182, 'roi_at_110': 0.0005}, 'conf_ge_0.560': {'n': 197, 'wins': 103, 'losses': 94, 'win_rate': 0.5228, 'net_units': -0.364, 'roi_at_110': -0.0018}}`
- **Season 2026 OOS Split:** Overall `{'n': 156, 'wins': 88, 'losses': 68, 'accuracy': 0.5641, 'brier': 0.2435, 'log_loss': 0.68005}` | Outdoor `{'n': 108, 'wins': 61, 'losses': 47, 'accuracy': 0.5648, 'brier': 0.24497, 'log_loss': 0.68305}` | Dome `{'n': 48, 'wins': 27, 'losses': 21, 'accuracy': 0.5625, 'brier': 0.2402, 'log_loss': 0.67331}`
- **Totals O/U:** `{'n': 2269, 'wins': 1192, 'losses': 1077, 'accuracy': 0.5253, 'brier': 0.2495, 'log_loss': 0.69216}` | Outdoor `{'n': 1584, 'wins': 830, 'losses': 754, 'accuracy': 0.524, 'brier': 0.24967, 'log_loss': 0.6925}`
- **Moneyline (vs Market Close):** Market `{'n': 2280, 'wins': 1516, 'losses': 764, 'accuracy': 0.6649, 'brier': 0.21044, 'log_loss': 0.6084}` vs Ensemble `{'n': 2280, 'wins': 1522, 'losses': 758, 'accuracy': 0.6675, 'brier': 0.21066, 'log_loss': 0.60907}`

## 3. Honest Family-by-Family & Leave-One-Out Root-Cause Ablation
| Intelligence Family | Solo ATS Acc | Solo Brier | Delta vs 0.2500 | LOFO Marginal Brier Impact |
|---|---:|---:|---:|---:|
| `F1_efficiency_air_yac` | 0.5164 | 0.25016 | +0.00016 | -0.00025 |
| `F2_turnover_td_luck` | 0.5007 | 0.25035 | +0.00035 | +0.00009 |
| `F3_qb_qbr_cpoe_cliff` | 0.4931 | 0.2507 | +0.00070 | -0.00055 |
| `F4_trench_ol_continuity` | 0.4953 | 0.25037 | +0.00037 | -0.00036 |
| `F5_contract_injury_war` | 0.4998 | 0.25033 | +0.00033 | -0.00019 |
| `F6_weather_aero_physics` | 0.5034 | 0.2503 | +0.00030 | -0.00025 |
| `F7_situational_rest_ref` | 0.5034 | 0.24996 | -0.00004 | +0.00016 |
| `F8_ftn_spatial_scheme` | 0.5052 | 0.25053 | +0.00053 | -0.00055 |

## 4. 8-Season (`2018-2025` -> `2026 W1-10` OOS) All 11 Prop Markets + Nov 22 Replay
- **7 Continuous Markets Pooled (`2026 W1-10` OOS):** `{'n_eval': 2008, 'n_hits': 1328, 'oos_dir_hit_rate': 0.6614}`
- **4 Discrete Markets (`2026 W1-10` OOS):** `{'anytime_td': {'n': 1326, 'wins': 986, 'losses': 340, 'accuracy': 0.7436, 'brier': 0.17996, 'log_loss': 0.54183, 'n_train': 23625}, 'pass_tds': {'n': 177, 'wins': 109, 'losses': 68, 'accuracy': 0.6158, 'brier': 0.22813, 'log_loss': 0.64729, 'n_train': 3237}, 'ints': {'n': 177, 'wins': 95, 'losses': 82, 'accuracy': 0.5367, 'brier': 0.24843, 'log_loss': 0.69, 'n_train': 3237}, 'fg_made': {'n': 193, 'wins': 106, 'losses': 87, 'accuracy': 0.5492, 'brier': 0.24792, 'log_loss': 0.68895, 'n_train': 3263}}`
- **Nov 22 Pinnacle 360 11-Market Replay:** `{'cycle17_mae_on_matched': 12.853, 'wave_l_8season_q50_mae': 12.924, 'SNIPER_TIER_A': {'n': 74, 'wins': 51, 'losses': 23, 'hit_rate': 0.6892, 'brier': 0.21261}, 'STANDARD_TIER_B': {'n': 95, 'wins': 54, 'losses': 41, 'hit_rate': 0.5684, 'brier': 0.24804}, 'RESEARCH_TIER_C': {'n': 347, 'wins': 192, 'losses': 155, 'hit_rate': 0.5533, 'brier': 0.25833}}`

## 5. Top Learned Empirical Standardized Weights
- **Outdoor Spread Top 8:** `[('spread_line', 0.14529), ('f8_separation_control_diff', 0.1239), ('f4_sack_rate_allowed_diff', 0.1215), ('f1_off_pass_epa_diff', -0.12041), ('f5_off_injury_war_diff', 0.11662), ('f2_to_margin_lag_diff', 0.11005), ('is_home_dog', 0.10969), ('f7_coach_over_te_sum', 0.08708)]`
- **Dome Spread Top 8:** `[('spread_line', -0.20146), ('f7_prev_ot_fatigue_diff', 0.16507), ('f7_ref_home_cover_bias', 0.16289), ('f8_blitz_rate_diff', -0.16151), ('f7_fourth_down_aggr_diff', 0.14985), ('abs_spread', 0.12438), ('f3_qb_switch_diff', -0.11492), ('f2_td_over_exp_luck_diff', 0.10821)]`
- **Totals O/U Top 8:** `[('f6_aero_kick_difficulty', -0.23683), ('f6_aero_total_drop_pts', -0.16374), ('f3_qb_switch_diff', 0.10594), ('f8_motion_rate_diff', -0.10241), ('f7_prev_ot_fatigue_diff', -0.09496), ('f7_coach_ats_te_diff', 0.08932), ('f7_rest_diff', 0.08578), ('f7_stadium_over_te', 0.08326)]`
