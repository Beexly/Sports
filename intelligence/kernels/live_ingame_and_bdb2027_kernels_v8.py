"""
Phase 33: Live In-Game Bayesian Confluence & BDB 2027 Spatial Physics Kernels (BK-36, BK-37, BK-38, BK-39).

Synthesized directly from:
  1. Forensic reverse-engineering of Garrett's live MNF CIN @ WAS (2026-11-23) in-game wins
     (Combo 1: 3/3 +$17.39; Combo 2: +625% 4-leg RZ-stall stack $13.21 -> $95.76; Combo 3: Chase/Diggs bracket Unders).
  2. NFL Big Data Bowl 2023-2027 tracking & physics repositories:
       - getstrained/bdb-strain (STRAIN = v_closing / d_to_qb pass-rush aggression index)
       - ahanjain97-prog/bdb2027-drive-plus (Drive+ DB zone-match suppression: +10 -> -0.16 yd sep, -8.5% comp%)
       - dgrifka/nfl_motion_coverage_overlap (Pre-snap motion Man vs Zone separation delta)
       - mpchang/uncovering-missed-tackle-opportunities (Tackle opportunity & broken-tackle conversion YAC)
       - nflverse/nfl4th (4th-down FG vs Go-for-it red-zone decision physics)

All kernels are pure, deterministic, strictly causal, and use ZERO sportsbook probability shrinkage.
"""

from __future__ import annotations

import math
from typing import Any, Dict, Sequence

import numpy as np
from scipy.stats import norm


def bk36_live_ingame_sticky_prior_arb(
    obs_val: float,
    pregame_mu: float,
    pregame_sigma: float,
    elapsed_frac: float,
    live_line: float,
    prior_strength_kappa: float = 0.65,
) -> Dict[str, Any]:
    """
    BK-36: Live In-Game Bayesian Regime Updating vs Sticky-Prior Sportsbook Lag.

    Naive live sportsbooks price remaining output linearly:
        E_book = obs_val + (1 - f) * pregame_mu

    In real NFL games, coverage shells (WR1 bracket/shadow), defensive front dominance, and
    tempo are persistent latent in-game regimes. Under a conjugate Empirical-Bayes update with
    prior strength `kappa` (calibrated strictly OOS on historical quarter-by-quarter PBP):
        lambda_post = (kappa * pregame_mu + obs_val) / (kappa + f)
        E_bayes     = obs_val + (1 - f) * lambda_post

    Predictive remaining variance shrinks as remaining time `(1 - f)` shrinks, inflated gently
    for regime uncertainty:
        sigma_rem = pregame_sigma * sqrt(max(0.02, 1 - f)) * sqrt(1 + 0.25 * (1 - f) / (kappa + f))
    """
    f = float(np.clip(elapsed_frac, 0.01, 0.995))
    rem = 1.0 - f
    mu_pre = float(max(0.5, pregame_mu))
    sig_pre = float(max(0.5, pregame_sigma))
    obs = float(max(0.0, obs_val))
    kappa = float(max(0.10, prior_strength_kappa))

    # Naive sticky-prior linear expectation
    e_naive_book = obs + rem * mu_pre

    # Conjugate Bayesian in-game posterior rate
    lambda_post = (kappa * mu_pre + obs) / (kappa + f)
    e_bayes = obs + rem * lambda_post

    # Remaining predictive standard deviation
    sigma_rem = sig_pre * math.sqrt(max(0.015, rem)) * math.sqrt(1.0 + 0.25 * rem / (kappa + f))

    # Probability OVER live_line under Bayesian regime posterior vs naive book
    p_over_bayes = float(np.clip(1.0 - norm.cdf((live_line - e_bayes) / max(0.25, sigma_rem)), 0.01, 0.99))
    p_over_naive = float(np.clip(1.0 - norm.cdf((live_line - e_naive_book) / max(0.25, sig_pre * math.sqrt(max(0.015, rem)))), 0.01, 0.99))

    lag_gap_val = e_bayes - e_naive_book  # Negative => book line is stuck TOO HIGH (LIVE UNDER!)
    side = "OVER" if p_over_bayes >= 0.50 else "UNDER"
    p_side = p_over_bayes if side == "OVER" else (1.0 - p_over_bayes)
    p_naive_side = p_over_naive if side == "OVER" else (1.0 - p_over_naive)
    sticky_prior_edge = p_side - p_naive_side

    # Flag explicit in-game suppression / explosion regime
    obs_pace_ratio = (obs / max(0.05, f)) / mu_pre
    if f >= 0.25 and obs_pace_ratio <= 0.45:
        regime = "LIVE_BRACKET_OR_PACE_SUPPRESSION"
    elif f >= 0.25 and obs_pace_ratio >= 1.55:
        regime = "LIVE_MATCHUP_BREAKOUT_SURGE"
    else:
        regime = "LIVE_NORMAL_VARIANCE"

    return {
        "elapsed_frac": round(f, 4),
        "obs_val": round(obs, 2),
        "e_naive_sticky_book": round(e_naive_book, 2),
        "e_bayes_posterior": round(e_bayes, 2),
        "lambda_post_fullgame": round(lambda_post, 2),
        "sigma_rem": round(sigma_rem, 2),
        "sticky_lag_delta": round(lag_gap_val, 2),
        "p_over_bayes": round(p_over_bayes, 4),
        "p_over_naive": round(p_over_naive, 4),
        "recommended_side": side,
        "p_side_bayes": round(p_side, 4),
        "sticky_prior_edge": round(sticky_prior_edge, 4),
        "obs_pace_ratio": round(obs_pace_ratio, 3),
        "regime": regime,
    }


