"""Wave V mathematical kernels extracted clean-room from OSF 9szk6 ('Goal-line Algorithms')
and vetted quantitative Google Drive sports/statistics/optimal-transport books.

All 8 kernels are pure deterministic, vectorized NumPy/Python math with strict 7-bit ASCII
compliance and zero external binary unpickling.
"""
from __future__ import annotations

from typing import Dict, Sequence
import math
import numpy as np


def compute_synthetic_hold(
    side_a_decimal_odds: Sequence[float],
    side_b_decimal_odds: Sequence[float],
) -> Dict[str, float]:
    """Ed Miller ('The Logic of Sports Betting'): compute true synthetic market hold
    from the sharpest best-available odds across books on each side of a two-way market.

    Synthetic overround = 1 / best_odds_a + 1 / best_odds_b.
    Synthetic hold = (overround - 1.0) / overround (can be negative -> arbitrage / +EV).
    """
    best_a = max((float(x) for x in side_a_decimal_odds if float(x) > 1.0), default=0.0)
    best_b = max((float(x) for x in side_b_decimal_odds if float(x) > 1.0), default=0.0)
    if best_a <= 1.0 or best_b <= 1.0:
        return {
            "best_odds_a": best_a,
            "best_odds_b": best_b,
            "synthetic_overround": 1.0,
            "synthetic_hold": 0.0,
            "fair_prob_a": 0.5,
            "fair_prob_b": 0.5,
            "is_synthetic_arb": 0.0,
        }
    imp_a = 1.0 / best_a
    imp_b = 1.0 / best_b
    overround = imp_a + imp_b
    hold = (overround - 1.0) / max(overround, 1e-12)
    return {
        "best_odds_a": float(best_a),
        "best_odds_b": float(best_b),
        "synthetic_overround": float(overround),
        "synthetic_hold": float(hold),
        "fair_prob_a": float(imp_a / overround),
        "fair_prob_b": float(imp_b / overround),
        "is_synthetic_arb": 1.0 if overround < 1.0 else 0.0,
    }


def compute_sgp_correlation_multiplier(
    leg_probs: Sequence[float],
    pairwise_corr: np.ndarray | Sequence[Sequence[float]],
    n_draws: int = 8000,
    seed: int = 20261123,
) -> Dict[str, float]:
    """SGP Gaussian-copula joint probability vs naive independence product (Miller / Severini).

    Detects sportsbook SGP over-pricing vs true positive/negative joint dependence.
    """
    probs = np.clip(np.asarray(leg_probs, dtype=np.float64), 1e-4, 1.0 - 1e-4)
    k = int(probs.size)
    if k == 0:
        return {"independent_prob": 0.0, "correlated_prob": 0.0, "correlation_multiplier": 1.0}
    indep_prob = float(np.prod(probs))
    if k == 1:
        return {
            "independent_prob": indep_prob,
            "correlated_prob": indep_prob,
            "correlation_multiplier": 1.0,
        }

    corr = np.asarray(pairwise_corr, dtype=np.float64)
    if corr.shape != (k, k):
        raise ValueError(f"Expected pairwise_corr shape {(k, k)}, got {corr.shape}")
    corr = 0.5 * (corr + corr.T)
    np.fill_diagonal(corr, 1.0)
    eigvals, eigvecs = np.linalg.eigh(corr)
    eigvals = np.maximum(eigvals, 1e-6)
    psd_corr = (eigvecs * eigvals) @ eigvecs.T
    d = np.sqrt(np.diag(psd_corr))
    psd_corr = psd_corr / np.outer(d, d)

    thresholds = np.array([_norm_ppf(float(p)) for p in probs], dtype=np.float64)
    rng = np.random.default_rng(int(seed))
    chol = np.linalg.cholesky(psd_corr)
    z = rng.standard_normal(size=(int(max(500, n_draws)), k)) @ chol.T
    joint_hits = np.all(z <= thresholds[None, :], axis=1)
    corr_prob = float(np.mean(joint_hits))
    mult = corr_prob / max(indep_prob, 1e-9)
    return {
        "independent_prob": float(indep_prob),
        "correlated_prob": float(corr_prob),
        "correlation_multiplier": float(mult),
    }


