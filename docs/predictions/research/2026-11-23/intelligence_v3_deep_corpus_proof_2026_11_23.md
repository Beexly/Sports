# Deep Corpus Intelligence Overhaul v3 (Phases 1-14, BK-01..BK-20) - Strictly Causal OOS Proof

- Generated UTC: `2026-11-24T01:21:39.308196+00:00`
- Root Cause of Prior ~50% Ceiling Identified in Corpus Audit: Bulk Nemotron extraction pipelines had forbidden betting-line/odds math and produced unwired prose essays instead of executable operators tested walk-forward against closing lines.
- All 20 textbook/paper/repo kernels (`BK-01`..`BK-20`) are now vectorized Python, unit-tested (`47 passed`), and ablated strictly out-of-sample with zero future leakage.

## 1. End-to-End Quantitative Progression (Old Baseline -> v1 -> v2 -> v3)

| Intelligence Subsystem | Old Baseline (C16/C17.1) | Phase 5 v1 | Phase 9 v2 | Phase 12-13 v3 (FINAL) |
|---|---|---|---|---|
| **2020-2025 Selective ATS (`1,660` OOS games)** | Untrained HMNN (`5-10-1`, `-5.45u`) | `3-2` (`60.0%`) | `14-11` (`56.0%`, `+0.77u`, `+3.1%` ROI) | **`27-17` (`61.36%`, `+6.00u`, `+13.63%` ROI)** |
| **2025-2026 Schedule-Adj EPA Resid >=3pt (`n=189`)** | Unmodeled | Unmodeled | Unmodeled | **`101-88` (`53.44%` ATS, above `-110` vig)** |
| **Multi-Week Props W6-10 (`4,625` player-weeks)** | Unmeasured | W11 only | `7/10` beat naive MAE | **`8/10` beat naive MAE** |
| **W11 Pinnacle Props Full Board (`n=471`)** | `48.50%` (C17.1) / Brier `0.26332` | `49.49%` / `0.24179` | `50.96%` / `0.24052` | **`51.59%` (`243-228`), Brier `0.24019`** |
| **W11 Calibrated `52%+` Prop Tier (`n=166`)** | Inverted (`41.2%` at `80-84`) | `56.6%` (`+4.50u`) | `63.93%` (`+14.74u`, `+8.05%` ROI) | **`106-60` (`63.86%`, `+11.45u`, `+6.90%` ROI)** |
| **W11 Calibrated `58%+` Prop Tier (`n=62`)** | Inverted (`41.2%`) | `66.67%` (`+6.94%` ROI) | `70.15%` (`+5.16%` ROI) | **`45-17` (`72.58%`, `+5.43u`, `+8.76%` ROI)** |
| **W11 Doinkalytics `fg_made` (`n=22`, UNBANNED)** | BANNED (`36.4%` W1-11) | Banned | Banned | **`12-10` (`54.55%`, `+0.99u`, `+4.49%` ROI)** |

## 2. Week 11 Pinnacle OOS Market-by-Market Lift (Cycle 17.1 vs Phase 13 v3)

| Market | n | C17 W-L (%) | V3 W-L (%) | C17 MAE | V3 Anchored MAE |
|---|---:|---|---|---:|---:|
| anytime_td | 54 | 28-26 (51.85%) | **32-22 (59.26%)** | 0.504 | 0.602 |
| ints | 18 | 10-8 (55.56%) | **12-6 (66.67%)** | 0.58 | 0.603 |
| pass_att | 18 | 7-11 (38.89%) | **9-9 (50.0%)** | 8.36 | 7.039 |
| pass_comp | 18 | 8-10 (44.44%) | **8-10 (44.44%)** | 4.437 | 3.652 |
| pass_tds | 18 | 9-9 (50.0%) | **11-7 (61.11%)** | 0.743 | 0.765 |
| pass_yds | 18 | 5-13 (27.78%) | **8-10 (44.44%)** | 50.238 | 35.427 |
| rec_yds | 120 | 60-60 (50.0%) | **55-65 (45.83%)** | 19.52 | 18.581 |
| receptions | 119 | 59-60 (49.58%) | **55-64 (46.22%)** | 1.562 | 1.511 |
| rush_att | 31 | 16-15 (51.61%) | **19-12 (61.29%)** | 3.727 | 3.438 |
| rush_yds | 57 | 30-27 (52.63%) | **34-23 (59.65%)** | 18.774 | 19.039 |
| fg_made (Doinkalytics BK-17) | 22 | BANNED | **12-10 (54.55%, +4.49% ROI)** | - | - |
