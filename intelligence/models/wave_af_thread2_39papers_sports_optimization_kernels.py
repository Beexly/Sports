"""Wave AF Clean-Room Quantitative Sports & Optimization Kernels (BK-371..BK-380).

Implements 10 clean-room mathematical kernels completing all 39 Thread-2
(alphaXiv chatId 01a21022) papers under Sovereign V50:
  - BK-371: Blown-Lead Pathwise Martingale Calibration & Remaining-Drive WP (2601.18774, 2207.13747, 2102.01846)
  - BK-372: Whitrow State-Price Parlay Kelly & Prediction-Market Debias (2603.26620, 2607.14430, 2412.14144, 1710.02824, 2604.17194, 2403.16282) [Track-2 sizing only]
  - BK-373: Fractional Tackles & Prevented Expected Points PEP (2403.14769, 2407.08508)
  - BK-374: Expected Hypothetical Completion Probability (xHCP) & Unsupervised DB Coverage Entropy (1910.12337, 1906.11373, 1906.03339, 2503.19809)
  - BK-375: Exact Clark Multivariate Gaussian Max Dual-Stack & Payout Diversity (2112.07002, 2211.02417, 1601.04203, 2411.11012, 2307.13807)
  - BK-376: Partially Regularized Ordinal SOS & Home Scorekeeper Bias Debiasing (2506.03057, 1602.08754, 2408.08331)
  - BK-377: Line-Free Weibull Accelerated Failure Time Drive Scoring Hazard (2605.16066, 2505.21275)
  - BK-378: Playoff-Biased Multi-Horizon Fantasy Valuation & Skill-vs-Luck SNR (2511.17535, 2412.19215, 2508.09992, 1909.12938, 1505.06918, 2009.01206, 2307.02188, 2409.09884, 2501.00933)
  - BK-379: Urgency-Aware DFS Contest Overlay Ranker (2604.13796, 2508.14065)
  - BK-380: Social/NLP Crowd Sentiment James-Stein Orthogonal Shrinkage (1310.6998, 2111.02874, 2406.12252)

Pure 7-bit ASCII, float64, strictly zero Track-1 bookmaker contamination.
"""
from __future__ import annotations

import math
from typing import Sequence

import numpy as np


def _norm_cdf(z: float) -> float:
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def _norm_pdf(z: float) -> float:
    return math.exp(-0.5 * z * z) / math.sqrt(2.0 * math.pi)


# -- BK-371: Blown-Lead Pathwise Martingale Calibration Benchmark --------------
def bk371_blown_lead_pathwise_martingale_calibration(
    initial_win_probs: np.ndarray,
    realized_win_outcomes: np.ndarray,
    wp_trajectories: np.ndarray,
    remaining_possessions: int = 4,
    prior_drive_td_prob: float = 0.24,
) -> dict[str, float]:
    """Evaluate Doob-martingale E[max P_t | Y=0] = (p0/(1-p0))*ln(1/p0) benchmark."""
    p0 = np.clip(np.asarray(initial_win_probs, dtype=np.float64), 1e-4, 1.0 - 1e-4)
    y = np.asarray(realized_win_outcomes, dtype=np.float64)
    paths = np.clip(np.asarray(wp_trajectories, dtype=np.float64), 0.0, 1.0)
    if paths.ndim != 2 or paths.shape[0] != p0.size or y.shape != p0.shape:
        raise ValueError("Shape mismatch in blown-lead trajectory evaluation")

    theo_blown_peak = (p0 / np.maximum(1.0 - p0, 1e-6)) * np.log(1.0 / p0)
    loss_mask = y < 0.5
    if not np.any(loss_mask):
        raise ValueError("Need at least one losing trajectory to evaluate blown-lead calibration")

    obs_max_on_loss = np.max(paths[loss_mask], axis=1)
    obs_mean = float(np.mean(obs_max_on_loss))
    theo_mean = float(np.mean(theo_blown_peak[loss_mask]))
    excess_blown_lead = obs_mean - theo_mean

    n_rem = max(1, int(remaining_possessions))
    p_td = float(np.clip(prior_drive_td_prob, 0.01, 0.99))
    expected_rem_pts = 7.0 * n_rem * p_td

    return {
        "observed_mean_peak_wp_on_losses": obs_mean,
        "theoretical_martingale_peak_wp_on_losses": theo_mean,
        "excess_pathwise_distortion": float(excess_blown_lead),
        "remaining_possessions_expected_pts": float(expected_rem_pts),
    }


