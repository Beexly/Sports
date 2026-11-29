# GSE Scoped NBA Build Plan & Estimation Constitution (2026-11-29)

Status: PRE-BUILD ARCHITECTURE & CALIBRATED ESTIMATION STACK (Wiring Order Item 6, V2 Item J, Amendment Item Y / Combination 11)
Implementation Artifact: `intelligence/nba/stars_at_the_gate_and_paired_hfa.py` -> `data/calibration/wiring_order_v2_nba_demand_and_hfa_2026_11_29.json`
Encoding: Pure 7-bit ASCII

This document scopes the Galaxy Sports Edge (GSE) NBA reasoning, ratings, prop, and valuation build using ONLY empirically verified, bias-audited mechanisms from our ingested canon: Berri, Schmidt & Brook (2004, *Stars at the Gate*), Kvam & Sokol (2004), Rosenbaum (2004, via Solieman 2006), Bunker (2025, Pub. 8), Filipe (2019), STOR 538 (`up3-simulations.py`), and Andreff in *The SAGE Handbook of Sports Economics* (2019, Ch. 2).

---

## 1. Five-Source Estimation Stack (Combination 11)

### 1.1 Paired Home-and-Home Logistic Home-Court Advantage (Kvam & Sokol Sec. 6 + Squeeze Overclaim #5)
- **Mechanism**: Estimate home-court advantage from paired two-meeting home-and-home series (`Team A` hosts `Team B` in Meeting 1 with margin `x > 0`, then visits `Team B` in Meeting 2):
  `logit P(Meeting-1 home winner wins road rematch | x) = beta_0 + beta_1 * x`
  with break-even first-game margin `x* = -beta_0 / beta_1` and implied single-venue home edge `x* / 2`.
- **Squeeze Overclaim #5 Quarantine**: Kvam & Sokol's printed NBA curve (`logit P = -0.6228 + 0.0292 * x`, `x* = 21.33` pts, single-venue `10.66` pts) reported **no sample size `N` anywhere in the paper**. Importing `10.7` as a fixed NBA constant is strictly prohibited.
- **Live Implementation**: `stars_at_the_gate_and_paired_hfa.py` records `21.33` solely as an unreported-`N` historical anchor (`reported_sample_n: null`) and runs `fit_paired_home_and_home_logistic()` on modern paired games with mandatory `pair_sample_n` disclosure (`pair_sample_n = 206` verified on `games.parquet` -> `8.66` pts break-even / `4.33` single-venue), scheduled for team-varying hierarchical extension via Harville & Smith (1994, *The American Statistician* 48(1)) and fairness-cap checking under *Statistical Thinking in Sports* Sec. 12.6.

### 1.2 Scully Two-Module Player Valuation & Uncensored Revenue Rule (Berri, Schmidt & Brook 2004)
- **Module 1 (Player Actions -> Team Wins)**: Marginal win production from possession-level box-score and tracking actions, paired with exposure offsets (minutes and possessions per Combination 15).
- **Module 2 (Team Wins -> Uncensored Gate Revenue)**: Demand is estimated strictly on **uncensored regular-season gate revenue**, never on stadium attendance counts. In Berri-Schmidt-Brook's 1992-1996 NBA panel (`n = 108` team-seasons), `43 / 108` (`39.8%`) of team-seasons in text (`0.343 = 37 / 108` in Table 1 `DCAP`) hit sellout capacity ceilings, censoring attendance on star teams.
- **Team-Specific Marginal Win Price**: Under double-log `ln(GATE) = alpha_1 * ln(WINS) + ...`, `price_of_win_team = (GATE / WINS) * alpha_1`. At 1992-1996 means (`$20.13M`, `41.43` wins, `alpha_1 = 0.171`), the historical anchor is `~$83,037` (`$83,085.45` at 3-decimal `0.171`), with `WINS` elasticity (`0.171`) roughly `17x` All-Star votes (`STARVOT` `0.010`, `~$0.22/vote`, `~370,000` votes = 1 win). Every published NBA dollar figure must carry an explicit `era_stamp` and be re-estimated on modern gate/cap data before publication.
- **Capacity Flag Sensitivity**: Because of the `0.398` vs `0.343` discrepancy in the source paper, `evaluate_capacity_flag_sensitivity()` defines sellout indicators directly from game-level sellout counts (`41/41` strict vs `>=38/41` near-capacity) and runs demand models under both definitions.

