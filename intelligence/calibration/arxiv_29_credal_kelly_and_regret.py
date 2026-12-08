"""Credal Uncertainty, Imprecise Proper Scoring, Fair-Gamble Regret & Adaptive Kelly Kernels.

Compiled cleanly under INGEST-AND-LEARN from peer-reviewed and 2026 arXiv literature:
  - arXiv:2602.09982 (Beuoy 2026): Iterative Kelly Betting as Bayesian Model Evaluation
    & Multinomial Perron-Frobenius Eigenvector Credibility.
  - arXiv:2505.22332v2 (Lohr, Hofman, Mohr, Hullermeier 2025): Credal Prediction
    based on Relative Likelihood alpha-cuts C_alpha = {h : L(h)/L(h_ML) >= alpha}.
  - arXiv:2503.16395v4 (Singh, Chau, Muandet 2025, UAI Oral): Truthful Elicitation
    of Imprecise Forecasts via Beta-Randomized Tailored Aggregation Scoring.
  - arXiv:2401.14483v4 (Derr & Williamson 2026): Evaluation Metrics as Averaged Outcomes
    of Fair Gambles (calibration gamble vs refinement/regret loss decomposition).
  - arXiv:2107.08827 (Uhrin et al. 2021) & arXiv:2307.13807 (Velez Jimenez et al. 2023):
    Adaptive Drawdown & Epistemic-Uncertainty-Damped Fractional Kelly Portfolio Sizing.
"""
from __future__ import annotations

import math
from typing import Any, Dict, Optional, Sequence, Union

import numpy as np


def beuoy_iterative_kelly_credibility_path(
    prob_matrix: Union[Sequence[Sequence[float]], np.ndarray],
    initial_bankrolls: Optional[Union[Sequence[float], np.ndarray]] = None,
    settled_outcome: Optional[int] = None,
) -> Dict[str, Any]:
    """Run Beuoy (arXiv:2602.09982) Steps 1-6 multi-round Kelly contest across M forecasters.

    At each update step t, market-clearing probability m_t clears net aggregate demand:
        m_t = sum_j(p_{t,j} * b_j) / (1 - sum_j(p_{t,j} * w_j))
    and each forecaster's marked-to-market real-time Bayesian credibility is c_{t,j} = b_j + m_t * w_j.
    """
    probs = np.asarray(prob_matrix, dtype=np.float64)
    if probs.ndim != 2 or probs.shape[0] < 1 or probs.shape[1] < 2:
        raise ValueError("prob_matrix must have shape (T, M) with T >= 1 and M >= 2")
    if not np.all(np.isfinite(probs)) or np.any(probs <= 0.0) or np.any(probs >= 1.0):
        raise ValueError("prob_matrix entries must be finite and strictly inside (0, 1)")

    n_steps, n_models = probs.shape
    if initial_bankrolls is None:
        bankrolls = np.full(n_models, 1.0 / float(n_models), dtype=np.float64)
    else:
        b_arr = np.asarray(initial_bankrolls, dtype=np.float64)
        if b_arr.shape != (n_models,) or not np.all(np.isfinite(b_arr)) or np.any(b_arr < 0.0):
            raise ValueError("initial_bankrolls must be non-negative and match M")
        total_b = float(np.sum(b_arr))
        if total_b <= 0.0:
            raise ValueError("initial_bankrolls must sum to a positive total")
        bankrolls = b_arr / total_b

    if settled_outcome is not None and (isinstance(settled_outcome, bool) or settled_outcome not in (0, 1)):
        raise ValueError(f"settled_outcome must be None, 0, or 1; got {settled_outcome!r}")

    win_shares = np.zeros(n_models, dtype=np.float64)
    market_probs: list[float] = []
    cred_traj = np.empty((n_steps, n_models), dtype=np.float64)
    bet_hist = np.empty((n_steps, n_models), dtype=np.float64)

    for t in range(n_steps):
        p_t = probs[t]
        denom = 1.0 - float(np.dot(p_t, win_shares))
        if abs(denom) <= 1e-12:
            raise ValueError(f"Degenerate market-clearing denominator at step {t}: {denom}")
        m_raw = float(np.dot(p_t, bankrolls)) / denom
        m_t = min(max(m_raw, 1e-9), 1.0 - 1e-9)

        # Real-time marked-to-market credibility equals bankroll + E_m[win_shares]
        cred_t = bankrolls + m_t * win_shares
        cred_traj[t] = cred_t
        market_probs.append(m_t)

        # Position-aware Kelly wager (Eq. 1 * b_j): bet_j = p*b - (m/(1-m))*(1-p)*(b+w)
        odds_ratio = m_t / (1.0 - m_t)
        bets_t = p_t * bankrolls - odds_ratio * (1.0 - p_t) * (bankrolls + win_shares)
        bet_hist[t] = bets_t

        bankrolls = bankrolls - bets_t
        win_shares = win_shares + bets_t / m_t

    final_cred = bankrolls + market_probs[-1] * win_shares
    result: Dict[str, Any] = {
        "n_steps": int(n_steps),
        "n_models": int(n_models),
        "market_clearing_probs": market_probs,
        "credibility_trajectory": cred_traj.tolist(),
        "bet_history": bet_hist.tolist(),
        "final_credibilities": final_cred.tolist(),
        "final_bankrolls": bankrolls.tolist(),
        "final_win_shares": win_shares.tolist(),
        "bankroll_conservation_err": float(abs(float(np.sum(bankrolls)) - 1.0)),
        "win_share_zero_sum_err": float(abs(float(np.sum(win_shares)))),
    }
    if settled_outcome is not None:
        settled = bankrolls + float(settled_outcome) * win_shares
        result["settled_outcome"] = int(settled_outcome)
        result["settled_bankrolls"] = settled.tolist()
    return result


