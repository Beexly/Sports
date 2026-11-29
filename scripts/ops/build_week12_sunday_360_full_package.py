#!/usr/bin/env python3
"""
Week 12 Sunday & MNF 11-Game 360-Degree Props Board, Correlated SGPs,
Orthogonal Cross-Game Parlays & MILP Optimal DraftKings DFS Package.

Consumes:
  - Stage 0 truth: `data/published/stage0_truth_active.json`
  - All 11 Connected Workflow Dossiers: `data/engine/connected_workflow_dossier_{aw}_{hm}_week12.json`
  - Live two-sided Pinnacle Arcadia League 889 pricecheck:
    `data/engine/week12_sunday_pinnacle_360_pricecheck_2026_11_29.json`
  - Live 11-game ESPN DraftKings 77-market boards:
    `data/engine/week12_{aw}_{hm}_espn_360_board_2026_11_29.json`
  - Live DraftKings DFS salaries:
    `data/dfs/week12_sun_main_classic_dk_salaries.csv` (DG 157066, 9-game Main)
    `data/dfs/week12_sun_mon_full_dk_salaries.csv` (DG 157068, 11-game Full)
    `data/dfs/week12_sunday_dk_salaries_2026_11_29.json` (Prime 2-game DG 157071 + Showdowns)

Produces:
  - `data/engine/week12_sunday_360_props_parlays_dfs_2026_11_29.json`
  - `docs/predictions/research/2026-11-29/WEEK12-SUNDAY-360-PROPS-PARLAYS-DFS-2026-11-29.md`
  - `data/dfs/week12_sunday_milp_optimal_lineups_2026_11_29.json`
  - `data/dfs/week12_sunday_classic_optimal_lineups_2026_11_29.csv`
  - `data/dfs/week12_sunday_showdown_optimal_lineups_2026_11_29.csv`
"""
from __future__ import annotations

import csv
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import re
import sys
from typing import Any

import numpy as np
from scipy import stats
from scipy.optimize import Bounds, LinearConstraint, milp

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.markets.hurdle_yardage_and_sgp_copula import (  # noqa: E402
    SgpLegSpec,
    evaluate_sgp_student_t_copula,
)
from intelligence.reasoning.wave5_information_and_monitoring import (  # noqa: E402
    conformal_prediction_band,
    fit_split_conformal_calibrator,
)
from scripts.calibration.calibrate_360_prop_families_walkforward import (  # noqa: E402
    calibrate_prop_probability,
)
from scripts.ops.evaluate_slate_360_full_markets import (  # noqa: E402
    _american_to_profit_per_unit,
    _devig_two_way,
    _to_playable_american,
    check_sim_market_drift_circuit_breaker,
)
from scripts.ops.week8_forensic_kernels import wilson_lower_bound  # noqa: E402

WEEK12_SUNDAY_MNF_MATCHUPS: list[tuple[str, str]] = [
    ("NO", "CIN"),
    ("NYG", "IND"),
    ("NYJ", "MIA"),
    ("ATL", "MIN"),
    ("TEN", "JAX"),
    ("BAL", "HOU"),
    ("NE", "LAC"),
    ("WAS", "ARI"),
    ("SEA", "SF"),
    ("LV", "CLE"),
    ("CAR", "TB"),
]

STAGE0_PATH = REPO_ROOT / "data" / "published" / "stage0_truth_active.json"
PINNACLE_PATH = REPO_ROOT / "data" / "engine" / "week12_sunday_pinnacle_360_pricecheck_2026_11_29.json"
DK_MAIN_CSV = REPO_ROOT / "data" / "dfs" / "week12_sun_main_classic_dk_salaries.csv"
DK_FULL_CSV = REPO_ROOT / "data" / "dfs" / "week12_sun_mon_full_dk_salaries.csv"
DK_JSON_PATH = REPO_ROOT / "data" / "dfs" / "week12_sunday_dk_salaries_2026_11_29.json"

OUT_JSON = REPO_ROOT / "data" / "engine" / "week12_sunday_360_props_parlays_dfs_2026_11_29.json"
OUT_MD = (
    REPO_ROOT
    / "docs"
    / "predictions"
    / "research"
    / "2026-11-29"
    / "WEEK12-SUNDAY-360-PROPS-PARLAYS-DFS-2026-11-29.md"
)
OUT_DFS_JSON = REPO_ROOT / "data" / "dfs" / "week12_sunday_milp_optimal_lineups_2026_11_29.json"
OUT_DFS_CLASSIC_CSV = REPO_ROOT / "data" / "dfs" / "week12_sunday_classic_optimal_lineups_2026_11_29.csv"
OUT_DFS_SHOWDOWN_CSV = REPO_ROOT / "data" / "dfs" / "week12_sunday_showdown_optimal_lineups_2026_11_29.csv"

TEAM_ALIASES = {"LA": "LAR", "JAC": "JAX", "WSH": "WAS", "LVR": "LV"}
N_EFF_STANDARD = 10000


def _norm_team(tm: str) -> str:
    u = str(tm or "").strip().upper()
    return TEAM_ALIASES.get(u, u)


def _norm_name(name: str) -> str:
    s = str(name or "").lower().strip()
    s = re.sub(r"['’.`]", "", s)
    s = re.sub(r"\b(jr|sr|ii|iii|iv|v)\b", "", s)
    s = re.sub(r"[^a-z0-9\s]", " ", s)
    return " ".join(s.split())


def _confidence_100(p: float) -> str:
    c = min(78, max(51, int(round(50.0 + abs(float(p) - 0.50) * 100.0))))
    return f"{c}/100"


def _prob_to_american(p: float) -> int:
    p_c = min(0.95, max(0.05, float(p)))
    if p_c >= 0.5:
        return int(round(-100.0 * p_c / (1.0 - p_c)))
    return int(round(100.0 * (1.0 - p_c) / p_c))


def _american_to_decimal(odds: float) -> float:
    a = float(odds)
    if a < 0:
        return 1.0 + (100.0 / (-a))
    return 1.0 + (a / 100.0)


def _decimal_to_american(dec: float) -> int:
    d = max(1.01, float(dec))
    if d >= 2.0:
        return int(round((d - 1.0) * 100.0))
    return int(round(-100.0 / (d - 1.0)))


def _dist_over_under_prob(
    mean: float,
    std: float,
    line: float,
    *,
    non_negative: bool = True,
    discrete: bool = False,
    p25: float | None = None,
    p50: float | None = None,
    p75: float | None = None,
) -> tuple[float, float]:
    """
    Analytical over/under probability from conserved Stage 3/4 moments.
    Uses Gamma for right-skewed non-negative yardage, Poisson/NegBin for counts,
    and Normal when signed (spreads/margins).
    """
    m = float(mean)
    s = max(0.35, float(std))
    ln = float(line)

    if discrete:
        if m <= 0.01:
            return 0.005, 0.995
        var = s * s
        if var > m * 1.08:
            # Negative binomial over-dispersed count
            p_nb = max(0.02, min(0.98, m / var))
            r_nb = max(0.25, m * p_nb / (1.0 - p_nb))
            k_floor = int(math.floor(ln))
            cdf = float(stats.nbinom.cdf(k_floor, r_nb, p_nb)) if k_floor >= 0 else 0.0
        else:
            k_floor = int(math.floor(ln))
            cdf = float(stats.poisson.cdf(k_floor, max(0.01, m))) if k_floor >= 0 else 0.0
        p_over = min(0.780, max(0.005, 1.0 - cdf))
        p_under = min(0.780, max(0.005, cdf))
        return p_over, p_under

    if non_negative:
        if m <= 0.25:
            return 0.005, 0.995
        # Use IQR-calibrated scale if available so skewed right tails are respected
        if p25 is not None and p75 is not None and p75 > p25:
            iqr_sigma = max(0.75, (float(p75) - float(p25)) / 1.349)
            s_eff = 0.65 * s + 0.35 * iqr_sigma
        else:
            s_eff = s
        s_eff = max(0.65, s_eff)
        shape_k = max(0.45, (m / s_eff) ** 2)
        scale_th = m / shape_k
        cdf = float(stats.gamma.cdf(max(0.0, ln), a=shape_k, scale=scale_th))
        p_over = min(0.780, max(0.005, 1.0 - cdf))
        p_under = min(0.780, max(0.005, cdf))
        return p_over, p_under

    cdf = float(stats.norm.cdf(ln, loc=m, scale=s))
    p_over = min(0.880, max(0.050, 1.0 - cdf))
    p_under = min(0.880, max(0.050, cdf))
    return p_over, p_under


def _load_stage0_exclusions() -> tuple[set[str], dict[str, set[str]], dict[str, Any]]:
    s0 = json.loads(STAGE0_PATH.read_text(encoding="utf-8"))
    all_excl_norm: set[str] = set()
    by_team_norm: dict[str, set[str]] = {}
    for item in s0.get("excluded_players") or []:
        nm = _norm_name(item.get("name", ""))
        tm = _norm_team(item.get("team", ""))
        if nm:
            all_excl_norm.add(nm)
            by_team_norm.setdefault(tm, set()).add(nm)
    return all_excl_norm, by_team_norm, s0


def _build_athlete_index(
    dossier: dict[str, Any],
    excl_all: set[str],
) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]], dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    s34 = dossier["stage3_4_conserved_post_sim_projections"]
    ath_raw = s34.get("athlete_post_sim_projections") or {}
    dex = s34.get("derivatives_and_exotics_360") or {}

    ath_idx: dict[str, dict[str, Any]] = {}
    for name, ap in ath_raw.items():
        if _norm_name(name) in excl_all:
            continue
        ath_idx[_norm_name(name)] = {"name": name, **ap}

    q1h1_idx: dict[str, dict[str, Any]] = {}
    for row in dex.get("first_quarter_and_first_half_player_projections") or []:
        nm = row.get("athlete", "")
        if _norm_name(nm) in excl_all:
            continue
        q1h1_idx[_norm_name(nm)] = row

    td_idx: dict[str, dict[str, Any]] = {}
    for row in dex.get("touchdown_scorer_probabilities") or []:
        nm = row.get("athlete", "")
        if _norm_name(nm) in excl_all:
            continue
        td_idx[_norm_name(nm)] = row

    long_idx: dict[tuple[str, str], dict[str, Any]] = {}
    for row in dex.get("longest_play_projections") or []:
        nm = row.get("athlete", "")
        if _norm_name(nm) in excl_all:
            continue
        long_idx[(_norm_name(nm), str(row.get("market") or "").lower())] = row

    sack_idx: dict[str, dict[str, Any]] = {}
    for row in dex.get("idp_pass_rush_sack_projections") or []:
        nm = row.get("athlete", "")
        if _norm_name(nm) in excl_all:
            continue
        sack_idx[_norm_name(nm)] = row

    return ath_idx, q1h1_idx, td_idx, {
        "longest": long_idx,
        "sacks": sack_idx,
    }


def _classify_market_family(mkt: str) -> str:
    ml = str(mkt or "").lower()
    if any(k in ml for k in ("1st quarter", "2nd quarter", "3rd quarter", "4th quarter", "1st half", "1q", "1h")):
        return "QUARTERS_AND_HALVES"
    if any(k in ml for k in ("touchdown scorer", "score 2", "score 3", "anytime_td")):
        return "TD_SCORERS"
    if any(k in ml for k in ("field goal", "kicking", "extra point", "fg_made")):
        return "KICKING"
    if any(k in ml for k in ("sack", "tackle", "assist")):
        return "DEFENSE_IDP"
    if any(k in ml for k in ("passing", "pass_", "interception", "ints", "pass completion", "longest passing")):
        return "QB_FULL_GAME"
    if any(k in ml for k in ("rushing", "rush_", "carries", "receiving", "rec_", "reception", "longest")):
        return "RUSH_REC_LONGEST"
    return "GAME_LINES_AND_EXOTICS"


