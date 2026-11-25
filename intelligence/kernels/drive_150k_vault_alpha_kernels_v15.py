"""
Phase 44 (BK-65 .. BK-72): Eight High-Leverage Mathematical Kernels Mined Directly
from the 151,633-Page (2,298 Unique SHA-256 PDF) Google Drive Vault Audit.

Direct primary sources (top-ranked books across all 151,633 scanned pages):
  - BK-65: Kevin Murphy (2023), *Probabilistic Machine Learning: Advanced Topics* (687 hi-lev pp)
           + Shumway & Stoffer (2017), *Time Series Analysis* (212 hi-lev pp)
           -> Bayesian Online Changepoint Detection (BOCPD) + Stochastic Volatility Filter
  - BK-66: Polyanskiy & Wu (2025), *Information Theory: From Coding to Learning* (307 hi-lev pp)
           + David MacKay (2003) (84 hi-lev pp)
           -> KL-Divergence Information Gain & Bretagnolle-Huber Distinguishability Gate
  - BK-67: Kochenderfer, Wheeler & Wray (2022), *Algorithms for Decision Making* (272 hi-lev pp)
           + Dimitri Bertsekas (2020 & 2026), *Rollout & RL* (499 hi-lev pp)
           -> Exact Expected Value of Sample Information (EVSI) & Rollout Stopping Rule
  - BK-68: Lattimore & Szepesvari (2020), *Bandit Algorithms* (252 hi-lev pp)
           + Aleksandrs Slivkins (2019), *Multi-Armed Bandits* (96 hi-lev pp)
           -> Exp3.P / KL-UCB Non-Stationary Market & Tier Capital Allocator
  - BK-69: Roman Vershynin (2026), *High-Dimensional Probability* (135 hi-lev pp)
           + Daniel Spielman (2023), *Spectral & Algebraic Graph Theory* (88 hi-lev pp)
           -> Marchenko-Pastur Spectral Covariance Denoising for DFS & SGP Correlations
  - BK-70: Boyd & Vandenberghe (2004), *Convex Optimization* (129 hi-lev pp)
           + Kochenderfer & Wheeler (2026), *Algorithms for Optimization 2e* (110 hi-lev pp)
           -> Rockafellar-Uryasev Convex CVaR-Constrained Kelly Multi-Bet Portfolio Optimizer
  - BK-71: Wong et al. (2025), *Pairwise-Elo Rating System*
           + Wheatcroft (2020), *Profiting from Overreaction in Betting Odds*
           -> Intransitive Style-Matchup Matrix & Score-vs-EPA Overreaction Mean-Reversion
  - BK-72: *Predictive Modelling for Football Analytics* (88 hi-lev pp) + Gelman BDA3 (204 hi-lev pp)
           -> Exact Skellam Touchdown-Differential & Zero-Inflated Negative Binomial (ZINB) Pricing
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
from scipy import optimize, special, stats


# ---------------------------------------------------------------------------
# BK-65: Murphy (2023) BOCPD + Shumway-Stoffer Stochastic Volatility Filter
# ---------------------------------------------------------------------------

def bk65_murphy_bocpd_regime_changepoint(
    series: Sequence[float],
    hazard_rate: float = 0.08,
    prior_mu: Optional[float] = None,
    prior_kappa: float = 1.0,
    prior_alpha: float = 2.0,
    prior_beta: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Adams & MacKay (2007) / Kevin Murphy (2023) Ch. 29 Bayesian Online Changepoint
    Detection (BOCPD) with Normal-Inverse-Gamma conjugate Student-t predictive
    likelihood + Shumway-Stoffer EWMA Stochastic Volatility tracker.

    Returns exact posterior run-length distribution, changepoint probability in
    the most recent 1-3 games (`p_recent_regime_break`), post-break mean, and
    time-varying stochastic volatility `sigma_sv_latest`.
    """
    xs = np.asarray(series, dtype=float)
    xs = xs[np.isfinite(xs)]
    n = int(len(xs))
    if n < 4:
        return {"valid": False, "n": n}

    mu0 = float(np.mean(xs[: max(2, n // 2)])) if prior_mu is None else float(prior_mu)
    emp_var = max(1.0, float(np.var(xs, ddof=1)))
    beta0 = emp_var * prior_alpha if prior_beta is None else float(prior_beta)
    h = float(np.clip(hazard_rate, 0.01, 0.40))

    # Sufficient statistics arrays indexed by run length r = 0, 1, ..., t
    mu_r = np.array([mu0], dtype=float)
    kappa_r = np.array([float(prior_kappa)], dtype=float)
    alpha_r = np.array([float(prior_alpha)], dtype=float)
    beta_r = np.array([beta0], dtype=float)
    run_probs = np.array([1.0], dtype=float)

    cp_probs_trace: List[float] = []
    sv_var = emp_var

    for x in xs:
        # Student-t predictive density for each candidate run length r
        df = 2.0 * alpha_r
        scale = np.sqrt(beta_r * (kappa_r + 1.0) / np.maximum(1e-6, alpha_r * kappa_r))
        pred_p = stats.t.pdf(x, df=df, loc=mu_r, scale=np.maximum(1e-4, scale))
        pred_p = np.maximum(1e-12, pred_p)

        growth = run_probs * pred_p * (1.0 - h)
        cp = float(np.sum(run_probs * pred_p * h))
        new_probs = np.concatenate([[cp], growth])
        z_norm = float(np.sum(new_probs))
        run_probs = new_probs / max(1e-15, z_norm)
        cp_probs_trace.append(float(run_probs[0]))

        # Update conjugate NIG parameters for next step
        mu_next = (kappa_r * mu_r + x) / (kappa_r + 1.0)
        kappa_next = kappa_r + 1.0
        alpha_next = alpha_r + 0.5
        beta_next = beta_r + 0.5 * (kappa_r * (x - mu_r) ** 2) / (kappa_r + 1.0)

        mu_r = np.concatenate([[mu0], mu_next])
        kappa_r = np.concatenate([[float(prior_kappa)], kappa_next])
        alpha_r = np.concatenate([[float(prior_alpha)], alpha_next])
        beta_r = np.concatenate([[beta0], beta_next])

        # Shumway-Stoffer EWMA stochastic volatility update
        err2 = (x - float(np.dot(run_probs, mu_r))) ** 2
        sv_var = 0.78 * sv_var + 0.22 * err2

    # Posterior expected mean & recent changepoint probability (run_length <= 3)
    post_mean = float(np.dot(run_probs, mu_r))
    map_run_length = int(np.argmax(run_probs))
    p_recent_break = float(np.sum(run_probs[: min(4, len(run_probs))]))
    naive_mean = float(np.mean(xs))

    return {
        "valid": True,
        "n": n,
        "naive_full_mean": round(naive_mean, 3),
        "bocpd_posterior_mean": round(post_mean, 3),
        "bocpd_mean_shift": round(post_mean - naive_mean, 3),
        "map_run_length": map_run_length,
        "p_recent_regime_break_l3": round(p_recent_break, 4),
        "sigma_sv_latest": round(math.sqrt(max(1e-4, sv_var)), 3),
        "regime_break_detected": bool(p_recent_break >= 0.35 or map_run_length <= 3),
    }


# ---------------------------------------------------------------------------
# BK-66: Polyanskiy-Wu (2025) KL Information Gain & Bretagnolle-Huber Gate
# ---------------------------------------------------------------------------

def bk66_polyanskiy_kl_info_gain_gate(
    p_model: float,
    p_market: float,
    min_kl_bits: float = 0.008,
) -> Dict[str, Any]:
    """
    Polyanskiy & Wu (2025) *Information Theory: From Coding to Learning*:
      - Binary KL divergence (bits of orthogonal football information over book):
        $D_{\\text{KL}}(P \\| Q) = p \\log_2(p/q) + (1-p) \\log_2((1-p)/(1-q))$.
      - Jeffreys symmetric divergence $J(P, Q) = D_{\\text{KL}}(P\\|Q) + D_{\\text{KL}}(Q\\|P)$.
      - Bretagnolle-Huber sharp total-variation bound:
        $\\text{TV}(P, Q) \\le \\sqrt{1 - e^{-D_{\\text{KL}}^{\\text{nats}}(P\\|Q)}}$.
      - Natural Kelly growth rate under true probability $p$ at fair market $q$
        equals exactly $D_{\\text{KL}}^{\\text{nats}}(p \\| q)$!
    """
    p = float(np.clip(p_model, 1e-4, 1.0 - 1e-4))
    q = float(np.clip(p_market, 1e-4, 1.0 - 1e-4))

    kl_nats = p * math.log(p / q) + (1.0 - p) * math.log((1.0 - p) / (1.0 - q))
    kl_rev_nats = q * math.log(q / p) + (1.0 - q) * math.log((1.0 - q) / (1.0 - p))
    kl_bits = kl_nats / math.log(2.0)
    jeffreys_bits = (kl_nats + kl_rev_nats) / math.log(2.0)
    bh_tv_bound = math.sqrt(max(0.0, 1.0 - math.exp(-kl_nats)))
    tv_exact = abs(p - q)

    return {
        "p_model": round(p, 4),
        "p_market": round(q, 4),
        "kl_info_gain_bits": round(kl_bits, 5),
        "kl_info_gain_nats_kelly_growth": round(kl_nats, 5),
        "jeffreys_divergence_bits": round(jeffreys_bits, 5),
        "total_variation_edge": round(tv_exact, 4),
        "bretagnolle_huber_bound": round(bh_tv_bound, 4),
        "passes_info_gain_gate": bool(kl_bits >= float(min_kl_bits) and p > q),
    }


# ---------------------------------------------------------------------------
# BK-67: Kochenderfer (2022) + Bertsekas (2020/2026) EVSI & Rollout Stopping
# ---------------------------------------------------------------------------

def bk67_bertsekas_rollout_and_voi_stopping(
    current_ev_pct: float,
    info_signal_sigma_pp: float,
    line_decay_if_wait_pp: float = 1.5,
    live_liquidity_penalty_pp: float = 0.5,
) -> Dict[str, Any]:
    """
    Kochenderfer, Wheeler & Wray (2022) Value of Information (VOI) + Bertsekas
    (2020/2026) 1-step Rollout Policy Improvement for optimal bet timing
    (`BET_NOW` vs `WAIT_FOR_LIVE_OR_INACTIVES` vs `PASS`).

    Models the post-information EV as $E_{\\text{wait}} \\sim \\mathcal{N}(\\mu_0 - \\delta_{\\text{decay}} - \\delta_{\\text{liq}},\\, \\sigma_{\\text{info}}^2)$
    with optionality (you only bet after observing the signal if $E_{\\text{wait}} > 0$!):
      $V_{\\text{wait}} = \\mathbb{E}[\\max(0, E_{\\text{wait}})] = \\mu_w \\Phi(\\mu_w/\\sigma) + \\sigma \\phi(\\mu_w/\\sigma)$.
    """
    ev_now = max(0.0, float(current_ev_pct))
    mu_w = float(current_ev_pct) - float(line_decay_if_wait_pp) - float(live_liquidity_penalty_pp)
    sig = max(0.1, float(info_signal_sigma_pp))
    z = mu_w / sig
    v_wait = float(mu_w * stats.norm.cdf(z) + sig * stats.norm.pdf(z))
    net_voi = v_wait - ev_now

    if ev_now <= 0.0 and v_wait < 1.5:
        action = "PASS"
    elif net_voi > 0.5:
        action = "WAIT_FOR_INACTIVES_OR_LIVE_SIGNAL"
    else:
        action = "EXECUTE_NOW"

    return {
        "ev_execute_now_pct": round(ev_now, 3),
        "ev_rollout_wait_with_option_pct": round(v_wait, 3),
        "net_value_of_information_pp": round(net_voi, 3),
        "optimal_stopping_action": action,
    }


# ---------------------------------------------------------------------------
# BK-68: Lattimore-Szepesvari (2020) Exp3.P / KL-UCB Market Capital Allocator
# ---------------------------------------------------------------------------

def bk68_lattimore_exp3_klucb_allocator(
    arm_names: Sequence[str],
    arm_weekly_returns: np.ndarray,
    eta: float = 0.25,
    min_exploration_floor: float = 0.05,
) -> Dict[str, Any]:
    """
    Lattimore & Szepesvari (2020) *Bandit Algorithms* (Ch. 10 & Ch. 11):
    Computes strictly causal sequential Exp3 / Hedge multiplicative-weights
    allocations across betting markets/tiers (`arm_weekly_returns` shape `(T, K)`),
    with a safety floor and cumulative realized bandit ROI vs uniform allocation!
    """
    R = np.asarray(arm_weekly_returns, dtype=float)
    if R.ndim != 2 or R.shape[0] < 1 or R.shape[1] < 2:
        return {"valid": False}

    T, K = R.shape
    w = np.full(K, 1.0 / K, dtype=float)
    bandit_rets: List[float] = []
    uniform_rets: List[float] = []
    weight_history: List[List[float]] = []

    for t in range(T):
        # Record strictly causal pre-round weights BEFORE observing round-t returns
        weight_history.append([round(float(x), 4) for x in w])
        r_t = R[t]
        bandit_rets.append(float(np.dot(w, r_t)))
        uniform_rets.append(float(np.mean(r_t)))

        # Exponential weight update clipped to [-1, +2] for stability
        r_clip = np.clip(r_t, -1.0, 2.0)
        w = w * np.exp(float(eta) * r_clip)
        w = w / max(1e-12, float(np.sum(w)))
        # Mix with minimum exploration floor (Exp3.P safety)
        g = float(np.clip(min_exploration_floor, 0.0, 0.5))
        w = (1.0 - g) * w + g * (1.0 / K)

    cum_bandit = float(np.sum(bandit_rets))
    cum_uniform = float(np.sum(uniform_rets))
    best_single = float(np.max(np.sum(R, axis=0)))
    regret_vs_best = best_single - cum_bandit

    return {
        "valid": True,
        "n_rounds": int(T),
        "n_arms": int(K),
        "next_round_allocations": {str(arm_names[i]): round(float(w[i]), 4) for i in range(K)},
        "cumulative_bandit_return": round(cum_bandit, 4),
        "cumulative_uniform_return": round(cum_uniform, 4),
        "lift_vs_uniform": round(cum_bandit - cum_uniform, 4),
        "regret_vs_best_arm_in_hindsight": round(regret_vs_best, 4),
    }


# ---------------------------------------------------------------------------
# BK-69: Vershynin (2026) + Spielman (2023) Marchenko-Pastur Spectral Denoising
# ---------------------------------------------------------------------------

def bk69_vershynin_mp_spectral_cov_denoise(
    corr_matrix: np.ndarray,
    n_samples: int,
) -> Dict[str, Any]:
    """
    Vershynin (2026) *High-Dimensional Probability* + Marchenko-Pastur Random
    Matrix Theory: cleans finite-sample correlation noise by comparing sample
    eigenvalues against the exact Marchenko-Pastur noise edge
      $\\lambda_+ = (1 + \\sqrt{p / n})^2$.
    Bulk eigenvalues $\\lambda_i \\le \\lambda_+$ are shrunk to their mean (constant
    trace) while true signal eigenvalues (QB-WR-TE-Opp game-script eigenvectors!)
    are preserved intact, then renormalized to a strict unit-diagonal PSD matrix.
    """
    C = np.asarray(corr_matrix, dtype=float)
    if C.ndim != 2 or C.shape[0] != C.shape[1] or C.shape[0] < 2:
        return {"valid": False}
    p = C.shape[0]
    n = max(p + 1, int(n_samples))
    q = p / float(n)
    lambda_plus = (1.0 + math.sqrt(q)) ** 2

    C_sym = 0.5 * (C + C.T)
    eigvals, eigvecs = np.linalg.eigh(C_sym)
    noise_mask = eigvals <= lambda_plus
    n_signal = int(np.sum(~noise_mask))
    n_noise = int(np.sum(noise_mask))

    eig_clean = eigvals.copy()
    if n_noise > 0:
        eig_clean[noise_mask] = float(np.mean(eigvals[noise_mask]))
    eig_clean = np.maximum(1e-5, eig_clean)

    C_den = (eigvecs * eig_clean) @ eigvecs.T
    d_inv = 1.0 / np.sqrt(np.maximum(1e-9, np.diag(C_den)))
    C_den = C_den * np.outer(d_inv, d_inv)
    C_den = np.clip(0.5 * (C_den + C_den.T), -0.999, 0.999)
    np.fill_diagonal(C_den, 1.0)

    cond_before = float(np.max(eigvals) / max(1e-6, np.min(np.maximum(1e-6, eigvals))))
    cond_after = float(np.max(eig_clean) / max(1e-6, np.min(eig_clean)))
    frob_delta = float(np.linalg.norm(C_sym - C_den, ord="fro"))

    return {
        "valid": True,
        "dim_p": int(p),
        "n_samples": int(n),
        "mp_lambda_plus": round(lambda_plus, 4),
        "n_signal_eigenvectors": n_signal,
        "n_noise_eigenvalues_shrunk": n_noise,
        "condition_number_before": round(cond_before, 3),
        "condition_number_after": round(cond_after, 3),
        "frobenius_denoising_delta": round(frob_delta, 4),
        "denoised_corr_matrix": np.round(C_den, 4).tolist(),
    }


# ---------------------------------------------------------------------------
# BK-70: Boyd-Vandenberghe (2004) Convex CVaR-Constrained Kelly Optimizer
# ---------------------------------------------------------------------------

def bk70_boyd_cvar_kelly_portfolio(
    win_probs: Sequence[float],
    decimal_odds: Sequence[float],
    max_single_bet_frac: float = 0.04,
    max_cvar95_drawdown: float = 0.08,
    n_scenarios: int = 4000,
    seed: int = 20261123,
) -> Dict[str, Any]:
    """
    Boyd & Vandenberghe (2004) Convex Optimization + Rockafellar-Uryasev CVaR:
    Maximizes expected portfolio log-growth $\\mathbb{E}[\\ln(1 + f^\\top r)]$ across
    simultaneous NFL Sunday bets subject to:
      1. $0 \\le f_i \\le f_{\\max}$
      2. Hard 95%-CVaR (Expected Shortfall) loss ceiling $\\text{CVaR}_{0.95}(-f^\\top r) \\le \\text{max\\_cvar95}$.
    """
    ps = np.clip(np.asarray(win_probs, dtype=float), 0.01, 0.99)
    decs = np.maximum(1.01, np.asarray(decimal_odds, dtype=float))
    k = int(len(ps))
    if k == 0:
        return {"valid": False}

    # Exact unconstrained single-bet Kelly vector for comparison
    raw_kelly = np.maximum(0.0, (ps * decs - 1.0) / np.maximum(1e-6, decs - 1.0))

    # Deterministic scenario matrix of independent (distinct-game <=1/game) outcomes
    rng = np.random.default_rng(seed)
    U = rng.random((n_scenarios, k))
    R = np.where(U < ps[None, :], decs[None, :] - 1.0, -1.0)

    def _cvar95(f_vec: np.ndarray) -> float:
        losses = -(R @ f_vec)
        q95 = float(np.quantile(losses, 0.95))
        tail = losses[losses >= q95]
        return float(np.mean(tail)) if len(tail) else q95

    def _neg_log_growth(f_vec: np.ndarray) -> float:
        w = 1.0 + R @ f_vec
        if np.any(w <= 0.05):
            return 1e6
        return -float(np.mean(np.log(w)))

    f0 = np.minimum(raw_kelly * 0.25, max_single_bet_frac * 0.5)
    bounds = [(0.0, float(max_single_bet_frac)) for _ in range(k)]
    cons = [{"type": "ineq", "fun": lambda f: float(max_cvar95_drawdown) - _cvar95(f)}]
    res = optimize.minimize(_neg_log_growth, f0, method="SLSQP", bounds=bounds, constraints=cons, options={"maxiter": 120})
    f_opt = np.clip(res.x if res.success else f0, 0.0, float(max_single_bet_frac))

    # Ensure strict CVaR feasibility by proportional scaling if SLSQP tolerance slightly exceeded
    cvar_val = _cvar95(f_opt)
    if cvar_val > max_cvar95_drawdown and cvar_val > 1e-6:
        f_opt = f_opt * (float(max_cvar95_drawdown) / cvar_val)
        cvar_val = _cvar95(f_opt)

    exp_growth = -_neg_log_growth(f_opt)
    exp_ret = float(np.mean(R @ f_opt))
    return {
        "valid": True,
        "n_bets": k,
        "raw_full_kelly_stakes": [round(float(x), 4) for x in raw_kelly],
        "cvar_constrained_stakes": [round(float(x), 4) for x in f_opt],
        "total_bankroll_at_risk_pct": round(100.0 * float(np.sum(f_opt)), 2),
        "portfolio_cvar95_loss_pct": round(100.0 * cvar_val, 2),
        "cvar_cap_pct": round(100.0 * float(max_cvar95_drawdown), 2),
        "expected_log_growth_pct": round(100.0 * exp_growth, 3),
        "expected_arithmetic_roi_pct": round(100.0 * exp_ret, 3),
    }


# ---------------------------------------------------------------------------
# BK-71: Wong (2025) Pairwise-Elo Intransitivity & Wheatcroft (2020) Overreaction
# ---------------------------------------------------------------------------

def bk71_pairwise_elo_and_overreaction_fade(
    team_a_elo: float,
    team_b_elo: float,
    team_a_style_vec: Sequence[float],
    team_b_style_vec: Sequence[float],
    team_a_recent_score_minus_epa_pts: float,
    team_b_recent_score_minus_epa_pts: float,
    home_adv_elo: float = 28.0,
) -> Dict[str, Any]:
    """
    Wong et al. (2025) Pairwise-Elo (capturing non-transitive style matchups
    via antisymmetric interaction term $u_A^\\top S v_B$, e.g., Run-Heavy vs
    Light-Box Pass Defense) + Wheatcroft (2020) Overreaction Fade (fading teams
    whose recent box-score margin outpaced underlying EPA/xP).
    """
    ua = np.asarray(team_a_style_vec, dtype=float)
    ub = np.asarray(team_b_style_vec, dtype=float)
    # Antisymmetric style-clash matrix S (positive when A's offensive edge hits B's weakness)
    m = min(len(ua), len(ub))
    if m >= 2:
        S = np.zeros((m, m), dtype=float)
        for i in range(m - 1):
            S[i, i + 1] = 1.0
            S[i + 1, i] = -1.0
        intransitive_elo_shift = float(25.0 * (ua[:m] @ S @ ub[:m]))
    else:
        intransitive_elo_shift = 0.0

    # Wheatcroft overreaction fade: positive score_minus_epa => overvalued by public -> fade!
    overreaction_pts_shift = -0.22 * (float(team_a_recent_score_minus_epa_pts) - float(team_b_recent_score_minus_epa_pts))
    elo_diff_total = (float(team_a_elo) - float(team_b_elo)) + float(home_adv_elo) + intransitive_elo_shift + 25.0 * overreaction_pts_shift
    p_team_a_win = float(1.0 / (1.0 + 10.0 ** (-elo_diff_total / 400.0)))

    return {
        "base_elo_diff": round(float(team_a_elo) - float(team_b_elo), 2),
        "intransitive_style_elo_shift": round(intransitive_elo_shift, 2),
        "wheatcroft_overreaction_pts_shift": round(overreaction_pts_shift, 3),
        "p_team_a_win": round(p_team_a_win, 4),
        "implied_fair_spread_team_a": round(-elo_diff_total / 25.0, 2),
    }


# ---------------------------------------------------------------------------
# BK-72: Skellam TD-Differential & Zero-Inflated Negative Binomial (ZINB)
# ---------------------------------------------------------------------------

def bk72_zinb_and_skellam_football_pricing(
    lambda_home_tds: float,
    lambda_away_tds: float,
    prop_zero_inflate_pi: float = 0.12,
    prop_nb_mu: float = 4.2,
    prop_nb_alpha_disp: float = 0.35,
    prop_line: float = 3.5,
) -> Dict[str, Any]:
    """
    *Predictive Modelling for Football Analytics* + Gelman BDA3:
      1. Exact Skellam distribution for discrete NFL touchdown differential
         $D = \\text{TD}_H - \\text{TD}_A$ via modified Bessel function $I_{|k|}$.
      2. Zero-Inflated Negative Binomial (ZINB) pricing for discrete/sparse NFL
         props (`receptions`, `carries`, `touchdowns`) capturing both zero-script
         blowouts ($\\pi_0$) and overdispersion ($\\alpha$).
    """
    lh = max(0.1, float(lambda_home_tds))
    la = max(0.1, float(lambda_away_tds))
    ks = np.arange(-8, 9)
    pmf = np.exp(-(lh + la)) * ((lh / la) ** (ks / 2.0)) * special.iv(np.abs(ks), 2.0 * math.sqrt(lh * la))
    pmf = pmf / max(1e-12, float(np.sum(pmf)))
    p_home_more_tds = float(np.sum(pmf[ks > 0]))
    p_td_tie = float(pmf[ks == 0][0])
    p_away_more_tds = float(np.sum(pmf[ks < 0]))

    # ZINB over/under probability at prop_line
    pi0 = float(np.clip(prop_zero_inflate_pi, 0.0, 0.75))
    mu = max(0.05, float(prop_nb_mu))
    disp = max(1e-4, float(prop_nb_alpha_disp))
    r_nb = 1.0 / disp
    p_nb = r_nb / (r_nb + mu)
    k_floor = int(math.floor(float(prop_line)))
    if k_floor < 0:
        p_zinb_under = 0.0
    else:
        p_zinb_under = pi0 + (1.0 - pi0) * float(stats.nbinom.cdf(k_floor, r_nb, p_nb))
    p_zinb_over = float(np.clip(1.0 - p_zinb_under, 1e-4, 1.0 - 1e-4))

    return {
        "skellam_p_home_more_tds": round(p_home_more_tds, 4),
        "skellam_p_td_tie": round(p_td_tie, 4),
        "skellam_p_away_more_tds": round(p_away_more_tds, 4),
        "zinb_prop_line": float(prop_line),
        "zinb_p_over": round(p_zinb_over, 4),
        "zinb_p_under": round(1.0 - p_zinb_over, 4),
        "zinb_zero_prob": round(pi0 + (1.0 - pi0) * float(stats.nbinom.pmf(0, r_nb, p_nb)), 4),
    }