def beuoy_multinomial_eigenvector_credibility(
    prob_matrix_k_by_m: Union[Sequence[Sequence[float]], np.ndarray],
    portfolio_k_by_m: Union[Sequence[Sequence[float]], np.ndarray],
    max_iter: int = 5000,
    tol: float = 1e-12,
) -> Dict[str, Any]:
    """Compute Perron-Frobenius credibility c and clearing probs m = P @ c for K outcomes.

    Enforces left-stochastic self-evaluating operator S = W^T P (Beuoy Eq. 4-5) so S c = c
    with sum_j c_j = 1.
    """
    p_mat = np.asarray(prob_matrix_k_by_m, dtype=np.float64)
    w_mat = np.asarray(portfolio_k_by_m, dtype=np.float64)
    if p_mat.ndim != 2 or w_mat.shape != p_mat.shape:
        raise ValueError("prob_matrix_k_by_m and portfolio_k_by_m must share shape (K, M)")
    k_outcomes, m_models = p_mat.shape
    if k_outcomes < 2 or m_models < 2:
        raise ValueError("Must have at least K >= 2 outcomes and M >= 2 models")
    if not np.all(np.isfinite(p_mat)) or np.any(p_mat < 0.0) or not np.all(np.isfinite(w_mat)) or np.any(w_mat < 0.0):
        raise ValueError("Probabilities and portfolio weights must be finite and non-negative")

    col_sums = np.sum(p_mat, axis=0)
    if np.any(np.abs(col_sums - 1.0) > 1e-6):
        raise ValueError("Each column of prob_matrix_k_by_m must lie on the K-simplex")
    row_sums = np.sum(w_mat, axis=1)
    if np.any(row_sums <= 0.0):
        raise ValueError("Every outcome row of portfolio_k_by_m must have positive total allocation")
    w_norm = w_mat / row_sums[:, np.newaxis]

    self_eval = w_norm.T @ p_mat  # Left-stochastic M x M matrix (columns sum to 1)
    c = np.full(m_models, 1.0 / float(m_models), dtype=np.float64)
    residual = math.inf
    iters_used = 0
    for it in range(1, max_iter + 1):
        c_next = self_eval @ c
        c_next_sum = float(np.sum(c_next))
        if c_next_sum > 0.0:
            c_next = c_next / c_next_sum
        residual = float(np.max(np.abs(c_next - c)))
        c = c_next
        iters_used = it
        if residual <= tol:
            break

    # Verify eigenvector fixed point residual directly
    eigen_res = float(np.max(np.abs(self_eval @ c - c)))
    m_vec = p_mat @ c
    m_vec = m_vec / float(np.sum(m_vec))

    return {
        "k_outcomes": int(k_outcomes),
        "m_models": int(m_models),
        "credibility": c.tolist(),
        "market_clearing_probs": m_vec.tolist(),
        "iterations": int(iters_used),
        "eigen_residual_linf": eigen_res,
    }


