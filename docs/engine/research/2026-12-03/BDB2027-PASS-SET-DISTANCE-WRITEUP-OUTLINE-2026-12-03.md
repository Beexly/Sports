# NFL Big Data Bowl 2027 -- Pass-Set Distance & Bilateral Asymmetry Writeup Outline

- **Date:** 2026-12-03
- **Status:** `VERIFIED` (zero raw Kaggle data in git; all raw CSVs kept in isolated scratch; temporary `game_tracking_2023.csv` deleted after extraction)
- **Code & Executed Notebook:**
  - `scripts/ops/bdb2027_pass_set_cv_and_asymmetry_cut.py`
  - `reports/bdb2027/gse_bdb2027_pass_set_distance_notebook.ipynb` (`8` cells executed, `0` errors)
  - `data/engine/bdb2027_cv_and_asymmetry_2026_12_03.json`

---

## 1. Dual-Lens Summary Verdict

- **GSE Verdict:** `TEST` (`trench_pocket_physics` / Pass-Protection Scouting Layer) -- **Reject fixed `(0.42/0.36/0.14/0.08)` heuristic weights on OL out-of-sample.** Across `120` Combine OL (`2023-2025` `draft_year` GroupKFold), `(0.42/0.36/0.14/0.08)` degraded to `r = -0.1788` (`Brier = 0.2549`), whereas 10 Hz Combine Peak Lateral Acceleration (`|s * omega|`) selected inside every training fold recovered positive out-of-sample signal (`r = +0.1434`, `AUC = 0.5454`, `Brier = 0.2496`). Across all `497` matched Combine rookies (`314,197` plays) under player GroupKFold, tuning `(comp_sim, comp_anchor) = (0.50, 0.50)` raised OOF correlation from `r = 0.1330` to `r = 0.2053` (`p = 4e-6`) and cut Brier from `0.2464` to `0.2444`.
- **GSI Verdict:** `LEARN-ONLY` (`gsi-research` Bilateral Tracking & Rehabilitation Arm) -- **Honest Empirical Null Retained for Single-Rookie Injury Prediction; Structural Play-Direction Split Promoted.** Stratifying `463,189` Combine tracking frames into symmetric shuttle/mirror drills (`n = 366`, `r = -0.0057`, `p = 0.914`) versus asymmetric single-direction route drills (`n = 379`, `r = +0.0299`, `p = 0.562`) and verifying against `3,665,443` live 2023 NFL 10 Hz tracking frames (`156` matched players, mean in-game asymmetry `5.596%`, `r = +0.0123`, `p = 0.891`) confirms single-session Combine turning imbalance cannot yet predict multi-year NFL injury-weeks/1k snaps without clinical pre-NFL baseline covariates. However, in-game `player_play.csv` OL directional splits (`106,317` snaps) reveal `8.45%` pressure allowed moving right vs `7.91%` moving left (`+0.54 pp` right-side pocket vulnerability).

---

## 2. Kaggle Competition Outline (Big Data Bowl 2027 -- Jan 6 Target)

### Section I: Problem Framing & Broadcast-to-Combine Gap
- Scouting Combine optical tracking publishes unsigned speed `s` and unsigned acceleration `a >= 0`, hiding deceleration load and left-vs-right directional turn dynamics.
- Using wrapped 10 Hz heading change `dtheta = wrap(dir_t - dir_{t-1})` (`dt = 0.10 s`), we reconstruct signed angular velocity `omega`, centripetal load `a_lat = s * omega`, and signed longitudinal braking `-a_long`.

### Section II: Leak-Free 3-Fold GroupKFold Benchmarks
| Cohort & Grouping | Model | Pearson r | Spearman rho | ROC-AUC | Brier |
|---|---|---|---|---|---|
| All Rookies (`n=497`, `draft_year`) | Baseline `(0.42/0.36/0.14/0.08)` | `0.1584` (`p=0.00039`) | `0.1972` | `0.4777` | `0.2521` |
| All Rookies (`n=497`, `draft_year`) | Inner-Tuned Simplex | `0.1354` (`p=0.00248`) | `0.1748` | `0.5063` | `0.2528` |
| All Rookies (`n=497`, `nfl_id`) | Baseline `(0.42/0.36/0.14/0.08)` | `0.1330` (`p=0.00298`) | `0.1457` | `0.5581` | `0.2464` |
| All Rookies (`n=497`, `nfl_id`) | Inner-Tuned `(0.50/0.50/0/0)` | `0.2053` (`p=4e-6`) | `0.2371` | `0.5836` | `0.2444` |
| OL Only (`n=120`, `draft_year`) | Baseline `(0.42/0.36/0.14/0.08)` | `-0.1788` (`p=0.0507`) | `-0.1437` | `0.4815` | `0.2549` |
| OL Only (`n=120`, `draft_year`) | Inner-Tuned `10 Hz Lat Accel` | `0.1434` (`p=0.1181`) | `0.1663` | `0.5454` | `0.2496` |

### Section III: Asymmetric Route Confounding & Directional Pocket Splits
- Naive Combine left/right asymmetry (`r = +0.0542`, `p = 0.293`) conflates unilateral drills (`FORTY_YARD_DASH`, `*_LEFT`, `*_RIGHT`) with true bilateral asymmetry; symmetric shuttle/mirror drills isolate true left-right mechanics (`r = -0.0057`, `p = 0.914`).
- `player_play.csv` shows OL right-directed plays concede `8.45%` pressure (`52,732` snaps) vs `7.91%` left-directed (`53,585` snaps), motivating tackle-side-specific pass-set weighting in the full Kaggle submission.

### Section IV: Remaining BDB 2027 Competition Next Steps
1. Extend the `game_tracking_2023.csv` extraction script pattern to frame-aligned snap+2.5s Pass-Set Frechet distance curves across 2023-2025 passing plays on a high-storage host (`game_tracking_2023..2025` ~ `2.07 GB` uncompressed).
2. Add player-level clinical baseline priors and right-vs-left tackle protection splits for the final Kaggle notebook visuals & broadcast animation stills.