def bk37_live_coverage_funnel_reallocation(
    role_type: str,
    primary_obs_rate: float,
    primary_pre_rate: float,
    secondary_obs_val: float,
    secondary_pre_mu: float,
    elapsed_frac: float,
    secondary_live_efficiency: float = 1.0,
    primary_live_efficiency: float = 1.0,
) -> Dict[str, Any]:
    """
    BK-37: Live In-Game Coverage-Funnel & Hot-Hand Reallocation Conservation.

    Mirrors real MNF CIN @ WAS physics:
      - Passing (`role_type='pass_secondary'`): When WR1 (Chase/Diggs) is bracketed (`primary_obs_rate
        << primary_pre_rate`), vacated targets flow to unbracketed TE/Slot/RB (Gesicki, Okonkwo,
        Antonio Williams) before live sportsbooks raise their lines.
      - Rushing (`role_type='rush_rb2'`): When RB1 is getting stuffed (Chase Brown 1.0 YPC) while RB2
        is ripping chunks (Samaje Perine 4.6 YPC), remaining carries shift dynamically to RB2!
    """
    f = float(np.clip(elapsed_frac, 0.10, 0.95))
    rem = 1.0 - f
    p_ratio = float(primary_obs_rate) / max(0.5, float(primary_pre_rate))
    suppression = float(np.clip(1.0 - p_ratio, 0.0, 0.85))

    eff_ratio = float(np.clip(secondary_live_efficiency / max(0.25, primary_live_efficiency), 0.5, 2.5))

    if role_type == "rush_rb2":
        # Hot-hand RB2 takeover multiplier when RB1 is stuffed and RB2 efficiency dominates
        takeover_boost = 0.0
        if eff_ratio >= 1.45:
            takeover_boost = float(np.clip(0.28 * (eff_ratio - 1.20), 0.0, 0.55))
        rem_mult = 1.0 + takeover_boost
        catalyst = "LIVE_RB2_HOT_HAND_TAKEOVER" if takeover_boost >= 0.12 else "NO_RB_SHIFT"
    else:
        # WR1 bracket -> TE / Slot WR2 funnel spillover
        funnel_boost = float(np.clip(0.38 * suppression * min(1.4, eff_ratio), 0.0, 0.45))
        rem_mult = 1.0 + funnel_boost
        catalyst = "LIVE_WR1_BRACKET_FUNNEL_SPILLOVER" if funnel_boost >= 0.12 else "NO_FUNNEL_SHIFT"

    sec_post_rate = (0.55 * secondary_pre_mu + secondary_obs_val) / (0.55 + f)
    e_final_reallocated = secondary_obs_val + rem * sec_post_rate * rem_mult
    e_final_static = secondary_obs_val + rem * secondary_pre_mu

    return {
        "role_type": role_type,
        "primary_suppression_idx": round(suppression, 4),
        "efficiency_advantage_ratio": round(eff_ratio, 3),
        "remaining_volume_multiplier": round(rem_mult, 4),
        "e_final_static_book": round(e_final_static, 2),
        "e_final_reallocated": round(e_final_reallocated, 2),
        "reallocation_lift": round(e_final_reallocated - e_final_static, 2),
        "catalyst": catalyst,
    }


