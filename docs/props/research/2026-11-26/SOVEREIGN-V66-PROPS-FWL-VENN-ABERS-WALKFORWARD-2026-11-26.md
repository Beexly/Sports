# Sovereign V66-Props (`BK-579P..BK-586P`) -- 4-Block FWL, Cross-Venn-Abers & Dynamic Bivariate Poisson Prop Engine

- **Date:** `2026-11-26`
- **Engine Version:** `SOVEREIGN_V66_PROPS_ENGINE` (`607` active verified kernels, `Surface 27`, `104` MCP tools)
- **Strict Causality & Firewall:** `train_week < eval_week` (`2025 + 2026 W1..w-1` -> evaluate `2026 Week w` across `Weeks 4..11`); zero sportsbook spreads, totals, or implied points in Stage 1-4 prop features.

---

## 1. Mathematical Architecture (`BK-579P..BK-586P`)

1. **`BK-581P` -- 4-Block Cascading Frisch-Waugh-Lovell (FWL) Differential Block-Ridge + Bai-Lee-Liang Deflation:**
   - **Block A (`A_usage_volume`):** Causal player median/season/L3 deltas vs threshold, target/carry/attempt volume, snap share (`offense_pct`), snap velocity (`l3 - szn`), air-yards share, and `BK-584P` Gamma snap-volume multiplier (`lambda_A = 14.0 * sqrt(d_A / 3)`).
   - **Block B (`B_efficiency_ngs`):** Residualized onto `(I - P_A)`: zero-bookmaker tree `q50` z-score, `BK-585P` dynamic bivariate Poisson count logit, NGS separation, YACOE, RYOE, CPAE, and `ff_opportunity` expected/diff metrics (`lambda_B = 50.0 * sqrt(d_B / 3)`). Eliminates `99.96%` cross-block collinearity (`0.999987 -> 0.000423` on `rec_yds`).
   - **Block C (`C_matchup_trench`):** Residualized onto `(I - P_{AB})`: causal opponent DVP, PFR defensive YPT/completion%/pressure/missed-tackle rates, FTN box/blitz rates, and `BK-582P` WR-vs-CB & Edge-vs-OT interactions (`lambda_C = 95.0 * sqrt(d_C / 3)`).
   - **Block D (`D_env_weather_rest`):** Residualized onto `(I - P_{ABC})`: dome indicator, wind speed, `BK-582P` outdoor wind x kicker & short-week rest compression, and `BK-584P` silent-count flag (`lambda_D = 150.0 * sqrt(d_D / 3)`).
   - **Finite-Sample Logit Deflation (Bai, Lee & Liang ICML 2021):** Computes exact per-block hat-matrix trace `df_b = tr(H_b)` and deflates raw logits by `kappa_bll = 1 / sqrt(1 + tau * df_total / n)`.
2. **`BK-579P + BK-580P` -- Pre-Sorted Exact K-Fold Cross-Venn-Abers (`[p0, p1]`) & Identity-Anchored Monotone Beta Pool:**
   - Calibrates out-of-fold (`30%` latest prior player-weeks across `K = 4` chronological folds) raw FWL prop scores via exact PAVA Cross-Venn-Abers geometric bounds `[p0, p1]` and 3-parameter Monotone Beta (`a, b >= 0.05` anchored to `(0, 1, 1)`), combined via Geweke-Amisano log-linear pooling (`w_cvap = 0.45`).
   - Enforces post-`GB@LAR` Stage-5 Anti-Regression Gate: blocks `> 12.0%` over-divergence traps, enforces `p_side_lower >= breakeven - 0.025`, vetoes `Questionable` injury-decoy `OVER`s, and vetoes `UNDER`s against surging `L3` role-takeover players.
3. **`BK-582P` -- Regime-Gated Swap-Antisymmetric Prop Matchup Physics (`I(A, B) = -I(B, A)`):**
   - Couples `prop_quantile_matchup_engine.py` and `wave_t_ot_biomech_and_sharp_props_engine.py` (`neg_log_t1` DL get-off, OT `<2.5s` early-pressure penalty, WR `braking_power_index` / `speed_cut_retention`, DB hip-flip kinematics) across `WR vs CB`, `Edge vs OT x Trench Depletion`, `Outdoor Wind > 10 mph x Kicker`, and `Short-Week Rest Snap Compression`.