def lohr_relative_likelihood_credal_set(
    candidate_log_likelihoods: Union[Sequence[float], np.ndarray],
    candidate_probs: Union[Sequence[float], Sequence[Sequence[float]], np.ndarray],
    alpha: float = 0.15,
) -> Dict[str, Any]:
    """Construct Lohr et al. (arXiv:2505.22332) alpha-cut credal prediction envelope.

    Selects C_alpha = {h_m : exp(l_m - max_j l_j) >= alpha} and computes lower/upper
    credible probability envelopes [p_low, p_high] plus MLE prediction p_mle.
    """
    alpha_f = float(alpha)
    if not math.isfinite(alpha_f) or not (0.0 < alpha_f <= 1.0):
        raise ValueError(f"alpha must lie in (0, 1], got {alpha}")

    ll = np.asarray(candidate_log_likelihoods, dtype=np.float64)
    if ll.ndim != 1 or len(ll) < 1 or not np.all(np.isfinite(ll)):
        raise ValueError("candidate_log_likelihoods must be a non-empty finite 1D sequence")
    n_models = len(ll)

    p_arr = np.asarray(candidate_probs, dtype=np.float64)
    was_1d = p_arr.ndim == 1
    if was_1d:
        p_arr = p_arr[:, np.newaxis]
    if p_arr.ndim != 2 or p_arr.shape[0] != n_models:
        raise ValueError(f"candidate_probs must have shape (M,) or (M, N) matching M={n_models}")
    if not np.all(np.isfinite(p_arr)) or np.any(p_arr < 0.0) or np.any(p_arr > 1.0):
        raise ValueError("candidate_probs must lie inside [0, 1]")

    max_ll = float(np.max(ll))
    mle_idx = int(np.argmax(ll))
    rel_lik = np.exp(ll - max_ll)
    active_mask = rel_lik >= alpha_f
    selected_indices = np.flatnonzero(active_mask)

    selected_probs = p_arr[active_mask]
    p_low_arr = np.min(selected_probs, axis=0)
    p_high_arr = np.max(selected_probs, axis=0)
    p_mle_arr = p_arr[mle_idx]
    width_arr = p_high_arr - p_low_arr

    return {
        "alpha": alpha_f,
        "mle_index": mle_idx,
        "relative_likelihoods": rel_lik.tolist(),
        "selected_model_indices": [int(i) for i in selected_indices],
        "active_count": int(len(selected_indices)),
        "p_low": float(p_low_arr[0]) if was_1d else p_low_arr.tolist(),
        "p_high": float(p_high_arr[0]) if was_1d else p_high_arr.tolist(),
        "p_mle": float(p_mle_arr[0]) if was_1d else p_mle_arr.tolist(),
        "epistemic_width": float(width_arr[0]) if was_1d else width_arr.tolist(),
    }


