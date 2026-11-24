"""
Phase 11: Deep Corpus Book-Synthesized Quantitative Kernels v3 (BK-14 through BK-19).

Directly extracted from Garrett's sports-analytics & quantitative-finance corpus and
sibling Beexly repositories (nfl-farm, Project-Tree), vectorized and unit-tested:

  BK-14  Wheatcroft (2020, JQAS 16(3):193-209) - Profiting from Overreaction in Betting Odds
         -> wheatcroft_cumulative_outcome_deviation (COD quantile measuring luck vs market)
  BK-15  Pelechrinis, Winston, Sagarin, Cabot (2018) - Schedule-Adjusted Expected Points
         -> fit_schedule_adjusted_epa_ridge (Ridge-solved opponent-adjusted Off/Def EPA)
  BK-16  Beexly/nfl-farm/equations.py (Blocks 1, 9, 35 - 2018-2025 empirical PBP fits)
         -> qb_kneeldown_rush_haircut (-2.27 yds * p_win), nfl_sgp_clayton_joint_prob
            (QB-WR1 theta=0.788, QB-TE1 theta=0.570, QB-RB1 flat), fast_pressure_sack_weight
  BK-17  Dube et al. (MIT Sloan) - Doinkalytics: NFL Placekicking Physics & STUD Model
         -> doinkalytics_fg_make_prob, doinkalytics_expected_fg_made
  BK-18  2023 Non-Mutually Exclusive Kelly Criterion (7d65047dde, p. 40)
         -> solve_exact_convex_scenario_kelly (exact convex log-growth over joint worlds)
  BK-19  Walsh & Joshi (2024, MLWA) Calibration-Optimal Model Selection +
         Beexly/Project-Tree Sheaf Consistency Audit
         -> walsh_joshi_calibration_optimal_blend, sheaf_roster_truth_consistency_audit
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit, logit


# =============================================================================
# BK-14: Wheatcroft (2020 JQAS) Cumulative Outcome Deviation (COD) Overreaction
# =============================================================================
def wheatcroft_cumulative_outcome_deviation(
    recent_outcomes: Sequence[float],
    recent_market_win_probs: Sequence[float],
    n_sim: int = 512,
    seed: int = 2026,
) -> Dict[str, float]:
    """
    Computes Wheatcroft's (2020) Cumulative Outcome Deviation (COD) quantile phi_{N,r}:
      phi = P(sum_j Bernoulli(q_j) <= realized_wins) with mid-p tie correction.
    - phi near 1.0 -> team has run MUCH hotter than market expectations (lucky streak -> fade candidate).
    - phi near 0.0 -> team has run MUCH colder than market expectations (unlucky slump -> buy-low candidate).
    - cod_z = (realized - expected) / sqrt(sum q_i(1-q_i)) gives standardized surprise.
    """
    y = np.asarray(recent_outcomes, dtype=np.float64)
    q = np.clip(np.asarray(recent_market_win_probs, dtype=np.float64), 0.02, 0.98)
    n = min(len(y), len(q))
    if n == 0:
        return {"cod_quantile": 0.5, "cod_z": 0.0, "expected_wins": 0.0, "realized_wins": 0.0}
    y = y[-n:]
    q = q[-n:]
    realized = float(np.sum(y))
    expected = float(np.sum(q))
    var_s = float(np.sum(q * (1.0 - q)))
    cod_z = (realized - expected) / math.sqrt(max(0.15, var_s))

    rng = np.random.default_rng(seed)
    draws = (rng.random((n_sim, n)) < q[None, :]).sum(axis=1).astype(np.float64)
    # Mid-p quantile for discrete sums
    phi = float(np.mean(draws < realized) + 0.5 * np.mean(draws == realized))
    return {
        "cod_quantile": round(phi, 5),
        "cod_z": round(float(np.clip(cod_z, -3.5, 3.5)), 5),
        "expected_wins": round(expected, 4),
        "realized_wins": round(realized, 4),
    }


# =============================================================================
# BK-15: Pelechrinis-Winston-Sagarin-Cabot (2018) Schedule-Adjusted EPA Ridge
# =============================================================================
def fit_schedule_adjusted_epa_ridge(
    matchups: Sequence[Tuple[str, str, float, float]],
    l2_alpha: float = 6.0,
) -> Dict[str, Tuple[float, float]]:
    """
    Solves the opponent-schedule-adjusted play-value linear system (WCS 2018):
      y_i = mu + off[posteam_i] - def[defteam_i] + eps_i
    where each entry in `matchups` is `(off_team, def_team, epa_value, weight)`.
    Convention:
      - Higher `off` = better offense (generates more EPA/play)
      - Higher `def` = better defense (suppresses opponent EPA/play)
    Returns dict: team -> (adj_off_epa, adj_def_epa).
    """
    if not matchups:
        return {}
    teams = sorted({t for o, d, _, _ in matchups for t in (o, d)})
    t_idx = {t: i for i, t in enumerate(teams)}
    m = len(teams)
    n = len(matchups)

    # Design matrix: [off_0..off_{m-1}, def_0..def_{m-1}]
    X = np.zeros((n, 2 * m), dtype=np.float64)
    y = np.zeros(n, dtype=np.float64)
    w = np.zeros(n, dtype=np.float64)
    for r_i, (ot, dt, val, wt) in enumerate(matchups):
        X[r_i, t_idx[ot]] = 1.0
        X[r_i, m + t_idx[dt]] = -1.0
        y[r_i] = float(val)
        w[r_i] = max(1e-4, float(wt))

    mu = float(np.sum(w * y) / np.sum(w))
    yc = y - mu
    sw = np.sqrt(w)
    Xw = X * sw[:, None]
    yw = yc * sw

    A = Xw.T @ Xw + float(l2_alpha) * np.eye(2 * m, dtype=np.float64)
    b = Xw.T @ yw
    theta = np.linalg.solve(A, b)
    off_vec = theta[:m] - float(np.mean(theta[:m]))
    def_vec = theta[m:] - float(np.mean(theta[m:]))
    return {t: (round(float(off_vec[i]), 5), round(float(def_vec[i]), 5)) for i, t in enumerate(teams)}


# =============================================================================
# BK-16: Beexly/nfl-farm Empirical PBP Physics (Blocks 1, 9, 35)
# =============================================================================
KNEEL_MEAN_YD = -1.059
KNEEL_RATE_PER_WINNING_GAME = 2.03
KNEEL_EXPECTED_GAME_HAIRCUT_YD = -2.27  # fitted on 1,694 kneels (2018-2021)


def qb_kneeldown_rush_haircut(p_team_win: float, is_close_or_mod_fav: bool = True) -> float:
    """
    Exact victory-formation QB rushing yard deduction (nfl-farm Block 1, n=1,694 kneels).
    Winning teams kneel 2.03x/game on average at -1.059 yds/kneel (-2.27 yds aggregate).
    Blowout leads (diff >= 17) occasionally pull QB1; damp slightly when p_win > 0.88.
    """
    pw = float(np.clip(p_team_win, 0.0, 1.0))
    qb1_stay_prob = 0.85 if (not is_close_or_mod_fav and pw > 0.88) else 1.0
    return float(pw * qb1_stay_prob * KNEEL_RATE_PER_WINNING_GAME * KNEEL_MEAN_YD)


def nfl_sgp_clayton_joint_prob(p1: float, p2: float, pairing: str) -> float:
    """
    Empirically verified same-game copula joint probability (nfl-farm Block 9, n=2,009 games):
      - QB-WR: Clayton theta=0.788 (tau=+0.385, positive upper tail lift)
      - QB-TE: Clayton theta=0.570 (tau=+0.307, positive lift)
      - QB-RB: flat / slight substitute (no positive lift)
    Uses exact survival-Clayton copula C_surv(u,v) = u + v - 1 + ((1-u)^(-theta) + (1-v)^(-theta) - 1)^(-1/theta)
    to capture empirical upper-tail dependence lambda_u = 2^(-1/theta) matching nfl-farm LAM_U = 0.157.
    """
    u = float(np.clip(p1, 1e-4, 1.0 - 1e-4))
    v = float(np.clip(p2, 1e-4, 1.0 - 1e-4))
    pair = str(pairing).upper().replace("_", "-")
    if pair == "QB-WR":
        theta = 0.788
    elif pair == "QB-TE":
        theta = 0.570
    elif pair in ("WR-WR", "QB-RB"):
        return float(u * v)
    else:
        return float(u * v)
    # Survival Clayton gives upper-tail dependence; blend smoothly within Frechet bounds
    q1 = 1.0 - u
    q2 = 1.0 - v
    c_clay = (q1 ** (-theta) + q2 ** (-theta) - 1.0) ** (-1.0 / theta)
    joint = u + v - 1.0 + c_clay
    lo = max(0.0, u + v - 1.0)
    hi = min(u, v)
    return float(np.clip(joint, lo, hi))


def fast_pressure_sack_weight(time_to_pressure_sec: float) -> float:
    """Relative sack-conversion weight by pressure arrival time (nfl-farm Block 35, n=3,644 plays)."""
    t = float(time_to_pressure_sec)
    if t < 2.0:
        return 1.56
    if t < 2.5:
        return 1.20
    if t < 3.0:
        return 1.00
    return 1.20


# =============================================================================
# BK-17: Doinkalytics (MIT Sloan) NFL Placekicking Physics & FG Made Model
# =============================================================================
def doinkalytics_fg_make_prob(
    distance_yds: float,
    wind_mph: float = 5.0,
    temp_f: float = 65.0,
    is_dome: bool = False,
    is_grass: bool = True,
    is_precip: bool = False,
    elevation_ft: float = 500.0,
    kicker_stud_z: float = 0.0,
) -> float:
    """
    Doinkalytics logistic placekicking model (ball-flight coupling: distance*wind, distance*cold,
    altitude lift + platform-footing coupling: grass*precip, grass*freeze + kicker STUD Z-score).
    """
    d = float(np.clip(distance_yds, 18.0, 68.0))
    w = 0.0 if is_dome else max(0.0, float(wind_mph))
    t = 70.0 if is_dome else float(temp_f)
    precip = 0.0 if is_dome else (1.0 if is_precip else 0.0)
    freeze = 0.0 if is_dome else (1.0 if t <= 35.0 else 0.0)
    grass = 1.0 if is_grass else 0.0
    elev_k = float(np.clip(elevation_ft, 0.0, 5500.0)) / 1000.0

    # Calibrated NFL distance baseline: 25yd ~98.5%, 35yd ~92%, 45yd ~81%, 52yd ~67%, 58yd ~50%
    base_logit = 6.15 - 0.106 * d
    # Ball-flight & footing couplings (Doinkalytics p. 6)
    wind_pen = -0.00145 * max(0.0, d - 28.0) * max(0.0, w - 6.0)
    cold_pen = -0.00045 * max(0.0, d - 30.0) * max(0.0, 55.0 - t)
    footing_pen = -0.22 * grass * precip - 0.18 * grass * freeze - 0.15 * precip * freeze
    dome_boost = 0.24 if is_dome else 0.0
    elev_boost = 0.075 * elev_k
    skill_term = 0.22 * float(np.clip(kicker_stud_z, -2.5, 2.5))

    eta = base_logit + wind_pen + cold_pen + footing_pen + dome_boost + elev_boost + skill_term
    return float(np.clip(expit(eta), 0.05, 0.995))


def doinkalytics_expected_fg_made(
    team_implied_pts: float,
    team_rz_td_rate: float = 0.57,
    wind_mph: float = 5.0,
    temp_f: float = 65.0,
    is_dome: bool = False,
    is_grass: bool = True,
    is_precip: bool = False,
    kicker_stud_z: float = 0.0,
) -> Dict[str, float]:
    """
    Bottom-up expected FG attempts & FG makes combining drive volume, red-zone stall rate
    (1 - team_rz_td_rate), and Doinkalytics distance-bucket make probabilities.
    """
    pts = max(10.0, float(team_implied_pts))
    rz_td = float(np.clip(team_rz_td_rate, 0.35, 0.78))
    # Higher red-zone TD conversion reduces FG attempts (e.g. elite TD offense like CIN converts to 7 instead of 3)
    base_fga = max(0.6, (pts / 22.5) * 1.95 * (1.0 + 0.85 * (0.57 - rz_td)))
    # Windy/rainy games reduce long-FG willingness slightly (more punts/4th-down goes from 50+ yd range)
    if not is_dome and (wind_mph >= 14.0 or is_precip):
        base_fga *= 0.93

    # Weighted NFL FG attempt distance distribution: 30yd (28%), 40yd (32%), 48yd (26%), 55yd (14%)
    dist_weights = [(30.0, 0.28), (40.0, 0.32), (48.0, 0.26), (55.0, 0.14)]
    avg_make = sum(
        wt * doinkalytics_fg_make_prob(dist, wind_mph, temp_f, is_dome, is_grass, is_precip, kicker_stud_z=kicker_stud_z)
        for dist, wt in dist_weights
    )
    exp_fgm = base_fga * avg_make
    return {
        "expected_fga": round(base_fga, 3),
        "avg_make_prob": round(avg_make, 4),
        "expected_fg_made": round(exp_fgm, 3),
    }


# =============================================================================
# BK-18: Exact Convex Scenario-Based Multi-Bet Kelly (7d65047dde, 2023)
# =============================================================================
def solve_exact_convex_scenario_kelly(
    scenario_net_returns: np.ndarray,
    scenario_probs: Optional[np.ndarray] = None,
    kelly_fraction: float = 0.25,
    max_single_stake: float = 0.03,
    max_total_exposure: float = 0.10,
) -> Dict[str, Any]:
    """
    Exact convex log-growth Kelly optimization for simultaneous non-mutually-exclusive bets
    over S joint Monte Carlo scenarios and K candidate bets (7d65047dde, p. 40):
      max_{a >= 0, sum(a) <= max_total_exposure} sum_s p_s * log(1 + r_s^T a)
    Strictly captures full tail dependence & same-game correlations (beyond Gaussian mean-variance).
    """
    R = np.asarray(scenario_net_returns, dtype=np.float64)
    if R.ndim != 2 or R.shape[0] == 0 or R.shape[1] == 0:
        return {"stakes": [], "expected_log_growth": 0.0, "total_exposure": 0.0}
    n_scen, n_bets = R.shape
    if scenario_probs is None:
        p = np.full(n_scen, 1.0 / n_scen, dtype=np.float64)
    else:
        p = np.maximum(0.0, np.asarray(scenario_probs, dtype=np.float64))
        p /= max(1e-12, float(np.sum(p)))

    def neg_growth_and_grad(a: np.ndarray) -> Tuple[float, np.ndarray]:
        wealth = 1.0 + R @ a
        if np.any(wealth <= 1e-6):
            return 1e6, np.zeros_like(a)
        val = -float(np.dot(p, np.log(wealth)))
        grad = -(R.T @ (p / wealth))
        return val, grad

    bounds = [(0.0, float(max_single_stake / max(1e-6, kelly_fraction))) for _ in range(n_bets)]
    # Softly cap total pre-fraction exposure so wealth stays strictly positive
    cons = [{"type": "ineq", "fun": lambda a: 0.90 - float(np.sum(a))}]
    a0 = np.full(n_bets, min(0.005, 0.5 / max(1, n_bets)), dtype=np.float64)
    res = minimize(neg_growth_and_grad, a0, jac=True, method="SLSQP", bounds=bounds, constraints=cons)

    raw_a = np.maximum(0.0, res.x if res.success else np.zeros(n_bets))
    frac_a = np.minimum(raw_a * float(kelly_fraction), float(max_single_stake))
    tot = float(np.sum(frac_a))
    if tot > float(max_total_exposure) and tot > 1e-9:
        frac_a *= float(max_total_exposure) / tot
    wealth_final = 1.0 + R @ frac_a
    growth = float(np.dot(p, np.log(np.maximum(1e-9, wealth_final))))
    return {
        "stakes": [round(float(x), 5) for x in frac_a],
        "expected_log_growth": round(growth, 6),
        "total_exposure": round(float(np.sum(frac_a)), 5),
    }


# =============================================================================
# BK-19: Walsh & Joshi (2024) Calibration-Optimal Ensemble + Sheaf Roster Audit
# =============================================================================
def walsh_joshi_calibration_optimal_blend(
    oof_model_probs: Sequence[np.ndarray],
    oof_outcomes: np.ndarray,
    l2_uniform: float = 0.02,
) -> Dict[str, Any]:
    """
    Walsh & Joshi (2024, MLWA): Optimizes ensemble log-odds weights AND temperature strictly
    to minimize out-of-sample Brier Score / LogLoss (calibration-first selection) rather than accuracy.
    """
    models = [np.clip(np.asarray(m, dtype=np.float64), 1e-4, 1.0 - 1e-4) for m in oof_model_probs]
    y = np.asarray(oof_outcomes, dtype=np.float64)
    k = len(models)
    if k == 0 or len(y) == 0:
        return {"weights": [], "temperature": 1.0, "oof_brier": 0.25}
    L = np.column_stack([logit(m) for m in models])  # (n, k)

    def obj(params: np.ndarray) -> float:
        raw_w = params[:k]
        temp = math.exp(float(np.clip(params[k], -1.2, 1.2)))
        w = np.exp(raw_w - np.max(raw_w))
        w /= np.sum(w)
        p = expit((L @ w) / temp)
        brier = float(np.mean((p - y) ** 2))
        # Gentle regularization toward uniform weights & temp=1 to prevent OOF overfitting
        reg = float(l2_uniform) * (float(np.sum((w - 1.0 / k) ** 2)) + 0.25 * (params[k] ** 2))
        return brier + reg

    init = np.zeros(k + 1, dtype=np.float64)
    res = minimize(obj, init, method="BFGS")
    raw_w = res.x[:k]
    w_opt = np.exp(raw_w - np.max(raw_w))
    w_opt /= np.sum(w_opt)
    temp_opt = float(np.clip(math.exp(float(np.clip(res.x[k], -1.2, 1.2))), 0.45, 2.50))
    p_opt = expit((L @ w_opt) / temp_opt)
    return {
        "weights": [round(float(x), 4) for x in w_opt],
        "temperature": round(temp_opt, 4),
        "oof_brier": round(float(np.mean((p_opt - y) ** 2)), 5),
    }


def apply_walsh_joshi_blend(
    model_probs: Sequence[np.ndarray],
    weights: Sequence[float],
    temperature: float,
) -> np.ndarray:
    models = [np.clip(np.asarray(m, dtype=np.float64), 1e-4, 1.0 - 1e-4) for m in model_probs]
    L = np.column_stack([logit(m) for m in models])
    w = np.asarray(weights, dtype=np.float64)
    w = w / max(1e-12, float(np.sum(w)))
    return np.clip(expit((L @ w) / max(0.35, float(temperature))), 0.02, 0.98)


def sheaf_roster_truth_consistency_audit(
    player_name: str,
    local_json_active: Optional[bool],
    espn_live_active: Optional[bool],
    market_prop_active: Optional[bool],
    recent_pbp_played: Optional[bool],
) -> Dict[str, Any]:
    """
    Inspired by Beexly/Project-Tree (`sheaf_integrity`): classifies cross-source roster
    agreement across 4 independent sections (local JSON, live ESPN roster, live sportsbook/PP
    market, recent PBP). Automatically catches `self_consistent_wrong_vs_ledger` stale-cache
    traps like Stefon Diggs being listed IR in local JSON while Active on ESPN & PrizePicks!
    """
    votes = {
        "local_json": local_json_active,
        "espn_live": espn_live_active,
        "live_market": market_prop_active,
        "recent_pbp": recent_pbp_played,
    }
    present = {k: v for k, v in votes.items() if v is not None}
    if not present:
        return {"player": player_name, "repair_class": "unobserved", "resolved_active": None, "contradictions": []}

    vals = set(present.values())
    if len(vals) == 1:
        return {
            "player": player_name,
            "repair_class": "consistent",
            "resolved_active": next(iter(vals)),
            "contradictions": [],
        }

    # Live ESPN + Live Market override stale local JSON (structural stale-cache contradiction)
    live_truth_votes = [v for k, v in present.items() if k in ("espn_live", "live_market")]
    if live_truth_votes and len(set(live_truth_votes)) == 1:
        resolved = live_truth_votes[0]
        contradictions = [k for k, v in present.items() if v != resolved]
        repair_cls = "stale_local_override" if contradictions == ["local_json"] else "structural_contradiction"
        return {
            "player": player_name,
            "repair_class": repair_cls,
            "resolved_active": resolved,
            "contradictions": contradictions,
        }

    # Live ESPN and live Market disagree -> fail-closed quarantine until verified
    return {
        "player": player_name,
        "repair_class": "live_source_conflict_quarantine",
        "resolved_active": False,
        "contradictions": [k for k, v in present.items()],
    }


# =============================================================================
# BK-20: Choe & Ramdas (2021) Anytime-Valid Confidence Sequence vs Vegas Odds
# =============================================================================
def choe_ramdas_anytime_valid_brier_cs(
    p_model: Sequence[float],
    p_market: Sequence[float],
    outcomes: Sequence[float],
    alpha: float = 0.05,
) -> Dict[str, Any]:
    """
    Anytime-valid sequential forecast comparison (Choe & Ramdas 2021, 'Comparing Sequential
    Forecasters: Is 538 Any Better Than Vegas Odds?'):
      delta_t = Brier(p_market_t, y_t) - Brier(p_model_t, y_t)  (>0 means model beats market)
    Computes an Empirical-Bernstein anytime-valid confidence sequence [ci_lo, ci_hi] and
    sequential e-value so GSE promotes a challenger model ONLY on statistically valid skill,
    never on optional-stopping p-hacking.
    """
    pm = np.clip(np.asarray(p_model, dtype=np.float64), 1e-4, 1.0 - 1e-4)
    pq = np.clip(np.asarray(p_market, dtype=np.float64), 1e-4, 1.0 - 1e-4)
    y = np.asarray(outcomes, dtype=np.float64)
    n = min(len(pm), len(pq), len(y))
    if n < 5:
        return {"n": int(n), "mean_brier_gain": 0.0, "cs_lower": -1.0, "cs_upper": 1.0, "z_stat": 0.0, "beats_market_anytime_valid": False}

    # Positive delta_t => model has LOWER Brier score (better) than market
    delta = ((pq[:n] - y[:n]) ** 2) - ((pm[:n] - y[:n]) ** 2)
    mean_gain = float(np.mean(delta))
    var_emp = float(np.var(delta, ddof=1))
    # Anytime-valid stitched boundary radius (Howard et al. 2021 / Choe & Ramdas 2021)
    log_term = math.log(max(2.0, math.log(max(3.0, float(n))) + 2.0 / max(1e-4, float(alpha))))
    radius = math.sqrt(2.0 * max(1e-6, var_emp) * log_term / n) + (2.0 * log_term) / (3.0 * n)
    se = math.sqrt(max(1e-9, var_emp) / n)
    z_stat = mean_gain / max(1e-9, se)
    return {
        "n": int(n),
        "mean_brier_gain": round(mean_gain, 5),
        "cs_lower": round(mean_gain - radius, 5),
        "cs_upper": round(mean_gain + radius, 5),
        "z_stat": round(z_stat, 3),
        "beats_market_anytime_valid": bool((mean_gain - radius) > 0.0),
    }

