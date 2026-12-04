"""Phase 142 (Sovereign V59, BK-523..BK-528): Engine A (`/ev`) Exact Pick'em
Multinomial `(Win, Push, DNP-Reboot)` Dynamic Programming, Sport x Stat Scale-Aware
Discrete NegBin / Student-t Line-Gap Pricing, Anti-Cannibalization Correlation Matrix,
and NBA / NHL / CFB Multi-Sport Structural Situational Engines.

Terms & Clean-Room Notices: Scholarly metadata retrieved in compliance with the
OpenAlex Terms of Use (https://help.openalex.org/) and arXiv API Terms of Use
(https://info.arxiv.org/help/api/index.html; thank you to arXiv for open-access
interoperability). Kaggle Big Data Bowl competition datasets (CC BY-NC 4.0) and
copyleft/unlicensed repositories are strictly quarantined to clean-room
mathematical study (commercial_runtime_allowed: false).

Covers:
  - BK-523: Exact Pick'em `(Win, Push, DNP-Reboot)` Multinomial Flex DP (`2-Power`,
            `3-Power`, `5-Flex`, `6-Flex` with exact active-leg downgrade payout tables)
            + Shin (1993) insider-trading root-finding devigging for heavy-juice props.
  - BK-524: Sport x Stat Scale-Aware Discrete NegBin PMF/CDF (exact integer `.0` push
            probability mass!) & Student-t_6 Yardage/Points Line-Gap Pricing (replacing
            flat `0.015 * gap`).
  - BK-525: Signed Multi-Sport Correlation & Anti-Cannibalization Slip Firewall
            (blocking negative cannibalization pairs while surfacing positive shootout /
            pace-up pairs across NFL, NBA, NHL, CFB).
  - BK-526: NBA Possession-Pace, Altitude B2B/3-in-4, Blowout Q4 Starter-Minute
            Truncation & Teammate Injury Usage-TS% Vacuum Engine.
  - BK-527: NHL Confirmed/Backup Goalie GSAx, Score-Effects SOG Funnel & Final-3-Min
            6v5 Empty-Net Goal Hazard Engine.
  - BK-528: CFB NCAA Sack-Deducted QB Rushing Yards Accounting Engine (where sacks count
            against official NCAA Rushing Yards!) & Halftime Blowout Throttle.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

from intelligence.kernels.out_of_box_dpi_kickoff_fatigue_trade_killline_v59 import (
    CANONICAL_TERMS_AND_CLEAN_ROOM_NOTICE,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_MULTISPORT_V59_JSON = REPO_ROOT / "data" / "engine" / "phase142_v59_multisport_pickem_dp_verdicts_2026_11_25.json"

# Official Flex / Power Payout Tables indexed by (active_non_pushed_legs, wins)
# When k legs Push or DNP-Reboot on a 5-Flex or 6-Flex slip, the slip downgrades to the
# corresponding (N - k)-leg Flex/Power payout schedule (1 leg active -> 1.0x refund; 0 active -> 1.0x refund).
FLEX_PAYOUT_TABLES: Dict[str, Dict[int, Dict[int, float]]] = {
    "6_flex": {
        6: {6: 25.0, 5: 2.0, 4: 0.4},
        5: {5: 10.0, 4: 2.0, 3: 0.4},
        4: {4: 5.0, 3: 1.5},
        3: {3: 2.25, 2: 1.25},
        2: {2: 3.0},
        1: {1: 1.0, 0: 1.0},
        0: {0: 1.0},
    },
    "5_flex": {
        5: {5: 10.0, 4: 2.0, 3: 0.4},
        4: {4: 5.0, 3: 1.5},
        3: {3: 2.25, 2: 1.25},
        2: {2: 3.0},
        1: {1: 1.0, 0: 1.0},
        0: {0: 1.0},
    },
    "3_power": {
        3: {3: 6.0},
        2: {2: 3.0},
        1: {1: 1.0, 0: 1.0},
        0: {0: 1.0},
    },
    "2_power": {
        2: {2: 3.0},
        1: {1: 1.0, 0: 1.0},
        0: {0: 1.0},
    },
}


def devig_shin_two_way(over_american: float, under_american: float) -> Tuple[float, float]:
    """BK-523: Shin (1993 Economic Journal) two-outcome insider-trading devigger.
    Corrects favorite-longshot bias on heavy-juice alt/main player props (e.g. -175/+135).
    For two outcomes with raw implied probabilities q1, q2 (S = q1 + q2 > 1), Shin's z
    satisfies exact closed-form / bisection root sum_i [ (sqrt(z^2 + 4*(1-z)*q_i^2/S) - z) / (2*(1-z)) ] = 1.
    """
    def _imp(odds: float) -> float:
        if odds < 0:
            return abs(odds) / (abs(odds) + 100.0)
        return 100.0 / (odds + 100.0)

    q1 = _imp(float(over_american))
    q2 = _imp(float(under_american))
    s = q1 + q2
    if s <= 1.000001:
        return round(q1 / max(s, 1e-9), 6), round(q2 / max(s, 1e-9), 6)

    lo, hi = 0.0, min(0.45, s - 1.0 + 0.05)
    for _ in range(45):
        mid = 0.5 * (lo + hi)
        denom = 2.0 * (1.0 - mid)
        p1 = (math.sqrt(mid * mid + 4.0 * (1.0 - mid) * (q1 * q1) / s) - mid) / denom
        p2 = (math.sqrt(mid * mid + 4.0 * (1.0 - mid) * (q2 * q2) / s) - mid) / denom
        if p1 + p2 > 1.0:
            lo = mid
        else:
            hi = mid
    z = 0.5 * (lo + hi)
    denom = 2.0 * (1.0 - z)
    p1 = (math.sqrt(z * z + 4.0 * (1.0 - z) * (q1 * q1) / s) - z) / denom
    p2 = 1.0 - p1
    return round(p1, 6), round(p2, 6)


def compute_exact_pickem_multinomial_slip_ev(
    legs: Sequence[Tuple[float, float, float]],
    slip_type: str = "6_flex",
) -> Dict[str, float]:
    """BK-523: Exact Dynamic Programming Evaluator over heterogeneous Pick'em legs
    `[(p_win_conditional_or_joint, p_push, p_dnp_reboot), ...]`.
    Here `p_win` is unconditional probability of winning the leg, `p_push` is exact
    integer-tie probability, `p_reboot` is DNP/injury reboot probability, and
    `p_loss = 1 - p_win - p_push - p_reboot`.
    """
    table = FLEX_PAYOUT_TABLES.get(slip_type, FLEX_PAYOUT_TABLES["6_flex"])
    # State DP over (active_legs_resolved, wins_count) -> probability mass
    dp: Dict[Tuple[int, int], float] = {(0, 0): 1.0}
    for p_w_raw, p_push_raw, p_reb_raw in legs:
        p_void = max(0.0, min(0.95, float(p_push_raw) + float(p_reb_raw)))
        p_w = max(0.0, min(1.0 - p_void, float(p_w_raw)))
        p_l = max(0.0, 1.0 - p_w - p_void)
        nxt: Dict[Tuple[int, int], float] = {}
        for (act, w), mass in dp.items():
            if p_w > 0.0:
                nxt[(act + 1, w + 1)] = nxt.get((act + 1, w + 1), 0.0) + mass * p_w
            if p_l > 0.0:
                nxt[(act + 1, w)] = nxt.get((act + 1, w), 0.0) + mass * p_l
            if p_void > 0.0:
                nxt[(act, w)] = nxt.get((act, w), 0.0) + mass * p_void
        dp = nxt

    expected_return = 0.0
    p_profit = 0.0
    p_downgraded = 0.0
    n_legs = len(legs)
    for (act, w), mass in dp.items():
        mult = table.get(act, {}).get(w, 0.0)
        expected_return += mass * mult
        if mult > 1.0:
            p_profit += mass
        if act < n_legs:
            p_downgraded += mass

    roi_pct = (expected_return - 1.0) * 100.0
    return {
        "expected_payout_multiplier": round(expected_return, 6),
        "slip_roi_pct": round(roi_pct, 4),
        "profit_probability": round(p_profit, 6),
        "push_or_reboot_downgrade_prob": round(p_downgraded, 6),
    }


_SPORT_STAT_DISCRETE_DISPERSION_R: Dict[Tuple[str, str], float] = {
    ("NHL", "pts"): 3.5,
    ("NHL", "points"): 3.5,
    ("NHL", "ast"): 2.8,
    ("NHL", "assists"): 2.8,
    ("NHL", "goals"): 4.5,
    ("NHL", "sog"): 5.8,
    ("NHL", "saves"): 16.0,
    ("NHL", "blocked_shots"): 3.2,
}

_DISCRETE_DISPERSION_R: Dict[str, float] = {
    "receptions": 5.5,
    "pass_tds": 8.0,
    "ints": 10.0,
    "rush_att": 7.5,
    "pass_att": 14.0,
    "pass_comp": 12.0,
    "threes": 4.2,
    "sog": 5.8,
    "goals": 4.5,
    "saves": 16.0,
    "reb": 8.5,
    "ast": 6.5,
    "stl": 2.8,
    "blk": 2.4,
    "stocks": 3.4,
    "tov": 4.5,
    "fg_made": 5.0,
}

_CONTINUOUS_SIGMA: Dict[str, float] = {
    "pass_yds": 64.0,
    "rec_yds": 28.0,
    "rush_yds": 24.0,
    "rush_rec_yds": 31.0,
    "pts": 6.8,
    "pra": 9.2,
}


def _negbin_pmf(k: int, mu: float, r: float) -> float:
    if k < 0 or mu <= 0.0:
        return 1.0 if (k == 0 and mu <= 0.0) else 0.0
    p = r / (r + mu)
    log_c = math.lgamma(k + r) - math.lgamma(k + 1.0) - math.lgamma(r)
    return math.exp(log_c + r * math.log(p) + k * math.log(1.0 - p))


def compute_scale_aware_prop_prob_and_push(
    stat_key: str,
    soft_line: float,
    sharp_mean_or_line: float,
    direction: str = "OVER",
    sharp_fair_prob_at_sharp_line: float = 0.50,
    sport: str = "",
) -> Dict[str, float]:
    """BK-524: Sport x Stat Scale-Aware Discrete NegBin / Continuous Logistic-t6
    Line-Gap Probability & Exact Integer `.0` Push Mass Estimator.

    Fixes the 12x discrete under-pricing & integer-push blindness of flat `0.015 * gap`!
    """
    sk = str(stat_key or "").lower().strip()
    sp = str(sport or "").upper().strip()
    side = str(direction or "OVER").upper().strip()
    is_integer_line = abs(float(soft_line) - round(float(soft_line))) < 1e-6

    r_val = _SPORT_STAT_DISCRETE_DISPERSION_R.get((sp, sk)) if sp else None
    if r_val is None and sk in _DISCRETE_DISPERSION_R:
        r_val = _DISCRETE_DISPERSION_R[sk]

    if r_val is not None:
        r = r_val
        p_target = min(0.92, max(0.08, float(sharp_fair_prob_at_sharp_line)))
        s_line = float(sharp_mean_or_line)
        s_is_int = abs(s_line - round(s_line)) < 1e-6

        def _cond_over_at_sharp(mu_cand: float) -> float:
            if s_is_int:
                ks = int(round(s_line))
                p_lt = sum(_negbin_pmf(k, mu_cand, r) for k in range(0, max(0, ks)))
                p_eq = _negbin_pmf(ks, mu_cand, r) if ks >= 0 else 0.0
                p_gt = max(0.0, 1.0 - p_lt - p_eq)
                return p_gt / max(1e-9, p_gt + p_lt)
            kf = int(math.floor(s_line))
            p_le = sum(_negbin_pmf(k, mu_cand, r) for k in range(0, max(0, kf + 1)))
            return max(0.0, 1.0 - p_le)

        lo_m, hi_m = 0.05, max(15.0, s_line * 3.0 + 10.0)
        for _ in range(40):
            mid_m = 0.5 * (lo_m + hi_m)
            if _cond_over_at_sharp(mid_m) < p_target:
                lo_m = mid_m
            else:
                hi_m = mid_m
        mu = 0.5 * (lo_m + hi_m)

        k_line = int(round(soft_line))
        if is_integer_line:
            p_less = sum(_negbin_pmf(k, mu, r) for k in range(0, max(0, k_line)))
            p_push = _negbin_pmf(k_line, mu, r) if k_line >= 0 else 0.0
            p_over = max(0.0, 1.0 - p_less - p_push)
            p_under = p_less
        else:
            k_floor = int(math.floor(float(soft_line)))
            p_under = sum(_negbin_pmf(k, mu, r) for k in range(0, max(0, k_floor + 1)))
            p_push = 0.0
            p_over = max(0.0, 1.0 - p_under)
    else:
        sigma = _CONTINUOUS_SIGMA.get(sk, max(3.5, 0.28 * max(1.0, float(sharp_mean_or_line))))
        p0 = min(0.92, max(0.08, float(sharp_fair_prob_at_sharp_line)))
        # Convert sharp_fair_prob at sharp_line into implied mean mu
        # Using logistic scale s = sigma / 1.702 (normal/t6 approximation)
        s_scale = sigma / 1.702
        mu_implied = float(sharp_mean_or_line) + s_scale * math.log(p0 / (1.0 - p0))
        if is_integer_line:
            # Continuity-corrected integer push band [L - 0.5, L + 0.5]
            cdf_hi = 1.0 / (1.0 + math.exp(-(float(soft_line) + 0.5 - mu_implied) / s_scale))
            cdf_lo = 1.0 / (1.0 + math.exp(-(float(soft_line) - 0.5 - mu_implied) / s_scale))
            p_push = max(0.0, cdf_hi - cdf_lo)
            p_over = max(0.0, 1.0 - cdf_hi)
            p_under = max(0.0, cdf_lo)
        else:
            cdf_l = 1.0 / (1.0 + math.exp(-(float(soft_line) - mu_implied) / s_scale))
            p_push = 0.0
            p_over = max(0.0, 1.0 - cdf_l)
            p_under = max(0.0, cdf_l)

    p_win = p_over if side == "OVER" else p_under
    p_loss = p_under if side == "OVER" else p_over
    cond_win = p_win / max(1e-9, p_win + p_loss)
    return {
        "p_win_unconditional": round(p_win, 6),
        "p_push_integer": round(p_push, 6),
        "p_loss_unconditional": round(p_loss, 6),
        "p_win_given_action": round(cond_win, 6),
    }


SIGNED_PAIR_CORRELATIONS: Dict[Tuple[str, str, str, bool], float] = {
    # (sport, stat_a, stat_b, same_team) -> rho
    ("NFL", "pass_yds", "rec_yds", True): 0.48,
    ("NFL", "pass_tds", "rec_yds", True): 0.35,
    ("NFL", "pass_yds", "pass_yds", False): 0.28,    # Game shootout bring-back
    ("NFL", "pass_yds", "rec_yds", False): 0.24,     # QB + opposing WR1 bring-back
    ("NFL", "pass_att", "rush_yds", True): -0.34,    # Game-script tug-of-war cannibalization!
    ("NFL", "rec_yds", "rec_yds", True): -0.18,      # Fixed-attempt target cannibalization!
    ("NBA", "pts", "ast", True): 0.24,               # PG Ast + Scorer Pts (different players)
    ("NBA", "pts", "pts", True): -0.22,              # Same-team high-USG shot cannibalization!
    ("NBA", "reb", "reb", True): -0.29,              # Same-team defensive glass cannibalization!
    ("NHL", "saves", "pts", True): -0.26,            # Score-effects: leading team faces fewer SOG!
    ("NHL", "saves", "sog", False): 0.44,            # Opposing skater SOG + Goalie Saves!
    ("CFB", "pass_yds", "rec_yds", True): 0.51,
    ("CFB", "pass_att", "rush_yds", True): -0.31,
}


def evaluate_pair_correlation_and_cannibalization(
    sport: str,
    stat_a: str,
    dir_a: str,
    stat_b: str,
    dir_b: str,
    same_team: bool,
) -> Dict[str, Any]:
    """BK-525: Multi-Sport Signed Correlation & Anti-Cannibalization Firewall."""
    sp = str(sport or "NFL").upper().strip()
    sa, sb = str(stat_a).lower().strip(), str(stat_b).lower().strip()
    key1 = (sp, sa, sb, bool(same_team))
    key2 = (sp, sb, sa, bool(same_team))
    base_rho = SIGNED_PAIR_CORRELATIONS.get(key1)
    if base_rho is None:
        base_rho = SIGNED_PAIR_CORRELATIONS.get(key2, 0.0)
    sign_mult = 1.0 if str(dir_a).upper() == str(dir_b).upper() else -1.0
    effective_rho = base_rho * sign_mult
    return {
        "base_stat_rho": round(base_rho, 4),
        "effective_directional_rho": round(effective_rho, 4),
        "is_cannibalized_negative_pair": bool(effective_rho <= -0.15),
        "is_synergistic_positive_pair": bool(effective_rho >= 0.20),
    }


def compute_nba_situational_prop_adjustment(
    base_minutes: float,
    base_pra_per_min: float,
    spread_abs: float,
    is_b2b_road: bool,
    is_high_altitude_venue: bool,
    vacated_team_usage_pct: float = 0.0,
    is_primary_star: bool = True,
) -> Dict[str, float]:
    """BK-526: NBA Blowout Q4 Starter-Minute Truncation, Altitude B2B/3-in-4 Fatigue
    & Non-Linear Usage-Efficiency Trade-Off (`+Delta USG% -> -0.125 Delta TS%`).
    """
    blowout_prob = 1.0 / (1.0 + math.exp(-(float(spread_abs) - 12.5) / 2.8))
    if is_primary_star:
        min_delta_blowout = -4.8 * blowout_prob
    else:
        min_delta_blowout = 3.2 * blowout_prob

    alt_b2b_min_tax = -1.6 if (is_b2b_road and is_high_altitude_venue) else (-0.8 if is_b2b_road else 0.0)
    proj_minutes = max(8.0, min(42.0, float(base_minutes) + min_delta_blowout + alt_b2b_min_tax))

    # Absorbed teammate usage lifts volume but incurs Nylon-Calculus efficiency drag (-0.125 TS% per +1% USG)
    absorbed_usg = max(0.0, float(vacated_team_usage_pct)) * (0.38 if is_primary_star else 0.22)
    efficiency_drag = 1.0 - 0.0045 * absorbed_usg
    rate_mult = (1.0 + 0.028 * absorbed_usg) * max(0.86, efficiency_drag)
    if is_b2b_road and is_high_altitude_venue:
        rate_mult *= 0.965

    proj_pra = proj_minutes * float(base_pra_per_min) * rate_mult
    return {
        "blowout_q4_truncation_prob": round(blowout_prob, 6),
        "projected_minutes": round(proj_minutes, 4),
        "projected_pra": round(proj_pra, 4),
        "net_pra_delta_vs_naive": round(proj_pra - float(base_minutes) * float(base_pra_per_min), 4),
    }


def compute_nhl_goalie_sog_and_empty_net_hazard(
    opp_base_sog: float,
    goalie_sv_pct: float,
    is_backup_b2b_goalie: bool,
    team_win_prob: float,
    close_game_final3min_prob: float = 0.44,
) -> Dict[str, float]:
    """BK-527: NHL Confirmed/Backup Goalie GSAx, Score-Effects SOG Funnel & 6v5 Empty-Net Hazard."""
    # Trailing teams shoot +13.8% more; leading favorites turtle (-7.5% SOG)
    score_effects_sog_mult = 1.0 + 0.22 * (float(team_win_prob) - 0.50)
    # Note: when team_win_prob > 0.50, OPPONENT trails more and shoots MORE at our goalie!
    proj_shots_against = max(18.0, float(opp_base_sog) * score_effects_sog_mult)
    eff_sv_pct = float(goalie_sv_pct) - (0.011 if is_backup_b2b_goalie else 0.0)
    eff_sv_pct = max(0.860, min(0.935, eff_sv_pct))
    proj_saves = proj_shots_against * eff_sv_pct

    # 6v5 empty-net goal hazard in final 3 minutes (~28.5% EN conversion when trailing by 1-2)
    empty_net_goal_prob = max(0.0, min(0.45, float(close_game_final3min_prob) * 0.285))
    return {
        "projected_shots_against": round(proj_shots_against, 4),
        "effective_save_pct": round(eff_sv_pct, 5),
        "projected_goalie_saves": round(proj_saves, 4),
        "empty_net_goal_prob": round(empty_net_goal_prob, 5),
    }


def compute_cfb_sack_adjusted_qb_rushing_projection(
    designed_rush_carries: float,
    designed_ypc: float,
    scramble_carries: float,
    scramble_ypc: float,
    projected_dropbacks: float,
    opp_pass_rush_sack_rate: float,
    spread_for_team: float = 0.0,
    mean_sack_loss_yds: float = -6.8,
) -> Dict[str, float]:
    """BK-528: CFB NCAA Official Box-Score Sack-as-Rushing-Yards Deduction Engine.
    In NCAA football (unlike NFL!), QB sack yardage is subtracted directly from official
    Player Rushing Yards on PrizePicks/Underdog (`league_id=15`)!
    """
    # Blowout H2 starter throttle when favored by >= 21 pts
    h2_throttle = 0.84 if float(spread_for_team) <= -21.0 else 1.0
    gross_rush_yds = (
        float(designed_rush_carries) * float(designed_ypc)
        + float(scramble_carries) * float(scramble_ypc)
    ) * h2_throttle
    expected_sacks = float(projected_dropbacks) * h2_throttle * max(0.01, min(0.22, float(opp_pass_rush_sack_rate)))
    sack_yardage_deduction = expected_sacks * float(mean_sack_loss_yds)
    ncaa_net_rush_yds = gross_rush_yds + sack_yardage_deduction
    return {
        "nfl_rules_gross_rush_yards": round(gross_rush_yds, 4),
        "expected_sacks_taken": round(expected_sacks, 4),
        "ncaa_sack_yardage_deduction": round(sack_yardage_deduction, 4),
        "ncaa_official_net_rush_yards": round(ncaa_net_rush_yds, 4),
    }


def run_phase142_multisport_and_pickem_dp_verifications(write_artifacts: bool = True) -> Dict[str, Any]:
    # 1. Verify Shin devigging corrects heavy-juice FLB vs multiplicative
    p_mult_fav, _ = (abs(-185) / 285.0) / ((abs(-185) / 285.0) + (100.0 / 245.0)), 0.0
    p_shin_fav, p_shin_dog = devig_shin_two_way(-185.0, 145.0)

    # 2. Verify Exact Multinomial Pick'em Flex DP on 6-Flex with integer push + DNP reboot
    clean_6flex = compute_exact_pickem_multinomial_slip_ev([(0.58, 0.0, 0.0)] * 6, "6_flex")
    integer_push_6flex = compute_exact_pickem_multinomial_slip_ev(
        [(0.52, 0.14, 0.02)] + [(0.57, 0.0, 0.01)] * 5, "6_flex"
    )

    # 3. Verify Scale-Aware Discrete NegBin vs Continuous Yardage 1-unit line-gap sensitivity
    rec_1unit = compute_scale_aware_prop_prob_and_push("receptions", 3.5, 4.5, "OVER", 0.50)
    passyds_1unit = compute_scale_aware_prop_prob_and_push("pass_yds", 244.5, 245.5, "OVER", 0.50)
    int_push_sog = compute_scale_aware_prop_prob_and_push("sog", 3.0, 3.1, "OVER", 0.50)

    # 4. Verify Anti-Cannibalization Firewall
    cannibal_nfl = evaluate_pair_correlation_and_cannibalization("NFL", "pass_att", "OVER", "rush_yds", "OVER", True)
    synergy_nhl = evaluate_pair_correlation_and_cannibalization("NHL", "saves", "OVER", "sog", "OVER", False)

    # 5. Verify NBA, NHL & CFB Structural Engines
    nba_blowout = compute_nba_situational_prop_adjustment(35.5, 1.28, 16.5, True, True, 0.0, True)
    nhl_underdog_goalie = compute_nhl_goalie_sog_and_empty_net_hazard(31.5, 0.912, False, 0.66, 0.48)
    cfb_qb_sack_trap = compute_cfb_sack_adjusted_qb_rushing_projection(8.0, 4.4, 3.5, 6.8, 36.0, 0.095, -6.5)

    assert p_shin_fav > p_mult_fav  # Shin assigns higher fair prob to heavy favorite (FLB correction)
    assert clean_6flex["slip_roi_pct"] > 25.0
    assert rec_1unit["p_win_unconditional"] > passyds_1unit["p_win_unconditional"] + 0.12
    assert int_push_sog["p_push_integer"] > 0.15
    assert cannibal_nfl["is_cannibalized_negative_pair"] is True
    assert synergy_nhl["is_synergistic_positive_pair"] is True
    assert nba_blowout["net_pra_delta_vs_naive"] < -5.0
    assert cfb_qb_sack_trap["ncaa_official_net_rush_yards"] < cfb_qb_sack_trap["nfl_rules_gross_rush_yards"] - 20.0

    payload = {
        "schema": "PHASE142_V59_MULTISPORT_PICKEM_DP_VERDICTS",
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "terms_and_clean_room_notices": CANONICAL_TERMS_AND_CLEAN_ROOM_NOTICE,
        "bk523_shin_and_multinomial_flex_dp": {
            "shin_heavy_fav_prob_minus185_plus145": p_shin_fav,
            "multiplicative_fav_prob_minus185_plus145": round(p_mult_fav, 6),
            "shin_sum_check": round(p_shin_fav + p_shin_dog, 6),
            "clean_6flex_at_58pct_roi_pct": clean_6flex["slip_roi_pct"],
            "heterogeneous_push_reboot_6flex": integer_push_6flex,
        },
        "bk524_scale_aware_negbin_and_integer_push": {
            "nfl_receptions_1unit_gap_over_prob": rec_1unit["p_win_unconditional"],
            "nfl_pass_yds_1yd_gap_over_prob": passyds_1unit["p_win_unconditional"],
            "nhl_sog_3_0_exact_integer_push_prob": int_push_sog["p_push_integer"],
        },
        "bk525_anti_cannibalization_firewall": {
            "nfl_same_team_pass_att_plus_rush_yds_over": cannibal_nfl,
            "nhl_goalie_saves_plus_opposing_sog_over": synergy_nhl,
        },
        "bk526_nba_blowout_altitude_engine": nba_blowout,
        "bk527_nhl_score_effects_empty_net_engine": nhl_underdog_goalie,
        "bk528_cfb_ncaa_sack_deducted_qb_rush_engine": cfb_qb_sack_trap,
    }
    if write_artifacts:
        OUT_MULTISPORT_V59_JSON.parent.mkdir(parents=True, exist_ok=True)
        OUT_MULTISPORT_V59_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="ascii")
    return payload


if __name__ == "__main__":
    out = run_phase142_multisport_and_pickem_dp_verifications(write_artifacts=True)
    print(json.dumps(out, indent=2))