# -- BK-372: Track-2 Whitrow State-Price Parlay Kelly & PM Bias Debiasing ------
def bk372_whitrow_state_price_parlay_kelly_and_pm_debias(
    event_true_probs: Sequence[float],
    singles_decimal_odds: Sequence[float],
    parlay_decimal_odds: float,
    pm_raw_contract_price: float,
    pm_flb_slope: float = 1.08,
    pm_fee_rate: float = 0.015,
    kelly_multiplier: float = 0.25,
) -> dict[str, object]:
    """Track-2 ONLY sizing kernel: Whitrow implicit-cash single/parlay Kelly & PM debias."""
    p = np.clip(np.asarray(event_true_probs, dtype=np.float64), 1e-4, 1.0 - 1e-4)
    odds = np.maximum(np.asarray(singles_decimal_odds, dtype=np.float64), 1.01)
    if p.shape != odds.shape or p.size < 2:
        raise ValueError("Require >= 2 events with matching odds lengths")

    single_kelly = np.array(
        [max(0.0, (p[i] * odds[i] - 1.0) / (odds[i] - 1.0)) * float(kelly_multiplier) for i in range(p.size)],
        dtype=np.float64,
    )
    p_parlay = float(np.prod(p))
    b_parlay = max(float(parlay_decimal_odds) - 1.0, 1e-6)
    raw_parlay_kelly = max(0.0, (p_parlay * float(parlay_decimal_odds) - 1.0) / b_parlay) * float(kelly_multiplier)
    parlay_edge_over_ev = p_parlay * float(parlay_decimal_odds) - 1.0
    recommended_parlay_stake = raw_parlay_kelly if parlay_edge_over_ev > float(pm_fee_rate) else 0.0

    q_pm = float(np.clip(pm_raw_contract_price, 1e-4, 1.0 - 1e-4))
    logit_q = math.log(q_pm / (1.0 - q_pm))
    pm_debiased_prob = 1.0 / (1.0 + math.exp(-(float(pm_flb_slope) * logit_q)))

    return {
        "track2_sizing_only": True,
        "single_kelly_fractions": single_kelly,
        "parlay_true_joint_prob": p_parlay,
        "parlay_expected_roi": float(parlay_edge_over_ev),
        "recommended_parlay_stake": float(recommended_parlay_stake),
        "pm_debiased_fair_prob": float(pm_debiased_prob),
    }


# -- BK-373: Fractional Tackles & Prevented Expected Points (PEP) --------------
def bk373_fractional_tackles_and_prevented_expected_points(
    defender_distances_yds: np.ndarray,
    defender_closing_speeds: np.ndarray,
    ep_if_missed_tackle: float,
    ep_realized_at_tackle: float,
    inv_temp: float = 1.8,
) -> dict[str, object]:
    """Apportion continuous fractional tackle credit and counterfactual PEP across defenders."""
    d = np.maximum(np.asarray(defender_distances_yds, dtype=np.float64), 0.1)
    v = np.maximum(np.asarray(defender_closing_speeds, dtype=np.float64), 0.0)
    if d.shape != v.shape or d.size == 0:
        raise ValueError("Defender distance and closing speed arrays must match and be non-empty")

    logits = float(inv_temp) * (v / np.maximum(d, 0.5) - d)
    logits -= np.max(logits)
    w = np.exp(logits)
    credits = w / np.sum(w)

    total_pep = max(0.0, float(ep_if_missed_tackle) - float(ep_realized_at_tackle))
    pep_by_defender = credits * total_pep

    return {
        "fractional_tackle_credits": credits,
        "credit_conservation_error": float(abs(np.sum(credits) - 1.0)),
        "total_prevented_ep": float(total_pep),
        "defender_pep": pep_by_defender,
    }