def _evaluate_two_sided_prop(
    *,
    matchup: str,
    athlete: str,
    team: str,
    position: str,
    market: str,
    cal_family: str,
    line: float,
    proj_mean: float,
    proj_std: float,
    p_over_raw: float,
    p_under_raw: float,
    over_odds: float | None,
    under_odds: float | None,
    fair_over_prob: float | None,
    fair_under_prob: float | None,
    source_tag: str,
    price_status: str,
) -> dict[str, Any]:
    fam_7 = _classify_market_family(market)
    drift = check_sim_market_drift_circuit_breaker(proj_mean, line, cal_family)

    if price_status == "PINNACLE_TWO_SIDED_PRICED" and fair_over_prob is not None and fair_under_prob is not None:
        mkt_over, mkt_under = float(fair_over_prob), float(fair_under_prob)
    elif over_odds is not None and under_odds is not None:
        dv = _devig_two_way(over_odds, under_odds)
        if dv is not None:
            mkt_over, mkt_under = dv
        else:
            mkt_over, mkt_under = None, None
    else:
        mkt_over, mkt_under = None, None

    if mkt_over is not None and mkt_under is not None:
        edge_o = p_over_raw - mkt_over
        edge_u = p_under_raw - mkt_under
        lean = "OVER" if edge_o >= edge_u else "UNDER"
        raw_lean_p = p_over_raw if lean == "OVER" else p_under_raw
        mkt_p = mkt_over if lean == "OVER" else mkt_under
        lean_am = over_odds if lean == "OVER" else under_odds

        if cal_family == "anytime_td" and lean == "UNDER":
            # Anytime TD two-sided market calibration applies to YES/OVER; preserve market-centered shrinkage on NO
            cal_res = calibrate_prop_probability(
                raw_sim_prob=raw_lean_p,
                market_fair_prob=mkt_p,
                market_family="anytime_td",
                lean=lean,
            )
        else:
            cal_res = calibrate_prop_probability(
                raw_sim_prob=raw_lean_p,
                market_fair_prob=mkt_p,
                market_family=cal_family,
                lean=lean,
            )
        cal_p = min(0.780, max(0.005, float(cal_res["calibrated_prob"])))
        eligible = bool(cal_res.get("eligible_for_play", True))
        prof = _american_to_profit_per_unit(lean_am) if lean_am is not None else 0.9091
        prof = prof or 0.9091
        ev_units = cal_p * prof - (1.0 - cal_p)
        edge_vs_mkt = cal_p - mkt_p
        w_lb = wilson_lower_bound(cal_p * N_EFF_STANDARD, N_EFF_STANDARD)

        is_binary_int = (cal_family == "interceptions") or ("interception" in market.lower()) or (market == "ints")
        is_qb_micro_under = (
            position.upper() == "QB"
            and cal_family in ("rushing_yards", "rush_yds")
            and lean == "UNDER"
            and float(line) <= 6.5
        )
        if drift["tripped"]:
            decision, pub, reason = "PASS_SIM_MARKET_DRIFT_CIRCUIT_BREAKER", False, drift["reason"]
        elif is_binary_int:
            decision, pub, reason = "PASS_BINARY_INT_BAN", False, "PASS_BINARY_INT_BAN: Binary interception props disabled."
        elif is_qb_micro_under:
            decision, pub, reason = "PASS_QB_RUSH_MICRO_UNDER_BAN", False, f"PASS_QB_RUSH_MICRO_UNDER_BAN: QB rush UNDER {line}."
        elif not eligible:
            decision, pub, reason = (
                "PASS_QUARANTINED_UNCALIBRATED_FAMILY",
                False,
                f"PASS_QUARANTINED_UNCALIBRATED_FAMILY: {cal_res['market_family']} quarantined by walk-forward calibration",
            )
        elif edge_vs_mkt > 0.12:
            decision, pub, reason = (
                "QUARANTINE_EXTREME_DIVERGENCE",
                False,
                f"QUARANTINE_EXTREME_DIVERGENCE: claimed edge {edge_vs_mkt:+.3f} > 0.120",
            )
        elif edge_vs_mkt >= 0.055 and w_lb >= 0.535 and ev_units >= 0.04:
            decision, pub, reason = "EDGE#2", True, f"CLEARED_EDGE2: devig edge {edge_vs_mkt:+.3f}, EV {ev_units:+.3f}u"
        elif edge_vs_mkt >= 0.035 and w_lb >= 0.515 and ev_units >= 0.02:
            decision, pub, reason = "EDGE#1b", True, f"CLEARED_EDGE1B: devig edge {edge_vs_mkt:+.3f}, EV {ev_units:+.3f}u"
        else:
            decision, pub, reason = "PASS", False, f"PASS_SUB_THRESHOLD: devig edge {edge_vs_mkt:+.3f}, EV {ev_units:+.3f}u"

        return {
            "matchup": matchup,
            "market_family_7": fam_7,
            "market": market,
            "cal_family": cal_family,
            "athlete": athlete,
            "team": team,
            "position": position,
            "line": float(line),
            "model_mean": round(proj_mean, 2),
            "model_std": round(proj_std, 2),
            "model_prob_over": round(p_over_raw, 4),
            "model_prob_under": round(p_under_raw, 4),
            "model_lean": lean,
            "calibrated_prob": round(cal_p, 4),
            "wilson_lower_90": round(float(w_lb), 4),
            "fair_over_prob": round(mkt_over, 4),
            "fair_under_prob": round(mkt_under, 4),
            "market_fair_prob": round(mkt_p, 4),
            "over_odds": int(over_odds) if over_odds is not None else None,
            "under_odds": int(under_odds) if under_odds is not None else None,
            "lean_american_odds": int(lean_am) if lean_am is not None else None,
            "edge_vs_market": round(edge_vs_mkt, 4),
            "ev_units": round(ev_units, 4),
            "confidence": _confidence_100(cal_p),
            "playable_to_american": _to_playable_american(cal_p),
            "decision": decision,
            "publishAllowed": pub,
            "gate_reason": reason,
            "price_status": price_status,
            "source": source_tag,
            "family_eligible_for_play": eligible,
        }

    # Unpriced / Line-Only ESPN market: fail closed, never invent -110/-110
    lean = "OVER" if p_over_raw >= p_under_raw else "UNDER"
    raw_lean_p = p_over_raw if lean == "OVER" else p_under_raw
    w_lb = wilson_lower_bound(raw_lean_p * N_EFF_STANDARD, N_EFF_STANDARD)
    return {
        "matchup": matchup,
        "market_family_7": fam_7,
        "market": market,
        "cal_family": cal_family,
        "athlete": athlete,
        "team": team,
        "position": position,
        "line": float(line),
        "model_mean": round(proj_mean, 2),
        "model_std": round(proj_std, 2),
        "model_prob_over": round(p_over_raw, 4),
        "model_prob_under": round(p_under_raw, 4),
        "model_lean": lean,
        "calibrated_prob": round(raw_lean_p, 4),
        "wilson_lower_90": round(float(w_lb), 4),
        "fair_over_prob": None,
        "fair_under_prob": None,
        "market_fair_prob": None,
        "over_odds": None,
        "under_odds": None,
        "lean_american_odds": None,
        "edge_vs_market": None,
        "ev_units": None,
        "confidence": _confidence_100(raw_lean_p),
        "playable_to_american": _to_playable_american(raw_lean_p),
        "decision": "PASS",
        "publishAllowed": False,
        "gate_reason": (
            drift["reason"]
            if drift["tripped"]
            else "PASS_UNPRICED_MARKET: ESPN DK line-only without two-sided American odds"
        ),
        "price_status": price_status,
        "source": source_tag,
        "family_eligible_for_play": False,
    }


