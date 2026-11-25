"""
Phase 36 (BK-49): Open Source Football (OSF) & EYI Archive Alpha Kernels.
Directly implements the 5 highest-leverage NEW methods documented in
`OSF-WIRING-BRIEF-2026-10-24.md` (inside EYI Package_11-24-2026_1795495153.zip)
that were previously documented in research but NEVER wired into engine code:

  1. OSF Article 4  -> `osf_student_t_multilevel_team_epa`:
     Student-t (df=4) IRLS robust opponent-adjusted multilevel team EPA ability.
     Prevents single fluke plays (e.g., 99-yard fumble return) from distorting
     defensive/offensive power ratings by ~8 ranking spots.
  2. OSF Article 11 -> `osf_team_specific_random_slope_hfa`:
     Empirical-Bayes team-specific random-slope Home Field Advantage estimator
     replacing stale flat HFA constants.
  3. OSF Article 10 -> `osf_selective_penalty_epa_decomposition`:
     Stability-based penalty-EPA filter: retains high-persistence pre-snap
     discipline fouls (false start, offside, neutral zone, delay of game) and
     strips noisy officiating-variance fouls (DPI/holding flukes) from ratings.
  4. OSF Article 2  -> `osf_qb_volatility_gini_and_voloe`:
     Modified Gini dispersion over QB play-by-play EPA + VOLoe regression-risk
     residual (high-VOLoe QBs regress ~ -0.08 EPA/play & require wider tails).
  5. OSF Article 3  -> `osf_wr1_split_defense_epa`:
     Defensive EPA allowed specifically vs opposing WR1 vs WR2/Slot/TE,
     quantifying shadow-CB1 suppression vs WR1 funnel matchups.

Filed Negative Result (OSF Article 39 -> MEM-15):
  - QB in-game hit accumulation shows ZERO causal passing efficiency decay once
    total hits are held constant. Never invent a QB-hit-accumulation penalty.
"""

from __future__ import annotations

import math
from typing import Any, Dict, Iterable, List, Sequence, Tuple

import numpy as np

# Pre-snap discipline fouls (stable team-controlled signal per OSF Article 10)
STABLE_PRESNAP_PENALTY_TYPES = frozenset(
    {
        "false start",
        "offensive offside",
        "defensive offside",
        "neutral zone infraction",
        "encroachment",
        "delay of game",
        "illegal formation",
        "illegal shift",
        "illegal motion",
        "too many men on the field",
        "defensive too many men on field",
    }
)


def osf_student_t_multilevel_team_epa(
    games: Sequence[Dict[str, Any]],
    df: float = 4.0,
    ridge_lambda: float = 12.0,
    n_irls_iters: int = 10,
) -> Dict[str, Any]:
    """
    OSF Article 4: Student-t (df=4) robust opponent-adjusted multilevel team EPA.
    Each record in `games` provides:
      - offense: str
      - defense: str
      - epa_per_play: float
      - weight: float (optional, default 1.0, e.g., plays or Dixon-Coles decay)
    Returns shrunk offensive and defensive ability estimates + robustness weight summary.
    """
    if not games:
        return {"offense_ability": {}, "defense_ability": {}, "league_mean": 0.0, "downweighted_flukes": 0}

    teams = sorted({str(g["offense"]) for g in games} | {str(g["defense"]) for g in games})
    t_idx = {t: i for i, t in enumerate(teams)}
    n_teams = len(teams)
    n_obs = len(games)

    y = np.array([float(g["epa_per_play"]) for g in games], dtype=float)
    base_w = np.array([max(1e-6, float(g.get("weight", 1.0))) for g in games], dtype=float)
    mu0 = float(np.average(y, weights=base_w))
    y_centered = y - mu0

    # Design matrix X: [off_0..off_{T-1}, def_0..def_{T-1}]
    # y_centered ~ off[o] + def[d]  (positive def_ability = defense allows MORE EPA = worse defense;
    # we report def_strength = -def[d] so positive = BETTER defense)
    X = np.zeros((n_obs, 2 * n_teams), dtype=float)
    for row_i, g in enumerate(games):
        X[row_i, t_idx[str(g["offense"])]] = 1.0
        X[row_i, n_teams + t_idx[str(g["defense"])]] = 1.0

    beta = np.zeros(2 * n_teams, dtype=float)
    robust_w = np.ones(n_obs, dtype=float)
    reg = ridge_lambda * np.eye(2 * n_teams, dtype=float)

    for _ in range(max(1, n_irls_iters)):
        w_eff = base_w * robust_w
        Xw = X * w_eff[:, None]
        lhs = Xw.T @ X + reg
        rhs = Xw.T @ y_centered
        beta = np.linalg.solve(lhs, rhs)
        resid = y_centered - X @ beta
        mad = float(np.median(np.abs(resid - np.median(resid))))
        scale = max(1e-3, 1.4826 * mad)
        # Student-t IRLS weight: (df + 1) / (df + (r / scale)^2)
        robust_w = (df + 1.0) / (df + (resid / scale) ** 2)

    off_ability = {teams[i]: round(float(beta[i]), 5) for i in range(n_teams)}
    # Negate defense parameter so positive = stronger defense (suppresses opponent EPA)
    def_strength = {teams[i]: round(float(-beta[n_teams + i]), 5) for i in range(n_teams)}
    net_ability = {t: round(off_ability[t] + def_strength[t], 5) for t in teams}
    downweighted = int(np.sum(robust_w < 0.65))

    return {
        "league_mean_epa": round(mu0, 5),
        "df": df,
        "ridge_lambda": ridge_lambda,
        "offense_ability": off_ability,
        "defense_strength": def_strength,
        "net_ability": net_ability,
        "downweighted_flukes": downweighted,
        "min_robust_weight": round(float(np.min(robust_w)), 4),
    }


