"""
Pillar C: Prediction Market Profit-Bias Identity, Kalshi TTE/Parlay Drag Audit & LEAP Aggregation.

Primary arXiv sources wired:
  - 2609.06739v1 (Dmochowski): The profit-bias identity in sports betting: bookmaker profit as the public's prediction error
  - 2607.14430v1 (Moshrefi): Prices, Probabilities, and Parlays: Systematic Bias in Sports Prediction Markets
  - 2609.01337v1 (LEAP): Likelihood Elicitation and Aggregation for LLM-based Probabilistic Forecasting
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Sequence, Tuple

BIB87_PILLAR_C_IDS: Tuple[str, ...] = (
    "2609.06739v1",
    "2607.14430v1",
    "2609.01337v1",
)


def _clamp_prob(p: float, eps: float = 1e-6) -> float:
    return min(1.0 - eps, max(eps, float(p)))


def _logit(p: float) -> float:
    pc = _clamp_prob(p, 1e-9)
    return math.log(pc / (1.0 - pc))


def _sigmoid(z: float) -> float:
    if z >= 0.0:
        ez = math.exp(-min(z, 60.0))
        return 1.0 / (1.0 + ez)
    ez = math.exp(max(z, -60.0))
    return ez / (1.0 + ez)


def compute_dmochowski_profit_bias_decomposition(
    f_home_win: float,
    b_home_loss: float,
    b_home_win: float,
    vig_phi: float = 10.0 / 11.0,
) -> Dict[str, Any]:
    """
    2609.06739v1 Equations (4)-(10) & Proposition 1 (Anatomy of the Book's Margin):
      Under symmetric payout multiplier phi (e.g. -110 -> phi = 100/110 = 10/11):
        Fbar_m(s) = Pr(M > s) = f_home_win
        F_m(s)    = Pr(M < s) = 1 - f_home_win
        b_h(s)    = F_m * b_{h,L} + Fbar_m * b_{h,W}
        delta(s)  = b_{h,L} - b_{h,W}
        theta(s)  = F_m - 0.5  (book shading when home priced at 50/50 spread)
        lambda(s) = b_h - 0.5  (public lean toward home)
        Q(s)      = F_m * b_{h,L} + Fbar_m * (1 - b_{h,W})
                  = 0.5 + 2 * theta * lambda + 2 * F_m * Fbar_m * delta
        E[pi(s)]  = (1 + phi) * Q(s) - phi
                  = (1 - phi)/2 + 2*(1 + phi)*(theta*lambda + F_m*Fbar_m*delta).
    """
    for name, v in (
        ("f_home_win", f_home_win),
        ("b_home_loss", b_home_loss),
        ("b_home_win", b_home_win),
    ):
        vf = float(v)
        if not math.isfinite(vf) or vf < 0.0 or vf > 1.0:
            raise ValueError(f"{name} must lie in [0, 1]")
    phi = float(vig_phi)
    if not math.isfinite(phi) or phi <= 0.0 or phi > 1.0:
        raise ValueError("vig_phi must lie in (0, 1]")

    fbar_m = float(f_home_win)
    f_m = 1.0 - fbar_m
    bh_l = float(b_home_loss)
    bh_w = float(b_home_win)

    b_h = f_m * bh_l + fbar_m * bh_w
    delta = bh_l - bh_w
    theta = f_m - 0.5
    lam = b_h - 0.5

    q_direct = f_m * bh_l + fbar_m * (1.0 - bh_w)
    e_pi_direct = (1.0 + phi) * q_direct - phi

    hold_component = (1.0 - phi) / 2.0
    shading_lean_component = 2.0 * (1.0 + phi) * theta * lam
    outcome_cov_component = 2.0 * (1.0 + phi) * f_m * fbar_m * delta
    e_pi_decomposed = hold_component + shading_lean_component + outcome_cov_component

    return {
        "arxiv_id": "2609.06739v1",
        "vig_phi": phi,
        "fbar_home_win": fbar_m,
        "f_home_loss": f_m,
        "b_h_unconditional": b_h,
        "delta_outcome_cov": delta,
        "theta_shading": theta,
        "lambda_public_lean": lam,
        "losing_handle_q": q_direct,
        "expected_profit": e_pi_direct,
        "hold_component": hold_component,
        "shading_lean_component": shading_lean_component,
        "outcome_cov_component": outcome_cov_component,
        "identity_abs_error": abs(e_pi_direct - e_pi_decomposed),
    }


def evaluate_kalshi_tte_and_parlay_overpricing(
    raw_prob: float,
    tte_hours: float,
    leg_count: int = 1,
    platt_a: float = 1.0,
    platt_b: float = 0.0,
    base_parlay_delta: float = 0.08,
    leg_growth: float = 1.35,
) -> Dict[str, Any]:
    """
    2607.14430v1 (Moshrefi):
      1. Condition prediction-market price calibration on time-to-expiry (TTE) via Platt logit fit:
           p_cal = sigmoid(platt_a * logit(p_raw) + platt_b)
         with heightened near-expiry Prelec/step distortion flagged when tte_hours <= (10/60).
      2. Model systematic cross-game parlay markup via:
           delta_k = min(0.95, base_parlay_delta * leg_growth ** (leg_count - 2))
           C_hat(p) = p_cal - delta_k * p_cal * (1 - p_cal)
         quarantining parlays with leg_count >= 2 whose overpricing drag >= 0.02.
    """
    p_raw = float(raw_prob)
    if not math.isfinite(p_raw) or p_raw <= 0.0 or p_raw >= 1.0:
        raise ValueError("raw_prob must lie strictly inside (0, 1)")
    tte = float(tte_hours)
    if not math.isfinite(tte) or tte < 0.0:
        raise ValueError("tte_hours must be non-negative")
    if leg_count < 1:
        raise ValueError("leg_count must be >= 1")
    if not (math.isfinite(platt_a) and math.isfinite(platt_b)) or platt_a <= 0.0:
        raise ValueError("platt_a must be positive finite and platt_b finite")
    if base_parlay_delta < 0.0 or leg_growth < 1.0:
        raise ValueError("base_parlay_delta must be >= 0 and leg_growth >= 1.0")

    p_cal = _sigmoid(float(platt_a) * _logit(p_raw) + float(platt_b))
    near_expiry_regime = bool(tte <= (10.0 / 60.0))

    if leg_count >= 2:
        delta_k = min(0.95, float(base_parlay_delta) * (float(leg_growth) ** (int(leg_count) - 2)))
        c_hat = max(1e-9, p_cal - delta_k * p_cal * (1.0 - p_cal))
    else:
        delta_k = 0.0
        c_hat = p_cal

    drag = max(0.0, p_cal - c_hat)
    auto_quarantine = bool(leg_count >= 2 and drag >= 0.02)

    return {
        "arxiv_id": "2607.14430v1",
        "raw_prob": p_raw,
        "calibrated_prob": float(p_cal),
        "tte_hours": tte,
        "near_expiry_prelec_warning": near_expiry_regime,
        "leg_count": int(leg_count),
        "delta_parlay": float(delta_k),
        "corrected_parlay_prob": float(c_hat),
        "parlay_overpricing_drag": float(drag),
        "auto_quarantine_parlay": auto_quarantine,
    }


def leap_tempered_likelihood_aggregation(
    prior_prob: float,
    log_likelihood_ratios: Sequence[float],
    temperature: float = 1.0,
) -> Dict[str, Any]:
    """
    2609.01337v1 (LEAP):
      Closed-form tempered Bayesian log-odds fusion:
        logit(p_post) = logit(p_prior) + sum_i (llr_i / T)
      plus exact per-item Leave-One-Out (LOO) attribution deltas:
        delta_i = p_post - p_loo_i.
    """
    p0 = float(prior_prob)
    if not math.isfinite(p0) or p0 <= 0.0 or p0 >= 1.0:
        raise ValueError("prior_prob must lie strictly inside (0, 1)")
    temp = float(temperature)
    if not math.isfinite(temp) or temp <= 0.0:
        raise ValueError("temperature must be positive and finite")

    llrs = [float(x) for x in log_likelihood_ratios]
    if not all(math.isfinite(x) for x in llrs):
        raise ValueError("All log_likelihood_ratios must be finite")

    prior_logit = _logit(p0)
    scaled_sum = sum(x / temp for x in llrs)
    post_logit = prior_logit + scaled_sum
    p_post = _sigmoid(post_logit)

    loo_probs: List[float] = []
    loo_deltas: List[float] = []
    for x in llrs:
        loo_logit = post_logit - (x / temp)
        p_loo = _sigmoid(loo_logit)
        loo_probs.append(float(p_loo))
        loo_deltas.append(float(p_post - p_loo))

    return {
        "arxiv_id": "2609.01337v1",
        "prior_prob": p0,
        "temperature": temp,
        "posterior_log_odds": float(post_logit),
        "posterior_prob": float(p_post),
        "loo_probs": loo_probs,
        "loo_deltas": loo_deltas,
    }
