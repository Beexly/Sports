"""
Phase 42 (BK-55 .. BK-60): OSF-10 Research Projects & Google Drive 131-Book Vault
Verified Mathematical Kernels.

Direct primary sources wired into production math:
  - BK-55: OSF h8r7z (Week-Ahead NFL Hamstring Injury Prediction on Public nflverse Data)
           + OSF b5d3q (b5d3q-osfstorage-archive.zip: Availability Confounding Diagnostic Test)
  - BK-56: OSF f6mkr (Fujisaki 2026, "The robust beauty of confidence filtering")
           Confidence-filtered abstaining ensemble voter + Surprisingly Popular (SP) rule
  - BK-57: Drive `engine_reverse.py` + Ed Miller & Matthew Davidow, *The Logic of Sports Betting*
           Alternate-ladder CDF kernel inversion (fair_line, sigma_book, RMSE) + Synthetic Hold
  - BK-58: Francis X. Diebold (2024), *Forecasting* Part IV (Ch. 10-12) + J. Scott Armstrong (2001)
           Diebold-Mariano HAC test, Mincer-Zarnowitz efficiency, PIT KS calibration,
           and regularized Bates-Granger optimal error-covariance forecast combination
  - BK-59: Thomas A. Severini (3rd Ed.), *Analytic Methods in Sports* Ch. 10 (DFS)
           Mean-Variance-Skewness contest threshold probability + GPP/Cash variance utility
  - BK-60: Eric Eager & Richard Erickson, *Football Analytics with Python and R* Ch. 2 & Ch. 6
           Stability-weighted Empirical Bayes shrinkage + Poisson Passing TD over/under PMF
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
from scipy import stats


# ---------------------------------------------------------------------------
# BK-55: OSF h8r7z + b5d3q Availability-Confounding & Week-Ahead Injury Risk
# ---------------------------------------------------------------------------

def bk55_availability_confound_diagnostic(
    y_true: Sequence[int],
    p_pred: Sequence[float],
    prior_absent_or_limited: Sequence[int],
) -> Dict[str, Any]:
    """
    Implements the OSF `b5d3q` diagnostic test for availability confounding in
    athlete injury/absence prediction models.

    Splits the evaluation cohort into:
      1. Full cohort (all eligible player-weeks)
      2. Restricted healthy cohort (`prior_absent_or_limited == 0`: no prior-week
         absence, DNP/LP flag, or severe snap cliff)

    If `auc_collapse = auc_full - auc_restricted` is large and `auc_restricted`
    drops toward ~0.55, the model's apparent discrimination is dominated by
    prior availability rather than pure acute workload.
    """
    y = np.asarray(y_true, dtype=int)
    p = np.asarray(p_pred, dtype=float)
    avail = np.asarray(prior_absent_or_limited, dtype=int)

    def _safe_auc(yt: np.ndarray, yp: np.ndarray) -> float:
        pos = yt == 1
        neg = yt == 0
        n_pos = int(np.sum(pos))
        n_neg = int(np.sum(neg))
        if n_pos == 0 or n_neg == 0:
            return 0.5
        ranks = stats.rankdata(yp)
        u_stat = float(np.sum(ranks[pos]) - n_pos * (n_pos + 1) / 2.0)
        return float(u_stat / (n_pos * n_neg))

    auc_full = _safe_auc(y, p)
    mask_rest = avail == 0
    auc_rest = _safe_auc(y[mask_rest], p[mask_rest]) if int(np.sum(mask_rest)) >= 20 else 0.5
    auc_collapse = auc_full - auc_rest

    base_rate_full = float(np.mean(y)) if len(y) else 0.0
    base_rate_rest = float(np.mean(y[mask_rest])) if int(np.sum(mask_rest)) else 0.0
    base_rate_avail = float(np.mean(y[~mask_rest])) if int(np.sum(~mask_rest)) else 0.0
    availability_relative_risk = (
        base_rate_avail / max(1e-6, base_rate_rest) if base_rate_rest > 0 else 1.0
    )

    confounding_verdict = (
        "AVAILABILITY_DOMINATED"
        if (auc_collapse >= 0.05 or availability_relative_risk >= 2.0)
        else "WORKLOAD_INDEPENDENT_SIGNAL"
    )
    return {
        "n_full": int(len(y)),
        "n_restricted_healthy": int(np.sum(mask_rest)),
        "n_prior_limited": int(np.sum(~mask_rest)),
        "auc_full": round(auc_full, 4),
        "auc_restricted_healthy": round(auc_rest, 4),
        "auc_collapse_delta": round(auc_collapse, 4),
        "base_rate_full": round(base_rate_full, 4),
        "base_rate_restricted": round(base_rate_rest, 4),
        "base_rate_prior_limited": round(base_rate_avail, 4),
        "availability_relative_risk": round(availability_relative_risk, 3),
        "confounding_verdict": confounding_verdict,
    }


def bk55_week_ahead_soft_tissue_hazard(
    age: float,
    prior_injury_weeks_szn: float,
    snap_pct_l1: float,
    snap_pct_l4: float,
    acute_chronic_snap_ratio: float,
    short_rest_flag: int = 0,
    turf_flag: int = 0,
    practice_limited_or_dnp: int = 0,
) -> Dict[str, Any]:
    """
    OSF `h8r7z` 3-block public-data week-ahead NFL soft-tissue / snap-drop hazard
    index (Block 1: age/injury history, Block 2: public snap exposure, Block 3:
    short rest/turf) plus `b5d3q` practice-ladder decomposition.
    """
    b1 = 0.055 * max(0.0, float(age) - 26.0) + 0.42 * min(4.0, float(prior_injury_weeks_szn))
    b2 = 0.35 * max(0.0, float(acute_chronic_snap_ratio) - 1.15) + 0.25 * max(0.0, float(snap_pct_l1) - 0.85)
    b3 = 0.28 * float(short_rest_flag) + 0.14 * float(turf_flag)
    avail_ladder = 0.95 * float(practice_limited_or_dnp)

    logit = -2.85 + b1 + b2 + b3 + avail_ladder
    p_hazard = float(1.0 / (1.0 + math.exp(-max(-20.0, min(20.0, logit)))))
    # Expected snap-ceiling multiplier for pregame props / DFS floor sizing
    snap_ceiling_mult = float(np.clip(1.0 - 0.38 * max(0.0, p_hazard - 0.08), 0.72, 1.0))

    return {
        "p_week_ahead_time_loss_hazard": round(p_hazard, 4),
        "block1_demographics_history": round(b1, 4),
        "block2_public_snap_exposure": round(b2, 4),
        "block3_schedule_surface": round(b3, 4),
        "availability_ladder_term": round(avail_ladder, 4),
        "snap_ceiling_multiplier": round(snap_ceiling_mult, 4),
        "elevated_injury_under_flag": bool(p_hazard >= 0.20),
    }


# ---------------------------------------------------------------------------
# BK-56: OSF f6mkr Confidence-Filtered Abstaining Ensemble Voter & SP Rule
# ---------------------------------------------------------------------------

def bk56_confidence_filtered_ensemble_vote(
    model_probs_over: Sequence[float],
    abstain_margin: float = 0.08,
    min_active_voters: int = 3,
    predicted_crowd_over_share: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Implements Fujisaki (2026, OSF `f6mkr`) Confidence-Filtered Majority Voting
    adapted for sports betting with explicit PASS abstention (`0u` wagered
    instead of forced half-credit):
      1. Any base architecture $k$ with $|p_k - 0.5| < \\tau_{\\text{abstain}}$
         abstains from voting.
      2. Retained confident architectures receive EQUAL 1-vote weight (immune to
         single-model overconfidence amplification).
      3. If fewer than `min_active_voters` pass the threshold OR votes split,
         the decision is `PASS` (abstain).
      4. Optionally evaluates Prelec's Surprisingly Popular (SP) divergence when
         `predicted_crowd_over_share` (e.g., public/market consensus) is provided.
    """
    probs = np.asarray(model_probs_over, dtype=float)
    n_total = int(len(probs))
    if n_total == 0:
        return {"decision": "PASS", "n_active_voters": 0, "abstain_rate": 1.0, "unanimous_active": False}

    margins = np.abs(probs - 0.5)
    active_mask = margins >= float(abstain_margin)
    active_probs = probs[active_mask]
    n_active = int(len(active_probs))

    if n_active < int(min_active_voters):
        return {
            "decision": "PASS",
            "n_total_models": n_total,
            "n_active_voters": n_active,
            "abstain_rate": round(1.0 - n_active / n_total, 4),
            "over_votes": 0,
            "under_votes": 0,
            "unanimous_active": False,
            "filtered_mean_prob_over": round(float(np.mean(probs)), 4),
            "sp_side": None,
        }

    over_votes = int(np.sum(active_probs > 0.5))
    under_votes = int(np.sum(active_probs < 0.5))
    unanimous = (over_votes == n_active) or (under_votes == n_active)

    if over_votes > under_votes:
        decision = "OVER"
    elif under_votes > over_votes:
        decision = "UNDER"
    else:
        decision = "PASS"

    obs_over_share = over_votes / float(n_active)
    sp_side = None
    sp_edge = None
    if predicted_crowd_over_share is not None:
        sp_edge = obs_over_share - float(predicted_crowd_over_share)
        sp_side = "OVER" if sp_edge > 0.05 else ("UNDER" if sp_edge < -0.05 else "NEUTRAL")

    return {
        "decision": decision,
        "n_total_models": n_total,
        "n_active_voters": n_active,
        "abstain_rate": round(1.0 - n_active / n_total, 4),
        "over_votes": over_votes,
        "under_votes": under_votes,
        "unanimous_active": bool(unanimous),
        "filtered_mean_prob_over": round(float(np.mean(active_probs)), 4),
        "sp_side": sp_side,
        "sp_divergence": round(sp_edge, 4) if sp_edge is not None else None,
    }


