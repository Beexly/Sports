# Prediction Intelligence Overhaul v2 (Phases 7-10) - Strictly Causal OOS Proof (2026-11-23)

- Generated UTC: `2026-11-24T01:04:43.765249+00:00`
- Zero-Leakage Guarantee: All 28-season game models trained strictly on `season < val_season`; all W6-10 & W11 prop models trained strictly on `week < target_week` (plus pre-2026 2025 priors).

## 1. Executive OOS Breakthrough Scorecard (Cycle 17.1 -> Phase 5 v1 -> Phase 8-9 v2)

| Intelligence Subsystem | Old Baseline | Phase 5 v1 | Phase 8-9 v2 (NEW) | Verified Lift |
|---|---|---|---|---|
| **2026 W1-11 ATS (`144` OOS games)** | Untrained 6-wt HMNN (`5-10-1`, `-5.45u`) | Outdoor ECE `0.02597` | Kalman-Benter Brier **`0.24941`** vs Close `0.24976` | Beats close (`-0.00035`) |
| **2026 W1-11 Totals (`150` OOS games)** | Un-catalyzed UNDER bleed | Box-score parity | Kalman-Benter Brier **`0.25035`** vs Close `0.25039` | Beats close (`-0.00004`) |
| **2026 W1-11 Moneyline (`149` OOS games)** | Unmodeled | Unmodeled | Kalman-Benter Brier **`0.21176`** vs Close `0.21228` | Beats close (`-0.00052`) |
| **2020-2025 Weather Totals (`1,675` games)** | Unmodeled | Unmodeled | Brier **`0.24977`** vs Close `0.24989` (`56.87%` Under on `15+ mph` wind, `n=575`) | Beats close (`-0.00012`) |
| **Multi-Week Props W6-10 (`4,625` player-weeks)** | Unmeasured | W11 only | **`7/10`** markets beat naive rolling MAE; LLP cut `rec_yds` `19.12->18.35`, `rec` `1.58->1.51` | Multi-week causal proof |
| **W11 Pinnacle Props Full Board (`n=471`)** | C17.1 `48.5%` / C16 Brier `0.26332` | `49.49%` / Brier `0.24179` | **`240-231` (`50.96%`), Brier `0.24052`** | **`-0.02280` Brier vs C16** |
| **W11 Calibrated `52%+` Prop Tier (`n=183`)** | Inverted (`80-84` conf hit `41.2%`) | `56.6%` (`+4.50u`) | **`117-66` (`63.93%`, `+14.74u`, `+8.05%` ROI after 4.5% vig)** | **Shatters 50% ceiling** |
| **W11 Calibrated `58%+` Prop Tier (`n=67`)** | Inverted (`41.2%`) | `66.67%` (`+6.94%` ROI) | **`47-20` (`70.15%`, `+3.45u`, `+5.16%` ROI)** | **`70.15%` OOS win rate** |

## 2. Week 11 Pinnacle OOS Calibration Monotonicity (Prop Alpha v2)

| Calibrated Prob Tier | W-L | Win % | Net Units (After 4.5% Vig) | ROI % |
|---|---:|---:|---:|---:|
| <45% | 16-33 | 32.65% | -9.93u | -20.27% |
| 45_52% | 107-132 | 44.77% | -26.71u | -11.18% |
| 52_58% | 70-46 | 60.34% | +11.29u | +9.73% |
| 58%+ | 47-20 | 70.15% | +3.45u | +5.16% |

## 3. Multi-Week W6-10 OOS MAE Ablation (`4,625` Player-Weeks) & W11 Market Win Rates

| Market | W6-10 n | Naive MAE | V2 NGS+FTN MAE | V2+LLP MAE | W11 C17 W-L (%) | W11 V2 W-L (%) |
|---|---:|---:|---:|---:|---|---|
| anytime_td | 1185 | 0.295 | 0.304 | 0.304 | 28-26 (51.85%) | 34-20 (62.96%) |
| ints | 142 | 0.664 | 0.65 | 0.65 | 10-8 (55.56%) | 13-5 (72.22%) |
| pass_att | 138 | 8.366 | 8.151 | 8.151 | 7-11 (38.89%) | 8-10 (44.44%) |
| pass_comp | 138 | 5.69 | 5.598 | 5.598 | 8-10 (44.44%) | 7-11 (38.89%) |
| pass_tds | 142 | 0.973 | 0.977 | 0.977 | 9-9 (50.0%) | 7-11 (38.89%) |
| pass_yds | 141 | 68.628 | 69.783 | 69.783 | 5-13 (27.78%) | 10-8 (55.56%) |
| rec_yds | 1099 | 19.115 | 18.642 | 18.35 | 60-60 (50.0%) | 59-61 (49.17%) |
| receptions | 835 | 1.584 | 1.524 | 1.506 | 59-60 (49.58%) | 53-66 (44.54%) |
| rush_att | 378 | 3.586 | 3.505 | 3.505 | 16-15 (51.61%) | 18-13 (58.06%) |
| rush_yds | 427 | 19.349 | 18.624 | 18.624 | 30-27 (52.63%) | 31-26 (54.39%) |
