"""
Phase 43 (BK-61 .. BK-64): Modern Sportsbook Exploitation, Tactical Football Scheme
Geometry, Fat-Tail Extreme Value Theory, and DFS Positional VORP Kernels.

Direct primary sources from Garrett's Google Drive Vault:
  - BK-61: Ed Miller & Matthew Davidow (2023), *Interception: The Secrets of Modern
           Sports Betting* (p.31 Extreme-Script SGP Tail Conditioning, p.43 Late-Game
           Kneeldown Scoring Error, p.129 Non-Average Coach 2-Pt/4th-Down Deviation)
  - BK-62: Chris B. Brown, *The Essential Smart Football* + Bradley Congelio (2024),
           *Introduction to NFL Analytics with R* Ch. 5 (Coverage-vs-Concept Tactical
           Matchup Matrix: Cover-1/2/3/4 vs Air Raid Mesh / RPO / Deep Air Yards)
  - BK-63: Nassim Nicholas Taleb (2020), *Statistical Consequences of Fat Tails*
           (Hill Pareto Tail Exponent alpha, Fat-Tail vs Gaussian Survival Ratio for
           100+ yd / 300+ yd +3 DK bonus & 25+ DK-pt GPP ceiling spikes)
  - BK-64: Nathan Braun, *Learn to Code with Fantasy Football* Ch. 7 + Congelio Ch. 5
           (Positional Salary-Peer VORP & Boom-Weighted GPP Leverage Score)
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence

import numpy as np
from scipy import stats


# ---------------------------------------------------------------------------
# BK-61: Interception (Miller & Davidow 2023) SGP Tail Copula & Coach Deviation
# ---------------------------------------------------------------------------

def bk61_student_t_upper_tail_dependence(rho: float, df: float = 4.0) -> float:
    """
    Exact upper tail dependence coefficient $\\lambda_U$ of a bivariate Student-t
    copula with correlation $\\rho$ and degrees of freedom $\\nu$:
      $\\lambda_U = 2 \\, t_{\\nu+1}\\!\\left(-\\sqrt{\\frac{(\\nu+1)(1-\\rho)}{1+\\rho}}\\right)$.
    Gaussian copulas have $\\lambda_U = 0$ identically; sportsbook SGP pricers
    anchored to average-game Gaussian copulas systematically underprice extreme
    same-script SGP combinations (*Interception*, p. 31).
    """
    r = float(np.clip(rho, -0.95, 0.98))
    nu = max(2.1, float(df))
    arg = -math.sqrt((nu + 1.0) * (1.0 - r) / max(1e-6, 1.0 + r))
    return float(2.0 * stats.t.cdf(arg, df=nu + 1.0))


def bk61_interception_sgp_extreme_script(
    leg_probs: Sequence[float],
    script_corr_rho: float,
    book_sgp_decimal_payout: float,
    student_t_df: float = 4.0,
    coach_2pt_aggression_delta: float = 0.0,
    late_kneeldown_flag: bool = False,
) -> Dict[str, Any]:
    """
    Prices a multi-leg same-script SGP under a Student-t extreme-script tail
    copula vs a naive/Gaussian sportsbook pricer (*Interception*, pp. 31, 43, 129).
    """
    ps = np.clip(np.asarray(leg_probs, dtype=float), 0.03, 0.97)
    k = int(len(ps))
    if k < 2:
        return {"valid": False, "n_legs": k}

    rho = float(np.clip(script_corr_rho, -0.60, 0.85))
    p_indep = float(np.prod(ps))
    lam_u = bk61_student_t_upper_tail_dependence(rho, df=student_t_df) if rho > 0 else 0.0

    # Fast deterministic Gaussian vs Student-t (df=student_t_df) quasi-Monte Carlo copula
    rng = np.random.default_rng(20261123)
    n_sim = 12000
    cov = np.full((k, k), rho, dtype=float)
    np.fill_diagonal(cov, 1.0)
    # Ensure PSD
    eigvals, eigvecs = np.linalg.eigh(cov)
    eigvals = np.maximum(eigvals, 1e-4)
    L = eigvecs @ np.diag(np.sqrt(eigvals))
    Z = rng.standard_normal((n_sim, k)) @ L.T

    # Gaussian copula joint hit prob (sportsbook average-game approximation)
    thresh_g = stats.norm.ppf(1.0 - ps)
    p_gauss = float(np.mean(np.all(Z > thresh_g, axis=1)))

    # Student-t extreme-script copula joint hit prob (Miller & Davidow p. 31)
    chi = rng.chisquare(df=student_t_df, size=(n_sim, 1))
    T = Z / np.sqrt(chi / float(student_t_df))
    thresh_t = stats.t.ppf(1.0 - ps, df=student_t_df)
    p_student_t = float(np.mean(np.all(T > thresh_t, axis=1)))

    # Non-average coach 2-pt / 4th-down aggression shift (Interception p. 129)
    coach_lift = 1.0 + 0.08 * float(np.clip(coach_2pt_aggression_delta, -1.0, 1.5))
    # Late-game kneeldown correction (Interception p. 43: books overprice late scoring)
    kneel_mult = 0.72 if late_kneeldown_flag else 1.0
    p_true_sgp = float(np.clip(p_student_t * coach_lift * kneel_mult, 1e-4, 0.95))

    book_dec = max(1.01, float(book_sgp_decimal_payout))
    book_implied = 1.0 / book_dec
    ev_roi_pct = 100.0 * (p_true_sgp * book_dec - 1.0)
    tail_lift_vs_gauss_pct = 100.0 * (p_student_t - p_gauss) / max(1e-5, p_gauss)

    return {
        "valid": True,
        "n_legs": k,
        "p_independent": round(p_indep, 5),
        "p_gaussian_copula": round(p_gauss, 5),
        "p_student_t_extreme_script": round(p_student_t, 5),
        "p_true_sgp_adjusted": round(p_true_sgp, 5),
        "upper_tail_dependence_lambda_u": round(lam_u, 4),
        "tail_lift_vs_gaussian_pct": round(tail_lift_vs_gauss_pct, 2),
        "book_implied_prob": round(book_implied, 5),
        "expected_roi_pct": round(ev_roi_pct, 2),
        "beats_sgp_hold": bool(ev_roi_pct >= 5.0),
    }


def bk61_interception_coach_deviation_and_kneel_guard(
    coach_go_for_2_down_14_rate: float,
    coach_go_for_4th_rate: float,
    league_avg_2pt_rate: float = 0.22,
    league_avg_4th_rate: float = 0.24,
    seconds_remaining: float = 300.0,
    score_diff_abs: float = 4.0,
    offense_timeouts: int = 2,
    book_drive_td_prob: Optional[float] = None,
) -> Dict[str, Any]:
    """
    *Interception* p. 129 (non-average coach 2-pt / 4th-down pricing edge) &
    p. 43 (late-game kneeldown / clock-drain scoring overprice detector).
    """
    delta_2pt = float(coach_go_for_2_down_14_rate) - float(league_avg_2pt_rate)
    delta_4th = float(coach_go_for_4th_rate) - float(league_avg_4th_rate)
    coach_non_avg_z = (delta_2pt / 0.15) * 0.55 + (delta_4th / 0.08) * 0.45
    # Key-number spread & total edge implied by aggressive coach vs league-avg model
    implied_total_pts_edge = round(0.45 * delta_4th * 10.0 + 0.18 * delta_2pt * 3.0, 3)

    kneel_regime = (float(seconds_remaining) <= 140.0) and (float(score_diff_abs) <= 8.0) and (int(offense_timeouts) <= 1)
    live_under_alert = False
    if kneel_regime and book_drive_td_prob is not None and float(book_drive_td_prob) >= 0.45:
        live_under_alert = True

    return {
        "coach_non_avg_z": round(coach_non_avg_z, 3),
        "is_non_average_aggressive_coach": bool(coach_non_avg_z >= 0.85),
        "implied_total_pts_edge": implied_total_pts_edge,
        "late_kneeldown_regime": bool(kneel_regime),
        "live_book_scoring_overprice_alert": bool(live_under_alert),
    }


# ---------------------------------------------------------------------------
# BK-62: The Essential Smart Football + Congelio Ch. 5 Scheme Matchup Matrix
# ---------------------------------------------------------------------------

def bk62_smart_football_scheme_matchup_matrix(
    def_cover1_man_rate: float = 0.28,
    def_cover2_zone_rate: float = 0.16,
    def_cover3_zone_rate: float = 0.30,
    def_cover4_quarters_rate: float = 0.18,
    def_blitz_rate: float = 0.27,
    off_air_yards_avg: float = 7.8,
    off_rpo_rate: float = 0.10,
    off_slot_te_target_share: float = 0.44,
) -> Dict[str, Any]:
    """
    Encodes Chris B. Brown's *The Essential Smart Football* (Air Raid Mesh/Shallow
    Cross, Two-High Cover-2/Quarters shell physics, RPO conflict defender, Blitz
    hot-route reallocation) + Congelio (2024) Ch. 5 deep-pass (`air_yards >= 11`)
    geometry into multiplicative prop/DFS modifiers.
    """
    two_high = float(def_cover2_zone_rate) + float(def_cover4_quarters_rate)
    single_high_man = float(def_cover1_man_rate)
    blitz = float(def_blitz_rate)
    deep_off = max(0.0, (float(off_air_yards_avg) - 7.5) / 3.0)

    # Two-high shell caps deep outside shots (air_yards >= 11) while opening light boxes & Mesh/TE underneath
    two_high_excess = two_high - 0.34
    man_excess = single_high_man - 0.28
    blitz_excess = blitz - 0.27

    wr1_deep_mult = float(np.clip(1.0 - 0.18 * two_high_excess * (1.0 + 0.4 * deep_off) + 0.14 * man_excess, 0.86, 1.15))
    slot_te_mesh_mult = float(np.clip(1.0 + 0.16 * two_high_excess + 0.15 * blitz_excess + 0.08 * float(off_rpo_rate), 0.90, 1.16))
    rb_light_box_mult = float(np.clip(1.0 + 0.20 * two_high_excess + 0.12 * float(off_rpo_rate) - 0.10 * blitz_excess, 0.88, 1.16))
    qb_hot_comp_boost = float(np.clip(0.035 * blitz_excess + 0.025 * two_high_excess, -0.04, 0.05))

    primary_script = (
        "TWO_HIGH_LIGHT_BOX_MESH_AND_RUN"
        if two_high >= 0.42
        else ("MAN_BLITZ_HOT_ROUTE_AND_WR1_ISO" if (single_high_man >= 0.34 or blitz >= 0.33) else "BALANCED_COVER3_SINGLE_HIGH")
    )
    return {
        "two_high_shell_rate": round(two_high, 4),
        "wr1_outside_deep_mult": round(wr1_deep_mult, 4),
        "slot_te_mesh_underneath_mult": round(slot_te_mesh_mult, 4),
        "rb_light_box_rpo_mult": round(rb_light_box_mult, 4),
        "qb_hot_completion_prob_shift": round(qb_hot_comp_boost, 4),
        "primary_tactical_script": primary_script,
    }


# ---------------------------------------------------------------------------
# BK-63: Taleb (2020) Fat-Tail Hill Pareto Exponent & Explosion Tail Ratio
# ---------------------------------------------------------------------------

def bk63_taleb_fat_tail_pareto_ceiling(
    historical_scores: Sequence[float],
    boom_threshold: float,
    tail_fraction: float = 0.20,
) -> Dict[str, Any]:
    """
    Taleb (2020), *Statistical Consequences of Fat Tails*:
      - Computes the Hill maximum-likelihood Pareto tail exponent $\\hat{\\alpha}$
        on the upper `tail_fraction` order statistics $X_{(1)} \\ge \\dots \\ge X_{(k)}$:
        $\\hat{\\alpha}_{\\text{Hill}} = \\left(\\frac{1}{k} \\sum_{i=1}^k \\ln(X_{(i)} / X_{(k+1)})\\right)^{-1}$.
      - Computes empirical vs Gaussian tail survival probability at `boom_threshold`
        (e.g., `100` rec/rush yds for `+3` DK bonus or `25.0` DK pts for GPP spikes).
      - Lower $\\hat{\\alpha}$ ($< 3.5$) + high `fat_tail_to_gaussian_ratio > 1.25`
        identifies genuine fat-tailed slate-breakers underpriced by Gaussian models!
    """
    arr = np.asarray(historical_scores, dtype=float)
    arr = arr[np.isfinite(arr) & (arr > 0.0)]
    n = int(len(arr))
    if n < 12:
        return {"valid": False, "n": n}

    mu = float(np.mean(arr))
    sd = max(1e-4, float(np.std(arr, ddof=1)))
    sorted_desc = np.sort(arr)[::-1]
    k = max(4, min(n - 2, int(round(n * float(tail_fraction)))))
    x_min = max(1e-4, float(sorted_desc[k]))
    top_k = sorted_desc[:k]
    log_excess = np.log(np.maximum(1.0, top_k / x_min))
    mean_log_exc = float(np.mean(log_excess))
    hill_alpha = float(1.0 / max(0.08, mean_log_exc)) if mean_log_exc > 1e-6 else 10.0
    hill_alpha = float(np.clip(hill_alpha, 1.2, 12.0))

    thresh = float(boom_threshold)
    p_gauss = float(np.clip(1.0 - stats.norm.cdf((thresh - mu) / sd), 1e-5, 0.99))
    p_emp = float(np.mean(arr >= thresh))
    # Pareto survival beyond x_min scaled by tail_fraction
    if thresh >= x_min:
        p_pareto = float(np.clip((k / float(n)) * ((thresh / x_min) ** (-hill_alpha)), 1e-5, 0.99))
    else:
        p_pareto = max(p_emp, p_gauss)

    p_fat_blend = 0.50 * p_emp + 0.50 * p_pareto
    fat_to_gauss_ratio = p_fat_blend / max(1e-5, p_gauss)
    kurtosis_excess = float(stats.kurtosis(arr, fisher=True))

    return {
        "valid": True,
        "n": n,
        "mean": round(mu, 2),
        "std": round(sd, 2),
        "hill_pareto_alpha": round(hill_alpha, 3),
        "excess_kurtosis": round(kurtosis_excess, 3),
        "boom_threshold": round(thresh, 2),
        "p_gaussian_boom": round(p_gauss, 4),
        "p_empirical_boom": round(p_emp, 4),
        "p_pareto_boom": round(p_pareto, 4),
        "fat_tail_to_gaussian_ratio": round(fat_to_gauss_ratio, 3),
        "is_fat_tail_slate_breaker": bool(hill_alpha <= 4.0 and fat_to_gauss_ratio >= 1.20),
    }


# ---------------------------------------------------------------------------
# BK-64: Nathan Braun + Congelio Ch. 5 Positional VORP & GPP Leverage
# ---------------------------------------------------------------------------

def bk64_dfs_positional_vorp_and_leverage(
    position: str,
    salary: float,
    proj_dk_pts: float,
    replacement_pts_at_pos: float,
    p_boom_fat_tail: float = 0.12,
    proj_ownership_pct: float = 12.0,
) -> Dict[str, Any]:
    """
    Nathan Braun (*Learn to Code with Fantasy Football*, Ch. 7) Positional VORP
    combined with salary efficiency and `BK-63` fat-tail GPP leverage.
    """
    sal_k = max(2.0, float(salary) / 1000.0)
    vorp = float(proj_dk_pts) - float(replacement_pts_at_pos)
    pts_per_1k = float(proj_dk_pts) / sal_k
    vorp_per_1k = vorp / sal_k
    own_frac = max(0.01, float(proj_ownership_pct) / 100.0)
    # Leverage ratio: fat-tail slate-breaking probability relative to field ownership
    boom_leverage = float(p_boom_fat_tail) / own_frac
    gpp_score = 0.45 * pts_per_1k + 0.35 * vorp_per_1k + 0.20 * min(4.0, boom_leverage)

    return {
        "position": str(position).upper(),
        "salary": int(salary),
        "vorp_pts": round(vorp, 2),
        "pts_per_1k": round(pts_per_1k, 3),
        "vorp_per_1k": round(vorp_per_1k, 3),
        "fat_tail_boom_leverage": round(boom_leverage, 3),
        "gpp_composite_leverage_score": round(gpp_score, 3),
    }