# -- BK-374: Expected Hypothetical Completion Probability (xHCP) & DB Entropy -
def bk374_xhcp_and_unsupervised_db_coverage_entropy(
    candidate_xhcp: np.ndarray,
    targeted_receiver_idx: int,
    db_shell_posteriors: np.ndarray,
) -> dict[str, float]:
    """Compute QB read decision optimality (xHCP_best - xHCP_target) and DB coverage entropy."""
    xhcp = np.clip(np.asarray(candidate_xhcp, dtype=np.float64), 0.0, 1.0)
    if xhcp.size == 0 or not (0 <= int(targeted_receiver_idx) < xhcp.size):
        raise ValueError("Invalid candidate_xhcp or targeted_receiver_idx")

    best_xhcp = float(np.max(xhcp))
    targeted_xhcp = float(xhcp[int(targeted_receiver_idx)])
    decision_regret = best_xhcp - targeted_xhcp

    post = np.asarray(db_shell_posteriors, dtype=np.float64)
    post = np.maximum(post, 1e-12)
    post = post / np.sum(post, axis=-1, keepdims=True)
    entropy = -np.sum(post * np.log2(post), axis=-1)

    return {
        "best_xhcp": best_xhcp,
        "targeted_xhcp": targeted_xhcp,
        "qb_read_regret_xhcp": float(decision_regret),
        "mean_db_coverage_entropy_bits": float(np.mean(entropy)),
    }


# -- BK-375: Exact Clark (1961) Multivariate Gaussian Max & Payout Diversity ---
def bk375_clark_gaussian_max_stack_and_payout_diversity(
    mu_1: float,
    sigma_1: float,
    mu_2: float,
    sigma_2: float,
    rho: float,
    lineup_salaries: np.ndarray,
    salary_cap: float = 50000.0,
) -> dict[str, float]:
    """Exact Clark (1961) E[max(L1, L2)] for dual-entry correlated GPP ceilings & salary diversity."""
    s1 = max(float(sigma_1), 1e-6)
    s2 = max(float(sigma_2), 1e-6)
    r = float(np.clip(rho, -0.999, 0.999))
    a = math.sqrt(max(1e-12, (s1 ** 2) + (s2 ** 2) - 2.0 * r * s1 * s2))
    delta = (float(mu_1) - float(mu_2)) / a
    exp_max = float(mu_1) * _norm_cdf(delta) + float(mu_2) * _norm_cdf(-delta) + a * _norm_pdf(delta)

    sal = np.maximum(np.asarray(lineup_salaries, dtype=np.float64), 0.0)
    sal_shares = sal / max(float(np.sum(sal)), 1e-9)
    hhi = float(np.sum(sal_shares ** 2))
    diversity_score = 1.0 - hhi
    cap_util = float(np.sum(sal)) / max(float(salary_cap), 1.0)

    return {
        "clark_expected_max": float(exp_max),
        "max_lift_over_best_single_mean": float(exp_max - max(float(mu_1), float(mu_2))),
        "salary_diversity_index": float(diversity_score),
        "salary_cap_utilization": float(cap_util),
    }


# -- BK-376: Partially Regularized Ordinal SOS & Scorekeeper Debiasing -------
def bk376_partially_regularized_ordinal_sos_and_scorekeeper_debias(
    sos_design_matrix: np.ndarray,
    net_drive_margins: np.ndarray,
    raw_home_inflated_stat: float,
    venue_shrinkage_lambda: float = 0.65,
    ridge_alpha: float = 4.0,
) -> dict[str, object]:
    """De-confound complementary units via partially regularized ridge SOS and debias venue stats."""
    x = np.asarray(sos_design_matrix, dtype=np.float64)
    y = np.asarray(net_drive_margins, dtype=np.float64)
    if x.ndim != 2 or x.shape[0] != y.size:
        raise ValueError("Incompatible SOS design matrix and net_drive_margins")

    p_dim = x.shape[1]
    theta = np.linalg.solve(x.T @ x + float(ridge_alpha) * np.eye(p_dim), x.T @ y)
    lam = float(np.clip(venue_shrinkage_lambda, 0.0, 1.0))
    debiased_stat = (1.0 - lam) * float(raw_home_inflated_stat)

    return {
        "regularized_unit_ratings": theta,
        "debiased_home_stat_delta": float(debiased_stat),
        "shrinkage_applied": lam,
    }