4. **`BK-584P` -- Bayesian Multilevel Gamma QB Snap-Timing Volume Modifier (`JRSS-A` Nov 2025):**
   - Scales projected player snap counts via QB motion-to-snap Gamma variability (`CV_q = 1 / sqrt(alpha_q)`, relative variance `1 / alpha_q`) and road silent-count crowd compression (`alpha_eff = alpha_q * exp(0.35 * crowd_excess)`).
5. **`BK-585P` -- Score-Driven Dynamic Bivariate Poisson & EWMA BT for Discrete Count Props:**
   - Replaces continuous Gaussian approximations on discrete counts (`receptions`, `rush_att`, `pass_comp`, `pass_att`, `tackles`, `sacks`) with Koopman-Lit / Nolan bivariate Poisson `(Y_player, Y_opp_context)` sharing pace intensity `lambda_0` + Cattelan-Varin-Firth EWMA BT line-clearing ability.

---

## 2. Strictly Out-of-Sample Walk-Forward Benchmark (`2026 NFL Weeks 4..11`, `n = 4,693` Props)

| Model Variant | N Props | OOS Brier | Log-Loss | Accuracy | Adaptive 8-Bin ECE | SmoothECE (`BK-583`) | Murphy Reliability |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Legacy `Quantile-50` Uncalibrated (`erf`) | 4,693 | `0.243164` | `0.690235` | `59.51%` | `0.054903` | `0.052962` | `0.005227` |
| Legacy `Tri-Signal` Scalar-L2 | 4,693 | `0.240084` | `0.676663` | `59.62%` | `0.055671` | `0.051937` | `0.003617` |
| V66-Props `4-Block FWL + BLL` (`BK-581P..585P`) | 4,693 | `0.234643` | `0.663263` | `61.22%` | `0.034613` | `0.034426` | `0.001860` |
| V66-Props `+ Monotone Beta` (`BK-580`) | 4,693 | `0.232013` | `0.656313` | `60.52%` | `0.019688` | `0.019349` | `0.000537` |
| V66-Props `+ Cross-Venn-Abers` (`BK-579`) | 4,693 | `0.232664` | `0.657446` | `60.60%` | `0.024963` | `0.023012` | `0.001030` |
| **Sovereign V66-Props (`CVAP + Beta Pool`)** | **4,693** | **`0.231941`** | **`0.655956`** | **`60.35%`** | **`0.025885`** | **`0.016421`** | **`0.001312`** |

- **vs Legacy `Quantile-50`:** `-112.23 bps` OOS Brier, `-0.034279` Log-Loss, **`-52.85%` Adaptive 8-Bin ECE reduction**, **`-68.99%` `SmoothECE` reduction**.
- **vs Legacy `Tri-Signal` Scalar-L2:** `-81.43 bps` OOS Brier, `-0.020707` Log-Loss, **`-53.50%` Adaptive 8-Bin ECE reduction**, **`-68.38%` `SmoothECE` reduction**.

---

## 3. Real Week 11 Sunday Pinnacle 360 Full-Board Replay (`as_of_week = 10`, `n = 352` Props)

| Engine | N Matched Props | OOS Brier | Log-Loss | Accuracy | SmoothECE (`BK-583`) | Murphy Reliability |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Legacy `Cycle-17` Raw | 352 | `0.285359` | `0.787865` | `49.43%` | `0.121126` | `0.040641` |
| Legacy `Quantile-50` Raw | 352 | `0.283096` | `0.781616` | `50.28%` | `0.112128` | `0.034858` |
| **Sovereign V66-Props** | **352** | **`0.260625`** | **`0.716079`** | **`50.85%`** | **`0.066325`** | **`0.019560`** |

- Beats `Quantile-50` on real Pinnacle closing prop lines by **`-224.71 bps` Brier**, **`-0.065537` Log-Loss**, and **`-40.85%` `SmoothECE`**.
