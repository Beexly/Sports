"""Simultaneous Correlated Portfolio Kelly Criterion Optimizer.

Maximizes exact entropic world expected log-wealth across a joint K-bet payoff matrix
for simultaneous correlated game lines, props, derivatives, and SGPs:

    max_f  sum_w  pi_w * ln(1 + R[w, :] @ f)

subject to per-bet exposure caps, total game exposure budget, and long-only simplex
feasibility, using SciPy SLSQP with exact analytic gradient plus 1/4-Kelly scaling.
"""
from __future__ import annotations

from typing import Any, Sequence

import numpy as np
from scipy.optimize import minimize


def _single_bet_full_kelly(returns_col: np.ndarray, weights: np.ndarray, max_f: float) -> float:
    """Solve single-asset expected log-wealth maximizer capped at `max_f`."""
    r = np.asarray(returns_col, dtype=np.float64)
    w = np.asarray(weights, dtype=np.float64)
    if float(np.sum(w * r)) <= 0.0:
        return 0.0

    def _neg_u(f_arr: np.ndarray) -> tuple[float, np.ndarray]:
        f = float(f_arr[0])
        wealth = np.maximum(1e-6, 1.0 + f * r)
        val = -float(np.sum(w * np.log(wealth)))
        grad = -float(np.sum(w * (r / wealth)))
        return val, np.array([grad], dtype=np.float64)

    res = minimize(
        _neg_u,
        x0=np.array([min(0.05, max_f * 0.25)], dtype=np.float64),
        method="L-BFGS-B",
        jac=True,
        bounds=[(0.0, max_f)],
    )
    return float(max(0.0, res.x[0])) if res.success else 0.0


