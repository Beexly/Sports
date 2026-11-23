# Hidden Markov Neural Networks (arXiv:2004.06963v3) -> GSE Sniper 5 Wiring

Source: Rimella & Whiteley (2025), *Hidden Markov Neural Networks* (`arXiv:2004.06963v3`, local `Downloads/2004.06963v3.pdf`).

## 1. Exact Mathematical Formulation Implemented (`intelligence/models/hmnn_sequential_filter.py`)

`VariationalDropConnectHMNN` implements Section 2.3 and Algorithm 1 directly:

- **Eq. (12) Variational DropConnect Posterior:**
  `q_theta(W^v) = gamma * N(W^v | m^v, (s^v)^2) + (1 - gamma) * N(W^v | 0, (s^v)^2)`, with `s^v = log(1 + exp(s_tilde^v))` and fixed retention hyperparameter `gamma in (0, 1]`.
- **Eq. (13) Bernoulli-Gaussian Reparameterization:**
  `W^v = eta^v * m^v + xi^v * s^v`, where `eta^v ~ Bernoulli(gamma)` and `xi^v ~ N(0, 1)`.
- **Eq. (14) Scale-Mixture Gaussian Markov Transition Kernel:**
  `p(W_{t-1}, W_t) = phi * N(W_t | mu + alpha*(W_{t-1} - mu), sigma^2 I) + (1 - phi) * N(W_t | mu + alpha*(W_{t-1} - mu), (sigma/c)^2 I)` with big-jump standard deviation `sigma` (capturing QB injury / coordinator / regime shifts) and small-jump `sigma/c`.
- **Eq. (15) Exact Closed-Form 4-Component Evolved Prior:**
  Evaluated in log-sum-exp space across `var_big = sigma^2 + alpha^2 * s_{t-1}^2` and `var_small = (sigma/c)^2 + alpha^2 * s_{t-1}^2` with active mean `mu - alpha*(mu - m_{t-1})` and dropped mean `mu - alpha*mu`.
- **Algorithm 1 / Eq. (11) Sequential ELBO Step:**
  Maximizes `E_q[log g(W, D_t)] - KL(q_theta || P pi_tilde_{t-1})` week-by-week with zero future leakage.

## 2. Role in GSE Sniper 5 Gate

1. Provides non-Gaussian 90% and 95% epistemic credible intervals (`ci_width_95` and `p_low_90`).
2. When early-season observations are sparse (`games_seen < 6`) or matchup regime shifts occur, posterior interval width expands ("I do not know" warning from Section 4.2), preventing overconfident ATS/Total bets.
3. Paired with split `indoor_dome` vs `outdoor` calibration heads and the weekly regress kill-switch (`rolling_units <= -5.0u` or `30d CLV < 0`), any unverified edge defaults to honest PASS (`PASS_WALKFORWARD_PENDING`) while Engine A (`/ev` Scanner) remains active.