def osf_team_specific_random_slope_hfa(
    home_margins: Sequence[Tuple[str, float]],
    prior_strength_games: float = 16.0,
) -> Dict[str, Any]:
    """
    OSF Article 11: Empirical-Bayes team-specific random-slope Home Field Advantage.
    `home_margins`: sequence of (home_team, realized_home_margin_minus_neutral_expected).
    Shrinks each venue toward the modern era league mean HFA rather than using a flat +2.5 constant.
    """
    if not home_margins:
        return {"league_hfa": 0.0, "team_hfa": {}}

    vals = [float(m) for _, m in home_margins]
    league_hfa = float(np.mean(vals))
    by_team: Dict[str, List[float]] = {}
    for tm, m in home_margins:
        by_team.setdefault(str(tm), []).append(float(m))

    team_hfa: Dict[str, Dict[str, Any]] = {}
    for tm, arr in sorted(by_team.items()):
        n = len(arr)
        raw_mean = float(np.mean(arr))
        shrunk = (n * raw_mean + prior_strength_games * league_hfa) / (n + prior_strength_games)
        team_hfa[tm] = {
            "n_home_games": n,
            "raw_hfa": round(raw_mean, 3),
            "shrunk_hfa": round(shrunk, 3),
            "delta_vs_league": round(shrunk - league_hfa, 3),
        }

    return {
        "league_hfa": round(league_hfa, 3),
        "prior_strength_games": prior_strength_games,
        "team_hfa": team_hfa,
    }


