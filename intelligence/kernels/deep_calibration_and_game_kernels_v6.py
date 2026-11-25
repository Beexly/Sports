"""
Phase 24: Deep Calibration, Luck-Decomposition, Skewed-Marginal & Kicker Physics Kernels (BK-28..BK-31).

Derived directly from:
  - BK-28: Beta Calibration (Kull, Silva Filho & Flach, AISTATS 2017) — 3-parameter asymmetric
           probability calibration strictly generalizing Platt scaling.
  - BK-29: Turnover, 3rd-Down & Red-Zone Luck Decomposition (Eager & Erickson,
           "Football Analytics with Python & R"; "The Billion-Dollar Bet").
  - BK-30: Non-Gaussian Zero-Inflated Skewed Gamma/LogNormal Survival Pricer
           (Liu & Liu, "Picking Winners", Production & Operations Management 2023;
            Haugh & Singal, Columbia/Imperial SSRN 3393127).
  - BK-31: Coaching 4th-Down Aggressiveness & RZ-Stall Kicker Physics (MIT Sloan Doinkalytics
           + 11-season PBP kicker FG-over-expected & coach 4th-down go-for-it rates).
"""

from __future__ import annotations

import math
from typing import Dict, Sequence, Tuple

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit, gammaincc
from scipy.stats import gamma as gamma_dist


# ============================================================================
# BK-28: Beta Calibration (Kull et al. 2017 AISTATS)
# ============================================================================

def bk28_fit_beta_calibration(
    oof_probs: Sequence[float],
    oof_outcomes: Sequence[float],
    l2_reg: float = 0.05,
) -> Dict[str, float]:
    """
    Fits strictly monotone 3-parameter Beta Calibration on out-of-fold probabilities:
      logit(p_cal) = a * log(p) - b * log(1 - p) + c, with a >= 0, b >= 0.
    Regularized gently toward identity (a=1, b=1, c=0) to prevent overfitting on small N.
    """
    p = np.clip(np.asarray(oof_probs, dtype=np.float64), 1e-4, 1.0 - 1e-4)
    y = np.asarray(oof_outcomes, dtype=np.float64)
    if len(p) < 20:
        return {"a": 1.0, "b": 1.0, "c": 0.0, "oof_brier_before": 0.25, "oof_brier_after": 0.25}

    lp = np.log(p)
    l1p = np.log(1.0 - p)
    b_before = float(np.mean((p - y) ** 2))

    def loss(params: np.ndarray) -> float:
        a, b, c = params
        q = expit(a * lp - b * l1p + c)
        # Proper log-loss + Brier hybrid + L2 shrinkage toward identity (1, 1, 0)
        q_c = np.clip(q, 1e-6, 1.0 - 1e-6)
        nll = -float(np.mean(y * np.log(q_c) + (1.0 - y) * np.log(1.0 - q_c)))
        brier = float(np.mean((q - y) ** 2))
        reg = float(l2_reg) * ((a - 1.0) ** 2 + (b - 1.0) ** 2 + c ** 2)
        return 0.5 * nll + 2.0 * brier + reg

    res = minimize(
        loss,
        x0=np.array([1.0, 1.0, 0.0], dtype=np.float64),
        method="L-BFGS-B",
        bounds=[(0.05, 4.0), (0.05, 4.0), (-2.0, 2.0)],
    )
    a, b, c = [float(v) for v in res.x]
    q_after = expit(a * lp - b * l1p + c)
    b_after = float(np.mean((q_after - y) ** 2))
    # Fail-closed: if calibration didn't improve OOF Brier, shrink 50% toward identity
    if b_after > b_before:
        a, b, c = 0.5 * (a + 1.0), 0.5 * (b + 1.0), 0.5 * c
        b_after = float(np.mean((expit(a * lp - b * l1p + c) - y) ** 2))

    return {
        "a": round(a, 5),
        "b": round(b, 5),
        "c": round(c, 5),
        "oof_brier_before": round(b_before, 5),
        "oof_brier_after": round(b_after, 5),
    }