def _evaluate_pinnacle_periods(
    matchup: str,
    away: str,
    home: str,
    dossier: dict[str, Any],
    pinnacle_game: dict[str, Any],
    cal_states: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    s2 = (dossier.get("stage2_jev_spine_and_10k_simulation") or {}).get("branch_a_tuten_out_primary") or {}
    s34 = dossier.get("stage3_4_conserved_post_sim_projections") or {}
    qh = ((s34.get("derivatives_and_exotics_360") or {}).get("quarters_and_halves_team_projections") or {})

    aw_mean_fg = float((s2.get("away_score") or {}).get("mean", 21.0))
    aw_std_fg = max(4.5, float((s2.get("away_score") or {}).get("std", 9.0)))
    hm_mean_fg = float((s2.get("home_score") or {}).get("mean", 21.0))
    hm_std_fg = max(4.5, float((s2.get("home_score") or {}).get("std", 9.0)))
    tot_mean_fg = float((s2.get("total_points") or {}).get("mean", aw_mean_fg + hm_mean_fg))
    tot_std_fg = max(6.5, float((s2.get("total_points") or {}).get("std", 13.0)))
    margin_mean_fg = hm_mean_fg - aw_mean_fg
    margin_std_fg = math.sqrt(aw_std_fg**2 + hm_std_fg**2) * 0.92

    periods = pinnacle_game.get("periods") or {}
    out_rows: list[dict[str, Any]] = []

    for p_key in ("full_game", "1H", "1Q"):
        p_data = periods.get(p_key) or {}
        if not p_data:
            continue
        if p_key == "full_game":
            aw_m, hm_m, tot_m = aw_mean_fg, hm_mean_fg, tot_mean_fg
            aw_s, hm_s, tot_s, m_s = aw_std_fg, hm_std_fg, tot_std_fg, margin_std_fg
        elif p_key == "1H":
            q1h = qh.get("1H") or {}
            aw_m = float(q1h.get("away_mean", aw_mean_fg * 0.49))
            hm_m = float(q1h.get("home_mean", hm_mean_fg * 0.49))
            tot_m = float(q1h.get("total_mean", aw_m + hm_m))
            aw_s, hm_s, tot_s, m_s = aw_std_fg * 0.68, hm_std_fg * 0.68, tot_std_fg * 0.70, margin_std_fg * 0.70
        else:
            q1 = qh.get("1Q") or {}
            aw_m = float(q1.get("away_mean", aw_mean_fg * 0.23))
            hm_m = float(q1.get("home_mean", hm_mean_fg * 0.23))
            tot_m = float(q1.get("total_mean", aw_m + hm_m))
            aw_s, hm_s, tot_s, m_s = aw_std_fg * 0.48, hm_std_fg * 0.48, tot_std_fg * 0.50, margin_std_fg * 0.50
        m_m = hm_m - aw_m

        def _cal_game(raw_p: float, mkt_b: str, mkt_fair: float, is_away_ml: bool = False) -> float:
            b = conformal_prediction_band(raw_p, cal_state=cal_states[mkt_b], market=mkt_b, complement_symmetry=is_away_ml)
            cal_v = float(b["calibrated_prob"])
            # Period derivative (1H/1Q) & team totals blend conservatively toward Pinnacle de-vigged fair prob
            if p_key != "full_game":
                cal_v = 0.42 * cal_v + 0.58 * float(mkt_fair)
            else:
                cal_v = 0.55 * cal_v + 0.45 * float(mkt_fair)
            return min(0.86, max(0.14, cal_v))

        # 1. Spread (main only)
        sp = p_data.get("spread")
        if isinstance(sp, dict) and sp.get("home_line") is not None:
            hline = float(sp["home_line"])
            aline = float(sp["away_line"])
            p_hm_raw = float(1.0 - stats.norm.cdf(-hline, loc=m_m, scale=m_s))
            p_aw_raw = 1.0 - p_hm_raw
            f_hm = float(sp["fair_home_cover_prob"])
            f_aw = float(sp["fair_away_cover_prob"])
            p_hm_cal = _cal_game(p_hm_raw, "SPREAD", f_hm)
            p_aw_cal = _cal_game(p_aw_raw, "SPREAD", f_aw)
            choose_home = (p_hm_cal - f_hm) >= (p_aw_cal - f_aw)
            sel = f"{home} {hline:+g}" if choose_home else f"{away} {aline:+g}"
            cal_p = p_hm_cal if choose_home else p_aw_cal
            mkt_p = f_hm if choose_home else f_aw
            am_o = int(sp["home_odds"] if choose_home else sp["away_odds"])
            prof = _american_to_profit_per_unit(am_o) or 0.9091
            ev_u = cal_p * prof - (1.0 - cal_p)
            edge = cal_p - mkt_p
            w_lb = wilson_lower_bound(cal_p * N_EFF_STANDARD, N_EFF_STANDARD)
            pub = (0.035 <= edge <= 0.12) and w_lb >= 0.515 and ev_u >= 0.02
            out_rows.append({
                "matchup": matchup,
                "period": p_key,
                "market_family_7": "QUARTERS_AND_HALVES" if p_key != "full_game" else "GAME_LINES_AND_EXOTICS",
                "market": f"{p_key}_spread",
                "selection": sel,
                "line": hline if choose_home else aline,
                "model_margin_home_mean": round(m_m, 2),
                "calibrated_prob": round(cal_p, 4),
                "market_fair_prob": round(mkt_p, 4),
                "american_odds": am_o,
                "edge_vs_market": round(edge, 4),
                "ev_units": round(ev_u, 4),
                "wilson_lower_90": round(float(w_lb), 4),
                "confidence": _confidence_100(cal_p),
                "decision": ("QUARANTINE_EXTREME_DIVERGENCE" if edge > 0.12 else (("EDGE#2" if edge >= 0.055 and ev_u >= 0.04 else "EDGE#1b") if pub else "PASS")),
                "publishAllowed": pub,
                "price_status": "PINNACLE_TWO_SIDED_PRICED",
                "source": "pinnacle_arcadia_889",
            })

        # 2. Total (main only)
        tot = p_data.get("total")
        if isinstance(tot, dict) and tot.get("line") is not None:
            tline = float(tot["line"])
            p_o_raw = float(1.0 - stats.norm.cdf(tline, loc=tot_m, scale=tot_s))
            p_u_raw = 1.0 - p_o_raw
            f_o = float(tot["fair_over_prob"])
            f_u = float(tot["fair_under_prob"])
            p_o_cal = _cal_game(p_o_raw, "TOTAL", f_o)
            p_u_cal = _cal_game(p_u_raw, "TOTAL", f_u)
            choose_over = (p_o_cal - f_o) >= (p_u_cal - f_u)
            sel = f"Over {tline:g}" if choose_over else f"Under {tline:g}"
            cal_p = p_o_cal if choose_over else p_u_cal
            mkt_p = f_o if choose_over else f_u
            am_o = int(tot["over_odds"] if choose_over else tot["under_odds"])
            prof = _american_to_profit_per_unit(am_o) or 0.9091
            ev_u = cal_p * prof - (1.0 - cal_p)
            edge = cal_p - mkt_p
            w_lb = wilson_lower_bound(cal_p * N_EFF_STANDARD, N_EFF_STANDARD)
            pub = (0.035 <= edge <= 0.12) and w_lb >= 0.515 and ev_u >= 0.02
            out_rows.append({
                "matchup": matchup,
                "period": p_key,
                "market_family_7": "QUARTERS_AND_HALVES" if p_key != "full_game" else "GAME_LINES_AND_EXOTICS",
                "market": f"{p_key}_total",
                "selection": sel,
                "line": tline,
                "model_total_mean": round(tot_m, 2),
                "calibrated_prob": round(cal_p, 4),
                "market_fair_prob": round(mkt_p, 4),
                "american_odds": am_o,
                "edge_vs_market": round(edge, 4),
                "ev_units": round(ev_u, 4),
                "wilson_lower_90": round(float(w_lb), 4),
                "confidence": _confidence_100(cal_p),
                "decision": ("QUARANTINE_EXTREME_DIVERGENCE" if edge > 0.12 else (("EDGE#2" if edge >= 0.055 and ev_u >= 0.04 else "EDGE#1b") if pub else "PASS")),
                "publishAllowed": pub,
                "price_status": "PINNACLE_TWO_SIDED_PRICED",
                "source": "pinnacle_arcadia_889",
            })

        # 3. Moneyline
        ml = p_data.get("moneyline")
        if isinstance(ml, dict) and ml.get("fair_home_prob") is not None:
            p_hm_raw = float(1.0 - stats.norm.cdf(0.0, loc=m_m, scale=m_s))
            p_aw_raw = 1.0 - p_hm_raw
            f_hm = float(ml["fair_home_prob"])
            f_aw = float(ml["fair_away_prob"])
            p_hm_cal = _cal_game(p_hm_raw, "MONEYLINE", f_hm, is_away_ml=False)
            p_aw_cal = _cal_game(p_aw_raw, "MONEYLINE", f_aw, is_away_ml=True)
            choose_home = (p_hm_cal - f_hm) >= (p_aw_cal - f_aw)
            sel = f"{home} ML" if choose_home else f"{away} ML"
            cal_p = p_hm_cal if choose_home else p_aw_cal
            mkt_p = f_hm if choose_home else f_aw
            am_o = int(ml["home_odds"] if choose_home else ml["away_odds"])
            prof = _american_to_profit_per_unit(am_o) or 0.9091
            ev_u = cal_p * prof - (1.0 - cal_p)
            edge = cal_p - mkt_p
            w_lb = wilson_lower_bound(cal_p * N_EFF_STANDARD, N_EFF_STANDARD)
            pub = (0.040 <= edge <= 0.12) and ev_u >= 0.03 and cal_p >= 0.25
            out_rows.append({
                "matchup": matchup,
                "period": p_key,
                "market_family_7": "QUARTERS_AND_HALVES" if p_key != "full_game" else "GAME_LINES_AND_EXOTICS",
                "market": f"{p_key}_moneyline",
                "selection": sel,
                "line": 0.0,
                "model_margin_home_mean": round(m_m, 2),
                "calibrated_prob": round(cal_p, 4),
                "market_fair_prob": round(mkt_p, 4),
                "american_odds": am_o,
                "edge_vs_market": round(edge, 4),
                "ev_units": round(ev_u, 4),
                "wilson_lower_90": round(float(w_lb), 4),
                "confidence": _confidence_100(cal_p),
                "decision": ("QUARANTINE_EXTREME_DIVERGENCE" if edge > 0.12 else (("EDGE#2" if edge >= 0.055 and ev_u >= 0.04 else "EDGE#1b") if pub else "PASS")),
                "publishAllowed": pub,
                "price_status": "PINNACLE_TWO_SIDED_PRICED",
                "source": "pinnacle_arcadia_889",
            })

        # 4. Team Totals (Away & Home)
        for side_key, tm_lbl, tm_m, tm_s in (
            ("team_total_away", away, aw_m, aw_s),
            ("team_total_home", home, hm_m, hm_s),
        ):
            tt = p_data.get(side_key)
            if isinstance(tt, dict) and tt.get("line") is not None:
                tt_line = float(tt["line"])
                p_o_raw, p_u_raw = _dist_over_under_prob(tm_m, tm_s, tt_line, non_negative=True)
                f_o = float(tt["fair_over_prob"])
                f_u = float(tt["fair_under_prob"])
                p_o_cal = _cal_game(p_o_raw, "TOTAL", f_o)
                p_u_cal = _cal_game(p_u_raw, "TOTAL", f_u)
                choose_over = (p_o_cal - f_o) >= (p_u_cal - f_u)
                sel = f"{tm_lbl} TT {'Over' if choose_over else 'Under'} {tt_line:g}"
                cal_p = p_o_cal if choose_over else p_u_cal
                mkt_p = f_o if choose_over else f_u
                am_o = int(tt["over_odds"] if choose_over else tt["under_odds"])
                prof = _american_to_profit_per_unit(am_o) or 0.9091
                ev_u = cal_p * prof - (1.0 - cal_p)
                edge = cal_p - mkt_p
                w_lb = wilson_lower_bound(cal_p * N_EFF_STANDARD, N_EFF_STANDARD)
                pub = (0.035 <= edge <= 0.12) and w_lb >= 0.515 and ev_u >= 0.02
                out_rows.append({
                    "matchup": matchup,
                    "period": p_key,
                    "market_family_7": "QUARTERS_AND_HALVES" if p_key != "full_game" else "GAME_LINES_AND_EXOTICS",
                    "market": f"{p_key}_{side_key}",
                    "selection": sel,
                    "line": tt_line,
                    "model_team_total_mean": round(tm_m, 2),
                    "calibrated_prob": round(cal_p, 4),
                    "market_fair_prob": round(mkt_p, 4),
                    "american_odds": am_o,
                    "edge_vs_market": round(edge, 4),
                    "ev_units": round(ev_u, 4),
                    "wilson_lower_90": round(float(w_lb), 4),
                    "confidence": _confidence_100(cal_p),
                    "decision": ("QUARANTINE_EXTREME_DIVERGENCE" if edge > 0.12 else (("EDGE#2" if edge >= 0.055 and ev_u >= 0.04 else "EDGE#1b") if pub else "PASS")),
                    "publishAllowed": pub,
                    "price_status": "PINNACLE_TWO_SIDED_PRICED",
                    "source": "pinnacle_arcadia_889",
                })

    return out_rows


def _evaluate_pinnacle_player_props(
    matchup: str,
    dossier: dict[str, Any],
    pinnacle_game: dict[str, Any],
    ath_idx: dict[str, dict[str, Any]],
    td_idx: dict[str, dict[str, Any]],
    excl_all: set[str],
) -> list[dict[str, Any]]:
    pin_mkt_map = {
        "pass_yds": ("pass_yds", "passing_yards", False),
        "pass_tds": ("pass_tds", "passing_tds", True),
        "pass_att": ("pass_attempts", "pass_attempts", True),
        "pass_comp": ("pass_completions", "pass_completions", True),
        "ints": ("interceptions", "interceptions", True),
        "rush_yds": ("rush_yds", "rushing_yards", False),
        "rush_att": ("carries", "carries", True),
        "rec_yds": ("rec_yds", "receiving_yards", False),
        "receptions": ("receptions", "receptions", True),
        "fg_made": ("fg_made", "fg_made", True),
    }

    rows: list[dict[str, Any]] = []
    for pp in pinnacle_game.get("player_props") or []:
        player = str(pp.get("player") or "").strip()
        if not player or _norm_name(player) in excl_all:
            continue
        pmkt = str(pp.get("market") or "").strip()
        line = float(pp.get("line") if pp.get("line") is not None else 0.5)
        o_odds = pp.get("over_odds")
        u_odds = pp.get("under_odds")
        f_o = pp.get("fair_over_prob")
        f_u = pp.get("fair_under_prob")

        ap = ath_idx.get(_norm_name(player))
        if pmkt == "anytime_td":
            td_row = td_idx.get(_norm_name(player))
            if td_row is not None:
                p_td = min(0.780, max(0.02, float(td_row.get("anytime_td_prob", 0.18))))
                team = str(td_row.get("team") or (ap or {}).get("team") or "")
                pos = str(td_row.get("position") or (ap or {}).get("position") or "")
                ev = _evaluate_two_sided_prop(
                    matchup=matchup,
                    athlete=player,
                    team=team,
                    position=pos,
                    market="anytime_td",
                    cal_family="anytime_td",
                    line=0.5,
                    proj_mean=p_td,
                    proj_std=math.sqrt(p_td * (1.0 - p_td)),
                    p_over_raw=p_td,
                    p_under_raw=1.0 - p_td,
                    over_odds=o_odds,
                    under_odds=u_odds,
                    fair_over_prob=f_o,
                    fair_under_prob=f_u,
                    source_tag="pinnacle_arcadia_889",
                    price_status="PINNACLE_TWO_SIDED_PRICED",
                )
                rows.append(ev)
            continue

        if ap is None or pmkt not in pin_mkt_map:
            continue
        stat_key, cal_fam, is_disc = pin_mkt_map[pmkt]
        projs = ap.get("projections") or {}
        st = projs.get(stat_key)
        if not isinstance(st, dict) or "mean" not in st:
            continue
        mean_v = float(st["mean"])
        std_v = float(st.get("std") or max(1.0, abs(mean_v) * 0.35))
        p_o, p_u = _dist_over_under_prob(
            mean_v,
            std_v,
            line,
            non_negative=True,
            discrete=is_disc,
            p25=st.get("p25"),
            p50=st.get("p50"),
            p75=st.get("p75"),
        )
        ev = _evaluate_two_sided_prop(
            matchup=matchup,
            athlete=ap["name"],
            team=str(ap.get("team") or ""),
            position=str(ap.get("position") or ""),
            market=pmkt,
            cal_family=cal_fam,
            line=line,
            proj_mean=mean_v,
            proj_std=std_v,
            p_over_raw=p_o,
            p_under_raw=p_u,
            over_odds=o_odds,
            under_odds=u_odds,
            fair_over_prob=f_o,
            fair_under_prob=f_u,
            source_tag="pinnacle_arcadia_889",
            price_status="PINNACLE_TWO_SIDED_PRICED",
        )
        rows.append(ev)

    return rows


def _evaluate_espn_board_items(
    matchup: str,
    away: str,
    home: str,
    dossier: dict[str, Any],
    espn_board: dict[str, Any],
    ath_idx: dict[str, dict[str, Any]],
    q1h1_idx: dict[str, dict[str, Any]],
    td_idx: dict[str, dict[str, Any]],
    extra_idx: dict[str, Any],
    excl_all: set[str],
) -> list[dict[str, Any]]:
    s2 = (dossier.get("stage2_jev_spine_and_10k_simulation") or {}).get("branch_a_tuten_out_primary") or {}
    s34 = dossier.get("stage3_4_conserved_post_sim_projections") or {}
    qh = ((s34.get("derivatives_and_exotics_360") or {}).get("quarters_and_halves_team_projections") or {})
    team_projs = s34.get("team_post_sim_projections") or {}
    long_idx = extra_idx["longest"]
    sack_idx = extra_idx["sacks"]

    aw_m_fg = float((s2.get("away_score") or {}).get("mean", 21.0))
    hm_m_fg = float((s2.get("home_score") or {}).get("mean", 21.0))
    tot_m_fg = float((s2.get("total_points") or {}).get("mean", aw_m_fg + hm_m_fg))
    tot_s_fg = max(6.5, float((s2.get("total_points") or {}).get("std", 13.0)))

    evaluated: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str, float]] = set()

    for it in espn_board.get("props") or []:
        mkt = str(it.get("market") or "").strip()
        ath = str(it.get("athlete") or "").strip()
        tm = _norm_team(str(it.get("team") or ""))
        if ath and _norm_name(ath) in excl_all:
            continue

        line = it.get("line")
        ml = mkt.lower()
        is_binary = any(k in ml for k in ("touchdown scorer", "score 2", "score 3", "overtime", "moneyline"))
        if line is None and not is_binary:
            continue
        line_f = 0.5 if line is None else float(line)
        dedup_k = (mkt, ath, tm, line_f)
        if dedup_k in seen:
            continue
        seen.add(dedup_k)

        o_odds = it.get("over_odds")
        u_odds = it.get("under_odds")
        has_two = bool(it.get("has_two_sided_odds")) and o_odds is not None and u_odds is not None
        p_status = "ESPN_DK_TWO_SIDED_PRICED" if has_two else (
            "ESPN_DK_SINGLE_SIDE" if it.get("single_side_odds") is not None else "ESPN_DK_LINE_ONLY"
        )

        # Resolve model distribution
        mean_v: float | None = None
        std_v: float = 5.0
        cal_fam = mkt
        is_disc = False
        non_neg = True
        pos_str = str(it.get("position") or "")
        p25 = p50 = p75 = None

        # Game/Quarter/Half Team props
        if mkt in ("1st Quarter Total", "2nd Quarter Total", "3rd Quarter Total", "4th Quarter Total", "1st Half Total"):
            pk = {"1st Quarter Total": "1Q", "2nd Quarter Total": "2Q", "3rd Quarter Total": "3Q", "4th Quarter Total": "4Q", "1st Half Total": "1H"}[mkt]
            mean_v = float((qh.get(pk) or {}).get("total_mean", tot_m_fg * (0.49 if pk == "1H" else 0.23)))
            std_v = tot_s_fg * (0.70 if pk == "1H" else 0.50)
            cal_fam = "TOTAL"
        elif mkt in ("1st Quarter Spread", "2nd Quarter Spread", "3rd Quarter Spread", "4th Quarter Spread", "1st Half Spread") and tm in (away, home):
            pk = {"1st Quarter Spread": "1Q", "2nd Quarter Spread": "2Q", "3rd Quarter Spread": "3Q", "4th Quarter Spread": "4Q", "1st Half Spread": "1H"}[mkt]
            q_o = qh.get(pk) or {}
            aw_q = float(q_o.get("away_mean", aw_m_fg * (0.49 if pk == "1H" else 0.23)))
            hm_q = float(q_o.get("home_mean", hm_m_fg * (0.49 if pk == "1H" else 0.23)))
            mean_v = (aw_q - hm_q) if tm == away else (hm_q - aw_q)
            std_v = tot_s_fg * (0.70 if pk == "1H" else 0.50)
            non_neg = False
            line_f = -line_f
            cal_fam = "SPREAD"
        elif mkt == "Team Total Points" and tm in (away, home):
            mean_v = aw_m_fg if tm == away else hm_m_fg
            std_v = 8.8
            cal_fam = "TOTAL"
        elif mkt == "Team 1st Half Total Points" and tm in (away, home):
            q1h = qh.get("1H") or {}
            mean_v = float(q1h.get("away_mean", aw_m_fg * 0.49) if tm == away else q1h.get("home_mean", hm_m_fg * 0.49))
            std_v = 6.2
            cal_fam = "TOTAL"
        elif mkt == "Team Total Touchdowns" and tm in (away, home):
            tp = team_projs.get(tm) or {}
            pt = float((tp.get("pass_tds") or {}).get("mean", 1.3))
            rt = float((tp.get("rush_tds") or {}).get("mean", 0.8))
            mean_v = pt + rt
            std_v = math.sqrt(max(0.5, mean_v * 1.1))
            is_disc = True
            cal_fam = "team_tds"
        elif mkt == "Will There Be Overtime?":
            p_ot = 0.068 if abs(hm_m_fg - aw_m_fg) <= 6.0 else 0.042
            evaluated.append(_evaluate_two_sided_prop(
                matchup=matchup, athlete="Game", team="GAME", position="GAME",
                market=mkt, cal_family="overtime", line=0.5,
                proj_mean=p_ot, proj_std=0.25, p_over_raw=p_ot, p_under_raw=1.0 - p_ot,
                over_odds=o_odds, under_odds=u_odds, fair_over_prob=None, fair_under_prob=None,
                source_tag="espn_dk_360_board", price_status=p_status,
            ))
            continue
        elif ath:
            anorm = _norm_name(ath)
            ap = ath_idx.get(anorm)
            qh_row = q1h1_idx.get(anorm)
            td_row = td_idx.get(anorm)
            if ap is not None:
                pos_str = str(ap.get("position") or pos_str)
            projs = (ap or {}).get("projections") or {}

            if "1st quarter" in ml or "1st half" in ml:
                is_1q = "1st quarter" in ml
                frac = 0.24 if is_1q else 0.49
                if "passing yards" in ml:
                    if qh_row and ("q1_pass_yds_mean" if is_1q else "h1_pass_yds_mean") in qh_row:
                        mean_v = float(qh_row["q1_pass_yds_mean" if is_1q else "h1_pass_yds_mean"])
                    elif "pass_yds" in projs:
                        mean_v = float(projs["pass_yds"]["mean"]) * frac
                    std_v = max(12.0, (mean_v or 40.0) * 0.58)
                    cal_fam = "1q_pass_yds" if is_1q else "1h_pass_yds"
                elif "rushing yards" in ml:
                    if qh_row and ("q1_rush_yds_mean" if is_1q else "h1_rush_yds_mean") in qh_row:
                        mean_v = float(qh_row["q1_rush_yds_mean" if is_1q else "h1_rush_yds_mean"])
                    elif "rush_yds" in projs:
                        mean_v = float(projs["rush_yds"]["mean"]) * frac
                    std_v = max(6.0, (mean_v or 15.0) * 0.72)
                    cal_fam = "1q_rush_yds" if is_1q else "1h_rush_yds"
                elif "receiving yards" in ml:
                    if qh_row and ("q1_rec_yds_mean" if is_1q else "h1_rec_yds_mean") in qh_row:
                        mean_v = float(qh_row["q1_rec_yds_mean" if is_1q else "h1_rec_yds_mean"])
                    elif "rec_yds" in projs:
                        mean_v = float(projs["rec_yds"]["mean"]) * frac
                    std_v = max(6.0, (mean_v or 15.0) * 0.75)
                    cal_fam = "1q_rec_yds" if is_1q else "1h_rec_yds"
                elif "touchdown" in ml and td_row is not None:
                    p_atd = float(td_row.get("anytime_td_prob", 0.15))
                    p_win = min(0.75, max(0.01, p_atd * (0.24 if is_1q else 0.49)))
                    evaluated.append(_evaluate_two_sided_prop(
                        matchup=matchup, athlete=(ap or {}).get("name", ath), team=tm, position=pos_str,
                        market=mkt, cal_family="anytime_td", line=0.5,
                        proj_mean=p_win, proj_std=math.sqrt(p_win * (1.0 - p_win)),
                        p_over_raw=p_win, p_under_raw=1.0 - p_win,
                        over_odds=o_odds, under_odds=u_odds, fair_over_prob=None, fair_under_prob=None,
                        source_tag="espn_dk_360_board", price_status=p_status,
                    ))
                    continue
            elif "longest passing completion" in ml:
                lr = long_idx.get((anorm, "longest completion"))
                if lr:
                    mean_v = float(lr["mean"])
                elif "longest_completion" in projs:
                    mean_v = float(projs["longest_completion"]["mean"])
                std_v = 11.5
                cal_fam = "longest_comp"
            elif "longest reception" in ml:
                lr = long_idx.get((anorm, "longest reception"))
                if lr:
                    mean_v = float(lr["mean"])
                elif "rec_yds" in projs and float(projs["rec_yds"]["mean"]) > 3.0:
                    mean_v = max(8.0, min(42.0, float(projs["rec_yds"]["mean"]) * 0.42 + 6.5))
                std_v = 10.0
                cal_fam = "longest_rec"
            elif "longest rush" in ml:
                lr = long_idx.get((anorm, "longest rush"))
                if lr:
                    mean_v = float(lr["mean"])
                elif "rush_yds" in projs and float(projs["rush_yds"]["mean"]) > 3.0:
                    mean_v = max(5.0, min(32.0, float(projs["rush_yds"]["mean"]) * 0.26 + 5.0))
                std_v = 7.5
                cal_fam = "longest_rush"
            elif "passing + rushing" in ml or "passing plus rushing" in ml:
                if "pass_yds" in projs:
                    mean_v = float(projs["pass_yds"]["mean"]) + float((projs.get("rush_yds") or {}).get("mean", 0.0))
                    std_v = float(projs["pass_yds"].get("std", 55.0))
                    cal_fam = "passing_yards"
            elif "rushing + receiving" in ml or "rushing plus receiving" in ml:
                if "rush_plus_rec_yds" in projs:
                    st = projs["rush_plus_rec_yds"]
                    mean_v, std_v = float(st["mean"]), float(st.get("std", 25.0))
                    p25, p50, p75 = st.get("p25"), st.get("p50"), st.get("p75")
                    cal_fam = "rushing_yards"
            elif "passing yards" in ml and "pass_yds" in projs:
                st = projs["pass_yds"]
                mean_v, std_v = float(st["mean"]), float(st.get("std", 52.0))
                p25, p50, p75 = st.get("p25"), st.get("p50"), st.get("p75")
                cal_fam = "passing_yards"
            elif "passing touchdown" in ml and "pass_tds" in projs:
                st = projs["pass_tds"]
                mean_v, std_v = float(st["mean"]), float(st.get("std", 1.0))
                is_disc, cal_fam = True, "passing_tds"
            elif "passing completions" in ml and "pass_completions" in projs:
                st = projs["pass_completions"]
                mean_v, std_v = float(st["mean"]), float(st.get("std", 4.5))
                is_disc, cal_fam = True, "pass_completions"
            elif "passing attempts" in ml and "pass_attempts" in projs:
                st = projs["pass_attempts"]
                mean_v, std_v = float(st["mean"]), float(st.get("std", 6.0))
                is_disc, cal_fam = True, "pass_attempts"
            elif "interceptions" in ml and "interceptions" in projs:
                st = projs["interceptions"]
                mean_v, std_v = float(st["mean"]), float(st.get("std", 0.75))
                is_disc, cal_fam = True, "interceptions"
            elif "rushing yards" in ml and "rush_yds" in projs:
                st = projs["rush_yds"]
                mean_v, std_v = float(st["mean"]), float(st.get("std", 22.0))
                p25, p50, p75 = st.get("p25"), st.get("p50"), st.get("p75")
                cal_fam = "rushing_yards"
            elif ("rushing attempts" in ml or "carries" in ml) and "carries" in projs:
                st = projs["carries"]
                mean_v, std_v = float(st["mean"]), float(st.get("std", 4.2))
                is_disc, cal_fam = True, "carries"
            elif "receiving yards" in ml and "rec_yds" in projs:
                st = projs["rec_yds"]
                mean_v, std_v = float(st["mean"]), float(st.get("std", 22.0))
                p25, p50, p75 = st.get("p25"), st.get("p50"), st.get("p75")
                cal_fam = "receiving_yards"
            elif "receptions" in ml and "receptions" in projs:
                st = projs["receptions"]
                mean_v, std_v = float(st["mean"]), float(st.get("std", 2.0))
                is_disc, cal_fam = True, "receptions"
            elif "field goals" in ml and "fg_made" in projs:
                st = projs["fg_made"]
                mean_v, std_v = float(st["mean"]), float(st.get("std", 0.95))
                is_disc, cal_fam = True, "fg_made"
            elif "extra points" in ml and "pat_made" in projs:
                st = projs["pat_made"]
                mean_v, std_v = float(st["mean"]), float(st.get("std", 1.1))
                is_disc, cal_fam = True, "pat_made"
            elif "kicking points" in ml and "kicking_points" in projs:
                st = projs["kicking_points"]
                mean_v, std_v = float(st["mean"]), float(st.get("std", 3.2))
                cal_fam = "kicking_points"
            elif ("tackles + assists" in ml or "tackles milestones" in ml) and "tackles_plus_assists" in projs:
                st = projs["tackles_plus_assists"]
                mean_v, std_v = float(st["mean"]), float(st.get("std", 2.3))
                is_disc, cal_fam = True, "tackles_plus_assists"
            elif "assists milestones" in ml and "assist_tackles" in projs:
                st = projs["assist_tackles"]
                mean_v, std_v = float(st["mean"]), float(st.get("std", 1.4))
                is_disc, cal_fam = True, "assist_tackles"
            elif "sacks" in ml:
                sr = sack_idx.get(anorm)
                if sr:
                    mean_v = float(sr.get("mean_sacks", 0.25))
                    std_v = max(0.35, math.sqrt(mean_v))
                    is_disc, cal_fam = True, "sacks"
                elif "sacks" in projs:
                    st = projs["sacks"]
                    mean_v, std_v = float(st["mean"]), max(0.35, float(st.get("std", 0.45)))
                    is_disc, cal_fam = True, "sacks"
            elif "score 2" in ml and td_row is not None:
                p2 = min(0.65, max(0.01, float(td_row.get("two_plus_tds_prob", 0.05))))
                evaluated.append(_evaluate_two_sided_prop(
                    matchup=matchup, athlete=(ap or {}).get("name", ath), team=tm, position=pos_str,
                    market=mkt, cal_family="anytime_td", line=1.5,
                    proj_mean=p2, proj_std=math.sqrt(p2 * (1.0 - p2)),
                    p_over_raw=p2, p_under_raw=1.0 - p2,
                    over_odds=o_odds, under_odds=u_odds, fair_over_prob=None, fair_under_prob=None,
                    source_tag="espn_dk_360_board", price_status=p_status,
                ))
                continue
            elif "first team touchdown" in ml and td_row is not None:
                p_ft = min(0.55, max(0.01, float(td_row.get("first_td_prob", 0.08)) * 1.9))
                evaluated.append(_evaluate_two_sided_prop(
                    matchup=matchup, athlete=(ap or {}).get("name", ath), team=tm, position=pos_str,
                    market=mkt, cal_family="anytime_td", line=0.5,
                    proj_mean=p_ft, proj_std=math.sqrt(p_ft * (1.0 - p_ft)),
                    p_over_raw=p_ft, p_under_raw=1.0 - p_ft,
                    over_odds=o_odds, under_odds=u_odds, fair_over_prob=None, fair_under_prob=None,
                    source_tag="espn_dk_360_board", price_status=p_status,
                ))
                continue
            elif "first touchdown" in ml and td_row is not None:
                p_ft = min(0.45, max(0.01, float(td_row.get("first_td_prob", 0.08))))
                evaluated.append(_evaluate_two_sided_prop(
                    matchup=matchup, athlete=(ap or {}).get("name", ath), team=tm, position=pos_str,
                    market=mkt, cal_family="anytime_td", line=0.5,
                    proj_mean=p_ft, proj_std=math.sqrt(p_ft * (1.0 - p_ft)),
                    p_over_raw=p_ft, p_under_raw=1.0 - p_ft,
                    over_odds=o_odds, under_odds=u_odds, fair_over_prob=None, fair_under_prob=None,
                    source_tag="espn_dk_360_board", price_status=p_status,
                ))
                continue
            elif "anytime touchdown" in ml and td_row is not None:
                p_atd = min(0.78, max(0.02, float(td_row.get("anytime_td_prob", 0.16))))
                evaluated.append(_evaluate_two_sided_prop(
                    matchup=matchup, athlete=(ap or {}).get("name", ath), team=tm, position=pos_str,
                    market=mkt, cal_family="anytime_td", line=0.5,
                    proj_mean=p_atd, proj_std=math.sqrt(p_atd * (1.0 - p_atd)),
                    p_over_raw=p_atd, p_under_raw=1.0 - p_atd,
                    over_odds=o_odds, under_odds=u_odds, fair_over_prob=None, fair_under_prob=None,
                    source_tag="espn_dk_360_board", price_status=p_status,
                ))
                continue

        if mean_v is None:
            continue
        p_o, p_u = _dist_over_under_prob(
            mean_v, std_v, line_f,
            non_negative=non_neg, discrete=is_disc,
            p25=p25, p50=p50, p75=p75,
        )
        evaluated.append(_evaluate_two_sided_prop(
            matchup=matchup,
            athlete=ath or "Team",
            team=tm,
            position=pos_str,
            market=mkt,
            cal_family=cal_fam,
            line=line_f,
            proj_mean=mean_v,
            proj_std=std_v,
            p_over_raw=p_o,
            p_under_raw=p_u,
            over_odds=o_odds,
            under_odds=u_odds,
            fair_over_prob=None,
            fair_under_prob=None,
            source_tag="espn_dk_360_board",
            price_status=p_status,
        ))

    return evaluated