def osf_selective_penalty_epa_decomposition(
    plays: Sequence[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    OSF Article 10: Stability-based Penalty-EPA decomposition.
    Separates raw play EPA into:
      - non_penalty_epa (pure football execution)
      - stable_presnap_penalty_epa (repeatable coaching/discipline signal: false start, offside, delay)
      - noisy_ref_variance_penalty_epa (low-persistence DPI/holding flukes stripped from team ratings)
    Returns `clean_signal_epa = non_penalty_epa + stable_presnap_penalty_epa`.
    """
    if not plays:
        return {
            "n_plays": 0,
            "raw_epa_per_play": 0.0,
            "clean_signal_epa_per_play": 0.0,
            "stable_presnap_epa_total": 0.0,
            "noisy_ref_epa_stripped_total": 0.0,
            "noisy_penalty_count": 0,
            "stable_penalty_count": 0,
        }

    raw_total = 0.0
    non_pen_total = 0.0
    stable_pen_total = 0.0
    noisy_pen_total = 0.0
    stable_cnt = 0
    noisy_cnt = 0

    for p in plays:
        epa = float(p.get("epa", 0.0))
        is_pen = bool(p.get("penalty", 0))
        ptype = str(p.get("penalty_type", "") or "").strip().lower()
        raw_total += epa
        if not is_pen:
            non_pen_total += epa
        elif ptype in STABLE_PRESNAP_PENALTY_TYPES:
            stable_pen_total += epa
            stable_cnt += 1
        else:
            noisy_pen_total += epa
            noisy_cnt += 1

    n = len(plays)
    clean_total = non_pen_total + stable_pen_total
    return {
        "n_plays": n,
        "raw_epa_per_play": round(raw_total / n, 5),
        "clean_signal_epa_per_play": round(clean_total / n, 5),
        "stable_presnap_epa_total": round(stable_pen_total, 4),
        "noisy_ref_epa_stripped_total": round(noisy_pen_total, 4),
        "stable_penalty_count": stable_cnt,
        "noisy_penalty_count": noisy_cnt,
    }


def osf_qb_volatility_gini_and_voloe(
    play_epas: Sequence[float],
    league_expected_gini_intercept: float = 0.56,
    league_expected_gini_slope: float = -0.35,
) -> Dict[str, Any]:
    """
    OSF Article 2: QB Volatility Modified Gini + VOLoe (Volatility Over Expected).
    Computes mean absolute difference normalized by spread on shifted positive EPA
    distribution, plus VOLoe = observed_gini - expected_gini(mean_epa).
    High VOLoe (> +0.05) flags boom/bust volatility regression risk (-0.08 EPA/play
    expected next window) and widens outcome tail scale rather than blindly chasing high mean.
    """
    arr = np.array([float(x) for x in play_epas if not math.isnan(float(x))], dtype=float)
    n = len(arr)
    if n < 5:
        return {
            "n_dropbacks": n,
            "mean_epa": round(float(np.mean(arr)), 4) if n else 0.0,
            "modified_gini": 0.50,
            "voloe": 0.0,
            "regression_risk_epa": 0.0,
            "tail_scale_multiplier": 1.0,
            "volatility_tier": "INSUFFICIENT_SAMPLE",
        }

    mean_epa = float(np.mean(arr))
    # Shift EPA to strictly non-negative scale anchored at min(arr) - 0.1 so Gini is well-defined
    shifted = arr - float(np.min(arr)) + 0.10
    s_sorted = np.sort(shifted)
    idx = np.arange(1, n + 1, dtype=float)
    denom = float(n * np.sum(s_sorted))
    gini = float((2.0 * np.sum(idx * s_sorted) / denom) - (n + 1.0) / n) if denom > 0 else 0.50
    gini = max(0.0, min(1.0, gini))

    expected_gini = max(0.25, min(0.85, league_expected_gini_intercept + league_expected_gini_slope * mean_epa))
    voloe = gini - expected_gini

    # OSF Article 2 empirical finding: high VOLoe QBs regress toward -0.08 EPA/play
    reg_risk = -0.08 * max(0.0, min(1.5, voloe / 0.08)) if voloe > 0.03 else 0.0
    tail_mult = max(0.88, min(1.25, 1.0 + 1.4 * voloe))

    if voloe >= 0.05:
        tier = "HIGH_VOLATILITY_REGRESSION_RISK"
    elif voloe <= -0.04:
        tier = "LOW_VOLATILITY_STABLE_FLOOR"
    else:
        tier = "NEUTRAL_VOLATILITY"

    return {
        "n_dropbacks": n,
        "mean_epa": round(mean_epa, 4),
        "modified_gini": round(gini, 4),
        "expected_gini": round(expected_gini, 4),
        "voloe": round(voloe, 4),
        "regression_risk_epa": round(reg_risk, 4),
        "tail_scale_multiplier": round(tail_mult, 4),
        "volatility_tier": tier,
    }


def osf_wr1_split_defense_epa(
    def_wr1_epa_allowed: float,
    def_non_wr1_epa_allowed: float,
    n_wr1_targets: int = 40,
    prior_targets: float = 35.0,
    league_avg_wr1_epa: float = 0.22,
) -> Dict[str, Any]:
    """
    OSF Article 3: Evaluates defenses specifically by how they cover the offense's WR1
    vs secondary receivers (WR2/Slot/TE). Empirically shrinks WR1 EPA allowed toward
    league average and classifies SHADOW_WR1_LOCKDOWN vs WR1_FUNNEL.
    """
    n = max(0, int(n_wr1_targets))
    shrunk_wr1 = (n * float(def_wr1_epa_allowed) + prior_targets * league_avg_wr1_epa) / (n + prior_targets)
    split_gap = shrunk_wr1 - float(def_non_wr1_epa_allowed)

    if split_gap <= -0.10 and shrunk_wr1 < league_avg_wr1_epa - 0.05:
        archetype = "SHADOW_WR1_LOCKDOWN_FEED_WR2_TE"
        wr1_proj_mult = max(0.86, 1.0 + 0.35 * (shrunk_wr1 - league_avg_wr1_epa))
        wr2_te_proj_mult = min(1.12, 1.0 - 0.25 * split_gap)
    elif split_gap >= 0.10 and shrunk_wr1 > league_avg_wr1_epa + 0.05:
        archetype = "WR1_FUNNEL_DEFENSE"
        wr1_proj_mult = min(1.14, 1.0 + 0.35 * (shrunk_wr1 - league_avg_wr1_epa))
        wr2_te_proj_mult = max(0.92, 1.0 - 0.15 * split_gap)
    else:
        archetype = "BALANCED_PERIMETER_COVERAGE"
        wr1_proj_mult = 1.0 + 0.20 * (shrunk_wr1 - league_avg_wr1_epa)
        wr2_te_proj_mult = 1.0

    return {
        "shrunk_wr1_epa_allowed": round(shrunk_wr1, 4),
        "non_wr1_epa_allowed": round(float(def_non_wr1_epa_allowed), 4),
        "wr1_minus_other_split": round(split_gap, 4),
        "coverage_archetype": archetype,
        "wr1_proj_mult": round(wr1_proj_mult, 4),
        "wr2_te_proj_mult": round(wr2_te_proj_mult, 4),
    }