def optimize_correlated_portfolio_kelly(
    payoff_matrix: np.ndarray,
    world_weights: np.ndarray,
    *,
    kelly_fraction: float = 0.25,
    max_single_bet: float = 0.03,
    max_total_game_exposure: float = 0.10,
    bet_labels: Sequence[str] | None = None,
) -> dict[str, Any]:
    """Compute exact simultaneous multivariate Kelly allocation across correlated bets.

    `payoff_matrix`: shape `(N_worlds, K)` where entry `(w, k)` equals
      `decimal_odds_k - 1.0` when leg `k` wins in world `w`, `0.0` on push, `-1.0` on loss.
    Returns portfolio metrics plus per-bet comparison between naive independent Kelly
    and correlation-adjusted simultaneous Kelly (`1 unit = 1% bankroll`).
    """
    R = np.asarray(payoff_matrix, dtype=np.float64)
    w = np.asarray(world_weights, dtype=np.float64)
    if R.ndim != 2:
        raise ValueError(f"Expected 2D payoff matrix, got shape {R.shape}")
    n_worlds, k_bets = R.shape
    w = w / max(1e-12, float(np.sum(w)))
    kf = float(np.clip(kelly_fraction, 0.05, 1.0))
    labels = list(bet_labels) if bet_labels is not None else [f"bet_{i}" for i in range(k_bets)]

    if k_bets == 0 or n_worlds == 0:
        return {
            "schema": "gse_correlated_portfolio_kelly_v1",
            "kelly_fraction": kf,
            "bet_count": 0,
            "allocations": [],
            "total_exposure_pct": 0.0,
            "total_units": 0.0,
            "expected_roi_pct": 0.0,
            "expected_log_growth": 0.0,
            "prob_profitable_night": 0.0,
            "var_5pct_units": 0.0,
            "correlation_matrix": [],
        }

    # Bound full-Kelly decision variables so scaling by `kf` hits desired fractional caps cleanly
    ub_single_full = max(1e-4, float(max_single_bet) / kf)
    ub_total_full = min(0.95, float(max_total_game_exposure) / kf)

    indep_scaled = np.array(
        [
            min(max_single_bet, _single_bet_full_kelly(R[:, j], w, ub_single_full) * kf)
            for j in range(k_bets)
        ],
        dtype=np.float64,
    )

    def _neg_portfolio_log_wealth(f_vec: np.ndarray) -> tuple[float, np.ndarray]:
        linear = 1.0 + R @ f_vec
        safe = np.maximum(1e-6, linear)
        val = -float(np.sum(w * np.log(safe)))
        if np.any(linear <= 1e-6):
            deficit = np.maximum(0.0, 1e-6 - linear)
            val += 1e4 * float(np.sum(w * (deficit**2)))
        grad = -((R.T * (w / safe)).sum(axis=1))
        return val, grad

    ev_per_col = w @ R
    x0 = np.where(ev_per_col > 0.0, min(0.02, ub_total_full / max(1, k_bets)), 0.0)
    bounds = [(0.0, ub_single_full if ev_per_col[j] > 0.0 else 0.0) for j in range(k_bets)]
    constraints = ({"type": "ineq", "fun": lambda f: ub_total_full - float(np.sum(f))},)

    res = minimize(
        _neg_portfolio_log_wealth,
        x0=x0,
        method="SLSQP",
        jac=True,
        bounds=bounds,
        constraints=constraints,
        options={"maxiter": 400, "ftol": 1e-10},
    )
    f_full = np.maximum(0.0, res.x) if res.success else x0
    f_scaled = np.minimum(max_single_bet, f_full * kf)
    tot_scaled = float(np.sum(f_scaled))
    if tot_scaled > max_total_game_exposure and tot_scaled > 1e-12:
        f_scaled *= float(max_total_game_exposure) / tot_scaled

    # World-by-world net portfolio return (as bankroll fraction and units where 1u = 1% bankroll)
    port_ret = R @ f_scaled
    port_units = port_ret * 100.0
    order = np.argsort(port_units)
    cdf = np.cumsum(w[order])
    var_5 = float(np.interp(0.05, cdf, port_units[order]))
    prob_prof = float(np.sum(w[port_ret > 0.0]))
    exp_ret = float(np.sum(w * port_ret))
    exp_roi = (exp_ret / max(1e-12, float(np.sum(f_scaled)))) * 100.0 if float(np.sum(f_scaled)) > 0 else 0.0
    exp_log_g = float(np.sum(w * np.log(np.maximum(1e-6, 1.0 + port_ret))))

    # Weighted empirical correlation matrix across bet payoffs
    means = w @ R
    centered = R - means
    cov = (centered.T * w) @ centered
    stds = np.sqrt(np.maximum(1e-12, np.diag(cov)))
    corr = cov / np.outer(stds, stds)
    corr = np.clip(corr, -1.0, 1.0)

    allocs: list[dict[str, Any]] = []
    for j in range(k_bets):
        corr_u = round(float(f_scaled[j] * 100.0), 3)
        indep_u = round(float(indep_scaled[j] * 100.0), 3)
        allocs.append(
            {
                "label": labels[j],
                "ev_pct": round(float(ev_per_col[j] * 100.0), 2),
                "uncorrelated_units": indep_u,
                "correlated_units": corr_u,
                "correlation_haircut_pct": round(
                    ((indep_u - corr_u) / max(1e-6, indep_u)) * 100.0 if indep_u > 0 else 0.0,
                    1,
                ),
            }
        )

    return {
        "schema": "gse_correlated_portfolio_kelly_v1",
        "solver_converged": bool(res.success),
        "kelly_fraction": kf,
        "max_single_bet_units": round(max_single_bet * 100.0, 2),
        "max_total_game_units": round(max_total_game_exposure * 100.0, 2),
        "bet_count": k_bets,
        "active_bet_count": int(sum(1 for a in allocs if a["correlated_units"] > 0.0)),
        "total_exposure_pct": round(float(np.sum(f_scaled) * 100.0), 3),
        "total_units": round(float(np.sum(f_scaled) * 100.0), 3),
        "uncorrelated_sum_units": round(float(np.sum(indep_scaled) * 100.0), 3),
        "expected_profit_units": round(exp_ret * 100.0, 4),
        "expected_roi_pct": round(exp_roi, 2),
        "expected_log_growth_bp": round(exp_log_g * 10000.0, 3),
        "prob_profitable_night": round(prob_prof, 4),
        "var_5pct_units": round(var_5, 3),
        "allocations": allocs,
        "correlation_matrix": [[round(float(corr[i, j]), 3) for j in range(k_bets)] for i in range(k_bets)],
    }
