"""
Executable Book-Synthesized Quantitative Alpha Kernels (Zero Regex Theater).

Every kernel in this module implements a real mathematical estimator derived from the
GSE textbook library (Google Drive `books-a-sports/`, `books-d-models/`, `books-must-have/`)
and relevant `google-research` algorithms, engineered for strict walk-forward ablation:

1. Gelman et al. (BDA3) / Efron-Morris Hierarchical Empirical-Bayes Shrinkage
   (`empirical_bayes_hierarchical_shrink`, `estimate_eb_prior_strength`)
2. Ed Miller (*The Logic of Sports Betting*) & Kuhn-Johnson Market-Anchored Shrinkage +
   Winner's Curse Edge Deflator (`market_anchored_logodds_shrink`, `market_anchored_mean_blend`)
3. Dixon & Coles (1997) Time-Decay + NFL Key-Number Discrete Score-Margin PMF
   (`dixon_coles_time_decay_weights`, `nfl_key_number_margin_pmf`, `spread_cover_prob_key_numbers`)
4. Hazan (*Intro to Online Convex Optimization*) + `google-research/adaptive_prediction`
   Discounted Hedge / Exponential-Weights Online Meta-Learner (`AdaptiveHedgeEnsemble`)
5. Taleb (*Statistical Consequences of Fat Tails*) Heavy-Tailed Student-t / Mixture Prop
   Tail Pricer (`heavy_tail_student_t_over_prob`, `sample_heavy_tail_yards`)
6. `google-research/Algorithms_and_Hardness_for_Learning_Linear_Thresholds_from_Label_Proportions`
   Bag-Constrained KL-Regularized Player Allocation (`llp_conserved_bag_allocation`)
7. Lattimore-Szepesvari (*Bandit Algorithms*) LCB Selection + Kochenderfer Correlated
   Fractional Portfolio Kelly (`lcb_correlated_portfolio_kelly`)
"""

from __future__ import annotations

import math
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
from scipy import stats


# ---------------------------------------------------------------------------
# 1. Gelman BDA3 / Efron-Morris Hierarchical Empirical-Bayes Shrinkage
# ---------------------------------------------------------------------------

def estimate_eb_prior_strength(
    group_means: np.ndarray,
    group_counts: np.ndarray,
    within_var: float,
) -> Tuple[float, float]:
    """
    Method-of-moments Empirical Bayes estimator (Gelman BDA3 Ch. 5; Efron & Morris 1975):
    estimates grand prior mean mu_0 and optimal pseudo-sample shrinkage k = sigma^2 / tau^2.
    """
    means = np.asarray(group_means, dtype=np.float64)
    counts = np.maximum(1.0, np.asarray(group_counts, dtype=np.float64))
    if len(means) < 3:
        return float(np.mean(means)) if len(means) else 0.0, 6.0

    w = counts / np.sum(counts)
    mu_0 = float(np.sum(w * means))
    total_var = float(np.sum(w * (means - mu_0) ** 2))
    avg_sampling_var = float(within_var) * float(np.mean(1.0 / counts))
    tau_sq = max(1e-6, total_var - avg_sampling_var)
    k_opt = float(np.clip(float(within_var) / tau_sq, 1.5, 25.0))
    return mu_0, k_opt


def empirical_bayes_hierarchical_shrink(
    observed_mean: float,
    n_obs: float,
    prior_mean: float,
    prior_strength_k: float,
    within_var: float = 1.0,
) -> Tuple[float, float]:
    """
    Exact Normal-Normal / Beta-Binomial conjugate Empirical-Bayes shrinkage:
        post_mean = (n * obs + k * prior) / (n + k)
        post_var  = within_var / (n + k)
    """
    n = max(0.0, float(n_obs))
    k = max(0.5, float(prior_strength_k))
    post_mean = (n * float(observed_mean) + k * float(prior_mean)) / (n + k)
    post_var = max(1e-6, float(within_var) / (n + k))
    return float(post_mean), float(post_var)


# ---------------------------------------------------------------------------
# 2. Ed Miller (Logic of Sports Betting) Market-Anchored Shrinkage & Winner's Curse Deflator
# ---------------------------------------------------------------------------

def _logit(p: float | np.ndarray) -> float | np.ndarray:
    pc = np.clip(p, 1e-5, 1.0 - 1e-5)
    return np.log(pc / (1.0 - pc))