def _norm_ppf(p: float) -> float:
    """Pure-Python Acklam inverse standard normal CDF (accurate to ~1.15e-9)."""
    p = min(max(float(p), 1e-12), 1.0 - 1e-12)
    a = (
        -3.969683028665376e01,
        2.209460984245205e02,
        -2.759285104469687e02,
        1.383577518672690e02,
        -3.066479806614716e01,
        2.506628277459239e00,
    )
    b = (
        -5.447609879822406e01,
        1.615858368580409e02,
        -1.556989798598866e02,
        6.680131188771972e01,
        -1.328068155288572e01,
    )
    c = (
        -7.784894002430293e-03,
        -3.223964580411365e-01,
        -2.400758277161838e00,
        -2.549732539343734e00,
        4.374664141464968e00,
        2.938163982698783e00,
    )
    d = (
        7.784695709041462e-03,
        3.224671290700398e-01,
        2.445134137142996e00,
        3.754408661907416e00,
    )
    plow = 0.02425
    phigh = 1.0 - plow
    if p < plow:
        q = math.sqrt(-2.0 * math.log(p))
        return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / (
            (((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1.0
        )
    if p > phigh:
        q = math.sqrt(-2.0 * math.log(1.0 - p))
        return -(((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / (
            (((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1.0
        )
    q = p - 0.5
    r = q * q
    return (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q / (
        ((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1.0
    )


def compute_2026_dynamic_kickoff_ep_delta(
    kickoff_outcome: str,
    landing_zone_return_avg_ydline: float = 29.5,
    wind_mph: float = 6.0,
) -> Dict[str, float]:
    """2026 NFL Rulebook Dynamic Kickoff field-position and Expected Points delta.

    - End-zone touchback places ball at own 35-yard line.
    - Short of landing zone / OOB places ball at own 40-yard line.
    - Landing-zone touchback places ball at own 20-yard line.
    - Live return adjusts slightly for crosswind stall/muff risk.
    """
    outcome = kickoff_outcome.strip().lower()
    wind_adj = max(-1.5, min(1.5, (float(wind_mph) - 10.0) * 0.08))
    if outcome in ("endzone_touchback", "touchback_endzone", "tb_35"):
        start_own_yd = 35.0
    elif outcome in ("short_of_landing_zone", "oob_kick", "penalty_40"):
        start_own_yd = 40.0
    elif outcome in ("landing_zone_touchback", "tb_20"):
        start_own_yd = 20.0
    else:
        start_own_yd = float(np.clip(landing_zone_return_avg_ydline - wind_adj, 15.0, 45.0))

    baseline_own_yd = 25.0
    ep_delta = (start_own_yd - baseline_own_yd) * 0.056
    return {
        "expected_start_own_yd": float(start_own_yd),
        "ep_vs_legacy_25_baseline": float(ep_delta),
    }


def compute_ten_second_runoff_clock_impact(
    seconds_remaining: float,
    offense_timeouts: int,
    defense_timeouts: int,
    is_inside_two_minutes: bool = True,
    foul_by_offense_or_injury: bool = True,
) -> Dict[str, float]:
    """2026 NFL Rulebook Article 4/5 10-second clock runoff impact near 2:00 / end of half."""
    rem = max(0.0, float(seconds_remaining))
    off_to = max(0, int(offense_timeouts))
    def_to = max(0, int(defense_timeouts))
    if not is_inside_two_minutes or not foul_by_offense_or_injury:
        return {
            "runoff_triggered": 0.0,
            "seconds_lost": 0.0,
            "post_runoff_seconds": rem,
            "ends_half_immediately": 0.0,
            "timeout_spared": 0.0,
            "defense_timeouts_remaining": float(def_to),
        }
    if rem <= 10.0 and off_to == 0:
        return {
            "runoff_triggered": 1.0,
            "seconds_lost": rem,
            "post_runoff_seconds": 0.0,
            "ends_half_immediately": 1.0,
            "timeout_spared": 0.0,
            "defense_timeouts_remaining": float(def_to),
        }
    if off_to > 0 and rem <= 24.0:
        return {
            "runoff_triggered": 1.0,
            "seconds_lost": 0.0,
            "post_runoff_seconds": rem,
            "ends_half_immediately": 0.0,
            "timeout_spared": 1.0,
            "defense_timeouts_remaining": float(def_to),
        }
    post = max(0.0, rem - 10.0)
    return {
        "runoff_triggered": 1.0,
        "seconds_lost": 10.0,
        "post_runoff_seconds": float(post),
        "ends_half_immediately": 1.0 if post == 0.0 else 0.0,
        "timeout_spared": 0.0,
        "defense_timeouts_remaining": float(def_to),
    }


def solve_2x2_playcalling_nash_equilibrium(
    payoff_matrix_row: np.ndarray | Sequence[Sequence[float]],
) -> Dict[str, float]:
    """2x2 zero-sum mixed-strategy Nash equilibrium for Run vs Pass vs Box vs Pass Shell
    (Bob Carroll 'Hidden Game of Football' / Game Theory 'GT_book.pdf').
    """
    m = np.asarray(payoff_matrix_row, dtype=np.float64)
    if m.shape != (2, 2):
        raise ValueError(f"Expected 2x2 payoff matrix, got {m.shape}")

    a, b = float(m[0, 0]), float(m[0, 1])
    c, d = float(m[1, 0]), float(m[1, 1])

    row_mins = np.min(m, axis=1)
    col_maxs = np.max(m, axis=0)
    maximin = float(np.max(row_mins))
    minimax = float(np.min(col_maxs))
    if abs(maximin - minimax) <= 1e-12:
        i_star = int(np.argmax(row_mins))
        p_run = 1.0 if i_star == 0 else 0.0
        j_star = int(np.argmin(col_maxs))
        q_box = 1.0 if j_star == 0 else 0.0
        val = maximin
    else:
        denom = a - b - c + d
        if abs(denom) < 1e-12:
            p_run, q_box = 0.5, 0.5
        else:
            p_run = float(np.clip((d - c) / denom, 0.0, 1.0))
            q_box = float(np.clip((d - b) / denom, 0.0, 1.0))
        val = float(
            p_run * q_box * a
            + p_run * (1.0 - q_box) * b
            + (1.0 - p_run) * q_box * c
            + (1.0 - p_run) * (1.0 - q_box) * d
        )

    return {
        "off_run_prob": float(p_run),
        "off_pass_prob": float(1.0 - p_run),
        "def_box_prob": float(q_box),
        "def_pass_shell_prob": float(1.0 - q_box),
        "equilibrium_epa": float(val),
    }


def _logsumexp_rows(mat: np.ndarray) -> np.ndarray:
    row_max = np.max(mat, axis=1, keepdims=True)
    return row_max[:, 0] + np.log(np.sum(np.exp(mat - row_max), axis=1))


def log_domain_sinkhorn_ot(
    cost_matrix: np.ndarray | Sequence[Sequence[float]],
    source_weights: Sequence[float],
    target_weights: Sequence[float],
    reg: float = 0.1,
    n_iters: int = 120,
) -> Dict[str, object]:
    """Numerically stable log-domain Sinkhorn-Knopp Optimal Transport plan
    ('6085_Accelerating_Sinkhorn_alg.pdf' / 'Sinkhorn_rate.pdf').
    """
    C = np.asarray(cost_matrix, dtype=np.float64)
    n, m = C.shape
    a = np.asarray(source_weights, dtype=np.float64)
    b = np.asarray(target_weights, dtype=np.float64)
    a = np.maximum(a, 1e-12)
    b = np.maximum(b, 1e-12)
    a /= np.sum(a)
    b /= np.sum(b)

    eps = max(float(reg), 1e-4)
    K_log = -C / eps
    f = np.zeros(n, dtype=np.float64)
    g = np.zeros(m, dtype=np.float64)
    log_a = np.log(a)
    log_b = np.log(b)

    for _ in range(int(max(10, n_iters))):
        f = log_a - _logsumexp_rows(K_log + g[None, :])
        g = log_b - _logsumexp_rows((K_log + f[:, None]).T)

    log_P = f[:, None] + K_log + g[None, :]
    log_P = np.minimum(log_P, 0.0)
    P = np.exp(log_P)
    transport_cost = float(np.sum(P * C))
    marg_err = float(np.max(np.abs(P.sum(axis=1) - a)) + np.max(np.abs(P.sum(axis=0) - b)))
    return {
        "plan": P,
        "transport_cost": transport_cost,
        "marginal_l1_error": marg_err,
    }


def compute_low_score_state_flip_volatility(
    home_goal_rate: float,
    away_goal_rate: float,
) -> Dict[str, float]:
    """OSF 9szk6 ('Goal-line Algorithms', Anderson & Sally 2013 / Madsen 2025):
    Quantifies draw / single-event state-flip variance in low-event scoring games.
    """
    lam_h = max(float(home_goal_rate), 0.05)
    lam_a = max(float(away_goal_rate), 0.05)
    max_g = 12
    g = np.arange(max_g + 1, dtype=np.float64)
    fact = np.array([math.factorial(int(k)) for k in g], dtype=np.float64)
    p_h = np.exp(-lam_h) * (lam_h ** g) / fact
    p_a = np.exp(-lam_a) * (lam_a ** g) / fact
    p_h /= np.sum(p_h)
    p_a /= np.sum(p_a)
    joint = np.outer(p_h, p_a)

    p_home_win = float(np.sum(np.tril(joint, k=-1)))
    p_draw = float(np.sum(np.diag(joint)))
    p_away_win = float(np.sum(np.triu(joint, k=1)))
    p_within_1 = p_draw + float(np.sum(np.diag(joint, k=-1))) + float(np.sum(np.diag(joint, k=1)))
    total_rate = lam_h + lam_a
    state_flip_vol = float(p_within_1 / math.sqrt(max(total_rate, 0.5)))
    return {
        "p_home_win": p_home_win,
        "p_draw": p_draw,
        "p_away_win": p_away_win,
        "p_within_one_score": float(p_within_1),
        "state_flip_volatility": state_flip_vol,
    }


def compute_narrative_overreaction_shrinkage(
    model_prob: float,
    market_fair_prob: float,
    recency_sample_games: int,
    hype_dispersion_z: float = 0.0,
) -> Dict[str, float]:
    """OSF 9szk6 ('Goal-line Algorithms', Anderson & Sally / Madsen) + GSE Doctrine:
    Shrinks post-hoc storytelling / small-sample recency extremes toward market fair anchor.
    """
    p_mod = min(max(float(model_prob), 1e-4), 1.0 - 1e-4)
    p_mkt = min(max(float(market_fair_prob), 1e-4), 1.0 - 1e-4)
    n_g = max(1, int(recency_sample_games))
    hype_pen = max(0.0, abs(float(hype_dispersion_z)) - 1.0) * 2.0
    k_prior = 8.0 + hype_pen
    w_model = n_g / (n_g + k_prior)
    logit_mod = math.log(p_mod / (1.0 - p_mod))
    logit_mkt = math.log(p_mkt / (1.0 - p_mkt))
    shrunk_logit = w_model * logit_mod + (1.0 - w_model) * logit_mkt
    shrunk_prob = 1.0 / (1.0 + math.exp(-shrunk_logit))
    return {
        "model_weight": float(w_model),
        "market_anchor_weight": float(1.0 - w_model),
        "shrunk_prob": float(shrunk_prob),
        "delta_from_market": float(shrunk_prob - p_mkt),
    }


__all__ = [
    "compute_synthetic_hold",
    "compute_sgp_correlation_multiplier",
    "compute_2026_dynamic_kickoff_ep_delta",
    "compute_ten_second_runoff_clock_impact",
    "solve_2x2_playcalling_nash_equilibrium",
    "log_domain_sinkhorn_ot",
    "compute_low_score_state_flip_volatility",
    "compute_narrative_overreaction_shrinkage",
]
