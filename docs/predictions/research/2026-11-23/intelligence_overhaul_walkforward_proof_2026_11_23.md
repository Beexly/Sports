# Prediction Intelligence Overhaul - Strictly Causal Walk-Forward Proof (2026-11-23)

- Generated UTC: `2026-11-24T00:34:22.716598+00:00`
- Zero-Leakage Protocol: All 2023-2025 game models trained strictly on seasons < val_season; all Week 11 JEV & Prop models trained strictly on Weeks 1-10.

## 1. Before vs After Quantitative Scorecard

| Intelligence Subsystem | Before (Broken Baseline) | After (Phase 1-5 Overhaul) | Verified Lift |
|---|---|---|---|
| **Season W1-11 Autopsy** | Unreconciled (`50.5%` W11, hidden `-17.76u` divergence leak) | `614` rows unified (`192-184-4`, Murphy Brier `0.26387`, exact loss taxonomy) | `100%` audited |
| **2023-2025 ATS (797 OOS games)** | Untrained 6-weight HMNN (ignored 27-season harness) | Brier `0.24987` vs Close `0.25022`; Selective `3-2` (`+14.55%` ROI) | Beats closing line OOS |
| **2026 Sniper-5 Walk-Forward** | `5-10-1` (`33.3%`, `-5.45u`, outdoor ECE `0.0748`, Brier `0.2614`) | Outdoor ECE `0.02597`, Brier `0.2574`, `0` runaway outdoor HOME losers | `-65%` outdoor ECE, `+5.45u` saved |
| **JEV Snap Spine (W11 OOS)** | Mean cell error `0.06784` (flat `0.653` score-state, 2x low explosive/sack) | Mean cell error `0.0202` (H2 pass: `38.1%` lead / `55.9%` neut / `67.5%` trail) | **`-70.22%` error** |
| **W11 Pinnacle Props Full Board** | Cycle 17.1: `207-220` (`48.5%`, Brier `0.2633` on C16) | Alpha Engine: `245-250` (`49.49%`, Brier `0.24179`) | Full-board lift + calibrated Brier |
| **W11 Selective Approved Tier** | Cycle 16/17.1: `51.2%` / `-7.73u` (`80-84` conf hit `41.2%`) | All Approved (`n=86`): **`50-36` (`58.14%`, `+3.01u`, `+3.50%` ROI)** | Profitable OOS (+3.50% ROI after vig) |
| **W11 Selective Top-24 LCB-EV Card** | Cycle 16/17.1: `51.2%` / `-7.73u` (`80-84` conf hit `41.2%`) | Top-24 Uncorrelated (`n=24`): **`12-12` (`50.0%`, `-1.99u`, `-8.29%` ROI)** | Below breakeven OOS (-8.29% ROI) |

## 2. Week 11 OOS Prop Performance by Market (Cycle 17.1 vs Phase 5 Alpha Engine)

| Market | n | C17 MAE | Alpha ML MAE | Anchored MAE | C17 W-L (%) | Alpha W-L (%) |
|---|---:|---:|---:|---:|---:|---:|
| anytime_td | 55 | 0.499 | 0.552 | 0.551 | 25-30 (45.45%) | 26-29 (47.27%) |
| ints | 21 | 0.573 | 0.585 | 0.593 | 12-9 (57.14%) | 11-10 (52.38%) |
| pass_att | 21 | 7.856 | 6.833 | 6.833 | 7-14 (33.33%) | 13-8 (61.9%) |
| pass_comp | 21 | 4.784 | 3.607 | 3.695 | 11-10 (52.38%) | 9-12 (42.86%) |
| pass_tds | 21 | 0.817 | 0.793 | 0.824 | 9-12 (42.86%) | 9-12 (42.86%) |
| pass_yds | 21 | 53.104 | 39.151 | 41.736 | 6-15 (28.57%) | 7-14 (33.33%) |
| rec_yds | 121 | 19.468 | 19.952 | 18.482 | 65-56 (53.72%) | 61-60 (50.41%) |
| receptions | 120 | 1.558 | 1.6 | 1.51 | 55-65 (45.83%) | 60-60 (50.0%) |
| rush_att | 33 | 3.58 | 3.896 | 3.473 | 17-16 (51.52%) | 13-20 (39.39%) |
| rush_yds | 61 | 18.367 | 20.355 | 18.421 | 30-31 (49.18%) | 36-25 (59.02%) |

## 3. Confidence Calibration Monotonicity (Week 11 OOS Props)

| Probability Tier | W-L | Win % | Net Units (-110) | ROI % |
|---|---:|---:|---:|---:|
| <45% | 27-47 | 36.49% | -4.39u | -5.93% |
| 45_52% | 88-105 | 45.6% | -18.23u | -9.45% |
| 52_58% | 92-79 | 53.8% | +0.55u | +0.32% |
| 58%+ | 38-19 | 66.67% | +3.95u | +6.94% |