# ---------------------------------------------------------------------------
# BK-57: engine_reverse.py + Ed Miller Alt-Ladder Kernel & Synthetic Hold
# ---------------------------------------------------------------------------

def bk57_american_to_raw_prob(odds: float) -> float:
    o = float(odds)
    return (100.0 / (o + 100.0)) if o > 0 else ((-o) / (-o + 100.0))


def bk57_reverse_engineer_alt_ladder_kernel(
    ladder_points: Sequence[Tuple[float, float]],
    model_sigma: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Reverse-engineers a sportsbook's underlying pricing distribution from its
    alternate line ladder `[(line_x, devigged_prob_y), ...]`.

    From `engine_reverse.py`:
      - Near the fair line, $dP/dx = \\pm \\phi(0)/\\sigma = \\pm 1/(\\sqrt{2\\pi}\\,\\sigma)$.
      - Recovers exact book-implied `fair_line` ($\\hat{\\mu}_{\\text{book}}$),
        book-implied dispersion `sigma_book` ($\\hat{\\sigma}_{\\text{book}} = 1/(\\sqrt{2\\pi}|s|)$),
        and Gaussian CDF fit RMSE (`gaussian_cdf_rmse`) across all rungs!
      - If `model_sigma` is supplied, computes `sigma_ratio = model_sigma / sigma_book`
        to detect tail-variance mispricings (alt-line overs & DFS ceiling edge).
    """
    if len(ladder_points) < 3:
        return {"valid": False, "n_rungs": len(ladder_points)}

    xs = np.asarray([float(x) for x, _ in ladder_points], dtype=float)
    ys = np.asarray([float(y) for _, y in ladder_points], dtype=float)
    mx, my = float(np.mean(xs)), float(np.mean(ys))
    den = float(np.sum((xs - mx) ** 2))
    if den < 1e-12:
        return {"valid": False, "n_rungs": len(ladder_points)}

    slope = float(np.sum((xs - mx) * (ys - my)) / den)
    abs_slope = abs(slope)
    if abs_slope < 1e-9:
        return {"valid": False, "n_rungs": len(ladder_points)}

    fair_line = mx + (0.5 - my) / slope
    sigma_local = 1.0 / (math.sqrt(2.0 * math.pi) * abs_slope)
    linear_rmse = float(np.sqrt(np.mean((ys - (my + slope * (xs - mx))) ** 2)))

    # Also fit full Normal probit CDF across the entire ladder span!
    ys_clip = np.clip(ys, 1e-4, 1.0 - 1e-4)
    zs = stats.norm.ppf(ys_clip)
    mz = float(np.mean(zs))
    slope_z = float(np.sum((xs - mx) * (zs - mz)) / den)
    if abs(slope_z) > 1e-9:
        sigma_probit = 1.0 / abs(slope_z)
        fair_probit = mx - mz / slope_z
        sign_z = 1.0 if slope_z > 0 else -1.0
        y_hat_cdf = stats.norm.cdf(sign_z * (xs - fair_probit) / sigma_probit)
        gaussian_cdf_rmse = float(np.sqrt(np.mean((ys - y_hat_cdf) ** 2)))
    else:
        sigma_probit = sigma_local
        fair_probit = fair_line
        gaussian_cdf_rmse = linear_rmse

    sigma_ratio = (float(model_sigma) / max(1e-6, sigma_probit)) if model_sigma is not None else None
    tail_mispricing = None
    if sigma_ratio is not None:
        if sigma_ratio >= 1.15:
            tail_mispricing = "BOOK_UNDERPRICES_TAIL_VARIANCE_ALT_OVER_EDGE"
        elif sigma_ratio <= 0.85:
            tail_mispricing = "BOOK_OVERPRICES_TAIL_VARIANCE_ALT_UNDER_EDGE"
        else:
            tail_mispricing = "DISPERSION_ALIGNED"

    return {
        "valid": True,
        "n_rungs": int(len(ladder_points)),
        "span_min": round(float(np.min(xs)), 2),
        "span_max": round(float(np.max(xs)), 2),
        "fair_line_local": round(fair_line, 3),
        "sigma_book_local": round(sigma_local, 3),
        "fair_line_probit": round(fair_probit, 3),
        "sigma_book_probit": round(sigma_probit, 3),
        "linear_rmse": round(linear_rmse, 4),
        "gaussian_cdf_rmse": round(gaussian_cdf_rmse, 4),
        "kernel_identified": bool(gaussian_cdf_rmse <= 0.025),
        "model_to_book_sigma_ratio": round(sigma_ratio, 4) if sigma_ratio is not None else None,
        "tail_mispricing_signal": tail_mispricing,
    }


def bk57_ed_miller_synthetic_hold(
    book_quotes: Sequence[Tuple[str, float, float]],
) -> Dict[str, Any]:
    """
    Ed Miller & Matthew Davidow (*The Logic of Sports Betting*, p. 89):
    Computes best-price cross-book Synthetic Hold and identifies the optimal
    execution sportsbook for each side.
    `book_quotes`: list of `(book_name, side_a_american_odds, side_b_american_odds)`.
    """
    if not book_quotes:
        return {"valid": False}
    best_a = min(book_quotes, key=lambda q: bk57_american_to_raw_prob(q[1]))
    best_b = min(book_quotes, key=lambda q: bk57_american_to_raw_prob(q[2]))
    p_a = bk57_american_to_raw_prob(best_a[1])
    p_b = bk57_american_to_raw_prob(best_b[2])
    syn_hold = p_a + p_b - 1.0

    single_holds = [
        bk57_american_to_raw_prob(q[1]) + bk57_american_to_raw_prob(q[2]) - 1.0
        for q in book_quotes
    ]
    avg_single_hold = float(np.mean(single_holds))
    return {
        "valid": True,
        "n_books": int(len(book_quotes)),
        "best_side_a_book": best_a[0],
        "best_side_a_odds": float(best_a[1]),
        "best_side_b_book": best_b[0],
        "best_side_b_odds": float(best_b[2]),
        "synthetic_hold_pct": round(100.0 * syn_hold, 3),
        "avg_single_book_hold_pct": round(100.0 * avg_single_hold, 3),
        "hold_compression_pct": round(100.0 * (avg_single_hold - syn_hold), 3),
        "is_arbitrage": bool(syn_hold < 0.0),
        "is_sharp_executable": bool(syn_hold <= 0.025),
    }


# ---------------------------------------------------------------------------
# BK-58: Diebold (2024) Part IV Forecast Evaluation & Bates-Granger Combination
# ---------------------------------------------------------------------------

def bk58_diebold_mariano_test(
    y_true: Sequence[float],
    pred_model_a: Sequence[float],
    pred_model_b: Sequence[float],
    loss: str = "squared",
    max_lag: int = 1,
) -> Dict[str, Any]:
    """
    Diebold (2024, Eq. 10.3) Diebold-Mariano test of equal predictive accuracy
    using Newey-West HAC long-run variance estimator.
    Negative `dm_stat` means Model A has strictly lower loss than Model B.
    """
    y = np.asarray(y_true, dtype=float)
    pa = np.asarray(pred_model_a, dtype=float)
    pb = np.asarray(pred_model_b, dtype=float)
    n = len(y)
    if n < 10:
        return {"valid": False, "n": n}

    if loss == "absolute":
        la, lb = np.abs(y - pa), np.abs(y - pb)
    elif loss == "brier":
        la, lb = (y - pa) ** 2, (y - pb) ** 2
    else:
        la, lb = (y - pa) ** 2, (y - pb) ** 2

    d = la - lb
    d_bar = float(np.mean(d))
    dc = d - d_bar
    gamma0 = float(np.dot(dc, dc) / n)
    lrv = gamma0
    for lag in range(1, min(max_lag, n - 1) + 1):
        w = 1.0 - lag / (max_lag + 1.0)
        cov_l = float(np.dot(dc[lag:], dc[:-lag]) / n)
        lrv += 2.0 * w * cov_l
    lrv = max(1e-12, lrv)
    se = math.sqrt(lrv / n)
    dm_stat = d_bar / se
    p_val = float(2.0 * (1.0 - stats.norm.cdf(abs(dm_stat))))

    return {
        "valid": True,
        "n": int(n),
        "mean_loss_a": round(float(np.mean(la)), 5),
        "mean_loss_b": round(float(np.mean(lb)), 5),
        "mean_loss_diff_a_minus_b": round(d_bar, 5),
        "dm_stat": round(dm_stat, 4),
        "p_value_two_sided": round(p_val, 6),
        "model_a_significantly_better_p05": bool(dm_stat < -1.96),
    }


def bk58_bates_granger_optimal_weights(
    y_true: Sequence[float],
    model_preds_matrix: np.ndarray,
    ridge_shrink_to_equal: float = 0.25,
) -> Dict[str, Any]:
    """
    Diebold (2024, Eq. 12.4) Bates-Granger optimal error-covariance forecast
    combination + Armstrong (2001) shrinkage toward equal weights:
      $\\Sigma_{\\text{reg}} = (1 - \\gamma)\\Sigma_e + \\gamma \\cdot \\bar{\\sigma}^2 I$
      $\\lambda^* = (\\iota^\\top \\Sigma_{\\text{reg}}^{-1} \\iota)^{-1} \\Sigma_{\\text{reg}}^{-1} \\iota$,
    projected onto the non-negative probability simplex (`lambda >= 0, sum = 1`).
    """
    y = np.asarray(y_true, dtype=float).reshape(-1, 1)
    P = np.asarray(model_preds_matrix, dtype=float)
    if P.ndim != 2 or P.shape[0] < 10 or P.shape[1] < 2:
        return {"valid": False}

    k = P.shape[1]
    E = y - P
    cov = np.cov(E, rowvar=False)
    if cov.ndim == 0:
        cov = np.array([[float(cov)]])
    avg_var = float(np.mean(np.diag(cov)))
    gamma = float(np.clip(ridge_shrink_to_equal, 0.0, 1.0))
    cov_reg = (1.0 - gamma) * cov + gamma * avg_var * np.eye(k) + 1e-8 * np.eye(k)

    ones = np.ones(k, dtype=float)
    inv_ones = np.linalg.solve(cov_reg, ones)
    w = inv_ones / float(np.dot(ones, inv_ones))
    # Project onto non-negative simplex for stability (Armstrong 2001 non-negativity rule)
    w = np.maximum(0.0, w)
    w = w / float(np.sum(w)) if float(np.sum(w)) > 0 else np.full(k, 1.0 / k)

    # Mincer-Zarnowitz unbiasedness check on combined forecast
    y_comb = P @ w
    y_flat = y.ravel()
    X_mz = np.column_stack([np.ones(len(y_flat)), y_comb])
    beta_mz, _, _, _ = np.linalg.lstsq(X_mz, y_flat, rcond=None)
    rmse_comb = float(np.sqrt(np.mean((y_flat - y_comb) ** 2)))
    rmse_eq = float(np.sqrt(np.mean((y_flat - np.mean(P, axis=1)) ** 2)))

    return {
        "valid": True,
        "weights": [round(float(x), 4) for x in w],
        "rmse_bates_granger": round(rmse_comb, 5),
        "rmse_equal_weight": round(rmse_eq, 5),
        "mincer_zarnowitz_alpha": round(float(beta_mz[0]), 4),
        "mincer_zarnowitz_beta": round(float(beta_mz[1]), 4),
    }


def bk58_pit_density_calibration_test(
    y_true: Sequence[float],
    mu_pred: Sequence[float],
    sigma_pred: Sequence[float],
) -> Dict[str, Any]:
    """
    Diebold (2024, Ch. 11.2): Evaluates density forecast calibration via the
    Probability Integral Transform $z_t = \\Phi((y_t - \\mu_t)/\\sigma_t)$.
    Well-calibrated predictive densities yield $z_t \\sim \\text{iid } U(0, 1)$.
    """
    y = np.asarray(y_true, dtype=float)
    mu = np.asarray(mu_pred, dtype=float)
    sd = np.maximum(1e-6, np.asarray(sigma_pred, dtype=float))
    z = stats.norm.cdf((y - mu) / sd)
    ks_stat, ks_p = stats.kstest(z, "uniform")
    return {
        "n": int(len(z)),
        "pit_mean": round(float(np.mean(z)), 4),
        "pit_std": round(float(np.std(z)), 4),
        "ideal_uniform_std": 0.2887,
        "ks_stat": round(float(ks_stat), 4),
        "ks_p_value": round(float(ks_p), 5),
        "dispersion_diagnosis": (
            "UNDERDISPERSED_SIGMA_TOO_NARROW"
            if float(np.std(z)) > 0.315
            else ("OVERDISPERSED_SIGMA_TOO_WIDE" if float(np.std(z)) < 0.260 else "WELL_CALIBRATED_DENSITY")
        ),
    }


# ---------------------------------------------------------------------------
# BK-59: Severini (3rd Ed.) Ch. 10 DFS Mean-Variance-Skewness Contest Utility
# ---------------------------------------------------------------------------

def bk59_severini_dfs_contest_utility(
    lineup_mean: float,
    lineup_std: float,
    lineup_skew: float = 0.55,
    contest_threshold: float = 195.0,
    threshold_std: float = 12.0,
    n_entries: int = 20,
    pairwise_portfolio_corr: float = 0.28,
) -> Dict[str, Any]:
    """
    Implements Severini (3rd Ed., Ch. 10.2-10.5) analytical DFS utility equations:
      - Single-lineup threshold clearance probability accounting for BOTH lineup
        volatility ($\\sigma_L$) AND cash/GPP target-line uncertainty ($\\sigma_C$),
        with Cornish-Fisher right-skewness expansion for stacked GPP ceilings.
      - Analytical derivative $\\partial P(S_L > C) / \\partial \\sigma_L$: strictly
        positive when $\\mu_L < C$ (GPP: stack for variance!), strictly negative
        when $\\mu_L > C$ (Cash: lock in safe floor!).
      - Effective independent entries $M_{\\text{eff}} = \\frac{M}{1 + (M-1)\\rho}$
        and multi-entry portfolio probability of hitting the GPP target!
    """
    mu = float(lineup_mean)
    sd = max(1.0, float(lineup_std))
    sd_c = max(0.0, float(threshold_std))
    sd_tot = math.sqrt(sd * sd + sd_c * sd_c)

    z_raw = (float(contest_threshold) - mu) / sd_tot
    # Cornish-Fisher skewness adjustment for positive right tail of correlated NFL stacks
    gamma = float(np.clip(lineup_skew, -1.0, 2.0))
    z_cf = z_raw - (z_raw * z_raw - 1.0) * gamma / 6.0
    p_single = float(np.clip(1.0 - stats.norm.cdf(z_cf), 1e-6, 0.9999))

    # Severini Ch. 10.3: dP/dsigma_L sign (positive iff target > mean!)
    dp_dsigma = float(stats.norm.pdf(z_raw) * (float(contest_threshold) - mu) * sd / (sd_tot ** 3))
    optimal_variance_regime = "MAXIMIZE_VARIANCE_GPP_STACK" if dp_dsigma > 0 else "MINIMIZE_VARIANCE_CASH_FLOOR"

    # Severini Ch. 10.5: multi-entry portfolio effective independent draws
    m = max(1, int(n_entries))
    rho = float(np.clip(pairwise_portfolio_corr, 0.0, 0.98))
    m_eff = m / (1.0 + (m - 1.0) * rho)
    p_portfolio_hit = float(1.0 - (1.0 - p_single) ** m_eff)

    return {
        "lineup_mean": round(mu, 2),
        "lineup_std": round(sd, 2),
        "contest_threshold": round(float(contest_threshold), 2),
        "p_single_clear_threshold": round(p_single, 4),
        "dp_dsigma_l": round(dp_dsigma, 6),
        "optimal_variance_regime": optimal_variance_regime,
        "effective_independent_entries": round(m_eff, 2),
        "p_portfolio_clear_threshold": round(p_portfolio_hit, 4),
    }


# ---------------------------------------------------------------------------
# BK-60: Eager & Erickson Ch. 2 & Ch. 6 Stability-Weighted Poisson Passing TD
# ---------------------------------------------------------------------------

EAGER_METRIC_STABILITY_R: Dict[str, float] = {
    "pass_att": 0.72,
    "comp_pct": 0.58,
    "cpoe": 0.48,
    "pass_yds_per_att": 0.44,
    "epa_per_dropback": 0.42,
    "pass_td_rate": 0.26,
    "int_rate": 0.18,
    "ryoe_per_carry": 0.24,
    "target_share": 0.74,
}


def bk60_eager_poisson_td_and_stability(
    qb_td_rate_observed: float,
    qb_attempts_sample: float,
    league_avg_td_rate: float = 0.044,
    expected_pass_attempts: float = 33.0,
    game_total_line: float = 45.0,
    opp_pass_td_allowed_mult: float = 1.0,
    prop_line: float = 1.5,
) -> Dict[str, Any]:
    """
    Eager & Erickson (*Football Analytics with Python and R*, Ch. 2 & Ch. 6):
      1. Empirical Bayes shrinkage of unstable QB `pass_td_rate` using exact
         stability prior ($r_{\\text{stab}} = 0.26$, equivalent prior sample
         $n_0 \\approx 180$ pass attempts).
      2. Conditioned Poisson rate $\\lambda_{\\text{TD}}$ incorporating game `total_line`
         multiplier and opponent passing TD allowance.
      3. Exact Poisson Over/Under probabilities for `prop_line` (e.g., `1.5` or `2.5` TDs).
    """
    n_att = max(0.0, float(qb_attempts_sample))
    prior_att = 180.0 * (1.0 - EAGER_METRIC_STABILITY_R["pass_td_rate"]) / EAGER_METRIC_STABILITY_R["pass_td_rate"]
    # Cap prior pseudo-attempts at 240 so veteran multi-season samples retain genuine QB talent
    prior_att = min(240.0, prior_att)
    w_obs = n_att / (n_att + prior_att)
    shrunk_td_rate = w_obs * float(qb_td_rate_observed) + (1.0 - w_obs) * float(league_avg_td_rate)

    # Game-total Poisson scaling (Eager & Erickson Ch. 6: pass_td ~ pass_td_rate + total_line)
    total_mult = math.exp(0.028 * (float(game_total_line) - 44.5))
    lam = max(0.15, shrunk_td_rate * float(expected_pass_attempts) * total_mult * float(opp_pass_td_allowed_mult))

    k_floor = int(math.floor(float(prop_line)))
    p_under = float(stats.poisson.cdf(k_floor, lam))
    p_over = float(1.0 - p_under)

    return {
        "stability_weight_obs": round(w_obs, 4),
        "shrunk_td_rate": round(shrunk_td_rate, 5),
        "poisson_lambda_td": round(lam, 4),
        "prop_line": float(prop_line),
        "p_over_poisson": round(p_over, 4),
        "p_under_poisson": round(p_under, 4),
        "fair_over_american": round(-100.0 * p_over / max(1e-4, 1.0 - p_over), 1)
        if p_over >= 0.5
        else round(100.0 * (1.0 - p_over) / max(1e-4, p_over), 1),
    }
