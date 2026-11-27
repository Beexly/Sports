# Chronos-2 (120M) & TabPFN v2 OOS CPU Benchmark (2026-11-26)

- **Hardware:** CPU-only (`torch 2.13.0+cpu`), `$0` local compute, total runtime `99.95s`
- **Chronos-2 (`amazon/chronos-2`):** Loaded in `0.96s`, OOS games inference `33.72s`
- **TabPFN v2 (`tabpfn 10.3.0`):** `available=False` (TabPFNLicenseError: TabPFN requires a one-time license acceptance to download model weights)

## 1. Games Harness OOS Holdout (`2024-2025`, pushes excluded)

| Market | Model | OOS n | Brier | BSS vs Base | BSS vs Close | 10-bin ECE | LogLoss | Verdict |
|---|---|---:|---:|---:|---:|---:|---:|---|
| MONEYLINE | GSE Current Head (`isotonic_logistic`) | 1219 | 0.2296 | -0.0301 | n/a | n/a | n/a | NEGATIVE_SKILL_BASELINE |
| MONEYLINE | Sharp Shin Close | 543 | 0.20590 | +0.07627 | +0.00000 | 0.03714 | 0.59753 | LAYER1_BENCHMARK |
| MONEYLINE | Logistic Residual | 543 | 0.20596 | +0.07599 | -0.00030 | 0.03106 | 0.59789 | FALSIFIED_DO_NOT_PROMOTE |
| MONEYLINE | LightGBM Residual | 543 | 0.20914 | +0.06171 | -0.01576 | 0.03995 | 0.60556 | FALSIFIED_DO_NOT_PROMOTE |
| MONEYLINE | Chronos-2 120M Raw | 543 | 0.22743 | -0.02031 | -0.10456 | 0.05599 | 0.64972 | FALSIFIED_DO_NOT_PROMOTE |
| MONEYLINE | Chronos-2 120M + Market 50/50 | 543 | 0.21188 | +0.04945 | -0.02903 | 0.03437 | 0.61166 | FALSIFIED_DO_NOT_PROMOTE |
| SPREAD | GSE Current Head (`conformal_cover_logistic`) | 795 | 0.2767 | -0.1146 | n/a | n/a | n/a | NEGATIVE_SKILL_BASELINE |
| SPREAD | Sharp Shin Close | 539 | 0.25035 | -0.00824 | +0.00000 | 0.01592 | 0.69384 | LAYER1_BENCHMARK |
| SPREAD | Logistic Residual | 539 | 0.25091 | -0.01050 | -0.00224 | 0.02289 | 0.69497 | FALSIFIED_DO_NOT_PROMOTE |
| SPREAD | LightGBM Residual | 539 | 0.25004 | -0.00700 | +0.00123 | 0.02189 | 0.69324 | PASS_PROMOTE |
| SPREAD | Chronos-2 120M Raw | 539 | 0.27321 | -0.10033 | -0.09134 | 0.11348 | 0.74780 | FALSIFIED_DO_NOT_PROMOTE |
| SPREAD | Chronos-2 120M + Market 50/50 | 539 | 0.25701 | -0.03508 | -0.02662 | 0.07023 | 0.70767 | FALSIFIED_DO_NOT_PROMOTE |
| TOTAL | GSE Current Head (`conformal_cover_logistic`) | 648 | 0.2555 | -0.0232 | n/a | n/a | n/a | NEGATIVE_SKILL_BASELINE |
| TOTAL | Sharp Shin Close | 541 | 0.25010 | -0.00161 | +0.00000 | 0.02993 | 0.69335 | LAYER1_BENCHMARK |
| TOTAL | Logistic Residual | 541 | 0.25116 | -0.00584 | -0.00423 | 0.04375 | 0.69547 | FALSIFIED_DO_NOT_PROMOTE |
| TOTAL | LightGBM Residual | 541 | 0.25069 | -0.00396 | -0.00235 | 0.04156 | 0.69453 | FALSIFIED_DO_NOT_PROMOTE |
| TOTAL | Chronos-2 120M Raw | 541 | 0.26755 | -0.07149 | -0.06977 | 0.12592 | 0.73175 | FALSIFIED_DO_NOT_PROMOTE |
| TOTAL | Chronos-2 120M + Market 50/50 | 541 | 0.25326 | -0.01427 | -0.01265 | 0.06565 | 0.69973 | FALSIFIED_DO_NOT_PROMOTE |

## 2. Player Weekly OOS Benchmark (`2024`, `n=320` stratified player-weeks, `prior_games >= 8`)

| Task | n | EWMA MAE | LightGBM MAE | Chronos-2 MAE | LightGBM 80% Cov | Chronos-2 80% Cov | Chronos-2 Pinball |
|---|---:|---:|---:|---:|---:|---:|---:|
| fantasy_points_all | 320 | 4.344 | 4.060 | 4.210 | 0.819 | 0.759 | 1.359 |
| passing_yards_qb | 80 | 72.471 | 65.761 | 71.498 | 0.800 | 0.675 | 22.669 |
| rushing_yards_rb | 80 | 22.790 | 21.643 | 21.651 | 0.850 | 0.750 | 7.478 |
| receiving_yards_wr_te | 160 | 19.801 | 19.116 | 20.415 | 0.850 | 0.806 | 6.441 |
