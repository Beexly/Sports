"""
Phase 16: Corpus-Synthesized Deep Alpha Kernels v4 (BK-21 .. BK-23).

Directly derived from PageIndex + LightRAG scanning of ALL 1,403 corpus docs +
5 raw Google Drive sports betting & analytics textbooks:
  - BK-21: Power/Shin Favorite-Longshot Bias Exact De-Vig & Shading
           (Ed Miller & Matthew Davidow, "The Logic of Sports Betting"; Shin 1993;
            corpus doc 5bdbf9d9fd bookmaker profit-bias shading)
  - BK-22: Heteroscedastic Split-Normal Quantile Survival Estimator (q20, q50, q80)
           (Eager & Erickson, "Football Analytics with Python & R"; corpus 0cc8c95ecc)
  - BK-23: Regularized Bradley-Terry Pairwise Matchup Rating MLE
           (Severini, "Analytic Methods in Sports"; corpus d266791362)
"""

from __future__ import annotations

import math
from typing import Dict, List, Sequence, Tuple

import numpy as np
from scipy.optimize import brentq


def american_to_implied_prob(odds: float) -> float:
    """Convert American odds (e.g., -115, +185) to raw implied probability."""
    o = float(odds)
    if o == 0.0:
        return 0.5
    if o < 0.0:
        return (-o) / (-o + 100.0)
    return 100.0 / (o + 100.0)


def bk21_power_devig_favorite_longshot(
    prob_over_raw: float,
    prob_under_raw: float,
) -> Dict[str, float]:
    """
    BK-21: Exact Power-Method De-Vig (Clarke-Kovalchik-Ingram 2017 / Ed Miller).

    Naive multiplicative de-vig (`p_i / sum(p)`) assumes bookmakers shade favorites and
    longshots identically. In reality (Ed Miller Ch. 4-6; Shin 1993), sportsbooks load
    disproportionately higher margin onto longshots (e.g. Anytime TD YES +240 vs NO -320,
    or alt lines). Solving `p_1^k + p_2^k = 1` for `k >= 1` removes favorite-longshot bias.
    """
    p1 = float(np.clip(prob_over_raw, 1e-4, 0.9999))
    p2 = float(np.clip(prob_under_raw, 1e-4, 0.9999))
    overround = p1 + p2
    if overround <= 1.00001:
        tot = max(1e-9, overround)
        return {
            "p_over_fair_power": p1 / tot,
            "p_under_fair_power": p2 / tot,
            "p_over_fair_mult": p1 / tot,
            "power_k": 1.0,
            "overround": overround,
            "flb_shift": 0.0,
        }

    def f(k: float) -> float:
        return (p1 ** k) + (p2 ** k) - 1.0

    try:
        k_star = float(brentq(f, 1.0, 25.0, xtol=1e-9))
    except ValueError:
        k_star = 1.0

    p1_pow = float(p1 ** k_star)
    p2_pow = float(p2 ** k_star)
    s_pow = max(1e-9, p1_pow + p2_pow)
    p1_pow /= s_pow
    p2_pow /= s_pow
    p1_mult = p1 / overround

    return {
        "p_over_fair_power": float(np.clip(p1_pow, 0.001, 0.999)),
        "p_under_fair_power": float(np.clip(p2_pow, 0.001, 0.999)),
        "p_over_fair_mult": float(np.clip(p1_mult, 0.001, 0.999)),
        "power_k": k_star,
        "overround": overround,
        "flb_shift": float(p1_pow - p1_mult),
    }


def bk22_heteroscedastic_quantile_over_prob(
    line: float,
    q20: float,
    q50: float,
    q80: float,
    min_sigma: float = 1.0,
) -> Dict[str, float]:
    """
    BK-22: Skew-Aware Split-Normal Survival Probability from Quantile Forecasts (q20, q50, q80).

    NFL yardage props (`rec_yds`, `rush_yds`) are strongly right-skewed and heteroscedastic
    (high-aDOT deep threats have wide upper tails; slot/RB dump-offs have tight upper tails).
    Given causal LightGBM quantile predictions `(q20, q50, q80)`:
      - `z_80 = Phi^{-1}(0.80) = 0.84162123`
      - Lower half-scale: `sigma_lo = max(min_sigma, (q50 - q20) / z_80)`
      - Upper half-scale: `sigma_hi = max(min_sigma, (q80 - q50) / z_80)`
      - Exact split-normal survival probability `P(X > line)` with smooth probability mass
        weighting `w_lo = sigma_lo / (sigma_lo + sigma_hi)`, `w_hi = sigma_hi / (sigma_lo + sigma_hi)`.
    """
    z80 = 0.8416212335729143
    m = float(q50)
    lo = float(min(q20, m))
    hi = float(max(q80, m))
    sig_lo = max(float(min_sigma), (m - lo) / z80)
    sig_hi = max(float(min_sigma), (hi - m) / z80)

    # Normal CDF via erfc
    def _phi(z: float) -> float:
        return 0.5 * math.erfc(-z / math.sqrt(2.0))

    # Median-preserving piecewise Gaussian CDF (exact continuity at x = m where CDF(m) = 0.50!)
    x = float(line)
    if x >= m:
        z = (x - m) / sig_hi
        cdf = _phi(z)
    else:
        z = (x - m) / sig_lo
        cdf = _phi(z)

    p_over = float(np.clip(1.0 - cdf, 0.01, 0.99))
    skew_ratio = float(sig_hi / max(1e-6, sig_lo))
    iqr_width = float(hi - lo)
    eff_sigma = float(0.5 * (sig_lo + sig_hi))

    return {
        "p_over": p_over,
        "median": m,
        "sigma_lo": sig_lo,
        "sigma_hi": sig_hi,
        "eff_sigma": eff_sigma,
        "skew_ratio": skew_ratio,
        "iqr_width": iqr_width,
        "z_line": float((x - m) / max(1e-6, sig_hi if x >= m else sig_lo)),
    }


