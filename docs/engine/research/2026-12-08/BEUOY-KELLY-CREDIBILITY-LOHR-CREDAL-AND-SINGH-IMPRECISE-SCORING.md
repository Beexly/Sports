# BEUOY KELLY CREDIBILITY, LOHR CREDAL RELATIVE LIKELIHOOD & SINGH IMPRECISE SCORING

- **Date:** 2026-12-08
- **Doctrine:** `INGEST-AND-LEARN` (compiled math kernels in GSE sandbox; zero unlicensed raw redistribution)
- **Skill:** `literature-search-arxiv`
- **Target Module:** [`intelligence/calibration/arxiv_29_credal_kelly_and_regret.py`](file:///home/antigravity/Beexly/Sports/intelligence/calibration/arxiv_29_credal_kelly_and_regret.py)
- **Gate Integration:** [`scripts/ops/gse_sniper_card.py`](file:///home/antigravity/Beexly/Sports/scripts/ops/gse_sniper_card.py), [`scripts/ops/verify_and_wire_all_layers_before_sim.py`](file:///home/antigravity/Beexly/Sports/scripts/ops/verify_and_wire_all_layers_before_sim.py)

## 1. Sources Synthesized (Full PDFs Verified via PyMuPDF)

1. **Beuoy (2026)** - *Kelly Betting as Bayesian Model Evaluation: A Framework for Time-Updating Probabilistic Forecasts* ([`https://arxiv.org/abs/2602.09982`](https://arxiv.org/abs/2602.09982), 31 pages extracted).
2. **Lohr, Hofman, Mohr, and Hullermeier (2025)** - *Credal Prediction based on Relative Likelihood* ([`https://arxiv.org/abs/2505.22332`](https://arxiv.org/abs/2505.22332), `v2`, 30 pages extracted).
3. **Singh, Chau, and Muandet (2025, UAI Oral)** - *Truthful Elicitation of Imprecise Forecasts* ([`https://arxiv.org/abs/2503.16395`](https://arxiv.org/abs/2503.16395), `v4`, 33 pages extracted).
4. **Derr and Williamson (2026)** - *Evaluation Metrics as Averaged Outcomes of Fair Gambles* ([`https://arxiv.org/abs/2401.14483`](https://arxiv.org/abs/2401.14483), `v4`, Atom metadata + abstract verified).
5. **Uhrin, Sourek, Hubacek, and Zelezny (2021)** - *Optimal sports betting strategies in practice: an experimental review* ([`https://arxiv.org/abs/2107.08827`](https://arxiv.org/abs/2107.08827), `10.1093/imaman/dpaa029`, Atom metadata + abstract verified).
6. **Velez Jimenez et al. (2023)** - *Sports Betting: an application of neural networks and modern portfolio theory to the English Premier League* ([`https://arxiv.org/abs/2307.13807`](https://arxiv.org/abs/2307.13807), Atom metadata + abstract verified).

## 2. Compiled Mathematical Kernels

### 2.1 Beuoy Market-Clearing Kelly Credibility (`beuoy_iterative_kelly_credibility_path` & `beuoy_multinomial_eigenvector_credibility`)

- **Binary sequential time-updating game:** Across $T$ steps and $M$ competing forecasters with initial bankrolls $b_j$ summing to $1$ and zero initial win shares $w_j = 0$, the equilibrium market-clearing price at step $t$ satisfies net zero aggregate wager:
  - `m_t = sum_j(p_{t,j} * b_j) / (1 - sum_j(p_{t,j} * w_j))`
  - Marked-to-market real-time Bayesian credibility equals `c_{t,j} = b_j + m_t * w_j`.
  - Position-aware Kelly bet sizes `bets_t = p_t * bankrolls - (m_t / (1 - m_t)) * (1 - p_t) * (bankrolls + win_shares)` update holdings while preserving exact conservation invariants (`sum(bankrolls) == 1.0`, `sum(win_shares) == 0.0`).
  - On Beuoy Table 2 (`probs = [[0.8, 0.5], [0.5, 0.5], [0.5, 0.8], [0.8, 0.8]]`), market-clearing prices trace `[0.65, 0.50, 60.5/91, 0.80]` and final marked-to-market credibilities trace `[0.40551..., 0.59449...]` (rounding to `0.41 / 0.59`).
- **Multinomial Perron-Frobenius fixed point:** Over $K$ outcomes, left-stochastic operator `S = W^T P` solves `S c = c` (`sum_j c_j = 1`) via power iteration, producing market-clearing simplex vector `m = P c`.

### 2.2 Lohr Relative-Likelihood Credal Envelopes (`lohr_relative_likelihood_credal_set`) & `FAIL_LOHR_CREDAL_RL_GATE`

- Constructs `C_alpha = {h_m : exp(l_m - max_j l_j) >= alpha}` (`alpha in (0, 1]`), returning `[p_low, p_high]`, `p_mle`, `selected_model_indices`, and `epistemic_width = p_high - p_low`. Decreasing `alpha` monotonically widens `C_alpha` and `[p_low, p_high]`.
- Wired into `SniperCandidate` via optional `credal_relative_likelihood_low` inside `evaluate_sniper_candidate` (`scripts/ops/gse_sniper_card.py`): candidates with cross-layer penalty-adjusted `credal_eff_low - breakeven < min_low_ci_edge` (`0.015`) fail with `FAIL_LOHR_CREDAL_RL_GATE`.

### 2.3 Singh Beta-Randomized Imprecise Brier (`singh_randomized_imprecise_brier_score`)

- Models truthful aggregation over interval prediction `[p_low, p_high]` with `lambda ~ Beta(a, b)` where `p(lambda) = (1 - lambda) * p_low + lambda * p_high`:
  - `E[(p(lambda) - y)^2] = (p_bar - y)^2 + (p_high - p_low)^2 * Var(lambda)`
  - Under `Beta(1, 1)` (Uniform `[0, 1]`), `Var(lambda) = 1/12`, strictly penalizing inflated epistemic intervals whenever interval ambiguity grows without genuine predictive calibration.

### 2.4 Derr-Williamson Fair-Gamble Regret (`derr_williamson_fair_gamble_decomposition`) & Uhrin Drawdown Kelly (`uhrin_adaptive_drawdown_fractional_kelly`)

- Decomposes Brier risk across probability bins into `calibration_gamble_loss` (squared residual edge against binned empirical outcomes) and `refinement_regret_loss` (inherent aleatoric outcome variance), plus `max_bin_fair_gamble_edge`.
- `uhrin_adaptive_drawdown_fractional_kelly` dampens base fractional Kelly linearly with drawdown toward `max_drawdown_cutoff` (`0.25` default) and linearly with credal `epistemic_width`, bounded by `max_stake` (`0.03` default).
