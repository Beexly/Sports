# Season 2026 (Weeks 1-11) Master Graded Pick Ledger & Forensic Autopsy

- Generated UTC: `2026-11-24T00:33:28.710396+00:00`
- Consolidated Rows: `614` (Pending MNF: `33`)
- Official Staked Overall: **`192-184-4` (51.06%)**, Net Units: **`-3.46u`**, ROI: **`-1.44%`**
- Murphy Brier Decomposition (n=298): Brier=`0.26387`, Reliability=`0.01893` (calibration error), Resolution=`0.00609` (signal skill), BSS vs 0.25=`-0.05548`

## 1. Claimed Edge Curve (Proof of Optimizer's Curse / Overconfidence)

| Claimed Edge Bin | W-L | Win % | Avg Model Prob | Cal Gap (Act - Pred) | Net Units |
|---|---:|---:|---:|---:|---:|
| 0_UNRECORDED | 11-13 | 45.83% | 0.396 | +0.062 | +3.67u |
| 2_3_TO_6PCT | 7-3 | 70.0% | 0.580 | +0.120 | +2.14u |
| 3_6_TO_10PCT | 32-33 | 49.23% | 0.601 | -0.109 | -3.34u |
| 4_10_TO_15PCT | 82-56 | 59.42% | 0.626 | -0.032 | +11.84u |
| 5_15PCT_PLUS | 60-79 | 43.17% | 0.698 | -0.266 | -17.76u |

## 2. Confidence Tier Monotonicity Audit

| Confidence Tier | W-L | Win % | Avg Model Prob | Cal Gap | Net Units |
|---|---:|---:|---:|---:|---:|
| 0_UNRECORDED | 11-13 | 45.83% | 0.396 | +0.062 | +3.67u |
| 1_LT_65 | 21-11 | 65.62% | 0.609 | +0.047 | +7.66u |
| 2_65_69 | 47-48 | 49.47% | 0.626 | -0.132 | -5.09u |
| 3_70_74 | 42-31 | 57.53% | 0.628 | -0.052 | -0.05u |
| 4_75_79 | 30-25 | 54.55% | 0.654 | -0.108 | +1.07u |
| 5_80_84 | 35-50 | 41.18% | 0.713 | -0.301 | -10.18u |
| 6_85_PLUS | 6-6 | 50.0% | n/a | n/a | -0.55u |

## 3. Root-Cause Loss Taxonomy (Official Staked Losses)

| Loss Taxonomy | Losses | Share of Losses | Net Units Lost |
|---|---:|---:|---:|
| OPTIMIZERS_CURSE_EXTREME_DIVERGENCE | 43 | 23.37% | -28.50u |
| UNCONDITIONED_SCORE_STATE_SCRIPT | 28 | 15.22% | -18.50u |
| SKEW_MEDIAN_MEAN_CONFLICT | 20 | 10.87% | -10.00u |
| RESIDUAL_VARIANCE_OR_CONTEXT_GAP | 18 | 9.78% | -13.15u |
| UNDERPRICED_RIGHT_TAIL_REC_UNDER | 17 | 9.24% | -8.50u |
| HIGH_VARIANCE_1Q_COINTOSS | 14 | 7.61% | -12.50u |
| HIGH_NOISE_QB_VOLUME_VARIANCE | 10 | 5.43% | -5.25u |
| MULTI_LEG_PARLAY_VIG_MULTIPLIER | 8 | 4.35% | -1.40u |
| DEFLATED_KICKER_DRIVE_STALL_BIAS | 7 | 3.8% | -3.75u |
| UNCATALYZED_TOTAL_UNDER_COMPRESSION | 6 | 3.26% | -6.00u |
| STALE_INJURY_EXIT_DENOMINATOR | 6 | 3.26% | -3.00u |
| TD_POISSON_VULTURE_VARIANCE | 5 | 2.72% | -2.50u |
| SPREAD_ML_MARKET_EFFICIENCY_GAP | 2 | 1.09% | -2.00u |

## 4. Market Family & Direction Performance

| Market Family | W-L | Win % | Net Units | ROI % |
|---|---:|---:|---:|---:|
| anytime_td | 13-9 | 59.09% | +0.91u | +7.57% |
| fg_made | 4-7 | 36.36% | -1.70u | -28.41% |
| idp_def | 4-4 | 50.0% | +0.16u | +2.27% |
| ints | 5-1 | 83.33% | +2.23u | +63.63% |
| moneyline | 7-4 | 63.64% | +1.75u | +19.00% |
| other | 3-3 | 50.0% | -0.27u | -4.54% |
| parlay_sgp | 1-8 | 11.11% | -1.40u | -100.00% |
| pass_att | 5-5 | 50.0% | -0.71u | -12.99% |
| pass_comp | 3-4 | 42.86% | -1.64u | -36.37% |
| pass_tds | 3-4 | 42.86% | -0.64u | -18.19% |
| pass_yds | 4-7 | 36.36% | -1.98u | -29.29% |
| period_1h | 13-12 | 52.0% | -0.50u | -2.33% |
| period_1q | 6-14 | 30.0% | -7.50u | -37.50% |
| rec_yds | 41-35 | 53.95% | +2.34u | +5.28% |
| receptions | 34-40 | 45.95% | -5.43u | -14.28% |
| rush_att | 11-6 | 64.71% | +2.00u | +23.52% |
| rush_yds | 16-11 | 59.26% | +2.18u | +14.54% |
| spread | 12-3 | 80.0% | +7.74u | +50.60% |
| team_total | 1-0 | 100.0% | +0.50u | +100.00% |
| total | 6-7 | 46.15% | -1.50u | -12.50% |
