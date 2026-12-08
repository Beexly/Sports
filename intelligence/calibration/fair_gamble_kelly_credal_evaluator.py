#!/usr/bin/env python3
"""Fair-Gamble Calibration/Regret, Beuoy Sequential Kelly Consensus, Credal Abstention & Compendium Bridge.

Integrates previously missing, unwired, or orphaned mathematical kernels from the
35-entry GSE bibliography and Master Data Compendium without duplicating existing
helpers:
  1. Derr & Williamson (2025/2026, arXiv:2401.14483v4): Fair-gamble calibration vs
     Brier swap-regret polar duality certificate and clairvoyance zero-profit invariant.
  2. Michael Beuoy (2026, arXiv:2602.09982v1): Win-share-adjusted Kelly equilibrium
     market-clearing consensus probability mp = sum(p_i*b_i) / (1 - sum(p_i*w_i)),
     exact binary/state-space portfolio rebalancing, and real-time mark-to-market
     Bayesian credibility tracking before settlement.
  3. McIver, Avalos & Nayak (2025, arXiv:2503.21790v1): Anti-symmetric
     difference-standardized logistic matchup odds and Spearman rank correlation.
  4. Xie & Muppidi (2026, arXiv:2609.07617v1): Conjugate empirical-Bayes
     progress-adaptive shrinkage p_hat = (n * r_live + kappa * pi_prior) / (n + kappa).
  5. Wang et al. (2026, arXiv:2607.18084v2): WorldCupArena multi-task Brier,
     RPS, and close-scoreline evaluator.
  6. Lohr et al. (2025, arXiv:2505.22332v2), Singh et al. (2025, arXiv:2503.16395v4),
     and Galaxy Sports Edge Master Data Compendium (galaxy-sports-edge-2026):
     Reuses credal interval ambiguity gating and causal Week >= 11 matchup priors.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Mapping, Optional, Sequence

import numpy as np

from intelligence.calibration.gse_master_compendium_2026_loader import (
    get_week11_plus_compendium_matchup_context,
)
from intelligence.models.wave_ab_credal_aggregation_coherence_and_scoring import (
    compute_relative_likelihood_credal_set,
    score_imprecise_credal_forecast,
)

BIB35_ARXIV_IDS: tuple[str, ...] = (
    "2609.07617v1",
    "2408.08331v1",
    "2503.21790v1",
    "2307.13807v1",
    "2602.09982v1",
    "2606.24171v1",
    "2401.14483v4",
    "2607.18084v2",
    "2107.08827v1",
    "1602.08754v2",
    "2112.07002v1",
    "2111.02874v1",
    "2307.02188v5",
    "2511.17535v1",
    "2111.02859v3",
    "2211.02417v3",
    "2009.01206v1",
    "2409.09884v1",
    "2501.00933v1",
    "2508.14065v1",
    "1604.01455v3",
    "2604.13796v1",
    "2411.11012v1",
    "1601.04203v2",
    "2412.19215v1",
    "2309.15253v2",
    "2505.22332v2",
    "2503.16395v4",
    "2501.05873v1",
    "2610.28480v3",
    "2604.01491v2",
    "2406.17220v2",
    "2603.17866v3",
    "2303.05774v1",
)


def evaluate_fair_gamble_regret_and_calibration(
    probs: Sequence[float] | np.ndarray,
    outcomes: Sequence[float] | np.ndarray,
    n_bins: int = 5,
    max_swap_regret: float = 0.05,
) -> Dict[str, Any]:
    """Audit Derr & Williamson (2401.14483v4) calibration-vs-swap-regret fair gamble equivalence.

    Computes restricted fair-gamble realized capital across equal-mass probability bins:
      - Mean-calibration L1 gamble capital: sum_b (|B_b| / N) * |mean(y_b - p_b)|
      - Mean-calibration L2 gamble capital: sum_b (|B_b| / N) * (mean(y_b - p_b))^2
      - Brier bin swap-regret capital:      BS(p, y) - BS(p_bin_recal, y)
    By Corollary 25 & Proposition 38/Corollary 43, within each bin, Brier swap-regret
    and squared mean-calibration gamble capital coincide up to within-bin variance
    reduction and both vanish identically for clairvoyant forecasts (p == y).
    """
    p = np.asarray(probs, dtype=np.float64).ravel()
    y = np.asarray(outcomes, dtype=np.float64).ravel()
    if p.size == 0 or p.shape != y.shape:
        raise ValueError("probs and outcomes must be non-empty arrays of identical length")
    if not (np.all(np.isfinite(p)) and np.all(np.isfinite(y))):
        raise ValueError("probs and outcomes must be finite")
    if np.any((p < 0.0) | (p > 1.0)) or np.any((y < 0.0) | (y > 1.0)):
        raise ValueError("probs and outcomes must lie in [0, 1]")

    n = int(p.size)
    bins = max(1, min(int(n_bins), n))
    rounded_levels = np.round(p, 9)
    unique_levels = np.unique(rounded_levels)
    if unique_levels.size <= bins:
        bin_splits = [np.flatnonzero(rounded_levels == lvl) for lvl in unique_levels]
    else:
        order = np.argsort(p, kind="mergesort")
        bin_splits = list(np.array_split(order, bins))

    brier_raw = float(np.mean((y - p) ** 2))
    l1_cap = 0.0
    l2_cap = 0.0
    worst_bin_exploit = 0.0
    p_swap = p.copy()

    for idxs in bin_splits:
        if idxs.size == 0:
            continue
        p_b = p[idxs]
        y_b = y[idxs]
        diff = float(np.mean(y_b - p_b))
        weight = float(idxs.size) / float(n)
        l1_cap += weight * abs(diff)
        l2_cap += weight * (diff ** 2)
        worst_bin_exploit = max(worst_bin_exploit, abs(diff))
        p_swap[idxs] = float(np.mean(y_b))

    # Bin-constant Brier reduction decomposes exact mean-bin shift vs within-bin dispersion:
    # sum_{i in B} ((y_i - p_i)^2 - (y_i - ybar)^2) / n
    #   = sum_b (|B|/n)*(ybar - pbar)^2 - sum_b (1/n)*sum_{i in B} (p_i - pbar)^2 + ...
    brier_after_swap = float(np.mean((y - p_swap) ** 2))
    swap_regret_brier = float(brier_raw - brier_after_swap)

    # Fair-gamble variance residual term (pure constant shift of predicted bin mean):
    p_shift = p.copy()
    for idxs in bin_splits:
        if idxs.size == 0:
            continue
        p_shift[idxs] = p[idxs] + float(np.mean(y[idxs] - p[idxs]))
    exact_swap_l2_duality = float(brier_raw - float(np.mean((y - p_shift) ** 2)))

    clairvoyant = bool(np.allclose(p, y, atol=1e-12))
    return {
        "n_samples": n,
        "n_bins": bins,
        "brier_score": round(brier_raw, 6),
        "calibration_gamble_l1": round(l1_cap, 6),
        "calibration_gamble_l2": round(l2_cap, 6),
        "swap_regret_brier_capital": round(swap_regret_brier, 6),
        "shift_swap_l2_duality_gap": round(abs(exact_swap_l2_duality - l2_cap), 12),
        "worst_bin_exploit": round(worst_bin_exploit, 6),
        "clairvoyant_zero_profit": clairvoyant and abs(l1_cap) <= 1e-12 and abs(swap_regret_brier) <= 1e-12,
        "certificate_passed": bool(l2_cap <= float(max_swap_regret)),
    }


def evaluate_beuoy_bayesian_kelly_consensus(
    model_probs_seq: Sequence[Sequence[float]] | np.ndarray,
    initial_bankrolls: Optional[Sequence[float]] = None,
    settled_outcome: Optional[int] = None,
    model_names: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """Run Beuoy (2602.09982v1) sequential Kelly betting market-clearing consensus.

    Implements Formulas (1), (2), and (3) for T update steps across M competing binary
    forecasters:
      - Market-clearing probability: mp_t = sum_i(p_{i,t} * b_i) / (1 - sum_i(p_{i,t} * w_i))
      - Pre-settlement mark-to-market Bayesian credibility: c_{i,t} = b_i + mp_t * w_i
      - Equilibrium rebalance (Appendix A.3 Eq. 3):
          b'_i = ((1 - p_{i,t}) / (1 - mp_t)) * c_{i,t}
          w'_i = c_{i,t} * (p_{i,t} - mp_t) / (mp_t * (1 - mp_t))
    Preserves unit wealth conservation sum_i(b_i) = 1.0 and sum_i(w_i) = 0.0 identically.
    """
    P = np.asarray(model_probs_seq, dtype=np.float64)
    if P.ndim == 1:
        P = P[np.newaxis, :]
    if P.ndim != 2 or P.shape[0] < 1 or P.shape[1] < 2:
        raise ValueError("model_probs_seq must have shape (T >= 1, M >= 2)")
    if not np.all(np.isfinite(P)):
        raise ValueError("model_probs_seq contains non-finite values")
    P = np.clip(P, 1e-4, 1.0 - 1e-4)

    n_steps, m_models = P.shape
    if initial_bankrolls is None:
        b = np.full(m_models, 1.0 / float(m_models), dtype=np.float64)
    else:
        b = np.asarray(initial_bankrolls, dtype=np.float64).ravel()
        if b.shape != (m_models,) or np.any(b <= 0.0):
            raise ValueError("initial_bankrolls must match model count and be strictly positive")
        b = b / float(np.sum(b))

    w = np.zeros(m_models, dtype=np.float64)
    names = list(model_names) if model_names is not None else [f"model_{i}" for i in range(m_models)]
    if len(names) != m_models:
        raise ValueError("model_names length must match model count")

    history: List[Dict[str, Any]] = []
    for t in range(n_steps):
        p_t = P[t]
        denom = float(1.0 - np.dot(p_t, w))
        if denom <= 1e-9:
            denom = 1e-9
        mp = float(np.clip(np.dot(p_t, b) / denom, 1e-4, 1.0 - 1e-4))
        credibility = np.maximum(1e-9, b + mp * w)
        credibility = credibility / float(np.sum(credibility))

        b_next = ((1.0 - p_t) / (1.0 - mp)) * credibility
        w_next = credibility * (p_t - mp) / (mp * (1.0 - mp))
        history.append(
            {
                "step": t + 1,
                "market_consensus_prob": round(mp, 6),
                "credibility_weights": {names[i]: round(float(credibility[i]), 6) for i in range(m_models)},
                "cash_bankrolls": {names[i]: round(float(b_next[i]), 6) for i in range(m_models)},
                "win_shares": {names[i]: round(float(w_next[i]), 6) for i in range(m_models)},
            }
        )
        b, w = b_next, w_next

    result: Dict[str, Any] = {
        "final_market_consensus_prob": history[-1]["market_consensus_prob"],
        "pre_settlement_credibility": history[-1]["credibility_weights"],
        "final_cash_bankrolls": history[-1]["cash_bankrolls"],
        "final_win_shares": history[-1]["win_shares"],
        "bankroll_sum": round(float(np.sum(b)), 9),
        "win_share_sum": round(float(np.sum(w)), 9),
        "steps": history,
    }
    if settled_outcome is not None:
        if settled_outcome not in (0, 1):
            raise ValueError("settled_outcome must be 0 or 1")
        settled_wealth = b + (w if settled_outcome == 1 else 0.0)
        result["settled_outcome"] = int(settled_outcome)
        result["post_settlement_weights"] = {
            names[i]: round(float(settled_wealth[i]), 6) for i in range(m_models)
        }
        result["post_settlement_wealth_sum"] = round(float(np.sum(settled_wealth)), 9)
    return result


def score_mciver_tournament_matchup_and_bracket(
    team_a_features: Sequence[float] | np.ndarray,
    team_b_features: Sequence[float] | np.ndarray,
    beta_weights: Sequence[float] | np.ndarray,
    intercept: float = 0.0,
    actual_ranks: Optional[Sequence[float]] = None,
    predicted_ranks: Optional[Sequence[float]] = None,
) -> Dict[str, Any]:
    """Implement McIver, Avalos & Nayak (2503.21790v1) anti-symmetric tournament log-odds & Spearman rho."""
    xa = np.asarray(team_a_features, dtype=np.float64).ravel()
    xb = np.asarray(team_b_features, dtype=np.float64).ravel()
    beta = np.asarray(beta_weights, dtype=np.float64).ravel()
    if xa.size == 0 or xa.shape != xb.shape or xa.shape != beta.shape:
        raise ValueError("team_a_features, team_b_features, and beta_weights must match and be non-empty")

    diff = xa - xb
    eta_a = float(intercept) + float(np.dot(beta, diff))
    eta_b = float(intercept) - float(np.dot(beta, diff))
    p_a = 1.0 / (1.0 + math.exp(-float(np.clip(eta_a, -30.0, 30.0))))
    p_b_zero_intercept = 1.0 / (1.0 + math.exp(-float(np.clip(eta_b - float(intercept), -30.0, 30.0))))

    out: Dict[str, Any] = {
        "linear_predictor_eta": round(eta_a, 6),
        "p_team_a_win": round(p_a, 6),
        "p_team_b_symmetric": round(1.0 - p_a, 6) if abs(float(intercept)) < 1e-12 else round(p_b_zero_intercept, 6),
    }

    if actual_ranks is not None and predicted_ranks is not None:
        r_act = np.asarray(actual_ranks, dtype=np.float64).ravel()
        r_pred = np.asarray(predicted_ranks, dtype=np.float64).ravel()
        n = int(r_act.size)
        if n < 2 or r_act.shape != r_pred.shape:
            raise ValueError("actual_ranks and predicted_ranks must match with length >= 2")
        d2 = float(np.sum((r_pred - r_act) ** 2))
        rho = 1.0 - (6.0 * d2) / float(n * (n ** 2 - 1))
        out["spearman_bracket_rho"] = round(rho, 6)
    return out


def compute_trace_conjugate_shrinkage(
    live_successes: float,
    live_trials: float,
    prior_prob: float,
    kappa: float = 160.0,
) -> Dict[str, float]:
    """Xie & Muppidi (2609.07617v1) Eq. 14-15 Bayesian conjugate live-vs-prior shrinkage."""
    n = max(0.0, float(live_trials))
    k = max(1e-6, float(kappa))
    pi0 = float(np.clip(prior_prob, 1e-4, 1.0 - 1e-4))
    r_live = float(np.clip(live_successes / n, 0.0, 1.0)) if n > 0.0 else pi0
    p_hat = float(np.clip((n * r_live + k * pi0) / (n + k), 1e-4, 1.0 - 1e-4))
    return {
        "live_rate": round(r_live, 6),
        "prior_prob": round(pi0, 6),
        "live_weight": round(n / (n + k), 6),
        "prior_weight": round(k / (n + k), 6),
        "shrunk_prob": round(p_hat, 6),
    }


def evaluate_worldcuparena_multi_task_forecast(
    p_3way: Sequence[float] | np.ndarray,
    outcome_3way: int,
    pred_home: int,
    pred_away: int,
    actual_home: int,
    actual_away: int,
) -> Dict[str, Any]:
    """Wang et al. (2607.18084v2) WorldCupArena 3-way Brier, RPS, exact-score, and closeness reward."""
    p = np.asarray(p_3way, dtype=np.float64).ravel()
    if p.shape != (3,) or np.any(p < 0.0) or float(np.sum(p)) <= 0.0:
        raise ValueError("p_3way must be a non-negative 3-simplex vector [p_home, p_draw, p_away]")
    p = p / float(np.sum(p))
    if outcome_3way not in (0, 1, 2):
        raise ValueError("outcome_3way must be 0 (home), 1 (draw), or 2 (away)")

    y_vec = np.zeros(3, dtype=np.float64)
    y_vec[int(outcome_3way)] = 1.0
    three_way_brier = float(np.mean((p - y_vec) ** 2))
    cdf_p = np.cumsum(p)[:2]
    cdf_y = np.cumsum(y_vec)[:2]
    rps = float(0.5 * np.sum((cdf_p - cdf_y) ** 2))

    exact_score = (int(pred_home) == int(actual_home)) and (int(pred_away) == int(actual_away))
    goal_l1 = abs(int(pred_home) - int(actual_home)) + abs(int(pred_away) - int(actual_away))
    scoreline_closeness = float(math.exp(-0.5 * goal_l1))
    return {
        "three_way_brier": round(three_way_brier, 6),
        "ranked_probability_score": round(rps, 6),
        "exact_score_hit": bool(exact_score),
        "scoreline_closeness": round(scoreline_closeness, 6),
    }


def evaluate_credal_ambiguity_and_compendium_gate(
    family_probs: Sequence[float] | np.ndarray,
    breakeven_prob: float,
    team: str = "",
    opp_team: str = "",
    target_week: int = 11,
    position: str = "QB",
    stat_family: str = "passing_yards",
    is_home: bool = True,
    alpha_cut: float = 0.50,
    pseudo_n: float = 45.0,
) -> Dict[str, Any]:
    """Unify Lohr (2505.22332v2) credal ambiguity gate, Singh (2503.16395v4) interval score,
    and Galaxy Sports Edge Master Data Compendium (galaxy-sports-edge-2026) causal context."""
    cred = compute_relative_likelihood_credal_set(
        family_probs=family_probs,
        pseudo_n=pseudo_n,
        alpha_cut=alpha_cut,
    )
    be = float(np.clip(breakeven_prob, 1e-4, 1.0 - 1e-4))
    straddles_breakeven = bool(cred["credal_lower"] < be)

    imprecise_savage = score_imprecise_credal_forecast(
        cred["credal_lower"],
        cred["credal_upper"],
        y_true=1.0 if float(cred["p_ml"]) >= be else 0.0,
    )

    comp_ctx: Dict[str, Any] = {"causal_eligible": False, "matchup_mult": 1.0, "logit_adj": 0.0}
    if str(team).strip() and str(opp_team).strip():
        comp_ctx = get_week11_plus_compendium_matchup_context(
            team=team,
            opp_team=opp_team,
            position=position,
            stat_family=stat_family,
            target_week=target_week,
            is_home=is_home,
        )

    return {
        **cred,
        "breakeven_prob": round(be, 6),
        "credal_straddles_breakeven": straddles_breakeven,
        "approved_by_credal_gate": not straddles_breakeven,
        "imprecise_savage_utility": round(imprecise_savage, 6),
        "compendium_context": comp_ctx,
    }