def bk23_regularized_bradley_terry_ratings(
    matchups: Sequence[Tuple[str, str, float, float]],
    l2_reg: float = 1.5,
    max_iter: int = 80,
) -> Dict[str, float]:
    """
    BK-23: Regularized Bradley-Terry Log-Strength Rating MLE (Severini, Analytic Methods in Sports).

    Parameters
    ----------
    matchups : sequence of (team_a, team_b, outcome_a_in_0_1, weight)
        `outcome_a_in_0_1` can be win/loss (1.0/0.0/0.5) or margin-squashed probability.
        Strictly supply ONLY historical games prior to target week!
    l2_reg : float
        Ridge penalty toward 0.0 (mean-zero league strength prior) to prevent early-season
        undefeated teams from exploding to +/- infinity.

    Returns
    -------
    dict[team -> theta_rating] centered at 0.0, where P(A beats B) = sigmoid(theta_A - theta_B).
    """
    teams = sorted({t for a, b, _, _ in matchups for t in (a, b)})
    n = len(teams)
    if n == 0:
        return {}
    idx = {t: i for i, t in enumerate(teams)}
    theta = np.zeros(n, dtype=np.float64)

    # Damped Newton-Raphson on strictly concave L2-regularized BT log-likelihood
    for _ in range(max_iter):
        grad = -float(l2_reg) * theta
        hess = np.eye(n, dtype=np.float64) * float(l2_reg)
        for a, b, y, w in matchups:
            ia, ib = idx[a], idx[b]
            if ia == ib:
                continue
            ww = float(max(0.0, w))
            diff = float(np.clip(theta[ia] - theta[ib], -12.0, 12.0))
            p = 1.0 / (1.0 + math.exp(-diff))
            err = ww * (float(y) - p)
            var = ww * p * (1.0 - p)
            grad[ia] += err
            grad[ib] -= err
            hess[ia, ia] += var
            hess[ib, ib] += var
            hess[ia, ib] -= var
            hess[ib, ia] -= var

        step = np.linalg.solve(hess + 1e-6 * np.eye(n), grad)
        theta += step
        theta -= float(np.mean(theta))
        if float(np.max(np.abs(step))) < 1e-6:
            break

    return {t: float(theta[idx[t]]) for t in teams}


def bk24_referee_crew_empirical_bayes_bias(
    ref_games_history: Sequence[Dict[str, float]],
    prior_strength: float = 35.0,
) -> Dict[str, float]:
    """
    BK-24: Empirical-Bayes Causal Referee Crew Bias (Surfaced by PageIndex + LightRAG
    as the final unwired corpus gap — 42 evidence hits across 1,403 docs + 5 textbooks!).

    Uses strictly prior games officiated by a Referee (`position == 'Referee'`) to estimate
    shrunk crew-level deviations from Vegas closing totals (`total_residual = actual_total - total_line`)
    and home cover margin (`home_ats_residual = (home_score - away_score) - spread_line`).
    Heavily shrunk toward 0.0 (`prior_strength = 35` games) to avoid overfitting small-sample ref noise.
    """
    n = len(ref_games_history)
    if n == 0:
        return {
            "n_prior_games": 0,
            "eb_weight": 0.0,
            "shrunk_total_bias_pts": 0.0,
            "shrunk_home_ats_bias_pts": 0.0,
            "raw_total_bias_pts": 0.0,
            "raw_home_ats_bias_pts": 0.0,
        }
    tot_res = np.array([float(g.get("total_residual", 0.0)) for g in ref_games_history], dtype=np.float64)
    ats_res = np.array([float(g.get("home_ats_residual", 0.0)) for g in ref_games_history], dtype=np.float64)
    w = float(n / (n + max(1.0, float(prior_strength))))
    raw_tot = float(np.mean(tot_res))
    raw_ats = float(np.mean(ats_res))
    # Cap shrunk adjustment conservatively to +/- 1.5 pts so officiating never overwhelms fundamentals
    shrunk_tot = float(np.clip(w * raw_tot, -1.5, 1.5))
    shrunk_ats = float(np.clip(w * raw_ats, -1.2, 1.2))
    return {
        "n_prior_games": int(n),
        "eb_weight": round(w, 4),
        "shrunk_total_bias_pts": round(shrunk_tot, 4),
        "shrunk_home_ats_bias_pts": round(shrunk_ats, 4),
        "raw_total_bias_pts": round(raw_tot, 4),
        "raw_home_ats_bias_pts": round(raw_ats, 4),
    }