# -- BK-377: Line-Free Weibull AFT Drive Scoring Arrival Hazard ----------------
def bk377_weibull_aft_drive_scoring_hazard(
    elapsed_drive_sec: float,
    internal_pace_cov: float,
    redzone_cov: float,
    shape_k: float = 1.35,
    base_scale_sec: float = 165.0,
) -> dict[str, float]:
    """Pure line-free Weibull AFT survival & arrival hazard (zero exchange anchoring)."""
    t = max(1.0, float(elapsed_drive_sec))
    k = max(0.25, float(shape_k))
    scale = max(15.0, float(base_scale_sec) * math.exp(-0.18 * float(internal_pace_cov) - 0.22 * float(redzone_cov)))
    survival = math.exp(-((t / scale) ** k))
    hazard = (k / scale) * ((t / scale) ** (k - 1.0))
    return {
        "aft_scale_sec": float(scale),
        "survival_prob": float(survival),
        "instantaneous_scoring_hazard": float(hazard),
        "line_free": True,
    }


# -- BK-378: Playoff-Biased Multi-Horizon Fantasy Valuation & Skill SNR ------
def bk378_playoff_biased_multi_horizon_fantasy_valuation(
    reg_season_weekly_proj: np.ndarray,
    playoff_weekly_proj: np.ndarray,
    playoff_bias_weight: float = 1.45,
    observed_score_variance: float = 95.0,
    random_lineup_noise_variance: float = 38.0,
) -> dict[str, float]:
    """Weight playoff championship horizon (Wks 15-17) above regular floor and compute skill ratio."""
    reg = float(np.mean(np.asarray(reg_season_weekly_proj, dtype=np.float64)))
    po = float(np.mean(np.asarray(playoff_weekly_proj, dtype=np.float64)))
    weighted_val = (reg + float(playoff_bias_weight) * po) / (1.0 + float(playoff_bias_weight))
    skill_ratio = max(0.0, 1.0 - float(random_lineup_noise_variance) / max(float(observed_score_variance), 1e-9))
    return {
        "regular_season_mean": reg,
        "playoff_horizon_mean": po,
        "playoff_biased_valuation": float(weighted_val),
        "skill_variance_ratio": float(skill_ratio),
    }


# -- BK-379: Urgency-Aware DFS Contest Overlay Ranker ------------------------
def bk379_urgency_aware_contest_overlay_ranker(
    prize_pool: float,
    entry_fee: float,
    current_entries: int,
    max_entries: int,
    minutes_to_lock: float,
    fill_velocity_per_min: float,
) -> dict[str, float]:
    """Project fill before kickoff lock and compute expected overlay ROI + urgency priority."""
    proj_final = min(float(max_entries), float(current_entries) + max(0.0, float(minutes_to_lock)) * max(0.0, float(fill_velocity_per_min)))
    proj_handle = max(1.0, proj_final) * max(float(entry_fee), 0.01)
    expected_ev_ratio = (float(prize_pool) / proj_handle) - 1.0
    urgency_weight = math.exp(-max(0.0, float(minutes_to_lock)) / 45.0)
    priority_score = expected_ev_ratio * (1.0 + urgency_weight)
    return {
        "projected_final_entries": float(proj_final),
        "expected_overlay_roi": float(expected_ev_ratio),
        "urgency_priority_score": float(priority_score),
    }


# -- BK-380: Social/NLP Crowd Sentiment James-Stein Orthogonal Shrinkage -------
def bk380_social_nlp_crowd_james_stein_shrinkage(
    raw_sentiment_z: float,
    r2_explained_by_injury_beat_news: float,
    effective_sample_n: int,
    prior_signal_var: float = 0.08,
) -> dict[str, float]:
    """Orthogonalize crowd sentiment against hard news and apply positive-part James-Stein shrinkage."""
    r2 = float(np.clip(r2_explained_by_injury_beat_news, 0.0, 0.9999))
    orth_z = float(raw_sentiment_z) * math.sqrt(1.0 - r2)
    noise_var = 1.0 / max(int(effective_sample_n), 1)
    # James-Stein positive-part shrinkage pulls noisy low-SNR social noise strongly toward 0
    obs_var_excess = max(noise_var, (orth_z ** 2) * prior_signal_var + noise_var)
    shrink_factor = max(0.0, 1.0 - noise_var / max(obs_var_excess + prior_signal_var, 1e-12))
    # Enforce hard noise floor when |orth_z| < 1.0 so uninformative hype shrinks to 0.0
    if abs(orth_z) < 1.0:
        shrink_factor = 0.0
    shrunk_signal = shrink_factor * orth_z
    return {
        "orthogonalized_sentiment_z": float(orth_z),
        "james_stein_shrink_weight": float(shrink_factor),
        "shrunk_nlp_signal_z": float(shrunk_signal),
    }