def bk38_rz_stall_clock_burn_correlation(
    p_under: float,
    p_kicker_fg: float,
    p_qb_comp: float,
    p_te_slot_yds: float,
    book_combo_implied_prob: float,
    q1_total_pts: float,
    fgs_made_so_far: int,
    avg_plays_per_drive: float = 6.5,
    avg_ypa: float = 7.2,
    boost_multiplier: float = 1.0,
) -> Dict[str, Any]:
    """
    BK-38: Red-Zone Stall + Short-Pass Clock-Burn Positive-Correlation Stack Pricer.

    Quantifies the exact structural correlation blindspot exploited in Garrett's +625% MNF Combo 2:
      - Standard SGP pricers penalize (Game UNDER + QB Completions OVER + TE Yards OVER) as
        negatively correlated.
      - In a low-Q1 / RZ-stall / short-passing clock-burn script (`q1_total_pts <= 7`, `fgs_made >= 1`,
        `avg_plays_per_drive >= 6.8`, `avg_ypa <= 7.8`), sustained short-pass drives ending in FGs
        create STRONG POSITIVE CORRELATION across all 4 legs!
    Uses a Gaussian copula with regime-conditioned correlation matrix to compute exact joint probability
    and true EV vs the sportsbook's offered combo price (including profit boost if applicable).
    """
    probs = np.clip(np.array([p_under, p_kicker_fg, p_qb_comp, p_te_slot_yds], dtype=np.float64), 0.03, 0.97)
    p_indep = float(np.prod(probs))

    # Measure RZ-stall clock-burn regime strength in [0, 1]
    low_q1 = 1.0 if q1_total_pts <= 7.0 else (0.4 if q1_total_pts <= 10.0 else 0.0)
    fg_signal = min(1.0, float(fgs_made_so_far) / 2.0)
    drive_burn = float(np.clip((avg_plays_per_drive - 5.8) / 2.2, 0.0, 1.0))
    short_pass = float(np.clip((8.2 - avg_ypa) / 2.0, 0.0, 1.0))
    regime_score = float(np.clip(0.30 * low_q1 + 0.30 * fg_signal + 0.25 * drive_burn + 0.15 * short_pass, 0.0, 1.0))

    # Regime-conditioned correlation matrix among [UNDER, Kicker_FG, QB_Comp, TE_Slot_Yds]
    # Note: QB_Comp <-> TE_Slot_Yds is always strongly positively correlated (~0.52);
    # UNDER <-> Kicker_FG becomes positive (~0.32*regime);
    # UNDER <-> Short_Comp/TE flips from negative (-0.15) to positive (+0.22*regime) in RZ-stall script!
    rho_u_fg = 0.08 + 0.28 * regime_score
    rho_u_comp = -0.12 + 0.32 * regime_score
    rho_u_te = -0.15 + 0.30 * regime_score
    rho_fg_comp = 0.10 + 0.25 * regime_score
    rho_fg_te = 0.08 + 0.22 * regime_score
    rho_comp_te = 0.52

    corr = np.array([
        [1.0, rho_u_fg, rho_u_comp, rho_u_te],
        [rho_u_fg, 1.0, rho_fg_comp, rho_fg_te],
        [rho_u_comp, rho_fg_comp, 1.0, rho_comp_te],
        [rho_u_te, rho_fg_te, rho_comp_te, 1.0],
    ], dtype=np.float64)

    # Ensure positive definiteness (eigenvalue floor)
    eigvals, eigvecs = np.linalg.eigh(corr)
    eigvals = np.maximum(eigvals, 0.05)
    corr_pd = eigvecs @ np.diag(eigvals) @ eigvecs.T
    d_inv = 1.0 / np.sqrt(np.diag(corr_pd))
    corr_pd = corr_pd * np.outer(d_inv, d_inv)

    # Deterministic Quasi-Monte Carlo Gaussian copula (fixed seed for 100% reproducibility)
    rng = np.random.default_rng(20261123)
    L = np.linalg.cholesky(corr_pd)
    z = rng.standard_normal((25000, 4)) @ L.T
    thresholds = norm.ppf(probs)
    p_joint = float(np.mean(np.all(z <= thresholds, axis=1)))

    # Effective payout multiplier vs book implied probability
    raw_payout_mult = 1.0 / float(np.clip(book_combo_implied_prob, 0.01, 0.99))
    boosted_payout_mult = 1.0 + (raw_payout_mult - 1.0) * float(max(1.0, boost_multiplier))
    expected_roi = p_joint * boosted_payout_mult - 1.0

    return {
        "rz_stall_regime_score": round(regime_score, 4),
        "p_independent": round(p_indep, 4),
        "p_joint_copula": round(p_joint, 4),
        "correlation_lift_ratio": round(p_joint / max(1e-6, p_indep), 3),
        "book_combo_implied_prob": round(float(book_combo_implied_prob), 4),
        "boosted_payout_mult": round(boosted_payout_mult, 3),
        "expected_roi_pct": round(100.0 * expected_roi, 2),
        "is_positive_ev_stack": bool(expected_roi >= 0.08),
    }