def singh_randomized_imprecise_brier_score(
    p_low: Union[Sequence[float], np.ndarray],
    p_high: Union[Sequence[float], np.ndarray],
    outcomes: Union[Sequence[float], Sequence[int], np.ndarray],
    beta_a: float = 1.0,
    beta_b: float = 1.0,
    pessimistic_breakeven: Optional[float] = None,
) -> Dict[str, Any]:
    """Compute Singh et al. (UAI 2025 Oral, arXiv:2503.16395) Beta-randomized imprecise Brier.

    When an imprecise interval forecast [p_low, p_high] is aggregated via lambda ~ Beta(a, b)
    for p(lambda) = (1 - lambda)*p_low + lambda*p_high, exact expected Brier decomposes into:
        E[(p(lambda) - y)^2] = (p_bar - y)^2 + (p_high - p_low)^2 * Var(lambda).
    """
    lo = np.asarray(p_low, dtype=np.float64)
    hi = np.asarray(p_high, dtype=np.float64)
    y = np.asarray(outcomes, dtype=np.float64)
    if lo.ndim != 1 or hi.shape != lo.shape or y.shape != lo.shape or len(lo) < 1:
        raise ValueError("p_low, p_high, and outcomes must be non-empty 1D vectors of identical length")
    if not np.all(np.isfinite(lo)) or not np.all(np.isfinite(hi)) or not np.all(np.isfinite(y)):
        raise ValueError("Non-finite values encountered in imprecise Brier inputs")
    if np.any(lo < 0.0) or np.any(hi > 1.0) or np.any(lo > hi + 1e-12):
        raise ValueError("Interval forecasts must satisfy 0 <= p_low <= p_high <= 1")
    if not np.all((y == 0.0) | (y == 1.0)):
        raise ValueError("outcomes must be strictly binary 0/1")

    a = float(beta_a)
    b = float(beta_b)
    if not math.isfinite(a) or not math.isfinite(b) or a <= 0.0 or b <= 0.0:
        raise ValueError("beta_a and beta_b must be positive finite numbers")

    ab = a + b
    mu_lam = a / ab
    var_lam = (a * b) / (ab * ab * (ab + 1.0))

    widths = np.maximum(0.0, hi - lo)
    p_bar = (1.0 - mu_lam) * lo + mu_lam * hi
    epistemic_pen = (widths ** 2) * var_lam
    per_obs = (p_bar - y) ** 2 + epistemic_pen

    out: Dict[str, Any] = {
        "n": int(len(lo)),
        "beta_a": a,
        "beta_b": b,
        "mean_lambda": mu_lam,
        "var_lambda": var_lam,
        "imprecise_brier": float(np.mean(per_obs)),
        "midpoint_brier_component": float(np.mean((p_bar - y) ** 2)),
        "epistemic_penalty_component": float(np.mean(epistemic_pen)),
        "mean_interval_width": float(np.mean(widths)),
    }
    if pessimistic_breakeven is not None:
        be = float(pessimistic_breakeven)
        mask = lo > be
        out["pessimistic_breakeven"] = be
        out["pessimistic_approved_mask"] = [bool(v) for v in mask]
        out["pessimistic_approved_count"] = int(np.sum(mask))
    return out


