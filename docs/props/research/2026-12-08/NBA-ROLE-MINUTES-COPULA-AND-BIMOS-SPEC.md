# NBA Role Similarity, Two-Tier Bayesian Copula, Shot Crowding CVaR & BIMOS Spec

- **Date:** 2026-12-08
- **Bucket:** `docs/props/research/2026-12-08/`
- **Compiled Module:** [`intelligence/nba/nba_role_copula_and_tactics.py`](../../../../intelligence/nba/nba_role_copula_and_tactics.py)
- **Extends (Zero Duplication):** [`nba_spatial_lrapm_and_sinkhorn.py`](../../../../intelligence/nba/spatial/nba_spatial_lrapm_and_sinkhorn.py), [`nba_sgp_and_portfolio_kelly.py`](../../../../intelligence/nba/nba_sgp_and_portfolio_kelly.py), [`nba_dk_classic_and_showdown_optimizer.py`](../../../../intelligence/nba/dfs/nba_dk_classic_and_showdown_optimizer.py)

## 1. Pregame Injury Role Reallocation Guardrail (`arXiv:2611.34688`)
- **Rotation Normalization (`Algorithm S1`):** Iteratively scale teammate trailing minutes (`last 20 >=0-min regular season games within 365d, >=5 GP, >=100 min`) to `sum_j b_j = 240.0` clamped at `u_j = min(40, q_0.9(hist))`.
- **Empirical-Bayes Role Rates & Similarity (`Eqs 1-2`):** Shrink `{3PA, AST, REB}/min` toward leave-one-out team mean with `100` pseudo-minutes prior weight; compute standardized cosine role similarity `sim_j in [-1, 1]` against weighted Out players (`removed_norm >= 0.06`).
- **Diagnostic-Only Coverage Boundary (`Tables 2 & 4`):** `sim_j` gives a modest individual minutes shift (`beta = 1.09 [0.72, 1.46]`, `+0.63 min/SD`, `partial R^2 = 0.45%`), whereas joint LP role coverage fails to explain team role output (`p = 0.070`, drops to `-0.053` with `bench_k` baseline) or game margins (`-0.10 [-0.58, +0.39]` per `0.1`). `evaluate_role_coverage_with_cuts_lp` therefore enforces `margin_adjustment_enabled=False` by default.

## 2. Two-Tier Covariate Bayesian Copula & Exact Hermite Pearson (`arXiv:2612.03168`)
- **Role Structure:** Tier 1 physical branch gates (`z_i` height/weight-for-height) + Tier 2 career stage (`x_i` starter/contract/tenure/years^2) + log-minutes heteroskedastic margin scaling across 6 discovered NBA roles (`Perimeter Scorer`, `Connector`, `Floor Spacer`, `Star Creator Big`, `Skilled Big`, `Rim Protector`; posterior probability `0.9998`).
- **Prop 4.1 Exact Hermite Conversion:** `compute_exact_hermite_copula_pearson` sums `r^n * a_n * b_n / (sigma_g * sigma_h)` across count thresholds `c_q = (log q - mu)/sigma` until remainder bound `< tol` (`1e-12`), eliminating `10^7`-draw Monte Carlo noise while computing branch-conditioned negative wing `3PAr-FTr` correlation (`-0.66`) and bigs' `AST-TOV` upper tail (`0.48` Skilled Bigs, `0.29` Rim Protectors) into `build_both_teams_leg_correlation_matrix(..., custom_stat_corr_matrix=...)`.

## 3. 25-Cell Shot Crowding, Capped Volume & CVaR DFS Portfolio (`arXiv:2611.33820`, `arXiv:2611.40744`, `arXiv:2406.08749`)
- **25-Cell Crowding & Capped Value (`arXiv:2611.33820`):** Teammates' expected attempts per 100 in the same `(5 zone x 5 movement)` cell apply crowding drag `gamma in [-0.0188, -0.0080]` (`-0.013` midpoint), damped by `kappa = 0.75` for newcomers, and lineups value volume as `(Pi/N) * min(N, N_bar)` (`Eq 3.2`) rather than unbounded attempt inflation; scenarios feed Rockafellar-Uryasev CVaR (`rho=0.5, alpha=0.2`) + Bertsimas-Sim `Gamma`-cell defensive scheme stress (`Eq 3.17`).
- **Tactical Execution vs Variance (`arXiv:2611.40744`):** `score_possession_timeline_cutoff_qa` blocks post-cutoff leakage and `grade_possession_execution_vs_outcome` splits lucky contested makes from structurally generated high-value shots.
- **BIMOS Dynamic PBCF (`arXiv:2406.08749`):** `compute_bimos_pbcf_offball_field` integrates dynamic ball-path interception along `r_mid(t)` with skewed-Cauchy arrival (`|a|=7.76 m/s^2`, `lambda=36.6/s`, `kappa=1.02`, `RT_att=0.157s`, `RT_def=0.495s`), paired with `score_bimos_with_rim_contest` to cure uncontested center/PF rim-value inflation.