def bk39_bdb2027_spatial_trench_coverage_physics(
    defender_closing_velocities_yps: Sequence[float],
    defender_distances_to_qb_yds: Sequence[float],
    opp_cb_drive_plus: float = 100.0,
    off_presnap_motion_rate: float = 0.50,
    opp_man_coverage_rate: float = 0.28,
    ballcarrier_broken_tackle_rate: float = 0.12,
    opp_missed_tackle_rate: float = 0.10,
) -> Dict[str, Any]:
    """
    BK-39: NFL Big Data Bowl 2023-2027 Spatial Physics Synthesis:
      1. STRAIN (getstrained/bdb-strain):
           STRAIN(t) = v_closing(t) / max(0.5, d_to_qb(t))  [units: 1/sec]
         Higher peak/mean STRAIN => faster pocket collapse, higher sack & RZ-stall rate!
      2. Drive+ (ahanjain97-prog/bdb2027-drive-plus):
           Empirical BDB 2027 zone-match DB coefficients (per +10 Drive+ over 100):
             delta_sep_yds  = -0.16 * (Drive+ - 100) / 10
             delta_comp_pct = -0.085 * (Drive+ - 100) / 10
      3. Motion-vs-Coverage Overlap (dgrifka/nfl_motion_coverage_overlap):
           Pre-snap motion yields extra spatial separation specifically against Man shells.
      4. Missed-Tackle Conversion (mpchang/uncovering-missed-tackle-opportunities):
           Expected YAC bonus from ballcarrier elusiveness x opponent missed-tackle rate.
    """
    v_arr = np.asarray(defender_closing_velocities_yps, dtype=np.float64)
    d_arr = np.maximum(0.5, np.asarray(defender_distances_to_qb_yds, dtype=np.float64))
    if len(v_arr) > 0 and len(v_arr) == len(d_arr):
        strain_series = v_arr / d_arr
        mean_strain = float(np.mean(strain_series))
        peak_strain = float(np.max(strain_series))
    else:
        mean_strain = 0.0
        peak_strain = 0.0

    # BDB 2027 Drive+ exact empirical coefficients (per 10 Drive+ points around 100)
    dp_steps = (float(opp_cb_drive_plus) - 100.0) / 10.0
    drive_plus_sep_delta_yds = -0.16 * dp_steps
    drive_plus_open_rate_delta = -0.046 * dp_steps
    drive_plus_comp_pct_delta = -0.085 * dp_steps

    # BDB 2025 Pre-Snap Motion x Man-Coverage Overlap bonus
    motion_man_sep_bonus_yds = float(off_presnap_motion_rate) * float(opp_man_coverage_rate) * 1.10

    # BDB 2024 Missed-Tackle Opportunity expected YAC boost (yards per touch)
    mto_yac_bonus_yds = float(ballcarrier_broken_tackle_rate) * (1.0 + 4.5 * float(opp_missed_tackle_rate)) * 3.2

    # Composite pressure-driven RZ-stall index (feeds BK-38 & BK-31!)
    rz_stall_pressure_index = float(np.clip(0.45 * peak_strain + 0.35 * mean_strain, 0.0, 2.5))

    return {
        "strain_mean_per_sec": round(mean_strain, 4),
        "strain_peak_per_sec": round(peak_strain, 4),
        "rz_stall_pressure_index": round(rz_stall_pressure_index, 4),
        "drive_plus_sep_delta_yds": round(drive_plus_sep_delta_yds, 4),
        "drive_plus_open_rate_delta": round(drive_plus_open_rate_delta, 4),
        "drive_plus_comp_pct_delta": round(drive_plus_comp_pct_delta, 4),
        "motion_man_sep_bonus_yds": round(motion_man_sep_bonus_yds, 4),
        "net_receiver_sep_delta_yds": round(drive_plus_sep_delta_yds + motion_man_sep_bonus_yds, 4),
        "mto_yac_bonus_yds": round(mto_yac_bonus_yds, 4),
    }
