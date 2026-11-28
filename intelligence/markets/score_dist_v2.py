"""Deterministic Multi-Sport Score-Distribution & Time-Weighted GLM Rating Engine (v2).

Drop-in Path:
    intelligence/markets/score_dist_v2.py

Implements pure-Python + NumPy + SciPy zero-network score-distribution primitives:
1. Strictly leakage-free time-weighted L2-regularized Poisson GLM team ratings
   with optional NHL xG / SOG denoising and diagonal-Hessian parameter SEs.
2. NHL two-stage Regulation (NB2 + Dixon-Coles) + exact Game-End Transition Operator
   (OT deterministic tie-break, 1-goal and 2-goal ENG / trailer-tie transitions)
   with goalie GSAx clamping and whole-number conditional push math.
3. NFL / NCAAF empirical key-number margin/total distributions (Stern SD + key boosts).
4. NBA pace + close-game late-foul & OT tail margin/total distribution (Stern/Winston SD).
5. MLB NB2 convolution + extra-innings tie-break + conditional push totals.
6. Exact Murphy Brier decomposition (binned Brier == reliability - resolution + uncertainty)
   plus purged OOF logit-temperature calibration wrapper reusing
   ``intelligence.calibration.oof_logit_temp_calibration``.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import math
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np
from scipy.optimize import minimize

from intelligence.calibration.oof_logit_temp_calibration import (
    LogitTempCalibrator,
    generate_purged_oof_calibrated_probs,
)
from intelligence.markets.nb2_prop_pricing_and_steam_detector import nb2_pmf


_SQRT2 = math.sqrt(2.0)

# Empirical key-number probability multipliers for football margins |m|
_FOOTBALL_KEY_BOOSTS: Dict[str, Dict[int, float]] = {
    "NFL": {3: 2.80, 7: 2.00, 6: 1.35, 10: 1.50, 14: 1.35},
    "NCAAF": {3: 2.20, 7: 1.75, 6: 1.25, 10: 1.35, 14: 1.25},
}

_FOOTBALL_STERN_SD: Dict[str, float] = {
    "NFL": 13.6,
    "NCAAF": 15.8,
}


def _norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / _SQRT2))


def _sigmoid(x: float) -> float:
    if x >= 0.0:
        z = math.exp(-min(500.0, x))
        return 1.0 / (1.0 + z)
    z = math.exp(max(-500.0, x))
    return z / (1.0 + z)


def _parse_iso_date(date_iso: str) -> date:
    return date.fromisoformat(str(date_iso).strip()[:10])


@dataclass(frozen=True)
class GameResult:
    """Single completed game record used for causal GLM team rating estimation."""

    game_id: str
    date_iso: str
    sport: str
    home: str
    away: str
    home_score: float
    away_score: float
    home_sog: Optional[float] = None
    away_sog: Optional[float] = None
    home_xg: Optional[float] = None
    away_xg: Optional[float] = None
    went_ot: Optional[bool] = None


@dataclass(frozen=True)
class TeamRatingSnapshot:
    """Point-in-time causal GLM attack/defense snapshot with diagonal-Hessian SEs."""

    mu_0: float
    home_adv: float
    attack: Dict[str, float]
    defense: Dict[str, float]
    team_param_se: Dict[str, float]
    n_games: int
    as_of_date: str
    half_life_days: float
    ridge_lambda: float

    def expected_rates(self, home: str, away: str) -> Tuple[float, float, float]:
        """Return (lam_home, lam_away, sigma_param) for a home vs away matchup."""
        att_h = float(self.attack.get(home, 0.0))
        def_h = float(self.defense.get(home, 0.0))
        att_a = float(self.attack.get(away, 0.0))
        def_a = float(self.defense.get(away, 0.0))

        eta_h = float(np.clip(self.mu_0 + self.home_adv + att_h - def_a, -10.0, 10.0))
        eta_a = float(np.clip(self.mu_0 + att_a - def_h, -10.0, 10.0))
        lam_home = math.exp(eta_h)
        lam_away = math.exp(eta_a)

        default_se = 1.0 / math.sqrt(max(1e-6, float(self.ridge_lambda)))
        se_h = float(self.team_param_se.get(home, default_se))
        se_a = float(self.team_param_se.get(away, default_se))
        sigma_param = math.sqrt((lam_home * se_h) ** 2 + (lam_away * se_a) ** 2)
        return lam_home, lam_away, sigma_param


def fit_weighted_glm_ratings(
    games: Sequence[GameResult],
    as_of_date: str,
    half_life_days: float = 35.0,
    ridge_lambda: float = 6.0,
    sog_blend_weight: float = 0.0,
) -> TeamRatingSnapshot:
    """Fit time-weighted L2-regularized log-linear Poisson GLM strictly on date_iso < as_of_date."""
    if half_life_days <= 0.0 or not math.isfinite(half_life_days):
        raise ValueError(f"half_life_days must be positive and finite, got {half_life_days!r}.")
    if ridge_lambda <= 0.0 or not math.isfinite(ridge_lambda):
        raise ValueError(f"ridge_lambda must be positive and finite, got {ridge_lambda!r}.")
    if not (0.0 <= sog_blend_weight <= 1.0):
        raise ValueError(f"sog_blend_weight must lie in [0.0, 1.0], got {sog_blend_weight!r}.")

    as_of_dt = _parse_iso_date(as_of_date)

    # Strict causal filter: only games strictly before as_of_date
    causal_games: List[Tuple[date, GameResult]] = []
    for g in games:
        g_dt = _parse_iso_date(g.date_iso)
        if g_dt < as_of_dt:
            causal_games.append((g_dt, g))

    causal_games.sort(key=lambda item: (item[0], item[1].game_id, item[1].home, item[1].away))

    if not causal_games:
        return TeamRatingSnapshot(
            mu_0=0.0,
            home_adv=0.0,
            attack={},
            defense={},
            team_param_se={},
            n_games=0,
            as_of_date=as_of_dt.isoformat(),
            half_life_days=float(half_life_days),
            ridge_lambda=float(ridge_lambda),
        )

    teams = sorted({g.home for _, g in causal_games} | {g.away for _, g in causal_games})
    team_to_idx = {t: idx for idx, t in enumerate(teams)}
    n_teams = len(teams)
    n_games = len(causal_games)

    home_idx = np.empty(n_games, dtype=np.int64)
    away_idx = np.empty(n_games, dtype=np.int64)
    weights = np.empty(n_games, dtype=np.float64)
    raw_y_h = np.empty(n_games, dtype=np.float64)
    raw_y_a = np.empty(n_games, dtype=np.float64)

    for idx, (g_dt, g) in enumerate(causal_games):
        home_idx[idx] = team_to_idx[g.home]
        away_idx[idx] = team_to_idx[g.away]
        age_days = float((as_of_dt - g_dt).days)
        weights[idx] = 2.0 ** (-age_days / float(half_life_days))
        raw_y_h[idx] = max(0.0, float(g.home_score))
        raw_y_a[idx] = max(0.0, float(g.away_score))

    # Optional denoising blend using xG or SOG * league shooting percentage
    if sog_blend_weight > 0.0:
        w_goal_sum = 0.0
        w_sog_sum = 0.0
        for idx, (_, g) in enumerate(causal_games):
            w_i = weights[idx]
            if g.home_sog is not None and g.home_sog > 0.0:
                w_goal_sum += w_i * raw_y_h[idx]
                w_sog_sum += w_i * float(g.home_sog)
            if g.away_sog is not None and g.away_sog > 0.0:
                w_goal_sum += w_i * raw_y_a[idx]
                w_sog_sum += w_i * float(g.away_sog)
        league_sh_pct = (w_goal_sum / w_sog_sum) if w_sog_sum > 0.0 else 0.10

        y_h = np.empty(n_games, dtype=np.float64)
        y_a = np.empty(n_games, dtype=np.float64)
        w_b = float(sog_blend_weight)
        for idx, (_, g) in enumerate(causal_games):
            if g.home_xg is not None and math.isfinite(float(g.home_xg)):
                proxy_h = max(0.0, float(g.home_xg))
                y_h[idx] = (1.0 - w_b) * raw_y_h[idx] + w_b * proxy_h
            elif g.home_sog is not None and math.isfinite(float(g.home_sog)):
                proxy_h = max(0.0, float(g.home_sog)) * league_sh_pct
                y_h[idx] = (1.0 - w_b) * raw_y_h[idx] + w_b * proxy_h
            else:
                y_h[idx] = raw_y_h[idx]

            if g.away_xg is not None and math.isfinite(float(g.away_xg)):
                proxy_a = max(0.0, float(g.away_xg))
                y_a[idx] = (1.0 - w_b) * raw_y_a[idx] + w_b * proxy_a
            elif g.away_sog is not None and math.isfinite(float(g.away_sog)):
                proxy_a = max(0.0, float(g.away_sog)) * league_sh_pct
                y_a[idx] = (1.0 - w_b) * raw_y_a[idx] + w_b * proxy_a
            else:
                y_a[idx] = raw_y_a[idx]
    else:
        y_h = raw_y_h
        y_a = raw_y_a

    mean_score = float(np.average(np.concatenate([y_h, y_a]), weights=np.concatenate([weights, weights])))
    mu_0_init = math.log(max(0.1, mean_score))

    x0 = np.zeros(2 + 2 * n_teams, dtype=np.float64)
    x0[0] = mu_0_init

    lam_r = float(ridge_lambda)

    def _obj_and_grad(theta: np.ndarray) -> Tuple[float, np.ndarray]:
        mu_0 = float(theta[0])
        home_adv = float(theta[1])
        att = theta[2 : 2 + n_teams]
        dfn = theta[2 + n_teams :]

        eta_h = np.clip(mu_0 + home_adv + att[home_idx] - dfn[away_idx], -15.0, 15.0)
        eta_a = np.clip(mu_0 + att[away_idx] - dfn[home_idx], -15.0, 15.0)

        mu_h = np.exp(eta_h)
        mu_a = np.exp(eta_a)

        nll = float(np.sum(weights * ((mu_h - y_h * eta_h) + (mu_a - y_a * eta_a))))
        ridge = 0.5 * lam_r * float(np.sum(att * att) + np.sum(dfn * dfn))

        res_h = weights * (mu_h - y_h)
        res_a = weights * (mu_a - y_a)

        grad = np.zeros_like(theta)
        grad[0] = float(np.sum(res_h) + np.sum(res_a))
        grad[1] = float(np.sum(res_h))

        grad_att = lam_r * att
        np.add.at(grad_att, home_idx, res_h)
        np.add.at(grad_att, away_idx, res_a)

        grad_def = lam_r * dfn
        np.add.at(grad_def, away_idx, -res_h)
        np.add.at(grad_def, home_idx, -res_a)

        grad[2 : 2 + n_teams] = grad_att
        grad[2 + n_teams :] = grad_def
        return nll + ridge, grad

    bounds = [(-6.0, 6.0), (-3.0, 3.0)] + [(-4.0, 4.0)] * (2 * n_teams)
    opt = minimize(
        _obj_and_grad,
        x0=x0,
        method="L-BFGS-B",
        jac=True,
        bounds=bounds,
        options={"ftol": 1e-12, "gtol": 1e-10, "maxiter": 800},
    )

    mu_0_fit = float(opt.x[0])
    home_adv_fit = float(opt.x[1])
    att_fit = np.array(opt.x[2 : 2 + n_teams], dtype=np.float64)
    def_fit = np.array(opt.x[2 + n_teams :], dtype=np.float64)

    # Enforce exact centering sum(att) == 0 without changing any matchup rate
    att_shift = float(np.mean(att_fit))
    att_fit = att_fit - att_shift
    mu_0_fit = mu_0_fit + att_shift

    # Diagonal Hessian information for each team's attack and defense parameters
    eta_h_opt = np.clip(mu_0_fit + home_adv_fit + att_fit[home_idx] - def_fit[away_idx], -15.0, 15.0)
    eta_a_opt = np.clip(mu_0_fit + att_fit[away_idx] - def_fit[home_idx], -15.0, 15.0)
    mu_h_opt = np.exp(eta_h_opt)
    mu_a_opt = np.exp(eta_a_opt)

    h_att = np.full(n_teams, lam_r, dtype=np.float64)
    h_def = np.full(n_teams, lam_r, dtype=np.float64)
    np.add.at(h_att, home_idx, weights * mu_h_opt)
    np.add.at(h_att, away_idx, weights * mu_a_opt)
    np.add.at(h_def, away_idx, weights * mu_h_opt)
    np.add.at(h_def, home_idx, weights * mu_a_opt)

    se_arr = np.sqrt((1.0 / h_att) + (1.0 / h_def))

    attack_map = {t: float(att_fit[idx]) for idx, t in enumerate(teams)}
    defense_map = {t: float(def_fit[idx]) for idx, t in enumerate(teams)}
    se_map = {t: float(se_arr[idx]) for idx, t in enumerate(teams)}

    return TeamRatingSnapshot(
        mu_0=mu_0_fit,
        home_adv=home_adv_fit,
        attack=attack_map,
        defense=defense_map,
        team_param_se=se_map,
        n_games=n_games,
        as_of_date=as_of_dt.isoformat(),
        half_life_days=float(half_life_days),
        ridge_lambda=lam_r,
    )


def _whole_or_half_over_under(
    total_probs: np.ndarray,
    line: float,
    grid_offset: int = 0,
) -> Dict[str, float]:
    """Compute exact push-conditional Over/Under probabilities on discrete integer total PMF."""
    totals = np.arange(grid_offset, grid_offset + total_probs.shape[0], dtype=np.int64)
    is_whole = abs(float(line) - round(float(line))) < 1e-9
    if is_whole:
        L = int(round(float(line)))
        idx_l = L - int(grid_offset)
        p_push = float(total_probs[idx_l]) if 0 <= idx_l < total_probs.shape[0] else 0.0
        p_over_uncond = float(np.sum(total_probs[totals > L]))
        p_under_uncond = float(np.sum(total_probs[totals < L]))
        denom = max(1e-12, 1.0 - p_push)
        p_over = float(np.clip(p_over_uncond / denom, 0.0, 1.0))
        p_under = float(np.clip(p_under_uncond / denom, 0.0, 1.0))
    else:
        p_push = 0.0
        p_over_uncond = float(np.sum(total_probs[totals > float(line)]))
        p_under_uncond = float(np.sum(total_probs[totals < float(line)]))
        p_over = float(np.clip(p_over_uncond, 0.0, 1.0))
        p_under = float(np.clip(p_under_uncond, 0.0, 1.0))
    return {
        "p_over": p_over,
        "p_under": p_under,
        "p_push": p_push,
        "p_over_unconditional": p_over_uncond,
        "p_under_unconditional": p_under_uncond,
    }


def nhl_regulation_ot_eng_matrix(
    lam_home: float,
    lam_away: float,
    alpha_nb: float = 0.08,
    rho: float = -0.05,
    p_eng_lead1: float = 0.28,
    p_tie_lead1: float = 0.24,
    p_eng_lead2: float = 0.12,
    goalie_gsax_home: float = 0.0,
    goalie_gsax_away: float = 0.0,
    max_goals: int = 12,
) -> Dict[str, Any]:
    """Two-stage NHL score matrix: NB2 + Dixon-Coles regulation -> exact OT + ENG transition."""
    if max_goals < 4:
        raise ValueError(f"max_goals must be >= 4, got {max_goals}.")
    for nm, val in (
        ("lam_home", lam_home),
        ("lam_away", lam_away),
        ("alpha_nb", alpha_nb),
        ("rho", rho),
        ("p_eng_lead1", p_eng_lead1),
        ("p_tie_lead1", p_tie_lead1),
        ("p_eng_lead2", p_eng_lead2),
        ("goalie_gsax_home", goalie_gsax_home),
        ("goalie_gsax_away", goalie_gsax_away),
    ):
        if not math.isfinite(float(val)):
            raise ValueError(f"{nm} must be finite, got {val!r}.")
    if float(lam_home) <= 0.0 or float(lam_away) <= 0.0:
        raise ValueError(f"lam_home and lam_away must be > 0, got ({lam_home!r}, {lam_away!r}).")
    if p_eng_lead1 < 0.0 or p_tie_lead1 < 0.0 or (p_eng_lead1 + p_tie_lead1) > 1.0 + 1e-12:
        raise ValueError("Require p_eng_lead1 >= 0, p_tie_lead1 >= 0, and sum <= 1.0.")
    if not (0.0 <= p_eng_lead2 <= 1.0):
        raise ValueError("Require 0.0 <= p_eng_lead2 <= 1.0.")

    gsax_h = float(np.clip(float(goalie_gsax_home), -0.65, 0.65))
    gsax_a = float(np.clip(float(goalie_gsax_away), -0.65, 0.65))

    eff_lam_home = max(0.40, float(lam_home) - gsax_a)
    eff_lam_away = max(0.40, float(lam_away) - gsax_h)

    # Stage A: Pre-pull regulation joint matrix with NB2 marginals, Dixon-Coles low-score rho,
    # and NHL 5v5 score-effects parity compression on multi-goal ties (2-2..5-5).
    pmf_h = np.array([nb2_pmf(k, eff_lam_home, alpha_nb) for k in range(max_goals + 1)], dtype=np.float64)
    pmf_a = np.array([nb2_pmf(k, eff_lam_away, alpha_nb) for k in range(max_goals + 1)], dtype=np.float64)
    pmf_h /= np.sum(pmf_h)
    pmf_a /= np.sum(pmf_a)

    reg = np.outer(pmf_h, pmf_a)
    reg[0, 0] *= max(0.0, 1.0 - eff_lam_home * eff_lam_away * float(rho))
    reg[1, 0] *= max(0.0, 1.0 + eff_lam_away * float(rho))
    reg[0, 1] *= max(0.0, 1.0 + eff_lam_home * float(rho))
    reg[1, 1] *= max(0.0, 1.0 - float(rho))
    for k_tie in range(2, min(6, max_goals + 1)):
        reg[k_tie, k_tie] *= 1.18
    reg /= np.sum(reg)

    # Stage B: Exact Game-End Transition Operator T_end on [0..max_goals+3, 0..max_goals+3].
    # Note: 6v5 goalie-pull tying goals (p_tie_lead1 on |diff| == 1) occur BEFORE 60:00 expires,
    # converting regulation 1-goal leads into 60-minute regulation draws (OT/SO)!
    r_idx, c_idx = np.indices(reg.shape)
    reg_diff = r_idx - c_idx
    tie_pull = float(p_tie_lead1)
    p_reg_home = float(np.sum(reg[reg_diff >= 2]) + (1.0 - tie_pull) * np.sum(reg[reg_diff == 1]))
    p_reg_draw = float(np.sum(reg[reg_diff == 0]) + tie_pull * np.sum(reg[np.abs(reg_diff) == 1]))
    p_reg_away = float(np.sum(reg[reg_diff <= -2]) + (1.0 - tie_pull) * np.sum(reg[reg_diff == -1]))

    g_dim = max_goals + 4
    final_matrix = np.zeros((g_dim, g_dim), dtype=np.float64)
    p_ot_h = _sigmoid(0.35 * (eff_lam_home - eff_lam_away))
    p_ot_a = 1.0 - p_ot_h
    p_stay_1 = max(0.0, 1.0 - float(p_eng_lead1) - float(p_tie_lead1))
    p_stay_2 = max(0.0, 1.0 - float(p_eng_lead2))

    for i in range(max_goals + 1):
        for j in range(max_goals + 1):
            mass = float(reg[i, j])
            if mass == 0.0:
                continue
            diff = i - j
            if diff == 0:
                final_matrix[i + 1, j] += mass * p_ot_h
                final_matrix[i, j + 1] += mass * p_ot_a
            elif diff == 1:
                final_matrix[i + 1, j] += mass * float(p_eng_lead1)
                final_matrix[i + 1, j + 1] += mass * float(p_tie_lead1) * p_ot_h
                final_matrix[i, j + 2] += mass * float(p_tie_lead1) * p_ot_a
                final_matrix[i, j] += mass * p_stay_1
            elif diff == -1:
                final_matrix[i, j + 1] += mass * float(p_eng_lead1)
                final_matrix[i + 2, j] += mass * float(p_tie_lead1) * p_ot_h
                final_matrix[i + 1, j + 1] += mass * float(p_tie_lead1) * p_ot_a
                final_matrix[i, j] += mass * p_stay_1
            elif diff == 2:
                final_matrix[i + 1, j] += mass * float(p_eng_lead2)
                final_matrix[i, j] += mass * p_stay_2
            elif diff == -2:
                final_matrix[i, j + 1] += mass * float(p_eng_lead2)
                final_matrix[i, j] += mass * p_stay_2
            else:
                final_matrix[i, j] += mass

    total_mass = float(np.sum(final_matrix))
    if abs(total_mass - 1.0) > 1e-12:
        raise RuntimeError(f"NHL final_matrix probability mass {total_mass} violated conservation.")

    fi, fj = np.indices(final_matrix.shape)
    p_final_tie = float(np.sum(final_matrix[fi == fj]))
    p_home_ml = float(np.sum(final_matrix[fi > fj]))
    p_away_ml = float(np.sum(final_matrix[fi < fj]))
    p_home_minus_1_5 = float(np.sum(final_matrix[(fi - fj) >= 2]))
    p_away_plus_1_5 = float(np.sum(final_matrix[(fi - fj) <= 1]))
    expected_total = float(np.sum((fi + fj) * final_matrix))

    max_tot = 2 * (g_dim - 1)
    total_probs = np.zeros(max_tot + 1, dtype=np.float64)
    np.add.at(total_probs, (fi + fj).ravel(), final_matrix.ravel())

    def p_over(line: float) -> float:
        return _whole_or_half_over_under(total_probs, line)["p_over"]

    totals_probs = {
        line: _whole_or_half_over_under(total_probs, line)
        for line in (5.5, 6.0, 6.5)
    }

    return {
        "final_matrix": final_matrix,
        "eff_lam_home": eff_lam_home,
        "eff_lam_away": eff_lam_away,
        "p_ot_h": p_ot_h,
        "p_final_tie": p_final_tie,
        "p_home_ml": p_home_ml,
        "p_away_ml": p_away_ml,
        "p_home_minus_1_5": p_home_minus_1_5,
        "p_away_plus_1_5": p_away_plus_1_5,
        "p_reg_home": p_reg_home,
        "p_reg_draw": p_reg_draw,
        "p_reg_away": p_reg_away,
        "expected_total": expected_total,
        "total_probs": total_probs,
        "p_over": p_over,
        "totals_probs": totals_probs,
    }


def football_key_number_dist(
    mu_margin: float,
    mu_total: float,
    home_spread: float,
    total_line: float,
    sport: str = "NFL",
    sigma_param: float = 0.0,
) -> Dict[str, float]:
    """Empirical Stern-SD integer margin/total distribution with key-number mass boosts."""
    sp = str(sport or "NFL").strip().upper()
    if sp not in _FOOTBALL_STERN_SD:
        raise ValueError(f"Unsupported football sport {sport!r}; expected 'NFL' or 'NCAAF'.")
    for nm, val in (
        ("mu_margin", mu_margin),
        ("mu_total", mu_total),
        ("home_spread", home_spread),
        ("total_line", total_line),
        ("sigma_param", sigma_param),
    ):
        if not math.isfinite(float(val)):
            raise ValueError(f"{nm} must be finite, got {val!r}.")

    sigma_game = _FOOTBALL_STERN_SD[sp]
    sigma_eff = math.sqrt(sigma_game ** 2 + float(sigma_param) ** 2)
    boosts = _FOOTBALL_KEY_BOOSTS[sp]

    margins = np.arange(-70, 71, dtype=np.int64)
    m_probs = np.empty(margins.shape[0], dtype=np.float64)
    for idx, m in enumerate(margins):
        base_mass = _norm_cdf((m + 0.5 - mu_margin) / sigma_eff) - _norm_cdf(
            (m - 0.5 - mu_margin) / sigma_eff
        )
        m_probs[idx] = max(0.0, base_mass) * boosts.get(abs(int(m)), 1.0)
    m_probs /= np.sum(m_probs)

    spread_eval = margins + float(home_spread)
    p_push_spread = float(np.sum(m_probs[np.abs(spread_eval) < 1e-9]))
    p_home_cover_raw = float(np.sum(m_probs[spread_eval > 1e-9]))
    denom_spread = max(1e-12, 1.0 - p_push_spread)
    p_home_cover = float(np.clip(p_home_cover_raw / denom_spread, 0.0, 1.0))

    p_tie = float(m_probs[margins == 0][0])
    p_home_ml = float(np.sum(m_probs[margins > 0]) + 0.5 * p_tie)

    totals = np.arange(0, 151, dtype=np.int64)
    t_probs = np.empty(totals.shape[0], dtype=np.float64)
    for idx, t in enumerate(totals):
        lo = -1e9 if t == 0 else (t - 0.5 - mu_total) / sigma_eff
        hi = (t + 0.5 - mu_total) / sigma_eff
        t_probs[idx] = max(0.0, _norm_cdf(hi) - _norm_cdf(lo))
    t_probs /= np.sum(t_probs)

    tot_ou = _whole_or_half_over_under(t_probs, total_line)

    return {
        "sport": sp,
        "sigma_eff": sigma_eff,
        "p_home_ml": p_home_ml,
        "p_away_ml": 1.0 - p_home_ml,
        "p_home_cover": p_home_cover,
        "p_away_cover": 1.0 - p_home_cover,
        "p_push_spread": p_push_spread,
        "p_over": tot_ou["p_over"],
        "p_under": tot_ou["p_under"],
        "p_push_total": tot_ou["p_push"],
        "expected_margin": float(np.sum(margins * m_probs)),
        "expected_total": float(np.sum(totals * t_probs)),
    }


def nba_pace_ot_dist(
    mu_margin: float,
    mu_total: float,
    home_spread: float,
    total_line: float,
    sigma_param: float = 0.0,
    p_ot_close: float = 0.06,
) -> Dict[str, float]:
    """NBA Stern/Winston 12.2-SD spread/total distribution with close-game late-foul & OT tail."""
    for nm, val in (
        ("mu_margin", mu_margin),
        ("mu_total", mu_total),
        ("home_spread", home_spread),
        ("total_line", total_line),
        ("sigma_param", sigma_param),
        ("p_ot_close", p_ot_close),
    ):
        if not math.isfinite(float(val)):
            raise ValueError(f"{nm} must be finite, got {val!r}.")
    if not (0.0 <= p_ot_close <= 1.0):
        raise ValueError(f"p_ot_close must lie in [0.0, 1.0], got {p_ot_close!r}.")

    sigma_eff = math.sqrt(12.2 ** 2 + float(sigma_param) ** 2)

    # Integer final margin grid (NBA cannot end in a tie; 0-margin regulation splits via OT)
    margins = np.arange(-70, 71, dtype=np.int64)
    m_probs = np.empty(margins.shape[0], dtype=np.float64)
    for idx, m in enumerate(margins):
        m_probs[idx] = max(
            0.0,
            _norm_cdf((m + 0.5 - mu_margin) / sigma_eff)
            - _norm_cdf((m - 0.5 - mu_margin) / sigma_eff),
        )
    m_probs /= np.sum(m_probs)

    zero_idx = int(np.flatnonzero(margins == 0)[0])
    zero_mass = float(m_probs[zero_idx])
    if zero_mass > 0.0:
        p_ot_home = _sigmoid(0.10 * float(mu_margin))
        m_probs[zero_idx] = 0.0
        m_probs[zero_idx + 1] += zero_mass * p_ot_home
        m_probs[zero_idx - 1] += zero_mass * (1.0 - p_ot_home)

    spread_eval = margins + float(home_spread)
    p_push_spread = float(np.sum(m_probs[np.abs(spread_eval) < 1e-9]))
    p_home_cover_raw = float(np.sum(m_probs[spread_eval > 1e-9]))
    p_home_cover = float(np.clip(p_home_cover_raw / max(1e-12, 1.0 - p_push_spread), 0.0, 1.0))

    p_home_ml = float(np.sum(m_probs[margins > 0]))

    # Close-game late-foul (+1.8) + OT (p_ot_close * 14.5) total tail adjustment
    is_close = abs(float(mu_margin)) <= 6.0
    late_foul_bump = 1.8 if is_close else 0.0
    p_ot_eff = float(p_ot_close) if is_close else 0.0

    mu_reg_tot = float(mu_total) + late_foul_bump
    mu_ot_tot = mu_reg_tot + 14.5
    sigma_ot_tot = math.sqrt(sigma_eff ** 2 + 6.0 ** 2)

    totals = np.arange(100, 341, dtype=np.int64)
    t_probs = np.empty(totals.shape[0], dtype=np.float64)
    for idx, t in enumerate(totals):
        p_reg = _norm_cdf((t + 0.5 - mu_reg_tot) / sigma_eff) - _norm_cdf(
            (t - 0.5 - mu_reg_tot) / sigma_eff
        )
        if p_ot_eff > 0.0:
            p_ot = _norm_cdf((t + 0.5 - mu_ot_tot) / sigma_ot_tot) - _norm_cdf(
                (t - 0.5 - mu_ot_tot) / sigma_ot_tot
            )
            t_probs[idx] = max(0.0, (1.0 - p_ot_eff) * p_reg + p_ot_eff * p_ot)
        else:
            t_probs[idx] = max(0.0, p_reg)
    t_probs /= np.sum(t_probs)

    tot_ou = _whole_or_half_over_under(t_probs, total_line, grid_offset=100)

    return {
        "sigma_eff": sigma_eff,
        "ot_tail_applied": float(1.0 if is_close else 0.0),
        "p_home_ml": p_home_ml,
        "p_away_ml": 1.0 - p_home_ml,
        "p_home_cover": p_home_cover,
        "p_away_cover": 1.0 - p_home_cover,
        "p_push_spread": p_push_spread,
        "p_over": tot_ou["p_over"],
        "p_under": tot_ou["p_under"],
        "p_push_total": tot_ou["p_push"],
        "expected_total": float(np.sum(totals * t_probs)),
    }


def mlb_nb2_dist(
    lam_home: float,
    lam_away: float,
    alpha_nb: float = 0.18,
    total_line: float = 8.5,
    max_runs: int = 22,
) -> Dict[str, float]:
    """MLB NB2 run convolution + extra-innings tie-break + push-conditional Over/Under & ML."""
    if max_runs < 6:
        raise ValueError(f"max_runs must be >= 6, got {max_runs}.")
    for nm, val in (
        ("lam_home", lam_home),
        ("lam_away", lam_away),
        ("alpha_nb", alpha_nb),
        ("total_line", total_line),
    ):
        if not math.isfinite(float(val)):
            raise ValueError(f"{nm} must be finite, got {val!r}.")
    if float(lam_home) <= 0.0 or float(lam_away) <= 0.0:
        raise ValueError(f"lam_home and lam_away must be > 0, got ({lam_home!r}, {lam_away!r}).")
    lh = max(0.1, float(lam_home))
    la = max(0.1, float(lam_away))

    pmf_h = np.array([nb2_pmf(k, lh, alpha_nb) for k in range(max_runs + 1)], dtype=np.float64)
    pmf_a = np.array([nb2_pmf(k, la, alpha_nb) for k in range(max_runs + 1)], dtype=np.float64)
    pmf_h /= np.sum(pmf_h)
    pmf_a /= np.sum(pmf_a)
    reg = np.outer(pmf_h, pmf_a)

    g_dim = max_runs + 2
    final_mat = np.zeros((g_dim, g_dim), dtype=np.float64)
    p_extra_h = _sigmoid(0.25 * (lh - la))
    p_extra_a = 1.0 - p_extra_h

    for i in range(max_runs + 1):
        for j in range(max_runs + 1):
            mass = float(reg[i, j])
            if i == j:
                final_mat[i + 1, j] += mass * p_extra_h
                final_mat[i, j + 1] += mass * p_extra_a
            else:
                final_mat[i, j] += mass

    fi, fj = np.indices(final_mat.shape)
    p_home_ml = float(np.sum(final_mat[fi > fj]))
    p_away_ml = float(np.sum(final_mat[fi < fj]))
    p_home_minus_1_5 = float(np.sum(final_mat[(fi - fj) >= 2]))
    p_away_plus_1_5 = float(np.sum(final_mat[(fi - fj) <= 1]))

    max_tot = 2 * (g_dim - 1)
    total_probs = np.zeros(max_tot + 1, dtype=np.float64)
    np.add.at(total_probs, (fi + fj).ravel(), final_mat.ravel())

    tot_ou = _whole_or_half_over_under(total_probs, total_line)

    return {
        "p_home_ml": p_home_ml,
        "p_away_ml": p_away_ml,
        "p_home_minus_1_5": p_home_minus_1_5,
        "p_away_plus_1_5": p_away_plus_1_5,
        "p_over": tot_ou["p_over"],
        "p_under": tot_ou["p_under"],
        "p_push_total": tot_ou["p_push"],
        "expected_total": float(np.sum((fi + fj) * final_mat)),
    }


def murphy_brier_decomposition(
    probs: Sequence[float] | np.ndarray,
    outcomes: Sequence[int | float] | np.ndarray,
    n_bins: int = 10,
) -> Dict[str, float]:
    """Exact Murphy decomposition matching ``brier-murphy.ts``: binned brier == reliability - resolution + uncertainty."""
    if n_bins < 2:
        raise ValueError(f"n_bins must be >= 2, got {n_bins}.")
    p_arr = np.asarray(probs, dtype=np.float64)
    y_arr = np.asarray(outcomes, dtype=np.float64)
    if p_arr.ndim != 1 or y_arr.ndim != 1 or p_arr.shape[0] != y_arr.shape[0]:
        raise ValueError("probs and outcomes must be 1D arrays of equal length.")
    n = int(p_arr.shape[0])
    if n == 0:
        raise ValueError("probs and outcomes must be non-empty.")
    if np.any(~np.isfinite(p_arr)) or np.any((p_arr < 0.0) | (p_arr > 1.0)):
        raise ValueError("probs must contain finite values in [0.0, 1.0].")
    if np.any(~np.isfinite(y_arr)) or np.any((y_arr != 0.0) & (y_arr != 1.0)):
        raise ValueError("outcomes must contain binary 0/1 values.")

    bin_idx = np.minimum(n_bins - 1, np.maximum(0, np.floor(p_arr * n_bins).astype(np.int64)))

    base_rate = float(np.mean(y_arr))
    reliability = 0.0
    resolution = 0.0
    ece = 0.0
    binned_p = np.empty(n, dtype=np.float64)

    for b in range(n_bins):
        mask = bin_idx == b
        cnt = int(np.sum(mask))
        if cnt == 0:
            continue
        mean_p = float(np.mean(p_arr[mask]))
        mean_y = float(np.mean(y_arr[mask]))
        binned_p[mask] = mean_p
        reliability += (cnt / n) * ((mean_p - mean_y) ** 2)
        resolution += (cnt / n) * ((mean_y - base_rate) ** 2)
        ece += (cnt / n) * abs(mean_p - mean_y)

    uncertainty = base_rate * (1.0 - base_rate)
    brier = float(np.mean((binned_p - y_arr) ** 2))
    raw_brier = float(np.mean((p_arr - y_arr) ** 2))

    p_clip = np.clip(p_arr, 1e-6, 1.0 - 1e-6)
    log_loss = float(-np.mean(y_arr * np.log(p_clip) + (1.0 - y_arr) * np.log(1.0 - p_clip)))

    return {
        "brier": brier,
        "reliability": reliability,
        "resolution": resolution,
        "uncertainty": uncertainty,
        "raw_brier": raw_brier,
        "ece": ece,
        "log_loss": log_loss,
        "n": float(n),
    }


def calibrate_score_dist_oof(
    raw_probs: Sequence[float] | np.ndarray,
    outcomes: Sequence[int | float] | np.ndarray,
    timestamps: Sequence[Any] | np.ndarray,
    purge_days: float = 7.0,
    embargo_days: float = 7.0,
    lambda_ridge: float = 10.0,
    a_0: float = 0.0,
    b_0: float = 0.78,
) -> Dict[str, Any]:
    """Purged chronological OOF logit-temperature calibration with symmetric spread prior (a_0=0.0, b_0=0.78)."""
    p_arr = np.asarray(raw_probs, dtype=np.float64)
    y_arr = np.asarray(outcomes, dtype=np.float64)

    oof_probs, fitted_mask = generate_purged_oof_calibrated_probs(
        p_arr,
        y_arr,
        timestamps,
        n_splits=5,
        purge_days=purge_days,
        embargo_days=embargo_days,
        lambda_ridge=lambda_ridge,
        a_0=a_0,
        b_0=b_0,
    )

    eval_mask = fitted_mask if np.any(fitted_mask) else np.ones(p_arr.shape[0], dtype=bool)
    murphy_before = murphy_brier_decomposition(p_arr[eval_mask], y_arr[eval_mask])
    murphy_after = murphy_brier_decomposition(oof_probs[eval_mask], y_arr[eval_mask])
    murphy_all_before = murphy_brier_decomposition(p_arr, y_arr)
    murphy_all_after = murphy_brier_decomposition(oof_probs, y_arr)

    final_cal = LogitTempCalibrator(lambda_ridge=lambda_ridge, a_0=a_0, b_0=b_0)
    fit_res = final_cal.fit(p_arr, y_arr)

    return {
        "calibrated_probs": oof_probs,
        "fitted_mask": fitted_mask,
        "n_total": int(p_arr.shape[0]),
        "n_oof_fitted": int(np.sum(fitted_mask)),
        "murphy_before": murphy_before,
        "murphy_after": murphy_after,
        "murphy_all_before": murphy_all_before,
        "murphy_all_after": murphy_all_after,
        "final_calibrator_params": {
            "a_m": fit_res.a_m,
            "b_m": fit_res.b_m,
            "a_0": fit_res.a_0,
            "b_0": fit_res.b_0,
            "lambda_ridge": fit_res.lambda_ridge,
            "n_samples": fit_res.n_samples,
            "converged": fit_res.converged,
        },
    }