def _sigmoid(x: float | np.ndarray) -> float | np.ndarray:
    xc = np.clip(x, -15.0, 15.0)
    return 1.0 / (1.0 + np.exp(-xc))


def market_anchored_logodds_shrink(
    p_model: float,
    p_market_fair: float,
    trust_weight: float = 0.25,
    max_raw_logit_div: float = 0.65,
) -> Dict[str, float]:
    """
    Precision-weighted log-odds pooling with concave Winner's Curse divergence damping.
    Prevents unshrunk model-vs-Pinnacle disagreements (>15% raw edge) from inverting
    high-confidence tiers (Week 11 forensic finding: 15%+ raw edge hit 45.1%).
    """
    lm = float(_logit(p_market_fair))
    lmod = float(_logit(p_model))
    raw_delta = lmod - lm
    # Smooth tanh saturation suppresses extreme outliers (missing injury/role traps)
    damped_delta = max_raw_logit_div * math.tanh(raw_delta / max(1e-6, max_raw_logit_div))
    # Divergence penalty: if raw_delta is huge, shrink trust weight down (Optimizer's Curse)
    div_ratio = abs(raw_delta) / max(1e-6, max_raw_logit_div)
    eff_trust = float(np.clip(trust_weight / (1.0 + 0.65 * max(0.0, div_ratio - 0.85) ** 2), 0.02, 0.85))
    post_logit = lm + eff_trust * damped_delta
    p_post = float(_sigmoid(post_logit))
    return {
        "p_post": round(p_post, 5),
        "raw_logit_delta": round(raw_delta, 5),
        "damped_logit_delta": round(damped_delta, 5),
        "effective_trust": round(eff_trust, 5),
        "shrunk_edge": round(p_post - float(p_market_fair), 5),
    }


def market_anchored_mean_blend(
    mu_model: float,
    mu_market_implied: float,
    model_precision_weight: float = 0.28,
    max_rel_shift: float = 0.14,
) -> Dict[str, float]:
    """
    Anchors a bottom-up player stat mean to the sharp Pinnacle line-implied mean so
    stale averages on returning starters (e.g., Barkley 36.6 vs 55.5) cannot trigger
    hallucinated 84/100 UNDER confidence.
    """
    m_mkt = float(mu_market_implied)
    m_mod = float(mu_model)
    w = float(np.clip(model_precision_weight, 0.0, 0.75))
    scale = max(1.0, abs(m_mkt))
    rel_div = abs(m_mod - m_mkt) / scale
    # Concave damping when model disagrees wildly with sharp line (>25% gap)
    div_damp = 1.0 / (1.0 + 2.5 * max(0.0, rel_div - 0.20) ** 2)
    eff_w = w * div_damp
    raw_shift = eff_w * (m_mod - m_mkt)
    capped_shift = float(np.clip(raw_shift, -max_rel_shift * scale, max_rel_shift * scale))
    mu_post = max(0.0, m_mkt + capped_shift)
    return {
        "mu_post": round(mu_post, 4),
        "effective_weight": round(eff_w, 4),
        "rel_divergence": round(rel_div, 4),
        "divergence_quarantine": bool(rel_div > 0.35),
    }


# ---------------------------------------------------------------------------
# 3. Dixon & Coles (1997) Time-Decay + NFL Key-Number Discrete Score-Margin PMF
# ---------------------------------------------------------------------------

def dixon_coles_time_decay_weights(weeks_ago: np.ndarray, xi: float = 0.085) -> np.ndarray:
    """Exponential time-decay kernel phi(t) = exp(-xi * weeks_ago) (Dixon & Coles 1997)."""
    dt = np.maximum(0.0, np.asarray(weeks_ago, dtype=np.float64))
    w = np.exp(-float(xi) * dt)
    s = float(np.sum(w))
    return w / s if s > 0 else np.ones_like(dt) / max(1, len(dt))


# Empirical NFL key-number excess point-mass boosts (multiples of 3 and 7)
_NFL_KEY_NUMBER_BOOST: Dict[int, float] = {
    3: 1.52,
    -3: 1.52,
    7: 1.38,
    -7: 1.38,
    6: 1.16,
    -6: 1.16,
    10: 1.22,
    -10: 1.22,
    14: 1.18,
    -14: 1.18,
    4: 1.06,
    -4: 1.06,
    1: 0.72,
    -1: 0.72,
    2: 0.68,
    -2: 0.68,
    0: 0.08,  # OT makes NFL ties extremely rare (~0.3%)
}