def derr_williamson_fair_gamble_decomposition(
    probs: Union[Sequence[float], np.ndarray],
    outcomes: Union[Sequence[float], Sequence[int], np.ndarray],
    n_bins: int = 10,
) -> Dict[str, Any]:
    """Compute Derr & Williamson (arXiv:2401.14483v4) calibration-gamble vs refinement regret."""
    p = np.asarray(probs, dtype=np.float64)
    y = np.asarray(outcomes, dtype=np.float64)
    if p.ndim != 1 or y.shape != p.shape or len(p) < 1:
        raise ValueError("probs and outcomes must be non-empty 1D sequences of equal length")
    if not np.all(np.isfinite(p)) or not np.all(np.isfinite(y)):
        raise ValueError("Non-finite values in probs or outcomes")
    if np.any(p < 0.0) or np.any(p > 1.0) or not np.all((y == 0.0) | (y == 1.0)):
        raise ValueError("probs must lie in [0, 1] and outcomes in {0, 1}")
    if int(n_bins) < 2:
        raise ValueError("n_bins must be >= 2")

    n_total = len(p)
    total_brier = float(np.mean((p - y) ** 2))
    edges = np.linspace(0.0, 1.0, int(n_bins) + 1)

    cal_loss = 0.0
    ref_loss = 0.0
    max_edge = 0.0
    non_empty = 0

    for b_idx in range(int(n_bins)):
        lo_e, hi_e = edges[b_idx], edges[b_idx + 1]
        if b_idx == int(n_bins) - 1:
            mask = (p >= lo_e) & (p <= hi_e)
        else:
            mask = (p >= lo_e) & (p < hi_e)
        cnt = int(np.sum(mask))
        if cnt == 0:
            continue
        non_empty += 1
        w = float(cnt) / float(n_total)
        p_bar = float(np.mean(p[mask]))
        y_bar = float(np.mean(y[mask]))
        cal_loss += w * ((p_bar - y_bar) ** 2)
        ref_loss += w * (y_bar * (1.0 - y_bar))
        max_edge = max(max_edge, abs(y_bar - p_bar))

    return {
        "n": int(n_total),
        "n_bins": int(n_bins),
        "non_empty_bins": int(non_empty),
        "total_brier": total_brier,
        "calibration_gamble_loss": float(cal_loss),
        "refinement_regret_loss": float(ref_loss),
        "max_bin_fair_gamble_edge": float(max_edge),
    }


def uhrin_adaptive_drawdown_fractional_kelly(
    p_win: float,
    decimal_odds: float,
    current_bankroll: float,
    peak_bankroll: float,
    epistemic_width: float = 0.0,
    base_fraction: float = 0.25,
    max_drawdown_cutoff: float = 0.25,
    max_stake: float = 0.03,
) -> Dict[str, Any]:
    """Compute drawdown- and epistemic-width-damped fractional Kelly stake (Uhrin et al. 2021)."""
    p = float(p_win)
    dec = float(decimal_odds)
    b_cur = float(current_bankroll)
    b_pk = float(peak_bankroll)
    width = float(epistemic_width)
    if not (0.0 <= p <= 1.0) or not math.isfinite(dec) or dec <= 1.0:
        raise ValueError("p_win must lie in [0, 1] and decimal_odds must be > 1.0")
    if b_pk <= 0.0 or b_cur < 0.0:
        raise ValueError("peak_bankroll must be > 0 and current_bankroll >= 0")

    b_profit = dec - 1.0
    full_kelly = max(0.0, (p * b_profit - (1.0 - p)) / b_profit)
    drawdown = max(0.0, 1.0 - (b_cur / b_pk))
    dd_cut = max(1e-9, float(max_drawdown_cutoff))
    dd_dampener = max(0.0, 1.0 - (drawdown / dd_cut))
    epistemic_dampener = max(0.0, min(1.0, 1.0 - max(0.0, width)))

    raw_adaptive = float(base_fraction) * dd_dampener * epistemic_dampener * full_kelly
    stake = min(float(max_stake), max(0.0, raw_adaptive))
    return {
        "full_kelly": round(full_kelly, 6),
        "drawdown": round(drawdown, 6),
        "drawdown_dampener": round(dd_dampener, 6),
        "epistemic_dampener": round(epistemic_dampener, 6),
        "recommended_stake_fraction": round(stake, 6),
        "drawdown_halted": dd_dampener <= 0.0,
    }


__all__ = [
    "beuoy_iterative_kelly_credibility_path",
    "beuoy_multinomial_eigenvector_credibility",
    "derr_williamson_fair_gamble_decomposition",
    "lohr_relative_likelihood_credal_set",
    "singh_randomized_imprecise_brier_score",
    "uhrin_adaptive_drawdown_fractional_kelly",
]