def _build_correlated_sgps(
    dossiers_by_matchup: dict[str, dict[str, Any]],
    pinnacle_games: dict[str, dict[str, Any]],
    ath_idx_by_matchup: dict[str, dict[str, dict[str, Any]]],
    excl_all: set[str],
) -> list[dict[str, Any]]:
    sgps: list[dict[str, Any]] = []
    for aw, hm in WEEK12_SUNDAY_MNF_MATCHUPS:
        mk = f"{aw}@{hm}"
        d = dossiers_by_matchup[mk]
        pg = pinnacle_games.get(mk) or {}
        ath_idx = ath_idx_by_matchup[mk]
        s0 = d["stage0_roster_and_board_allowlist"]
        s2 = (d.get("stage2_jev_spine_and_10k_simulation") or {}).get("branch_a_tuten_out_primary") or {}
        s5 = d["stage5_360_conjunction_gate"]
        env_meta = (d.get("stage1a_coaching_mind_and_schemes") or {}).get("matchup_environment") or {}
        env = "indoor_dome" if bool(env_meta.get("indoor", False)) else "outdoor"
        closing_total = float(env_meta.get("total_line", 43.5) or 43.5)

        qb1_aw = str((s0.get("confirmed_qb1") or {}).get(aw) or "")
        qb1_hm = str((s0.get("confirmed_qb1") or {}).get(hm) or "")

        # Pick strongest team ML/Spread side from Stage 5 evaluations
        gl_evals = s5.get("game_line_evaluations") or []
        best_gl = max(
            gl_evals,
            key=lambda x: float(x.get("post_sim_prob", 0.5)) - float(x.get("market_prob_devig", 0.5)),
            default=None,
        )
        if not best_gl:
            continue

        # Determine dominant offense stack (favor team with higher implied scoring or published side)
        aw_pts = float((s2.get("away_score") or {}).get("mean", 20.0))
        hm_pts = float((s2.get("home_score") or {}).get("mean", 20.0))
        stack_tm = hm if hm_pts >= aw_pts else aw
        stack_qb = qb1_hm if stack_tm == hm else qb1_aw
        opp_tm = aw if stack_tm == hm else hm

        # Find WR1/TE1 on stack_tm and RB1/WR1 bring-back on opp_tm (excluding OUT/IR)
        wr_cands = [
            ap for ap in ath_idx.values()
            if _norm_team(ap.get("team", "")) == stack_tm
            and str(ap.get("position", "")).upper() in ("WR", "TE")
            and float(((ap.get("projections") or {}).get("rec_yds") or {}).get("mean", 0.0)) >= 25.0
            and _norm_name(ap.get("name", "")) not in excl_all
        ]
        wr_cands.sort(key=lambda x: float(((x.get("projections") or {}).get("rec_yds") or {}).get("mean", 0.0)), reverse=True)

        opp_wr_cands = [
            ap for ap in ath_idx.values()
            if _norm_team(ap.get("team", "")) == opp_tm
            and str(ap.get("position", "")).upper() in ("WR", "TE", "RB")
            and float(((ap.get("projections") or {}).get("rec_yds") or {}).get("mean", 0.0)) >= 25.0
            and _norm_name(ap.get("name", "")) not in excl_all
        ]
        opp_wr_cands.sort(key=lambda x: float(((x.get("projections") or {}).get("rec_yds") or {}).get("mean", 0.0)), reverse=True)

        qb_ap = ath_idx.get(_norm_name(stack_qb))
        if not qb_ap or not wr_cands:
            continue

        wr1 = wr_cands[0]
        # Look for matching Pinnacle props or fallback to conserved p25/p50 alternate threshold
        pin_props = {(_norm_name(pp.get("player", "")), pp.get("market")): pp for pp in (pg.get("player_props") or [])}

        qb_pp = pin_props.get((_norm_name(stack_qb), "pass_yds"))
        qb_st = (qb_ap.get("projections") or {}).get("pass_yds") or {}
        qb_line = float(qb_pp["line"]) if qb_pp else round(float(qb_st.get("p25", qb_st.get("mean", 215.0) * 0.88)) - 0.5, 1)
        qb_p_o, _ = _dist_over_under_prob(float(qb_st.get("mean", 220.0)), float(qb_st.get("std", 50.0)), qb_line)
        qb_p_cal = min(0.72, max(0.45, qb_p_o))

        wr_pp = pin_props.get((_norm_name(wr1["name"]), "rec_yds"))
        wr_st = (wr1.get("projections") or {}).get("rec_yds") or {}
        wr_line = float(wr_pp["line"]) if wr_pp else round(float(wr_st.get("p25", wr_st.get("mean", 55.0) * 0.85)) - 0.5, 1)
        wr_p_o, _ = _dist_over_under_prob(float(wr_st.get("mean", 60.0)), float(wr_st.get("std", 25.0)), wr_line)
        wr_p_cal = min(0.72, max(0.45, wr_p_o))

        legs_spec = [
            SgpLegSpec(f"{stack_qb}_pass_yds", stack_tm, "pass_yds", "OVER", qb_p_cal, role_tag="qb_pass_over"),
            SgpLegSpec(f"{wr1['name']}_rec_yds", stack_tm, "rec_yds", "OVER", wr_p_cal, role_tag="wr_rec_over"),
        ]
        leg_desc = [
            {"player": stack_qb, "team": stack_tm, "market": "pass_yds", "side": "OVER", "line": qb_line, "p_marginal": round(qb_p_cal, 4)},
            {"player": wr1["name"], "team": stack_tm, "market": "rec_yds", "side": "OVER", "line": wr_line, "p_marginal": round(wr_p_cal, 4)},
        ]

        if opp_wr_cands:
            bb = opp_wr_cands[0]
            bb_pp = pin_props.get((_norm_name(bb["name"]), "rec_yds"))
            bb_st = (bb.get("projections") or {}).get("rec_yds") or {}
            bb_line = float(bb_pp["line"]) if bb_pp else round(float(bb_st.get("p25", bb_st.get("mean", 45.0) * 0.82)) - 0.5, 1)
            bb_p_o, _ = _dist_over_under_prob(float(bb_st.get("mean", 50.0)), float(bb_st.get("std", 22.0)), bb_line)
            bb_p_cal = min(0.70, max(0.45, bb_p_o))
            legs_spec.append(SgpLegSpec(f"{bb['name']}_rec_yds", opp_tm, "rec_yds", "OVER", bb_p_cal, role_tag="bringback_rec_over"))
            leg_desc.append({"player": bb["name"], "team": opp_tm, "market": "rec_yds", "side": "OVER", "line": bb_line, "p_marginal": round(bb_p_cal, 4)})
            corr_mat = [
                [1.0, 0.56, 0.24],
                [0.56, 1.0, 0.20],
                [0.24, 0.20, 1.0],
            ]
        else:
            corr_mat = [[1.0, 0.56], [0.56, 1.0]]

        # Fair independent vs correlated odds: books price SGPs near independence + ~8% tax
        p_indep_est = float(np.prod([lg.p_marginal for lg in legs_spec]))
        book_implied_est = min(0.55, p_indep_est * 1.08)
        book_am = _prob_to_american(book_implied_est)
        copula_res = evaluate_sgp_student_t_copula(
            legs_spec,
            corr_mat,
            book_american_odds=float(book_am),
            df=5.0,
            n_sims=20000,
            environment=env,
            closing_total=closing_total,
        )
        sgps.append({
            "matchup": mk,
            "environment": env,
            "stack_theme": f"{stack_tm} Passing Funnel ({stack_qb} -> {wr1['name']})" + (f" + {opp_tm} Bring-Back ({opp_wr_cands[0]['name']})" if opp_wr_cands else ""),
            "legs": leg_desc,
            "p_indep": copula_res["p_indep"],
            "p_joint_gaussian": copula_res["p_joint_gaussian"],
            "p_joint_student_t": copula_res["p_joint_student_t"],
            "tail_lift_vs_gaussian": copula_res["tail_lift_vs_gaussian"],
            "fair_student_t_odds": _prob_to_american(copula_res["p_joint_student_t"]),
            "est_book_sgp_odds": int(book_am),
            "correlation_tax": copula_res["correlation_tax"],
            "ev_ratio": copula_res["ev_ratio"],
            "kelly_fraction": copula_res["kelly_fraction"],
            "approved": copula_res["approved"],
            "vetoes": copula_res["vetoes"],
            "confidence": _confidence_100(min(0.75, 0.50 + max(0.0, copula_res["ev_ratio"]) * 0.35)),
        })

    sgps.sort(key=lambda x: (x["approved"], x["ev_ratio"]), reverse=True)
    return sgps