### 1.3 Functional-Form Gate: Zarembka (1968) Box-Cox + Trend & Skew Discipline
- **Zarembka Test**: Scales `Y` by its geometric mean and evaluates `(n / 2) * ln(RSS_linear / RSS_log)` alongside the base-10 variant (`3.698` / paper's printed `3.74` on `n = 108, RSS 4.25 vs 3.63`). Because `3.74 < 3.8415` (`chi^2_1` 5% critical value), the paper's star finding clears 10% (`2.7055`) only and fails 5%.
- **Standing Demand Rules**:
  1. Every functional-form choice must print the Zarembka statistic, critical value, and exact level cleared.
  2. Any functional form whose year fixed effects null out a raw-mean secular trend visible in descriptive tables (e.g. gate revenue rising `$17.85M -> $23.16M` across 1992-1996) is rejected (`log_form_nulls_raw_year_trend_warning`).
  3. Any regressor with `SD > mean` (`WCHM20`: mean `0.40`, SD `0.89`; `POP`: mean `4.18M`, SD `4.35M`) is automatically flagged for log or two-part hurdle treatment before fitting.

### 1.4 Rosenbaum Adjusted Plus/Minus (APM) Reference Group & SE Shrinkage
- Every lineup/on-off ridge or OLS rating (`shrink_rosenbaum_apm_estimates()`) must declare its omitted reference group (`replacement_11th_to_15th_rotation_bench_unit`) and apply Empirical-Bayes precision shrinkage `tau^2 / (tau^2 + SE_i^2)` so low-minute outliers (`SE 5.3-6.3` pts/100) cannot outrank high-minute regulars (`SE 2.1-3.3` pts/100).

### 1.5 SAGE 2019 Ch. 2 (Andreff) Win-Maximization FOC & Winner's-Curse Shrinkage
- Under Andreff's closed-form team model (printed pp. 12-15, Eqs. 1-8), profit maximization sets marginal revenue of talent `RM_i = s` (wage), whereas win maximization under a budget constraint yields first-order condition `RM_i = s - 1 / lambda_i < s` (Eq. 7, p. 13).
- In soft-cap/luxury-tax arms races (NBA soft cap since 1984, luxury tax since 2003), clubs overbid past profit-maximizing value and acquire a winner's-curse biased price. `compute_sage_ch2_win_maximization_winners_curse_shrinkage()` shrinks free-agency salaries and DFS chalk multipliers by `RM_i / s` before reading market salary as true talent value, and declares the assumed equilibrium conjecture (`Walras` vs `Nash`, since Kesenne 2005 shows Rottenberg invariance fails under Nash).

---

## 2. Road-Draw Quarantine (Squeeze Overclaim #4)

- Berri, Schmidt & Brook (2004) analyze **home** regular-season gate revenue only; road attendance and road gate revenue are never modeled in the paper.
- Therefore `road_draw_status` is locked to `"UNMEASURED_REQUIRES_GAME_LEVEL_ESTIMATION"` until game-level road attendance/pricing panels (`nba_api` / secondary ticket feeds) are estimated directly with visiting-star indicators and dynamic-pricing endogeneity controls (Paul, SAGE 2019 Ch. 51).

---

## 3. Simulation, Endgame & Roster Continuity Guardrails

1. **McCloud 2-Year Roster Continuity (`continuity_2yr`)**: Computed via Stars at the Gate Note 14 as the 2-season average of returning-player minute shares `0.5 * (share_t + share_{t-1})`, feeding early-season cold-start ratings (Combination 13).
2. **Play-by-Play Lead Paths & Possession-Share Sim Audit (Combination 14 / Filipe Audit)**:
   - Live NBA features must track play-by-play `peak_deficit` and `time_of_first_lead` (Kvam & Sokol Sec. 3.3 MIN-PHI example where period scores hide an 18-point deficit).
   - Every NBA box-score simulator must pass a team FGA (`~85-90` norm, blocking Filipe Table 5.21's `103` FGA / `19.3` REB fixed-starter inflation) and possession-share conservation audit across all offensive, playmaking, and defensive stat families before Stage-3 release.
3. **Validated Substitute Possession-Quality Labels (Bunker Pub. 8)**: No "effective possession" or "quality shot" intermediate target enters the NBA simulator without a printed label-validation block (counts, conditional scoring rates `P(score | effective)` vs `P(score | ineffective)`, and chi-squared test).
4. **Endgame Foul-Up-3 Monte Carlo (`simulate_foul_up_3_endgame`)**: Wired in `muthukrishnan_stream_integrity_and_intake_gates.py` from STOR 538 Ch. 38 (`up3-simulations.py`), conditioning late-game cover and overtime probabilities on opponent 3P%, FT%, offensive rebound rate, and coaching policy.