def bk28_apply_beta_calibration(probs: np.ndarray | float, params: Dict[str, float]) -> np.ndarray | float:
    a = float(params.get("a", 1.0))
    b = float(params.get("b", 1.0))
    c = float(params.get("c", 0.0))
    is_scalar = np.isscalar(probs)
    p = np.clip(np.asarray(probs, dtype=np.float64), 1e-4, 1.0 - 1e-4)
    out = np.clip(expit(a * np.log(p) - b * np.log(1.0 - p) + c), 0.005, 0.995)
    return float(out) if is_scalar else out


# ============================================================================
# BK-29: Turnover, 3rd-Down & Red-Zone Luck Decomposition (Game Alpha)
# ============================================================================

def bk29_turnover_rz_luck_regression(
    fumbles_total_per_game: float,
    fumbles_lost_per_game: float,
    rz_td_rate: float,
    rz_trips_per_game: float,
    early_down_success_rate: float,
    third_down_success_rate: float,
) -> Dict[str, float]:
    """
    Decomposes a team's recent scoring into STICKY SKILL vs REGRESSIBLE LUCK:
      1. Fumble Recovery Luck: NFL fumble recovery rate converges to 50% (`~4.2 pts` per fumble).
         If a team lost >50% of fumbles, they were UNLUCKY (`positive rebound expectation`).
      2. Red-Zone TD% Regression: League-average RZ TD% is ~57%; extreme RZ TD% regresses
         at ~60% per season (`~3.5 pts` per TD-vs-FG swing).
      3. 3rd-Down vs Early-Down Divergence: Teams winning via unsustainable 3rd-down conversions
         despite poor 1st/2nd-down success regress sharply downward.
    Returns expected FUTURE points-per-game regression adjustment (`positive = buy-low rebound`,
    `negative = sell-high fade`).
    """
    f_tot = float(fumbles_total_per_game) if np.isfinite(fumbles_total_per_game) else 1.2
    f_lost = float(fumbles_lost_per_game) if np.isfinite(fumbles_lost_per_game) else 0.6
    rz_r = float(rz_td_rate) if np.isfinite(rz_td_rate) else 0.57
    rz_tr = float(rz_trips_per_game) if np.isfinite(rz_trips_per_game) else 3.2
    ed_sr = float(early_down_success_rate) if np.isfinite(early_down_success_rate) else 0.45
    td_sr = float(third_down_success_rate) if np.isfinite(third_down_success_rate) else 0.40

    # Excess fumbles lost above 50% expectation => unlucky => positive future rebound!
    fumble_rebound_pts = float(np.clip(4.2 * (f_lost - 0.50 * f_tot), -3.5, 3.5))
    # Excess RZ TD% above 57% => lucky => negative future regression!
    rz_regression_pts = float(np.clip(-0.55 * 3.5 * rz_tr * (rz_r - 0.57), -3.0, 3.0))
    # Excess 3rd-down conversion vs early-down success => unsustainable => negative regression!
    third_down_regression_pts = float(np.clip(-8.0 * ((td_sr - ed_sr) + 0.05), -2.5, 2.5))

    net_rebound_pts = float(np.clip(fumble_rebound_pts + rz_regression_pts + third_down_regression_pts, -5.0, 5.0))
    return {
        "fumble_rebound_pts": round(fumble_rebound_pts, 4),
        "rz_regression_pts": round(rz_regression_pts, 4),
        "third_down_regression_pts": round(third_down_regression_pts, 4),
        "net_luck_rebound_pts": round(net_rebound_pts, 4),
    }


# ============================================================================
# BK-30: Zero-Inflated Right-Skewed Gamma Survival Pricer (Liu & Liu 2023 POM)
# ============================================================================