def nfl_key_number_margin_pmf(
    expected_home_margin: float,
    sigma: float = 13.45,
    max_margin: int = 45,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Discrete NFL score-margin PMF combining Gaussian base density with exact NFL
    key-number structural mass at +-3, +-7, +-6, +-10, +-14 and suppressed tie/1/2 mass.
    """
    margins = np.arange(-max_margin, max_margin + 1, dtype=np.int32)
    base_probs = stats.norm.cdf(margins + 0.5, loc=expected_home_margin, scale=sigma) - stats.norm.cdf(
        margins - 0.5, loc=expected_home_margin, scale=sigma
    )
    boosts = np.array([_NFL_KEY_NUMBER_BOOST.get(int(m), 1.0) for m in margins], dtype=np.float64)
    pmf = np.maximum(1e-12, base_probs * boosts)
    pmf /= np.sum(pmf)
    return margins, pmf


def spread_cover_prob_key_numbers(
    expected_home_margin: float,
    home_spread_line: float,
    sigma: float = 13.45,
) -> Dict[str, float]:
    """
    Exact ATS cover / push probabilities respecting NFL half-point hooks on 3 and 7.
    Convention: `home_spread_line` = nflverse spread_line (>0 means HOME favored by that many points;
    home covers when home_margin > home_spread_line).
    """
    margins, pmf = nfl_key_number_margin_pmf(expected_home_margin, sigma=sigma)
    eps = 1e-6
    p_win = float(np.sum(pmf[margins > home_spread_line + eps]))
    p_push = float(np.sum(pmf[np.abs(margins - home_spread_line) <= eps]))
    p_loss = float(np.sum(pmf[margins < home_spread_line - eps]))
    denom = max(1e-9, p_win + p_loss)
    return {
        "p_home_cover_no_push": round(p_win / denom, 5),
        "p_home_win_incl_push": round(p_win, 5),
        "p_push": round(p_push, 5),
        "p_away_cover_no_push": round(p_loss / denom, 5),
    }


# ---------------------------------------------------------------------------
# 4. Hazan (Online Convex Optimization) + google-research/adaptive_prediction Hedge
# ---------------------------------------------------------------------------

class AdaptiveHedgeEnsemble:
    """
    Discounted Exponential-Weights / Adaptive Dynamics Meta-Learner (Hazan OCO Ch. 1.3;
    google-research/adaptive_prediction). Adapts expert weights causally under non-stationary
    NFL regime drift with floor mixing (Fixed-Share) to guarantee fast recovery after shocks.
    """

    def __init__(
        self,
        expert_names: Sequence[str],
        eta: float = 1.5,
        alpha_share: float = 0.04,
        init_weights: Optional[Sequence[float]] = None,
    ) -> None:
        self.expert_names = list(expert_names)
        self.n_experts = len(self.expert_names)
        self.eta = float(max(0.05, eta))
        self.alpha_share = float(np.clip(alpha_share, 0.0, 0.25))
        if init_weights is not None and len(init_weights) == self.n_experts:
            w = np.maximum(1e-6, np.asarray(init_weights, dtype=np.float64))
            self.weights = w / np.sum(w)
        else:
            self.weights = np.full(self.n_experts, 1.0 / max(1, self.n_experts), dtype=np.float64)
        self.cum_loss = np.zeros(self.n_experts, dtype=np.float64)
        self.steps = 0

    def predict(self, expert_probs: Sequence[float]) -> float:
        p = np.clip(np.asarray(expert_probs, dtype=np.float64), 1e-4, 1.0 - 1e-4)
        # Log-odds linear pool (sharper & better calibrated than arithmetic probability average)
        logits = _logit(p)
        agg_logit = float(np.dot(self.weights, logits))
        return float(_sigmoid(agg_logit))

    def update(self, expert_probs: Sequence[float], y_outcome: int) -> Dict[str, float]:
        """Causal post-outcome Brier-loss update with Fixed-Share mixing for drift resilience."""
        p = np.clip(np.asarray(expert_probs, dtype=np.float64), 1e-4, 1.0 - 1e-4)
        losses = (p - float(y_outcome)) ** 2
        self.cum_loss += losses
        # Multiplicative weights update
        unnorm = self.weights * np.exp(-self.eta * losses)
        unnorm /= max(1e-12, float(np.sum(unnorm)))
        # Fixed-Share mixing (Herbster & Warmuth / Hazan dynamic regret)
        self.weights = (1.0 - self.alpha_share) * unnorm + (self.alpha_share / self.n_experts)
        self.steps += 1
        return {name: round(float(w), 4) for name, w in zip(self.expert_names, self.weights)}


# ---------------------------------------------------------------------------
# 5. Taleb (Fat Tails) Heavy-Tailed Student-t / Gamma-Mixture Prop Tail Pricer
# ---------------------------------------------------------------------------

def heavy_tail_student_t_over_prob(
    mean_proj: float,
    line: float,
    std_proj: float,
    df_nu: float = 5.0,
    skew_right: float = 0.15,
) -> float:
    """
    Computes P(X > line) under a right-skewed heavy-tailed Student-t / shifted-lognormal blend.
    Fixes the thin-tailed Gaussian/narrow-Gamma defect that underpriced right-tail receiving
    explosions and caused 0-26 PR_REC_UNDER_LOST in Week 11.
    """
    s = max(0.35, float(std_proj))
    nu = max(2.5, float(df_nu))
    # Scale parameter so Student-t variance equals s^2
    t_scale = s * math.sqrt((nu - 2.0) / nu)
    p_t = float(1.0 - stats.t.cdf(float(line), df=nu, loc=float(mean_proj), scale=t_scale))

    # Right-skewed lognormal component for positive yardage / reception tails
    if mean_proj > 0.25 and line >= 0.0:
        cv2 = min(1.5, (s / max(0.5, mean_proj)) ** 2)
        sigma_ln = math.sqrt(math.log1p(cv2))
        mu_ln = math.log(max(0.25, mean_proj)) - 0.5 * sigma_ln ** 2
        p_ln = float(1.0 - stats.lognorm.cdf(max(1e-6, float(line)), s=sigma_ln, scale=math.exp(mu_ln)))
        alpha = float(np.clip(skew_right, 0.0, 0.65))
        p_mix = (1.0 - alpha) * p_t + alpha * p_ln
    else:
        p_mix = p_t
    return float(np.clip(p_mix, 0.02, 0.98))


def sample_heavy_tail_yards(
    mean_vec: np.ndarray,
    std_rel: float,
    df_nu: float,
    rng: np.random.Generator,
) -> np.ndarray:
    """Vectorized positive heavy-tailed yardage sampler preserving exact expected mean."""
    mu = np.maximum(0.0, np.asarray(mean_vec, dtype=np.float64))
    nu = max(3.0, float(df_nu))
    # Gamma-InverseGamma (Pareto-like) multiplier with mean=1 and finite variance
    chi = rng.chisquare(nu, size=len(mu)) / nu
    t_mult = 1.0 + float(std_rel) * (rng.normal(0.0, 1.0, size=len(mu)) / np.sqrt(np.maximum(0.15, chi)))
    raw = np.clip(mu * np.clip(t_mult, 0.10, 3.2), 0.0, 300.0)
    # Exact mean conservation rescaling across Monte Carlo worlds
    raw_mean = float(np.mean(raw))
    mu_mean = float(np.mean(mu))
    if raw_mean > 1e-6 and mu_mean > 1e-6:
        raw = raw * (mu_mean / raw_mean)
    return raw


# ---------------------------------------------------------------------------
# 6. google-research LLP Bag-Constrained Conserved Player Allocation
# ---------------------------------------------------------------------------

def llp_conserved_bag_allocation(
    raw_player_priors: Sequence[float],
    team_bag_total: float,
    temperature: float = 1.0,
    min_share: float = 0.01,
    max_share: float = 0.45,
) -> np.ndarray:
    """
    Inspired by Learning from Label Proportions (Saket NeurIPS'22 / google-research LLP):
    projects individual player volume priors onto the exact team-level bag proportion
    constraint (sum_i alloc_i == team_bag_total) via KL-regularized Iterative Bregman
    Projection respecting box bounds [min_share, max_share].
    """
    priors = np.maximum(1e-6, np.asarray(raw_player_priors, dtype=np.float64))
    n = len(priors)
    if n == 0:
        return np.zeros(0, dtype=np.float64)
    if n == 1:
        return np.array([float(team_bag_total)], dtype=np.float64)

    # Temperature-sharpened log-prior weights
    log_w = np.log(priors) / max(0.25, float(temperature))
    log_w -= np.max(log_w)
    shares = np.exp(log_w)
    shares /= np.sum(shares)

    lo = min(float(min_share), 0.9 / n)
    hi = max(float(max_share), 1.1 / n)
    # Alternating Bregman projection onto capped simplex
    for _ in range(25):
        shares = np.clip(shares, lo, hi)
        diff = 1.0 - float(np.sum(shares))
        if abs(diff) < 1e-9:
            break
        free = (shares > lo + 1e-9) & (shares < hi - 1e-9)
        if not np.any(free):
            shares /= np.sum(shares)
            break
        shares[free] += diff * (shares[free] / np.sum(shares[free]))
    shares /= np.sum(shares)
    return shares * float(team_bag_total)


# ---------------------------------------------------------------------------
# 7. Lattimore-Szepesvari LCB Selection + Kochenderfer Correlated Portfolio Kelly
# ---------------------------------------------------------------------------

def lcb_correlated_portfolio_kelly(
    p_means: Sequence[float],
    p_low_90s: Sequence[float],
    american_odds: Sequence[float],
    corr_matrix: Optional[np.ndarray] = None,
    kelly_fraction: float = 0.25,
    min_lcb_edge: float = 0.015,
    max_single_stake: float = 0.025,
    max_total_slate_exposure: float = 0.12,
) -> Dict[str, Any]:
    """
    Selects bets strictly via Lower-Confidence-Bound (LCB) clearing vig + buffer,
    then sizes jointly with regularized inverse-covariance Kelly (penalizing correlated
    same-game legs so one blowout cannot produce 5x losses like Week 11 LV@DEN).
    """
    pm = np.asarray(p_means, dtype=np.float64)
    plo = np.asarray(p_low_90s, dtype=np.float64)
    odds = np.asarray(american_odds, dtype=np.float64)
    n = len(pm)
    if n == 0:
        return {"stakes": [], "approved_mask": [], "total_exposure": 0.0}

    dec_b = np.where(odds < 0, 100.0 / np.maximum(1.0, np.abs(odds)), odds / 100.0)
    breakeven = 1.0 / (1.0 + dec_b)
    # Use conservative LCB probability for edge gating AND shrunk mean for EV
    approved = (plo >= breakeven + float(min_lcb_edge)) & (pm > breakeven)
    idx = np.where(approved)[0]
    stakes = np.zeros(n, dtype=np.float64)
    if len(idx) == 0:
        return {"stakes": stakes.tolist(), "approved_mask": approved.tolist(), "total_exposure": 0.0}

    # Conservative expected return vector using 0.5*mean + 0.5*lcb
    p_cons = 0.5 * pm[idx] + 0.5 * plo[idx]
    b_sub = dec_b[idx]
    mu_ret = p_cons * b_sub - (1.0 - p_cons)
    var_ret = p_cons * (1.0 - p_cons) * ((1.0 + b_sub) ** 2)

    if corr_matrix is not None and corr_matrix.shape == (n, n):
        R = np.asarray(corr_matrix, dtype=np.float64)[np.ix_(idx, idx)]
    else:
        R = np.eye(len(idx), dtype=np.float64)
    std_ret = np.sqrt(np.maximum(1e-6, var_ret))
    cov = np.outer(std_ret, std_ret) * R + 0.05 * np.diag(var_ret)

    raw_f = np.linalg.solve(cov, np.maximum(0.0, mu_ret))
    raw_f = np.maximum(0.0, raw_f) * float(kelly_fraction)
    raw_f = np.minimum(raw_f, float(max_single_stake))
    tot = float(np.sum(raw_f))
    if tot > float(max_total_slate_exposure) and tot > 1e-9:
        raw_f *= float(max_total_slate_exposure) / tot
    stakes[idx] = np.round(raw_f, 5)
    return {
        "stakes": stakes.tolist(),
        "approved_mask": approved.tolist(),
        "total_exposure": round(float(np.sum(stakes)), 5),
    }
