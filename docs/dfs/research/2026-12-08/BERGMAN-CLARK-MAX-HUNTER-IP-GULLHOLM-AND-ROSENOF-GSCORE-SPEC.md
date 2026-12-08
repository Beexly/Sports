# BERGMAN CLARK EXPECTED-MAX, HUNTER CORRELATION IP, GULLHOLM SALARY DIVERSITY & ROSENOF G-SCORE SPEC

- **Date:** 2026-12-08
- **Doctrine:** `INGEST-AND-LEARN`
- **Skill:** `literature-search-arxiv`
- **DFS Module:** [`intelligence/dfs/dfs_literature_optimization_engine.py`](file:///home/antigravity/Beexly/Sports/intelligence/dfs/dfs_literature_optimization_engine.py) (`EQ-DFS-08` & `evaluate_lineup_with_8_dfs_equations`)
- **NBA Valuation Module:** [`intelligence/nba/rosenof_fantasy_basketball_valuation.py`](file:///home/antigravity/Beexly/Sports/intelligence/nba/rosenof_fantasy_basketball_valuation.py)

## 1. Sources Synthesized

1. **Bergman, Cardonha, Imbrogno, and Lozano (2021)** - *Optimizing the expected maximum of two linear functions defined on a multivariate Gaussian distribution* ([`https://arxiv.org/abs/2112.07002`](https://arxiv.org/abs/2112.07002), 29 pages extracted).
2. **Hunter, Vielma, and Zaman (2016)** - *Picking Winners in Daily Fantasy Sports Using Integer Programming* ([`https://arxiv.org/abs/1604.01455`](https://arxiv.org/abs/1604.01455), Atom metadata + abstract verified).
3. **Gullholm, Klunder, Rowlett et al. (2022/2025)** - *Diversity is Key: Fantasy football dream teams under budget constraints* ([`https://arxiv.org/abs/2211.02417`](https://arxiv.org/abs/2211.02417), `10.3389/fcpxs.2025.1544420`, Atom metadata + abstract verified).
4. **Rosenof (2023-2025 Trio):**
   - [`https://arxiv.org/abs/2307.02188`](https://arxiv.org/abs/2307.02188) (`v5`, 17 pages extracted) - *Improving Algorithms for Fantasy Basketball* (counting & percentage G-scores).
   - [`https://arxiv.org/abs/2409.09884`](https://arxiv.org/abs/2409.09884) (`v1`, Atom verified) - *Dynamic quantification of player value for fantasy basketball* (`H_0` marginal category slopes).
   - [`https://arxiv.org/abs/2501.00933`](https://arxiv.org/abs/2501.00933) (`v1`, Atom verified) - *Optimizing for Rotisserie Fantasy Basketball* (normal-CDF Roto standings balance utility).

## 2. Compiled Equations & Properties

### 2.1 Exact Clark Expected Maximum `EQ-DFS-08` (`clark_expected_max_two_correlated_lineups`)

Given mean vector `mu` and PSD player fantasy-point covariance matrix `Sigma` for candidate lineup indicators `x1, x2`:
- `mu_k = x_k^T mu`, `var_k = x_k^T Sigma x_k`, `cov_12 = x1^T Sigma x2`, `theta = sqrt(max(0, var_1 + var_2 - 2 * cov_12))`.
- Closed-form Clark (1961) / Bergman Eqs. 1-5:
  - When `theta <= 1e-12`: `E[max(Z1, Z2)] = max(mu_1, mu_2)`.
  - Otherwise, with `z = (mu_1 - mu_2) / theta`: `E[max(Z1, Z2)] = mu_1 * Phi(z) + mu_2 * Phi(-z) + theta * phi(z)`.
- **Key Property:** Strictly increases as inter-lineup correlation `rho_12` drops (quantifying GPP portfolio tail upside over duplicate chalk).
- [`eq_dfs_08_bergman_expected_max_and_salary_diversity`](file:///home/antigravity/Beexly/Sports/intelligence/dfs/dfs_literature_optimization_engine.py#L448-L534) builds a PSD correlation matrix over teammates (`QB-WR/TE +0.38`, `WR/TE-WR/TE -0.12`) and bring-backs (`+0.22`), pairing Clark `min_expected_max_over_prior` and `clark_marginal_uplift` with Gullholm salary dispersion.

### 2.2 Gullholm Budget-Constrained Salary Diversity (`gullholm_salary_dispersion_diversity`)

- Measures `salary_cv` (`std(salary) / mean(salary)`), `unique_1k_tiers`, normalized 1k-tier Shannon entropy `tier_shannon_entropy_norm`, `cap_utilization`, and flags `is_salary_diverse = (salary_cv >= 0.15 and unique_tiers >= 3)`.
- Exposed alongside `EQ-DFS-01..07` in [`evaluate_lineup_with_8_dfs_equations`](file:///home/antigravity/Beexly/Sports/intelligence/dfs/dfs_literature_optimization_engine.py#L536-L556).

### 2.3 Rosenof Stochastic G-Scores, Dynamic `H_0` & Roto Utility

- **Counting & Percentage G-Scores:** Scales within-player week-to-week stochastic variance `tau^2` by `kappa = 2N / (2N - 1)`. When `W = 1` (`tau = 0`), `G == Z` identically; when `W > 1` (`tau > 0`), `|G| < |Z|` shrinks volatile players cleanly toward zero while inverting `negative_cat_indices` (`TOV`).
- **Dynamic `H_0` Category Weights (`compute_rosenof_dynamic_h0_weights`):** Weight `w_c proportional phi(Delta_c / sigma_c) / sigma_c` elevates swing categories near `Delta_c = 0` and downweights punted/lopsided categories automatically.
- **Rotisserie Balance Utility (`compute_rosenof_roto_balance_utility`):** `U_roto(T) = sum_c (1 + n_opp * Phi((T_c - mu_opp_c) / sigma_opp_c))`; concavity above the median strictly favors balanced multi-category builds over single-category extremes.

## 3. Queued DFS Papers (`UNTESTED - QUEUED FOR EVALUATION`)

- `2411.11012v1` (Grody MLB LP), `2309.15253v2` (Mahoney NFL NN+MILP), `1601.04203v2` (Musco DFS payouts), `2412.19215v1` (Bhattacharjee RL team selection) remain indexed in [`arxiv_29_paper_batch_receipt_2026_12_08.json`](file:///home/antigravity/Beexly/Sports/docs/arxiv-program/research/2026-12-08/arxiv_29_paper_batch_receipt_2026_12_08.json) with `production_weight: 0.0` pending walk-forward out-of-sample benchmarking.