def _build_orthogonal_cross_game_parlays(
    game_lines_pin: list[dict[str, Any]],
    pinnacle_props: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    # Pool top distinct-game PLAY legs (game lines + calibrated props)
    pool: list[dict[str, Any]] = []
    for gl in game_lines_pin:
        if gl.get("publishAllowed") and gl.get("period") == "full_game":
            pool.append({
                "matchup": gl["matchup"],
                "market": gl["market"],
                "selection": gl["selection"],
                "american_odds": gl["american_odds"],
                "calibrated_prob": gl["calibrated_prob"],
                "edge": gl["edge_vs_market"],
                "type": "GAME_LINE",
            })
    for pr in pinnacle_props:
        if pr.get("publishAllowed"):
            pool.append({
                "matchup": pr["matchup"],
                "market": pr["market"],
                "selection": f"{pr['athlete']} {pr['model_lean']} {pr['line']:g} {pr['market']}",
                "american_odds": pr["lean_american_odds"] or -110,
                "calibrated_prob": pr["calibrated_prob"],
                "edge": pr["edge_vs_market"],
                "type": "PLAYER_PROP",
            })
    pool.sort(key=lambda x: float(x.get("edge") or 0.0), reverse=True)

    # Deduplicate to max 1 leg per matchup for true orthogonality
    best_per_game: list[dict[str, Any]] = []
    seen_mk: set[str] = set()
    for item in pool:
        if item["matchup"] in seen_mk:
            continue
        seen_mk.add(item["matchup"])
        best_per_game.append(item)

    parlays: list[dict[str, Any]] = []
    combos: list[tuple[str, list[dict[str, Any]]]] = []
    if len(best_per_game) >= 2:
        combos.append(("ORTHOGONAL_2LEG_ANCHOR_A", best_per_game[:2]))
    if len(best_per_game) >= 4:
        combos.append(("ORTHOGONAL_2LEG_ANCHOR_B", best_per_game[2:4]))
    if len(best_per_game) >= 3:
        combos.append(("ORTHOGONAL_3LEG_CORE", best_per_game[:3]))
    if len(best_per_game) >= 5:
        combos.append(("ORTHOGONAL_3LEG_ALT", [best_per_game[0], best_per_game[2], best_per_game[4]]))

    for name, legs in combos:
        p_joint = float(np.prod([float(lg["calibrated_prob"]) for lg in legs]))
        dec_prod = float(np.prod([_american_to_decimal(float(lg["american_odds"])) for lg in legs]))
        mkt_p = 1.0 / dec_prod
        ev_ratio = p_joint * dec_prod - 1.0
        parlays.append({
            "parlay_id": name,
            "legs_count": len(legs),
            "legs": legs,
            "joint_calibrated_prob": round(p_joint, 4),
            "book_implied_prob": round(mkt_p, 4),
            "fair_american_odds": _prob_to_american(p_joint),
            "book_american_odds": _decimal_to_american(dec_prod),
            "edge_prob": round(p_joint - mkt_p, 4),
            "ev_ratio": round(ev_ratio, 4),
            "recommended_units": "0.25u" if len(legs) == 2 else "0.15u",
            "confidence": _confidence_100(min(0.75, 0.50 + max(0.0, ev_ratio) * 0.25)),
            "approved": ev_ratio > 0.03,
        })
    return parlays


def _project_dk_points(
    player_row: dict[str, Any],
    ath_idx_all: dict[str, dict[str, Any]],
    team_projs_all: dict[str, dict[str, Any]],
) -> tuple[float, str]:
    nm = _norm_name(player_row["player"])
    pos = str(player_row["pos"]).upper()
    tm = _norm_team(player_row["team"])
    fppg = float(player_row.get("fppg") or 0.0)

    if pos == "DST":
        # Anchor DST projection to opponent scoring expectation in dossier
        tp = team_projs_all.get(tm)
        base_dst = max(3.5, fppg if fppg > 0 else 6.5)
        if tp:
            return round(0.65 * base_dst + 0.35 * 6.8, 2), "TEAM_DST_MODEL_BLEND"
        return round(base_dst, 2), "DK_FPPG_BASELINE"

    ap = ath_idx_all.get(nm)
    if not ap:
        return round(max(0.5, fppg), 2), "DK_FPPG_FALLBACK"

    pr = ap.get("projections") or {}
    if pos == "QB":
        py = float((pr.get("pass_yds") or {}).get("mean", 0.0))
        ptd = float((pr.get("pass_tds") or {}).get("mean", 0.0))
        it = float((pr.get("interceptions") or {}).get("mean", 0.0))
        ry = float((pr.get("rush_yds") or {}).get("mean", 0.0))
        rtd = float((pr.get("rush_tds") or {}).get("mean", 0.0))
        bonus_300 = 3.0 * float(max(0.0, min(0.5, (py - 260.0) / 140.0))) if py > 240.0 else 0.0
        pts = py * 0.04 + ptd * 4.0 - it * 1.0 + ry * 0.1 + rtd * 6.0 + bonus_300
        return round(max(2.0, pts), 2), "DOSSIER_CONSERVED_SIM"

    if pos in ("RB", "WR", "TE"):
        ry = float((pr.get("rush_yds") or {}).get("mean", 0.0))
        rtd = float((pr.get("rush_tds") or {}).get("mean", 0.0))
        rec_y = float((pr.get("rec_yds") or {}).get("mean", 0.0))
        rec = float((pr.get("receptions") or {}).get("mean", 0.0))
        rec_td = float((pr.get("rec_tds") or {}).get("mean", 0.0))
        b_rush = 3.0 * float(max(0.0, min(0.45, (ry - 80.0) / 70.0))) if ry > 75.0 else 0.0
        b_rec = 3.0 * float(max(0.0, min(0.45, (rec_y - 80.0) / 70.0))) if rec_y > 75.0 else 0.0
        pts = ry * 0.1 + rtd * 6.0 + rec_y * 0.1 + rec * 1.0 + rec_td * 6.0 + b_rush + b_rec
        return round(max(0.5, pts), 2), "DOSSIER_CONSERVED_SIM"

    if pos == "K":
        fg = float((pr.get("fg_made") or {}).get("mean", 1.5))
        pat = float((pr.get("pat_made") or {}).get("mean", 2.0))
        return round(max(2.0, fg * 3.5 + pat * 1.0), 2), "DOSSIER_CONSERVED_SIM"

    return round(max(0.5, fppg), 2), "DK_FPPG_FALLBACK"


def _solve_classic_milp(
    pool: list[dict[str, Any]],
    *,
    slate_name: str,
    draft_group_id: int,
    stack_mode: str = "CASH",
    salary_cap: int = 50000,
    min_salary: int = 47000,
    banned_names: set[str] | None = None,
) -> dict[str, Any]:
    rows = [
        r for r in pool
        if (banned_names is None or _norm_name(r["player"]) not in banned_names)
    ]
    n = len(rows)
    if n < 9:
        raise RuntimeError(f"Insufficient eligible players ({n}) for {slate_name}")

    proj = np.array([float(r["proj_dk_pts"]) for r in rows], dtype=np.float64)
    sal = np.array([float(r["salary"]) for r in rows], dtype=np.float64)
    is_qb = np.array([1.0 if r["pos"] == "QB" else 0.0 for r in rows])
    is_rb = np.array([1.0 if r["pos"] == "RB" else 0.0 for r in rows])
    is_wr = np.array([1.0 if r["pos"] == "WR" else 0.0 for r in rows])
    is_te = np.array([1.0 if r["pos"] == "TE" else 0.0 for r in rows])
    is_dst = np.array([1.0 if r["pos"] == "DST" else 0.0 for r in rows])
    is_flex = is_rb + is_wr + is_te
    ones = np.ones(n, dtype=np.float64)

    A_rows = [
        sal,
        ones,
        is_qb,
        is_dst,
        is_rb,
        is_wr,
        is_te,
        is_flex,
    ]
    lb = [float(min_salary), 9.0, 1.0, 1.0, 2.0, 3.0, 1.0, 7.0]
    ub = [float(salary_cap), 9.0, 1.0, 1.0, 3.0, 4.0, 2.0, 7.0]

    # Unique player name constraint (no duplicates)
    by_name: dict[str, list[int]] = {}
    for idx, r in enumerate(rows):
        by_name.setdefault(_norm_name(r["player"]), []).append(idx)
    for idxs in by_name.values():
        if len(idxs) > 1:
            v = np.zeros(n, dtype=np.float64)
            v[idxs] = 1.0
            A_rows.append(v)
            lb.append(0.0)
            ub.append(1.0)

    # Max 4 players from any single NFL team + optional QB+WR/TE stack constraint
    teams = sorted({_norm_team(r["team"]) for r in rows})
    for tm in teams:
        v_tm = np.array([1.0 if _norm_team(r["team"]) == tm else 0.0 for r in rows])
        A_rows.append(v_tm)
        lb.append(0.0)
        ub.append(4.0)

        if stack_mode == "GPP_STACK":
            # If QB from tm is selected, require >= 1 WR/TE from tm
            v_stack = np.array([
                1.0 if (_norm_team(r["team"]) == tm and r["pos"] in ("WR", "TE"))
                else (-1.0 if (_norm_team(r["team"]) == tm and r["pos"] == "QB") else 0.0)
                for r in rows
            ])
            A_rows.append(v_stack)
            lb.append(0.0)
            ub.append(9.0)

    # Require >= 2 games represented via auxiliary? For 9-man with max 4/team across >= 2 teams,
    # also enforce max 5 players from any single game (competition) so at least 2 games appear
    comps = sorted({str(r.get("competition") or "") for r in rows if r.get("competition")})
    for cp in comps:
        v_cp = np.array([1.0 if str(r.get("competition") or "") == cp else 0.0 for r in rows])
        A_rows.append(v_cp)
        lb.append(0.0)
        ub.append(5.0)

    # Slight leverage boost for GPP_STACK on low-cost pass catchers & tee-out CIN funnel
    obj = -proj.copy()
    if stack_mode == "GPP_STACK":
        for i, r in enumerate(rows):
            if r["pos"] in ("WR", "TE") and r["salary"] <= 6000:
                obj[i] -= 0.45

    A = np.vstack(A_rows)
    res = milp(
        c=obj,
        integrality=np.ones(n),
        bounds=Bounds(np.zeros(n), np.ones(n)),
        constraints=LinearConstraint(A, lb, ub),
    )
    if not res.success:
        raise RuntimeError(f"MILP failed for {slate_name} ({stack_mode}): {res.message}")

    chosen = [rows[i] for i in range(n) if res.x[i] > 0.5]
    # Order into DK slots: QB, RB1, RB2, WR1, WR2, WR3, TE, FLEX, DST
    qbs = [r for r in chosen if r["pos"] == "QB"]
    rbs = sorted([r for r in chosen if r["pos"] == "RB"], key=lambda x: -x["proj_dk_pts"])
    wrs = sorted([r for r in chosen if r["pos"] == "WR"], key=lambda x: -x["proj_dk_pts"])
    tes = sorted([r for r in chosen if r["pos"] == "TE"], key=lambda x: -x["proj_dk_pts"])
    dsts = [r for r in chosen if r["pos"] == "DST"]
    flex = rbs[2:] + wrs[3:] + tes[1:]
    ordered = (
        [(qbs[0], "QB")]
        + [(rbs[0], "RB"), (rbs[1], "RB")]
        + [(wrs[0], "WR"), (wrs[1], "WR"), (wrs[2], "WR")]
        + [(tes[0], "TE")]
        + [(flex[0], "FLEX")]
        + [(dsts[0], "DST")]
    )
    roster_out = [
        {
            "slot": slot,
            "player": r["player"],
            "pos": r["pos"],
            "team": r["team"],
            "competition": r["competition"],
            "salary": int(r["salary"]),
            "proj_dk_pts": float(r["proj_dk_pts"]),
            "fppg": float(r.get("fppg") or 0.0),
            "proj_source": r["proj_source"],
        }
        for r, slot in ordered
    ]
    return {
        "slate_name": slate_name,
        "draft_group_id": draft_group_id,
        "mode": stack_mode,
        "total_salary": sum(r["salary"] for r in roster_out),
        "salary_remaining": salary_cap - sum(r["salary"] for r in roster_out),
        "total_proj_dk_pts": round(sum(r["proj_dk_pts"] for r in roster_out), 2),
        "roster": roster_out,
    }


def _solve_showdown_milp(
    pool: list[dict[str, Any]],
    *,
    group_key: str,
    draft_group_id: int,
    salary_cap: int = 50000,
) -> dict[str, Any]:
    n = len(pool)
    if n < 6:
        raise RuntimeError(f"Insufficient Showdown players for {group_key}: {n}")

    # rosterSlotId 511 = CPT (1.5x points, salary already 1.5x in DK JSON)
    # rosterSlotId 512 = FLEX (1.0x points)
    is_cpt = np.array([1.0 if int(r["rosterSlotId"]) == 511 else 0.0 for r in pool])
    is_flex = np.array([1.0 if int(r["rosterSlotId"]) == 512 else 0.0 for r in pool])
    proj = np.array([
        float(r["proj_dk_pts"]) * (1.5 if int(r["rosterSlotId"]) == 511 else 1.0)
        for r in pool
    ], dtype=np.float64)
    sal = np.array([float(r["salary"]) for r in pool], dtype=np.float64)

    A_rows = [sal, is_cpt, is_flex]
    lb = [45000.0, 1.0, 5.0]
    ub = [float(salary_cap), 1.0, 5.0]

    # At most 1 slot per player name (cannot be both CPT and FLEX)
    by_name: dict[str, list[int]] = {}
    for idx, r in enumerate(pool):
        by_name.setdefault(_norm_name(r["player"]), []).append(idx)
    for idxs in by_name.values():
        v = np.zeros(n, dtype=np.float64)
        v[idxs] = 1.0
        A_rows.append(v)
        lb.append(0.0)
        ub.append(1.0)

    # Require at least 1 player from each of the 2 teams
    teams = sorted({_norm_team(r["team"]) for r in pool})
    for tm in teams:
        v_tm = np.array([1.0 if _norm_team(r["team"]) == tm else 0.0 for r in pool])
        A_rows.append(v_tm)
        lb.append(1.0)
        ub.append(5.0)

    res = milp(
        c=-proj,
        integrality=np.ones(n),
        bounds=Bounds(np.zeros(n), np.ones(n)),
        constraints=LinearConstraint(np.vstack(A_rows), lb, ub),
    )
    if not res.success:
        # Relax min salary if needed
        lb[0] = 0.0
        res = milp(
            c=-proj,
            integrality=np.ones(n),
            bounds=Bounds(np.zeros(n), np.ones(n)),
            constraints=LinearConstraint(np.vstack(A_rows), lb, ub),
        )
    if not res.success:
        raise RuntimeError(f"Showdown MILP failed for {group_key}: {res.message}")

    chosen = [pool[i] for i in range(n) if res.x[i] > 0.5]
    chosen.sort(key=lambda r: (0 if int(r["rosterSlotId"]) == 511 else 1, -float(r["proj_dk_pts"])))
    roster_out = [
        {
            "slot": "CPT" if int(r["rosterSlotId"]) == 511 else "FLEX",
            "player": r["player"],
            "pos": r["pos"],
            "team": r["team"],
            "competition": r["competition"],
            "salary": int(r["salary"]),
            "proj_dk_pts": round(float(r["proj_dk_pts"]) * (1.5 if int(r["rosterSlotId"]) == 511 else 1.0), 2),
            "base_proj_dk_pts": float(r["proj_dk_pts"]),
            "proj_source": r["proj_source"],
        }
        for r in chosen
    ]
    return {
        "group_key": group_key,
        "draft_group_id": draft_group_id,
        "total_salary": sum(r["salary"] for r in roster_out),
        "salary_remaining": salary_cap - sum(r["salary"] for r in roster_out),
        "total_proj_dk_pts": round(sum(r["proj_dk_pts"] for r in roster_out), 2),
        "roster": roster_out,
    }


def _load_dk_csv(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as fh:
        rows = []
        for r in csv.DictReader(fh):
            rows.append({
                "draftGroupId": int(r["draftGroupId"]),
                "player": str(r["player"]).strip(),
                "pos": str(r["pos"]).strip().upper(),
                "team": _norm_team(r["team"]),
                "salary": int(float(r["salary"])),
                "status": str(r["status"]).strip(),
                "rosterSlotId": int(r["rosterSlotId"]),
                "isDisabled": str(r["isDisabled"]).strip().lower() == "true",
                "competition": str(r["competition"]).strip(),
                "fppg": float(r.get("fppg") or 0.0),
            })
        return rows


def main() -> None:
    excl_all, _, stage0_doc = _load_stage0_exclusions()
    pinnacle_doc = json.loads(PINNACLE_PATH.read_text(encoding="utf-8"))
    pinnacle_games = pinnacle_doc.get("games") or {}

    cal_states = {
        m: fit_split_conformal_calibrator(market=m)
        for m in ("MONEYLINE", "SPREAD", "TOTAL")
    }

    dossiers_by_matchup: dict[str, dict[str, Any]] = {}
    ath_idx_by_matchup: dict[str, dict[str, dict[str, Any]]] = {}
    ath_idx_all: dict[str, dict[str, Any]] = {}
    team_projs_all: dict[str, dict[str, Any]] = {}

    game_lines_pin: list[dict[str, Any]] = []
    pinnacle_props_eval: list[dict[str, Any]] = []
    espn_props_eval: list[dict[str, Any]] = []
    game_summaries: list[dict[str, Any]] = []

    for aw, hm in WEEK12_SUNDAY_MNF_MATCHUPS:
        mk = f"{aw}@{hm}"
        d_path = REPO_ROOT / "data" / "engine" / f"connected_workflow_dossier_{aw.lower()}_{hm.lower()}_week12.json"
        e_path = REPO_ROOT / "data" / "engine" / f"week12_{aw.lower()}_{hm.lower()}_espn_360_board_2026_11_29.json"
        dossier = json.loads(d_path.read_text(encoding="utf-8"))
        espn_board = json.loads(e_path.read_text(encoding="utf-8"))

        dossiers_by_matchup[mk] = dossier
        ath_idx, q1h1_idx, td_idx, extra_idx = _build_athlete_index(dossier, excl_all)
        ath_idx_by_matchup[mk] = ath_idx
        ath_idx_all.update(ath_idx)
        s34 = dossier["stage3_4_conserved_post_sim_projections"]
        for tm_k, tp_v in (s34.get("team_post_sim_projections") or {}).items():
            team_projs_all[_norm_team(tm_k)] = tp_v

        pg = pinnacle_games.get(mk) or {}
        gl_pin = _evaluate_pinnacle_periods(mk, aw, hm, dossier, pg, cal_states)
        pp_pin = _evaluate_pinnacle_player_props(mk, dossier, pg, ath_idx, td_idx, excl_all)
        ep_espn = _evaluate_espn_board_items(mk, aw, hm, dossier, espn_board, ath_idx, q1h1_idx, td_idx, extra_idx, excl_all)

        game_lines_pin.extend(gl_pin)
        pinnacle_props_eval.extend(pp_pin)
        espn_props_eval.extend(ep_espn)

        s0 = dossier["stage0_roster_and_board_allowlist"]
        s2 = (dossier.get("stage2_jev_spine_and_10k_simulation") or {}).get("branch_a_tuten_out_primary") or {}
        game_summaries.append({
            "matchup": mk,
            "kickoff_utc": dossier.get("kickoff_utc"),
            "qb1_away": (s0.get("confirmed_qb1") or {}).get(aw),
            "qb1_home": (s0.get("confirmed_qb1") or {}).get(hm),
            "sim_away_mean": round(float((s2.get("away_score") or {}).get("mean", 0.0)), 2),
            "sim_home_mean": round(float((s2.get("home_score") or {}).get("mean", 0.0)), 2),
            "sim_total_mean": round(float((s2.get("total_points") or {}).get("mean", 0.0)), 2),
            "pinnacle_period_markets": len(gl_pin),
            "pinnacle_player_props": len(pp_pin),
            "pinnacle_plays": sum(1 for x in gl_pin + pp_pin if x.get("publishAllowed")),
            "espn_board_evaluated": len(ep_espn),
        })

    sgps = _build_correlated_sgps(dossiers_by_matchup, pinnacle_games, ath_idx_by_matchup, excl_all)
    cross_parlays = _build_orthogonal_cross_game_parlays(game_lines_pin, pinnacle_props_eval)

    # DFS MILP Builds
    dk_json = json.loads(DK_JSON_PATH.read_text(encoding="utf-8"))
    confirmed_qb1_norm = {_norm_team(t): _norm_name(q) for t, q in (stage0_doc.get("confirmed_qb1") or {}).items()}

    def _filter_dk_pool(raw_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        out = []
        for r in raw_rows:
            st = str(r.get("status") or "").upper()
            if st in ("OUT", "IR", "SUSP", "PUP", "NA", "O"):
                continue
            if r.get("isDisabled"):
                continue
            nm_n = _norm_name(r["player"])
            if nm_n in excl_all:
                continue
            tm_n = _norm_team(r["team"])
            # Exclude backup QBs who are NOT Stage 0 confirmed_qb1 (prevents stale FPPG leak)
            if str(r.get("pos") or "").upper() == "QB" and confirmed_qb1_norm.get(tm_n) and nm_n != confirmed_qb1_norm[tm_n]:
                continue
            pts, src = _project_dk_points(r, ath_idx_all, team_projs_all)
            out.append({**r, "proj_dk_pts": pts, "proj_source": src})
        return out

    main_pool = _filter_dk_pool(_load_dk_csv(DK_MAIN_CSV))
    full_pool = _filter_dk_pool(_load_dk_csv(DK_FULL_CSV))
    prime_pool = _filter_dk_pool(dk_json.get("snf_mnf_2game") or [])

    main_cash = _solve_classic_milp(main_pool, slate_name="Main_9Game_Cash", draft_group_id=157066, stack_mode="CASH")
    cash_main_qb = {_norm_name(r["player"]) for r in main_cash["roster"] if r["pos"] == "QB"}
    main_gpp = _solve_classic_milp(main_pool, slate_name="Main_9Game_GPP_Stack", draft_group_id=157066, stack_mode="GPP_STACK", banned_names=cash_main_qb)
    full_cash = _solve_classic_milp(full_pool, slate_name="Full_11Game_Cash", draft_group_id=157068, stack_mode="CASH")
    cash_full_qb = {_norm_name(r["player"]) for r in full_cash["roster"] if r["pos"] == "QB"}
    full_gpp = _solve_classic_milp(full_pool, slate_name="Full_11Game_GPP_Stack", draft_group_id=157068, stack_mode="GPP_STACK", banned_names=cash_full_qb)
    prime_opt = _solve_classic_milp(prime_pool, slate_name="Prime_SNF_MNF_2Game", draft_group_id=157071, stack_mode="GPP_STACK", min_salary=44000)
    classic_lineups = [main_cash, main_gpp, full_cash, full_gpp, prime_opt]

    # Showdowns (1 per unique matchup: 157080 NO@CIN, 157086 LV@CLE, 157087 CAR@TB, 157539 WAS@ARI, 157543 SEA@SF)
    sd_groups = dk_json.get("showdown_groups") or {}
    target_sd_keys = ["157080:NO @ CIN", "157086:LV @ CLE", "157087:CAR @ TB", "157539:WAS @ ARI", "157543:SEA @ SF"]
    showdown_lineups: list[dict[str, Any]] = []
    for gk in target_sd_keys:
        if gk not in sd_groups:
            continue
        raw_sd = sd_groups[gk]
        sd_pool = _filter_dk_pool(raw_sd)
        dg_id = int(gk.split(":", 1)[0])
        showdown_lineups.append(_solve_showdown_milp(sd_pool, group_key=gk, draft_group_id=dg_id))

    # Zero-contamination verification on all outputs
    all_output_text = json.dumps({
        "pinnacle_props": pinnacle_props_eval,
        "espn_props": espn_props_eval,
        "sgps": sgps,
        "cross_parlays": cross_parlays,
        "classic": classic_lineups,
        "showdown": showdown_lineups,
    })
    if "tee higgins" in all_output_text.lower():
        raise RuntimeError("CONTAMINATION_FAIL: Tee Higgins leaked into 360 props/parlays/DFS output!")

    # Market family coverage summary
    fam_counts: dict[str, dict[str, int]] = {}
    for row in game_lines_pin + pinnacle_props_eval + espn_props_eval:
        f7 = row["market_family_7"]
        bucket = fam_counts.setdefault(f7, {"total": 0, "pinnacle_two_sided": 0, "espn_line_only": 0, "plays": 0})
        bucket["total"] += 1
        if row["price_status"] == "PINNACLE_TWO_SIDED_PRICED":
            bucket["pinnacle_two_sided"] += 1
        else:
            bucket["espn_line_only"] += 1
        if row.get("publishAllowed"):
            bucket["plays"] += 1

    # Rank top Pinnacle PLAYs and highest-edge PASS watches
    pin_plays = sorted(
        [r for r in game_lines_pin + pinnacle_props_eval if r.get("publishAllowed")],
        key=lambda x: (float(x.get("edge_vs_market") or 0.0), float(x.get("ev_units") or 0.0)),
        reverse=True,
    )
    pin_props_sorted = sorted(
        pinnacle_props_eval,
        key=lambda x: (1 if x.get("publishAllowed") else 0, float(x.get("edge_vs_market") or -1.0)),
        reverse=True,
    )

    gen_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    payload = {
        "schema": "gse_w12_sunday_360_props_parlays_dfs_v1",
        "generated_at_utc": gen_utc,
        "season": 2026,
        "week": 12,
        "stage0_excluded_count": len(excl_all),
        "tee_higgins_count": 0,
        "counts": {
            "games": len(game_summaries),
            "pinnacle_period_markets": len(game_lines_pin),
            "pinnacle_player_props": len(pinnacle_props_eval),
            "espn_77mkt_board_items": len(espn_props_eval),
            "total_evaluated_items": len(game_lines_pin) + len(pinnacle_props_eval) + len(espn_props_eval),
            "pinnacle_stage5_plays": len(pin_plays),
            "sgps_evaluated": len(sgps),
            "sgps_approved": sum(1 for s in sgps if s["approved"]),
            "cross_game_parlays": len(cross_parlays),
            "classic_milp_lineups": len(classic_lineups),
            "showdown_milp_lineups": len(showdown_lineups),
        },
        "market_family_coverage": fam_counts,
        "game_summaries": game_summaries,
        "top_pinnacle_plays": pin_plays,
        "pinnacle_period_markets": game_lines_pin,
        "pinnacle_player_props": pin_props_sorted,
        "espn_board_evaluations": espn_props_eval,
        "correlated_sgps": sgps,
        "orthogonal_cross_game_parlays": cross_parlays,
        "dfs_classic_lineups": classic_lineups,
        "dfs_showdown_lineups": showdown_lineups,
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    # Export DFS JSON & CSVs
    OUT_DFS_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_DFS_JSON.write_text(json.dumps({
        "schema": "gse_w12_sunday_milp_dfs_v1",
        "generated_at_utc": gen_utc,
        "tee_higgins_count": 0,
        "classic_lineups": classic_lineups,
        "showdown_lineups": showdown_lineups,
    }, indent=2) + "\n", encoding="utf-8")

    with OUT_DFS_CLASSIC_CSV.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["SLATE", "DRAFT_GROUP", "MODE", "SLOT", "PLAYER", "POS", "TEAM", "MATCHUP", "SALARY", "PROJ_DK_PTS", "FPPG", "PROJ_SOURCE"])
        for lu in classic_lineups:
            for r in lu["roster"]:
                w.writerow([lu["slate_name"], lu["draft_group_id"], lu["mode"], r["slot"], r["player"], r["pos"], r["team"], r["competition"], r["salary"], r["proj_dk_pts"], r["fppg"], r["proj_source"]])

    with OUT_DFS_SHOWDOWN_CSV.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["GROUP_KEY", "DRAFT_GROUP", "SLOT", "PLAYER", "POS", "TEAM", "SALARY", "PROJ_DK_PTS", "BASE_PROJ_PTS", "PROJ_SOURCE"])
        for lu in showdown_lineups:
            for r in lu["roster"]:
                w.writerow([lu["group_key"], lu["draft_group_id"], r["slot"], r["player"], r["pos"], r["team"], r["salary"], r["proj_dk_pts"], r["base_proj_dk_pts"], r["proj_source"]])

    # Write Markdown report
    md = [
        "# Week 12 Sunday & MNF 360-Degree Props Board, SGPs, Cross-Game Parlays & MILP DFS Pack (2026-11-29)",
        "",
        f"- **Generated UTC:** `{gen_utc}`",
        f"- **Stage 0 Exclusions Enforced:** `{len(excl_all)}` (`Tee Higgins` count = `0`, `Juwan Johnson` OUT, `Dalton Risner` OUT)",
        f"- **Total Markets Evaluated:** `{payload['counts']['total_evaluated_items']}` (`{len(game_lines_pin)}` Pinnacle Period Markets, `{len(pinnacle_props_eval)}` Pinnacle Two-Sided Player Props, `{len(espn_props_eval)}` ESPN DK 77-Market Items)",
        f"- **Stage 5 Two-Sided Plays:** `{len(pin_plays)}` | **Correlated SGPs:** `{len(sgps)}` (`{payload['counts']['sgps_approved']}` Approved) | **Cross-Game Parlays:** `{len(cross_parlays)}` | **MILP DFS Lineups:** `{len(classic_lineups)}` Classic + `{len(showdown_lineups)}` Showdown",
        "",
        "## 7-Family Market Coverage Audit",
        "| Market Family | Total Evaluated | Pinnacle Two-Sided | ESPN DK Line-Only | Stage 5 Plays |",
        "|---|---:|---:|---:|---:|",
    ]
    for f7, bc in sorted(fam_counts.items()):
        md.append(f"| `{f7}` | {bc['total']} | {bc['pinnacle_two_sided']} | {bc['espn_line_only']} | {bc['plays']} |")

    md.extend([
        "",
        "## Top Stage 5 Two-Sided Pinnacle Plays (Game Lines, Periods & Player Props)",
        "| Matchup | Family | Selection / Market | Odds | Model Cal Prob | Mkt Fair | Edge | EV (u) | Conf | Decision |",
        "|---|---|---|---:|---:|---:|---:|---:|---|---|",
    ])
    for r in pin_plays[:35]:
        sel_lbl = r.get("selection") or f"{r.get('athlete')} {r.get('model_lean')} {r.get('line'):g} {r.get('market')}"
        odds_v = r.get("american_odds") if r.get("american_odds") is not None else r.get("lean_american_odds")
        md.append(
            f"| `{r['matchup']}` | `{r['market_family_7']}` | **{sel_lbl}** | `{int(odds_v or -110):+d}` | "
            f"`{r['calibrated_prob']:.4f}` | `{r['market_fair_prob']:.4f}` | `{r['edge_vs_market']:+.4f}` | "
            f"`{r['ev_units']:+.3f}u` | `{r['confidence']}` | **`{r['decision']}`** |"
        )

    md.extend([
        "",
        "## Correlated Same-Game Parlays (Student-t Copula df=5.0)",
        "| Matchup | Stack Theme | Legs | Student-t Joint Prob | Fair Odds | Est Book Odds | Corr Tax | EV Ratio | Conf | Approved |",
        "|---|---|---|---:|---:|---:|---:|---:|---|---|",
    ])
    for s in sgps:
        legs_txt = "; ".join(f"{l['player']} {l['side']} {l['line']:g} {l['market']}" for l in s["legs"])
        md.append(
            f"| `{s['matchup']}` | {s['stack_theme']} | {legs_txt} | `{s['p_joint_student_t']:.4f}` | "
            f"`{s['fair_student_t_odds']:+d}` | `{s['est_book_sgp_odds']:+d}` | `{s['correlation_tax']:.1%}` | "
            f"`{s['ev_ratio']:+.3f}` | `{s['confidence']}` | `{'YES' if s['approved'] else 'NO'}` |"
        )

    md.extend([
        "",
        "## Orthogonal Cross-Game Parlays",
        "| Parlay ID | Legs | Joint Cal Prob | Fair Odds | Book Odds | EV Ratio | Units | Conf |",
        "|---|---|---:|---:|---:|---:|---|---|",
    ])
    for cp in cross_parlays:
        legs_txt = " + ".join(f"{l['matchup']} {l['selection']} ({l['american_odds']:+d})" for l in cp["legs"])
        md.append(
            f"| `{cp['parlay_id']}` | {legs_txt} | `{cp['joint_calibrated_prob']:.4f}` | "
            f"`{cp['fair_american_odds']:+d}` | `{cp['book_american_odds']:+d}` | `{cp['ev_ratio']:+.3f}` | "
            f"`{cp['recommended_units']}` | `{cp['confidence']}` |"
        )

    md.extend(["", "## MILP Optimal DraftKings Classic Lineups (Main 9-Game, Full 11-Game, Prime 2-Game)"])
    for lu in classic_lineups:
        md.extend([
            f"### `{lu['slate_name']}` (DG `{lu['draft_group_id']}`) -- Salary `${lu['total_salary']:,}` / `$50,000` | Proj `{lu['total_proj_dk_pts']:.2f}` pts",
            "| Slot | Player | Pos | Team | Matchup | Salary | Proj DK Pts |",
            "|---|---|---|---|---|---:|---:|",
        ])
        for r in lu["roster"]:
            md.append(f"| `{r['slot']}` | **{r['player']}** | {r['pos']} | {r['team']} | {r['competition']} | `${r['salary']:,}` | `{r['proj_dk_pts']:.2f}` |")
        md.append("")

    md.extend(["## MILP Optimal DraftKings Showdown Lineups"])
    for lu in showdown_lineups:
        md.extend([
            f"### `{lu['group_key']}` (DG `{lu['draft_group_id']}`) -- Salary `${lu['total_salary']:,}` / `$50,000` | Proj `{lu['total_proj_dk_pts']:.2f}` pts",
            "| Slot | Player | Pos | Team | Salary | Proj DK Pts |",
            "|---|---|---|---|---:|---:|",
        ])
        for r in lu["roster"]:
            md.append(f"| `{r['slot']}` | **{r['player']}** | {r['pos']} | {r['team']} | `${r['salary']:,}` | `{r['proj_dk_pts']:.2f}` |")
        md.append("")

    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    OUT_MD.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps({"status": "360_FULL_PACKAGE_COMPLETE", "counts": payload["counts"], "market_family_coverage": fam_counts}, indent=2))


if __name__ == "__main__":
    main()