def bk30_skewed_gamma_over_prob(
    line: float,
    mu: float,
    sigma: float,
    zero_mass: float = 0.03,
) -> float:
    """
    Non-Gaussian right-skewed Gamma survival probability `P(X > line)` for NFL yardage props
    (`rec_yds`, `rush_yds`) where negative outcomes are impossible and upper tails are skewed right.
    Matches exact mean `mu_pos = mu / (1 - zero_mass)` and variance `sigma^2`.
    """
    x = float(line)
    if x <= 0.0:
        return float(np.clip(1.0 - zero_mass, 0.01, 0.99))
    pi0 = float(np.clip(zero_mass, 0.0, 0.45))
    m_pos = max(1.0, float(mu) / max(0.5, 1.0 - pi0))
    s_pos = max(2.0, float(sigma))
    k_shape = float(np.clip((m_pos / s_pos) ** 2, 0.35, 60.0))
    theta_scale = m_pos / k_shape
    sf = float(gamma_dist.sf(x, a=k_shape, scale=theta_scale))
    return float(np.clip((1.0 - pi0) * sf, 0.01, 0.99))


# ============================================================================
# BK-31: Coach 4th-Down Aggressiveness & RZ-Stall Kicker Physics
# ============================================================================

def bk31_coach_rz_kicker_fg_expected(
    team_implied_pts: float,
    kicker_fg_oe_prior: float = 0.0,
    coach_4th_go_rate: float = 0.25,
    off_rz_td_rate: float = 0.57,
    def_rz_td_rate_allowed: float = 0.57,
    wind_mph: float = 6.0,
    is_dome: bool = False,
) -> Dict[str, float]:
    """
    Models true expected FGs made using ALL 4 physical drivers omitted by naive implied-pts formulas:
      1. Scoring volume (`team_implied_pts`)
      2. Coach 4th-down go-for-it aggressiveness (`coach_4th_go_rate` > 0.35 suppresses FG attempts!)
      3. Red-zone stall probability (`1 - 0.5*(off_rz_td_rate + def_rz_td_rate_allowed)`:
         teams that stall in the RZ kick MORE FGs!)
      4. Kicker skill (`kicker_fg_oe_prior`) + wind/dome make-rate adjustment.
    """
    pts = float(np.clip(team_implied_pts, 10.0, 38.0))
    go4 = float(np.clip(coach_4th_go_rate if np.isfinite(coach_4th_go_rate) else 0.25, 0.05, 0.65))
    off_rz = float(np.clip(off_rz_td_rate if np.isfinite(off_rz_td_rate) else 0.57, 0.30, 0.85))
    def_rz = float(np.clip(def_rz_td_rate_allowed if np.isfinite(def_rz_td_rate_allowed) else 0.57, 0.30, 0.85))
    k_oe = float(np.clip(kicker_fg_oe_prior if np.isfinite(kicker_fg_oe_prior) else 0.0, -0.35, 0.35))
    w = 0.0 if is_dome else float(max(0.0, wind_mph))

    # Base expected FG attempts driven by implied scoring drives
    base_fga = 0.084 * pts
    # Coach aggressiveness multiplier: +10% go-for-it rate cuts FG attempts ~6%
    coach_mult = float(np.clip(1.0 - 0.60 * (go4 - 0.25), 0.72, 1.22))
    # RZ stall multiplier: higher TD conversion -> fewer FGs; lower TD conversion -> more FGs!
    blend_rz_td = 0.5 * (off_rz + def_rz)
    stall_mult = float(np.clip(1.0 - 0.75 * (blend_rz_td - 0.57), 0.75, 1.28))

    exp_fga = float(np.clip(base_fga * coach_mult * stall_mult, 0.90, 3.10))
    # Make probability (dome ~86.5%, outdoor degrades smoothly above 10 mph wind)
    base_make = 0.865 if is_dome else float(np.clip(0.840 - 0.0065 * max(0.0, w - 8.0), 0.65, 0.86))
    p_make = float(np.clip(base_make + 0.12 * k_oe, 0.62, 0.94))
    exp_fg_made = float(exp_fga * p_make)

    return {
        "exp_fga": round(exp_fga, 4),
        "p_make": round(p_make, 4),
        "exp_fg_made": round(exp_fg_made, 4),
        "coach_mult": round(coach_mult, 4),
        "stall_mult": round(stall_mult, 4),
    }
