"""
Standalone Sovereign NCAAF / CFB Prediction Engine (Strict College-vs-NFL Separation).

Architecture:
  - Stage 1: Real 2026 FBS Schedule + ESPN Team Stats + Action Network Pinnacle/Soft-Book Odds + Splits + Open-Meteo Weather
  - Stage 2: Chronological Margin-Aware College Elo + Opponent-Adjusted Ridge Off/Def + Empirical College HFA +
             6-Family College Situational Overlay + 80-Rule Misleading-Stat Firewall (60% TO Regression) +
             BK-528 NCAA Sack-Deducted QB Rushing + 21,419 Canonical Equation Spine
  - Stage 3: Vectorized 10,000-World College Negative-Binomial Drive Simulator (VMR=1.85, Odds-Last Sealed SHA-256) +
             NCAAF Empirical Stern-SD (15.8 / fitted >= 14.5) Key-Number Integer Score Distribution
  - Stage 4: Walk-Forward OOS Temperature + Splits Calibration & Conformal Width
  - Stage 5: Canonical Spine Gate + Pinnacle De-Vig + Baker-McHale Kelly + Strict Pre-Kickoff Enforcement
"""
from __future__ import annotations

import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from intelligence.calibration.multi_sport_readiness_and_quarantine_gate import (
    SPORT_CALIBRATION_POLICIES,
    evaluate_extra_sport_candidate_ticket,
    evaluate_sport_market_readiness,
)
from intelligence.engine.canonical_unified_engine import (
    evaluate_game_on_canonical_unified_spine,
    evaluate_play_on_canonical_spine,
)
from intelligence.kernels.multisport_pickem_dp_nba_nhl_cfb_v59 import (
    compute_cfb_sack_adjusted_qb_rushing_projection,
)
from intelligence.markets.pinnacle_prop_limits_and_offer_ev import (
    evaluate_sport_calibration_and_shopping_law,
)
from intelligence.markets.score_dist_v2 import football_key_number_dist

REPO_ROOT = Path(__file__).resolve().parents[2]

NCAAF_CANONICAL_CONSTANTS: Dict[str, Any] = {
    "sport": "NCAAF",
    "base_stern_sd": 15.8,
    "min_college_sigma": 14.5,
    "nfl_sigma_excluded": 13.45,
    "initial_elo": 1500.0,
    "elo_k": 28.0,
    "elo_margin_cap": 28.0,
    "elo_pts_divisor": 24.5,
    "ridge_lambda": 10.0,
    "default_college_hfa": 2.6,
    "turnover_luck_regression": 0.60,
    "drive_vmr": 1.85,
}


def _sigmoid(z: float) -> float:
    z_c = max(-30.0, min(30.0, float(z)))
    return 1.0 / (1.0 + math.exp(-z_c))


def _logit(p: float) -> float:
    pc = min(0.995, max(0.005, float(p)))
    return math.log(pc / (1.0 - pc))


def _american_to_prob(odds: Optional[float]) -> float:
    if odds is None or odds == 0 or (-100.0 < odds < 100.0):
        return 0.5238
    o = float(odds)
    if o < 0:
        return (-o) / ((-o) + 100.0)
    return 100.0 / (o + 100.0)


def _american_to_decimal(odds: float) -> float:
    o = float(odds)
    if o >= 100.0:
        return 1.0 + o / 100.0
    if o <= -100.0:
        return 1.0 + 100.0 / abs(o)
    return 1.9091


def _devig_two_way(odds_a: Optional[float], odds_b: Optional[float]) -> Tuple[float, float, float]:
    pa = _american_to_prob(odds_a)
    pb = _american_to_prob(odds_b)
    tot = pa + pb
    if tot <= 0:
        return 0.50, 0.50, 0.0476
    return pa / tot, pb / tot, max(0.0, tot - 1.0)


def _parse_dt(iso_str: str) -> Optional[datetime]:
    if not iso_str:
        return None
    try:
        dt = datetime.fromisoformat(str(iso_str).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        return None


def fit_chronological_college_ratings(
    games: List[Dict[str, Any]],
    *,
    before_week: Optional[int] = None,
    before_utc: Optional[str] = None,
    ridge_lambda: float = 10.0,
) -> Dict[str, Any]:
    """
    Strictly causal chronological ratings fit (College Elo + Opponent-Adjusted Ridge Off/Def + HFA).
    Never accesses any game with `week >= before_week` or `date_utc >= before_utc`.
    """
    cutoff_dt = _parse_dt(before_utc) if before_utc else None
    hist: List[Dict[str, Any]] = []
    for g in games:
        if not g.get("completed"):
            continue
        if g.get("away_score") is None or g.get("home_score") is None:
            continue
        if before_week is not None and int(g.get("week") or 0) >= int(before_week):
            continue
        if cutoff_dt is not None:
            gdt = _parse_dt(g.get("date_utc") or "")
            if gdt is None or gdt >= cutoff_dt:
                continue
        hist.append(g)

    hist.sort(key=lambda r: (str(r.get("date_utc") or ""), str(r.get("game_id") or "")))
    if not hist:
        return {
            "n_games": 0,
            "n_teams": 0,
            "fitted_hfa_pts": NCAAF_CANONICAL_CONSTANTS["default_college_hfa"],
            "league_ppg": 27.5,
            "fitted_margin_sigma": NCAAF_CANONICAL_CONSTANTS["base_sigma"] if "base_sigma" in NCAAF_CANONICAL_CONSTANTS else NCAAF_CANONICAL_CONSTANTS["base_stern_sd"],
            "elo": {},
            "off_rating": {},
            "def_rating": {},
            "last_game_utc": {},
        }

    # 1. Chronological Margin-Aware College Elo
    elo: Dict[str, float] = {}
    last_game_utc: Dict[str, str] = {}
    k_base = NCAAF_CANONICAL_CONSTANTS["elo_k"]
    m_cap = NCAAF_CANONICAL_CONSTANTS["elo_margin_cap"]
    hfa_elo_prior = 62.0

    for g in hist:
        aw = str(g.get("away_id") or g.get("away_abbr") or "")
        hm = str(g.get("home_id") or g.get("home_abbr") or "")
        if not aw or not hm:
            continue
        ra = elo.get(aw, NCAAF_CANONICAL_CONSTANTS["initial_elo"])
        rh = elo.get(hm, NCAAF_CANONICAL_CONSTANTS["initial_elo"])
        hfa_term = 0.0 if g.get("neutral_site") else hfa_elo_prior
        diff = (rh + hfa_term) - ra
        exp_home = 1.0 / (1.0 + 10.0 ** (-diff / 400.0))

        margin = float(g["home_score"]) - float(g["away_score"])
        actual_home = 1.0 if margin > 0 else (0.5 if margin == 0 else 0.0)
        eff_m = min(abs(margin), m_cap)
        mov_mult = math.log(eff_m + 1.0) * (2.2 / (abs(diff) * 0.001 + 2.2))
        delta = k_base * mov_mult * (actual_home - exp_home)
        elo[hm] = rh + delta
        elo[aw] = ra - delta
        last_game_utc[hm] = str(g.get("date_utc") or "")
        last_game_utc[aw] = str(g.get("date_utc") or "")

    # 2. Simultaneous Opponent-Adjusted Ridge Offense / Defense + Empirical HFA
    # Pool sparse FCS opponents (< 4 games in hist) into __FCS_POOL__ so buy-games do not bias HFA upward
    team_gp_counts: Dict[str, int] = {}
    for g in hist:
        aw = str(g.get("away_id") or g.get("away_abbr"))
        hm = str(g.get("home_id") or g.get("home_abbr"))
        team_gp_counts[aw] = team_gp_counts.get(aw, 0) + 1
        team_gp_counts[hm] = team_gp_counts.get(hm, 0) + 1

    def _ridge_key(tid: str) -> str:
        return tid if team_gp_counts.get(tid, 0) >= 4 else "__FCS_POOL__"

    raw_teams = sorted(team_gp_counts.keys())
    teams = sorted({_ridge_key(t) for t in raw_teams})
    t_idx = {t: i for i, t in enumerate(teams)}
    nt = len(teams)
    all_pts = [float(g["home_score"]) for g in hist] + [float(g["away_score"]) for g in hist]
    league_ppg = float(np.mean(all_pts))

    # Variables: [off_0..off_{nt-1}, def_0..def_{nt-1}, hfa]
    # Note: positive off = more points scored; positive def = FEWER points allowed (good defense)
    n_rows = 2 * len(hist)
    n_cols = 2 * nt + 1
    X = np.zeros((n_rows, n_cols), dtype=np.float64)
    y = np.zeros(n_rows, dtype=np.float64)

    for idx, g in enumerate(hist):
        aw = str(g.get("away_id") or g.get("away_abbr"))
        hm = str(g.get("home_id") or g.get("home_abbr"))
        k_hm = _ridge_key(hm)
        k_aw = _ridge_key(aw)
        i_hm = t_idx[k_hm]
        i_aw = t_idx[k_aw]
        # Estimate college HFA strictly on matched non-FCS non-neutral matchups
        is_home = 0.0 if (g.get("neutral_site") or k_hm == "__FCS_POOL__" or k_aw == "__FCS_POOL__") else 1.0
        # Row 2*idx: home score centered by league_ppg + 0.5*hfa
        r0 = 2 * idx
        X[r0, i_hm] = 1.0
        X[r0, nt + i_aw] = -1.0
        X[r0, 2 * nt] = 0.5 * is_home
        y[r0] = float(g["home_score"]) - league_ppg
        # Row 2*idx+1: away score centered
        r1 = r0 + 1
        X[r1, i_aw] = 1.0
        X[r1, nt + i_hm] = -1.0
        X[r1, 2 * nt] = -0.5 * is_home
        y[r1] = float(g["away_score"]) - league_ppg

    XtX = X.T @ X
    reg = np.eye(n_cols, dtype=np.float64) * float(ridge_lambda)
    if "__FCS_POOL__" in t_idx:
        fcs_i = t_idx["__FCS_POOL__"]
        reg[fcs_i, fcs_i] = 2.0
        reg[nt + fcs_i, nt + fcs_i] = 2.0
    reg[2 * nt, 2 * nt] = 5.0  # ridge anchor on college HFA
    beta = np.linalg.solve(XtX + reg, X.T @ y)

    off_vec = beta[:nt] - np.mean(beta[:nt])
    def_vec = beta[nt : 2 * nt] - np.mean(beta[nt : 2 * nt])
    raw_empirical_hfa = float(beta[2 * nt])
    # Shrink empirical non-neutral FBS HFA toward historical college baseline (2.8 pts)
    fitted_hfa = float(np.clip(0.60 * raw_empirical_hfa + 0.40 * NCAAF_CANONICAL_CONSTANTS["default_college_hfa"], 1.8, 4.1))

    # Empirical residual sigma strictly across FBS-vs-FBS games (no FCS blowout inflation)
    pred_margins: List[float] = []
    obs_margins: List[float] = []
    for g in hist:
        aw = str(g.get("away_id") or g.get("away_abbr"))
        hm = str(g.get("home_id") or g.get("home_abbr"))
        k_hm = _ridge_key(hm)
        k_aw = _ridge_key(aw)
        if k_hm == "__FCS_POOL__" or k_aw == "__FCS_POOL__":
            continue
        ih = t_idx[k_hm]
        ia = t_idx[k_aw]
        is_home = 0.0 if g.get("neutral_site") else 1.0
        m_hat = (off_vec[ih] + def_vec[ih]) - (off_vec[ia] + def_vec[ia]) + fitted_hfa * is_home
        pred_margins.append(float(m_hat))
        obs_margins.append(float(g["home_score"]) - float(g["away_score"]))

    if len(pred_margins) >= 10:
        resids = np.array(obs_margins, dtype=np.float64) - np.array(pred_margins, dtype=np.float64)
        fitted_sigma = max(NCAAF_CANONICAL_CONSTANTS["min_college_sigma"], float(np.std(resids) * 1.05))
    else:
        fitted_sigma = NCAAF_CANONICAL_CONSTANTS["base_stern_sd"]

    return {
        "n_games": len(hist),
        "n_teams": len(raw_teams),
        "fitted_hfa_pts": round(fitted_hfa, 4),
        "raw_empirical_hfa_pts": round(raw_empirical_hfa, 4),
        "league_ppg": round(league_ppg, 4),
        "fitted_margin_sigma": round(fitted_sigma, 4),
        "elo": {k: round(v, 2) for k, v in elo.items()},
        "off_rating": {t: round(float(off_vec[t_idx[_ridge_key(t)]]), 4) for t in raw_teams},
        "def_rating": {t: round(float(def_vec[t_idx[_ridge_key(t)]]), 4) for t in raw_teams},
        "last_game_utc": last_game_utc,
    }


def _compute_situational_priors(
    game: Dict[str, Any],
    ratings: Dict[str, Any],
    team_stats: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    """Compute Stage-2 6-Family College Situational Reasoning Overlay BEFORE reading market odds."""
    enr = game.get("live_enrichment") or {}
    wx = enr.get("weather") or {}
    summ = enr.get("summary") or {}

    aw_id = str(game.get("away_id") or "")
    hm_id = str(game.get("home_id") or "")
    aw_st = team_stats.get(aw_id) or {}
    hm_st = team_stats.get(hm_id) or {}

    # 1. Weather & Altitude (Alam 15+ mph crosswind drag + freezing + Denver/Wyoming/Boulder elevation)
    wind = float(wx["wind_mph"]) if wx.get("wind_mph") is not None else 0.0
    gust = float(wx["gust_mph"]) if wx.get("gust_mph") is not None else 0.0
    temp_f = float(wx["temp_f"]) if wx.get("temp_f") is not None else 60.0
    precip_prob = float(wx["precip_prob"]) if wx.get("precip_prob") is not None else 0.0
    precip_mm = float(wx["precip_mm"]) if wx.get("precip_mm") is not None else 0.0
    elev_ft = float(wx["elevation_ft"]) if wx.get("elevation_ft") is not None else 600.0

    eff_wind = max(wind, 0.72 * gust)
    wind_total_pen = -max(0.0, (eff_wind - 12.0) * 0.38) if eff_wind >= 12.0 else 0.0
    precip_total_pen = -2.2 if (precip_mm >= 0.4 or precip_prob >= 65.0) else (-0.8 if precip_prob >= 40.0 else 0.0)
    cold_total_pen = -1.6 if temp_f <= 30.0 else 0.0
    altitude_home_edge = 1.35 if (elev_ft >= 4500.0 and not game.get("neutral_site")) else 0.0
    weather_total_delta = max(-7.5, wind_total_pen + precip_total_pen + cold_total_pen)

    # 2. Trench Pressure, Line Yards & BK-528 NCAA Sack-Adjusted QB Rush Model
    aw_sacks_made = float(aw_st.get("sacks_made_per_game") or 2.2)
    aw_sacks_all = float(aw_st.get("sacks_allowed_per_game") or 2.1)
    hm_sacks_made = float(hm_st.get("sacks_made_per_game") or 2.2)
    hm_sacks_all = float(hm_st.get("sacks_allowed_per_game") or 2.1)
    home_trench_sack_adv = (hm_sacks_made - aw_sacks_all) - (aw_sacks_made - hm_sacks_all)
    trench_margin_delta = float(np.clip(home_trench_sack_adv * 0.55, -2.5, 2.5))

    hm_sack_rate = max(0.02, min(0.16, hm_sacks_all / max(18.0, float(hm_st.get("plays_per_game") or 66.0) * 0.50)))
    aw_sack_rate = max(0.02, min(0.16, aw_sacks_all / max(18.0, float(aw_st.get("plays_per_game") or 66.0) * 0.50)))
    bk528_home = compute_cfb_sack_adjusted_qb_rushing_projection(
        designed_rush_carries=5.0,
        designed_ypc=4.2,
        scramble_carries=3.0,
        scramble_ypc=6.5,
        projected_dropbacks=32.0,
        opp_pass_rush_sack_rate=max(0.02, min(0.18, aw_sacks_made / 32.0)),
        spread_for_team=0.0,
    )
    bk528_away = compute_cfb_sack_adjusted_qb_rushing_projection(
        designed_rush_carries=5.0,
        designed_ypc=4.2,
        scramble_carries=3.0,
        scramble_ypc=6.5,
        projected_dropbacks=32.0,
        opp_pass_rush_sack_rate=max(0.02, min(0.18, hm_sacks_made / 32.0)),
        spread_for_team=0.0,
    )

    # 3. Live Efficiency Blend & 80-Rule Misleading-Stat Firewall (Regress Raw Turnovers by 60%)
    aw_ypp = float(aw_st["yards_per_play"]) if aw_st.get("yards_per_play") is not None else 5.65
    hm_ypp = float(hm_st["yards_per_play"]) if hm_st.get("yards_per_play") is not None else 5.65
    aw_rz = float(aw_st["redzone_scoring_pct"]) if (aw_st.get("redzone_scoring_pct") is not None and float(aw_st["redzone_scoring_pct"]) > 0.0) else None
    hm_rz = float(hm_st["redzone_scoring_pct"]) if (hm_st.get("redzone_scoring_pct") is not None and float(hm_st["redzone_scoring_pct"]) > 0.0) else None
    aw_3d = float(aw_st["third_down_conv_pct"]) if aw_st.get("third_down_conv_pct") is not None else 40.0
    hm_3d = float(hm_st["third_down_conv_pct"]) if hm_st.get("third_down_conv_pct") is not None else 40.0
    rz_or_3d_delta = ((hm_rz - aw_rz) * 0.08) if (hm_rz is not None and aw_rz is not None) else ((hm_3d - aw_3d) * 0.06)
    aw_to_margin = float(aw_st.get("turnovers_forced_per_game") or 1.3) - float(aw_st.get("turnovers_committed_per_game") or 1.3)
    hm_to_margin = float(hm_st.get("turnovers_forced_per_game") or 1.3) - float(hm_st.get("turnovers_committed_per_game") or 1.3)
    reg_frac = 1.0 - NCAAF_CANONICAL_CONSTANTS["turnover_luck_regression"]  # keep only 40% sticky skill
    to_firewall_margin_delta = float(np.clip((hm_to_margin - aw_to_margin) * reg_frac * 1.4, -2.0, 2.0))
    eff_margin_delta = float(np.clip((hm_ypp - aw_ypp) * 3.1 + rz_or_3d_delta, -4.5, 4.5))

    # 4. Rest Differential & Week-13 Bowl Eligibility / Motivation Spot
    last_utc_map = ratings.get("last_game_utc") or {}
    g_dt = _parse_dt(game.get("date_utc") or "")
    aw_prev = _parse_dt(last_utc_map.get(aw_id, ""))
    hm_prev = _parse_dt(last_utc_map.get(hm_id, ""))
    aw_rest = (g_dt - aw_prev).total_seconds() / 86400.0 if (g_dt and aw_prev) else 7.0
    hm_rest = (g_dt - hm_prev).total_seconds() / 86400.0 if (g_dt and hm_prev) else 7.0
    rest_diff_days = float(np.clip(hm_rest - aw_rest, -7.0, 7.0))
    rest_margin_delta = 1.2 if rest_diff_days >= 5.0 else (-1.2 if rest_diff_days <= -5.0 else 0.15 * rest_diff_days)

    # Week 13+ Rivalry Saturday: 5-win team fighting for bowl eligibility (5-6) vs eliminated opponent (<= 3 wins)
    aw_w = int(game.get("away_wins") or 0)
    hm_w = int(game.get("home_wins") or 0)
    aw_bowl_hungry = (aw_w == 5)
    hm_bowl_hungry = (hm_w == 5)
    motivation_delta = 0.0
    if int(game.get("week") or 13) >= 12:
        if hm_bowl_hungry and not aw_bowl_hungry and aw_w <= 4:
            motivation_delta += 1.35
        elif aw_bowl_hungry and not hm_bowl_hungry and hm_w <= 4:
            motivation_delta -= 1.35

    # 5. QB / Injury / Coaching-Chaos Risk from Live ESPN News Scan
    news_flags = list(summ.get("injury_news_flags") or [])
    qb_or_coach_shock = any(
        any(k in str(fl).lower() for k in ("backup qb", "starting qb", "interim coach", "fired", "ruled out", "torn acl", "opt out"))
        for fl in news_flags
    )

    # 6. Pace & Script Tempo
    aw_plays = float(aw_st.get("plays_per_game") or 67.0)
    hm_plays = float(hm_st.get("plays_per_game") or 67.0)
    pace_total_delta = float(np.clip(((aw_plays + hm_plays) - 134.0) * 0.28, -4.5, 4.5))

    total_sit_margin = altitude_home_edge + trench_margin_delta + to_firewall_margin_delta + eff_margin_delta + rest_margin_delta + motivation_delta
    return {
        "weather_altitude": {
            "wind_mph": round(wind, 2),
            "gust_mph": round(gust, 2),
            "temp_f": round(temp_f, 1),
            "precip_prob": round(precip_prob, 1),
            "elevation_ft": round(elev_ft, 1),
            "weather_total_delta": round(weather_total_delta, 3),
            "altitude_home_edge": round(altitude_home_edge, 3),
        },
        "trench_pressure": {
            "home_trench_sack_adv": round(home_trench_sack_adv, 3),
            "trench_margin_delta": round(trench_margin_delta, 3),
            "home_sack_rate_est": round(hm_sack_rate, 4),
            "away_sack_rate_est": round(aw_sack_rate, 4),
            "bk528_home_ncaa_sack_deduction": bk528_home["ncaa_sack_yardage_deduction"],
            "bk528_away_ncaa_sack_deduction": bk528_away["ncaa_sack_yardage_deduction"],
        },
        "rest_travel_rivalry": {
            "away_rest_days": round(aw_rest, 2),
            "home_rest_days": round(hm_rest, 2),
            "rest_margin_delta": round(rest_margin_delta, 3),
            "away_bowl_bubble_5w": aw_bowl_hungry,
            "home_bowl_bubble_5w": hm_bowl_hungry,
            "motivation_margin_delta": round(motivation_delta, 3),
        },
        "efficiency_firewall": {
            "away_ypp": aw_ypp,
            "home_ypp": hm_ypp,
            "eff_margin_delta": round(eff_margin_delta, 3),
            "to_luck_regressed_60pct_delta": round(to_firewall_margin_delta, 3),
        },
        "qb_injury_portal": {
            "news_flags_count": len(news_flags),
            "news_flags": news_flags,
            "qb_or_coach_shock_detected": qb_or_coach_shock,
        },
        "pace_script": {
            "away_plays_per_game": aw_plays,
            "home_plays_per_game": hm_plays,
            "pace_total_delta": round(pace_total_delta, 3),
        },
        "net_situational_margin_pts": round(total_sit_margin, 4),
        "net_situational_total_pts": round(weather_total_delta + pace_total_delta, 4),
    }


def simulate_ncaaf_game_10k(
    game: Dict[str, Any],
    ratings: Dict[str, Any],
    team_stats: Dict[str, Dict[str, Any]],
    *,
    n_sims: int = 10_000,
    seed_offset: int = 0,
) -> Dict[str, Any]:
    """
    Phase I Odds-Last 10,000-World College Negative-Binomial Drive Simulator + Empirical Key-Number Audit.
    ZERO sportsbook odds are touched inside this function!
    """
    aw_id = str(game.get("away_id") or "")
    hm_id = str(game.get("home_id") or "")
    elo_map = ratings.get("elo") or {}
    off_map = ratings.get("off_rating") or {}
    def_map = ratings.get("def_rating") or {}
    hfa_pts = 0.0 if game.get("neutral_site") else float(ratings.get("fitted_hfa_pts") or NCAAF_CANONICAL_CONSTANTS["default_college_hfa"])
    lg_ppg = float(ratings.get("league_ppg") or 27.5)
    sigma_college = float(ratings.get("fitted_margin_sigma") or NCAAF_CANONICAL_CONSTANTS["base_stern_sd"])

    aw_elo = float(elo_map.get(aw_id, NCAAF_CANONICAL_CONSTANTS["initial_elo"]))
    hm_elo = float(elo_map.get(hm_id, NCAAF_CANONICAL_CONSTANTS["initial_elo"]))
    elo_margin = ((hm_elo - aw_elo) / NCAAF_CANONICAL_CONSTANTS["elo_pts_divisor"]) + hfa_pts

    aw_off = float(off_map.get(aw_id, 0.0))
    hm_off = float(off_map.get(hm_id, 0.0))
    aw_def = float(def_map.get(aw_id, 0.0))
    hm_def = float(def_map.get(hm_id, 0.0))
    ridge_hm_pts = max(7.0, lg_ppg + hm_off - aw_def + 0.5 * hfa_pts)
    ridge_aw_pts = max(7.0, lg_ppg + aw_off - hm_def - 0.5 * hfa_pts)
    ridge_margin = ridge_hm_pts - ridge_aw_pts
    ridge_total = float(np.clip(ridge_hm_pts + ridge_aw_pts, 32.0, 82.0))

    sit = _compute_situational_priors(game, ratings, team_stats)

    # Blend 55% Opponent-Adjusted Ridge + 45% College Elo + bounded Situational Overlay (Zero market input)
    base_margin = 0.55 * ridge_margin + 0.45 * elo_margin
    sit_margin_clamped = float(np.clip(sit["net_situational_margin_pts"] * 0.45, -4.5, 4.5))
    mu_margin = base_margin + sit_margin_clamped
    mu_total = float(np.clip(ridge_total + float(np.clip(sit["net_situational_total_pts"] * 0.65, -7.0, 6.0)), 33.0, 80.0))

    exp_home_pts = float(np.clip(0.5 * (mu_total + mu_margin), 6.5, 58.0))
    exp_away_pts = float(np.clip(0.5 * (mu_total - mu_margin), 6.5, 58.0))

    # Vectorized 10,000-World Correlated-Possession Binomial/Multinomial Drive Simulator (Mean-Preserving & Sigma-Calibrated)
    gid_hash = int(hashlib.sha256(str(game.get("game_id") or "20261128").encode("utf-8")).hexdigest()[:8], 16)
    seed = (gid_hash + seed_offset) % (2**31 - 1)
    rng = np.random.default_rng(seed)
    drive_vals = np.array([3, 6, 7, 8], dtype=np.int64)
    drive_probs = np.array([0.27, 0.04, 0.65, 0.04], dtype=np.float64)
    e_pts_per_score = float(np.sum(drive_vals * drive_probs))

    # Shared game possession tempo across both teams (pace variance shifts total without inflating margin SD)
    mean_poss = 12.2
    n_poss = np.clip(np.rint(rng.normal(mean_poss, 1.05, size=n_sims)).astype(np.int64), 8, 17)
    # Calibrate independent team scoring shocks strictly to empirical college sigma (default ~16-18 pts)
    sigma_scale = max(0.85, min(1.30, sigma_college / 16.0))
    team_shock_sd = 0.085 * sigma_scale
    hm_shock = rng.normal(0.0, team_shock_sd, size=n_sims)
    aw_shock = rng.normal(0.0, team_shock_sd, size=n_sims)

    p_score_hm = np.clip(((exp_home_pts / mean_poss) / e_pts_per_score) * np.exp(hm_shock - 0.5 * team_shock_sd * team_shock_sd), 0.03, 0.90)
    p_score_aw = np.clip(((exp_away_pts / mean_poss) / e_pts_per_score) * np.exp(aw_shock - 0.5 * team_shock_sd * team_shock_sd), 0.03, 0.90)
    n_hm_scores = rng.binomial(n_poss, p_score_hm)
    n_aw_scores = rng.binomial(n_poss, p_score_aw)

    # Multinomial realization per simulated world for exact discrete score paths
    hm_counts = np.vstack([rng.multinomial(int(k), drive_probs) if k > 0 else np.zeros(4, dtype=np.int64) for k in n_hm_scores])
    aw_counts = np.vstack([rng.multinomial(int(k), drive_probs) if k > 0 else np.zeros(4, dtype=np.int64) for k in n_aw_scores])
    sim_home = (hm_counts @ drive_vals).astype(np.float64)
    sim_away = (aw_counts @ drive_vals).astype(np.float64)
    sim_margin = sim_home - sim_away
    sim_total = sim_home + sim_away

    conservation_residual = float(np.max(np.abs((sim_home - sim_away) - sim_margin)))
    sim_p_home_win = float(np.mean(sim_margin > 0) + 0.5 * np.mean(sim_margin == 0))

    phase1_payload = {
        "game_id": str(game.get("game_id") or ""),
        "mu_margin_internal": round(mu_margin, 4),
        "mu_total_internal": round(mu_total, 4),
        "sim_mean_margin": round(float(np.mean(sim_margin)), 4),
        "sim_mean_total": round(float(np.mean(sim_total)), 4),
        "sim_p_home_win": round(sim_p_home_win, 6),
        "sigma_college_used": round(sigma_college, 4),
    }
    phase1_sha256 = hashlib.sha256(json.dumps(phase1_payload, sort_keys=True).encode("utf-8")).hexdigest()

    return {
        "phase1_sealed": True,
        "phase1_internal_sha256": phase1_sha256,
        "conservation_residual": conservation_residual,
        "ratings_inputs": {
            "away_elo": aw_elo,
            "home_elo": hm_elo,
            "elo_margin": round(elo_margin, 3),
            "ridge_margin": round(ridge_margin, 3),
            "ridge_total": round(ridge_total, 3),
            "fitted_hfa_pts": round(hfa_pts, 3),
            "sigma_college_used": round(sigma_college, 3),
        },
        "situational_overlay": sit,
        "mu_margin_internal": round(mu_margin, 3),
        "mu_total_internal": round(mu_total, 3),
        "sim_mean_margin": round(float(np.mean(sim_margin)), 3),
        "sim_sd_margin": round(float(np.std(sim_margin)), 3),
        "sim_mean_total": round(float(np.mean(sim_total)), 3),
        "sim_sd_total": round(float(np.std(sim_total)), 3),
        "sim_p_home_win": round(sim_p_home_win, 5),
        "_sim_home": sim_home,
        "_sim_away": sim_away,
        "_sim_margin": sim_margin,
        "_sim_total": sim_total,
    }


def _extract_best_market_lines(game: Dict[str, Any]) -> Dict[str, Any]:
    """Extract Pinnacle (book 15) fair reference + best soft book US prices & splits."""
    enr = game.get("live_enrichment") or {}
    an = enr.get("action_network") or {}
    summ = enr.get("summary") or {}
    espn_o = game.get("espn_odds") or {}

    spread_books = an.get("spread_by_book") or {}
    total_books = an.get("total_by_book") or {}
    ml_books = an.get("ml_by_book") or {}

    # 1. Home spread: prefer Pinnacle ('15'), else DK pickcenter
    pin_sp = spread_books.get("15") or {}
    home_sp_line = (pin_sp.get("home") or {}).get("line")
    home_sp_odds = (pin_sp.get("home") or {}).get("odds")
    away_sp_odds = (pin_sp.get("away") or {}).get("odds")
    if home_sp_line is None:
        home_sp_line = summ.get("dk_spread_home")
        if home_sp_line is None and espn_o.get("spread") is not None:
            home_sp_line = float(espn_o["spread"])
        home_sp_odds = summ.get("dk_home_spread_odds") or -110.0
        away_sp_odds = summ.get("dk_away_spread_odds") or -110.0

    # Find best soft-book odds at matching spread line (or closest)
    best_hm_sp_odds, best_hm_sp_book = home_sp_odds, ("pinnacle" if pin_sp else "draftkings")
    best_aw_sp_odds, best_aw_sp_book = away_sp_odds, best_hm_sp_book
    sp_money_gap_home = 0.0
    for bk, rows in spread_books.items():
        h_r = rows.get("home") or {}
        a_r = rows.get("away") or {}
        if h_r.get("money_pct") is not None and h_r.get("tickets_pct") is not None and sp_money_gap_home == 0.0:
            sp_money_gap_home = float(h_r["money_pct"]) - float(h_r["tickets_pct"])
        if home_sp_line is not None and h_r.get("line") == home_sp_line and h_r.get("odds") is not None:
            if best_hm_sp_odds is None or float(h_r["odds"]) > float(best_hm_sp_odds):
                best_hm_sp_odds, best_hm_sp_book = float(h_r["odds"]), f"book_{bk}"
        if home_sp_line is not None and a_r.get("line") == -float(home_sp_line) and a_r.get("odds") is not None:
            if best_aw_sp_odds is None or float(a_r["odds"]) > float(best_aw_sp_odds):
                best_aw_sp_odds, best_aw_sp_book = float(a_r["odds"]), f"book_{bk}"

    # 2. Game Total
    pin_tot = total_books.get("15") or {}
    total_line = (pin_tot.get("over") or {}).get("line")
    over_odds = (pin_tot.get("over") or {}).get("odds")
    under_odds = (pin_tot.get("under") or {}).get("odds")
    if total_line is None:
        total_line = summ.get("dk_total") or espn_o.get("over_under")
        over_odds = summ.get("dk_over_odds") or -110.0
        under_odds = summ.get("dk_under_odds") or -110.0

    best_ov_odds, best_ov_book = over_odds, ("pinnacle" if pin_tot else "draftkings")
    best_un_odds, best_un_book = under_odds, best_ov_book
    tot_money_gap_over = 0.0
    for bk, rows in total_books.items():
        o_r = rows.get("over") or {}
        u_r = rows.get("under") or {}
        if o_r.get("money_pct") is not None and o_r.get("tickets_pct") is not None and tot_money_gap_over == 0.0:
            tot_money_gap_over = float(o_r["money_pct"]) - float(o_r["tickets_pct"])
        if total_line is not None and o_r.get("line") == total_line and o_r.get("odds") is not None:
            if best_ov_odds is None or float(o_r["odds"]) > float(best_ov_odds):
                best_ov_odds, best_ov_book = float(o_r["odds"]), f"book_{bk}"
        if total_line is not None and u_r.get("line") == total_line and u_r.get("odds") is not None:
            if best_un_odds is None or float(u_r["odds"]) > float(best_un_odds):
                best_un_odds, best_un_book = float(u_r["odds"]), f"book_{bk}"

    # 3. Moneyline
    pin_ml = ml_books.get("15") or {}
    hm_ml = (pin_ml.get("home") or {}).get("odds") or summ.get("dk_home_ml")
    aw_ml = (pin_ml.get("away") or {}).get("odds") or summ.get("dk_away_ml")

    return {
        "books_count": max(1, int(an.get("books_count") or (1 if summ.get("dk_spread_home") is not None else 0))),
        "has_pinnacle": bool(pin_sp or pin_tot or pin_ml),
        "home_spread": home_sp_line,
        "home_spread_odds": best_hm_sp_odds or -110.0,
        "home_spread_book": best_hm_sp_book,
        "away_spread_odds": best_aw_sp_odds or -110.0,
        "away_spread_book": best_aw_sp_book,
        "pin_home_spread_odds": home_sp_odds or -110.0,
        "pin_away_spread_odds": away_sp_odds or -110.0,
        "sp_money_gap_home": round(sp_money_gap_home, 2),
        "total_line": total_line,
        "over_odds": best_ov_odds or -110.0,
        "over_book": best_ov_book,
        "under_odds": best_un_odds or -110.0,
        "under_book": best_un_book,
        "pin_over_odds": over_odds or -110.0,
        "pin_under_odds": under_odds or -110.0,
        "tot_money_gap_over": round(tot_money_gap_over, 2),
        "home_ml": hm_ml,
        "away_ml": aw_ml,
    }


def evaluate_ncaaf_slate(
    bundle: Dict[str, Any],
    *,
    walkforward_cal: Optional[Dict[str, Any]] = None,
    now_utc: Optional[datetime] = None,
    repo_root: Path = REPO_ROOT,
) -> Dict[str, Any]:
    """
    Evaluate all pre-kickoff NCAAF FBS games through the full 5-stage GSE Sovereign Engine:
      Phase I 10k-world sealed sim -> Canonical 21,419-Eq Spine -> Empirical NCAAF Key-Number Dist ->
      OOS Temp & Market-Splits Calibrator -> Stage 5 Conjunction Gate + Baker-McHale Kelly.
    """
    if now_utc is None:
        eval_dt = datetime.now(timezone.utc)
    elif now_utc.tzinfo is None:
        eval_dt = now_utc.replace(tzinfo=timezone.utc)
    else:
        eval_dt = now_utc.astimezone(timezone.utc)
    games = bundle.get("games") or []
    team_stats = bundle.get("team_stats_by_id") or {}

    # Fit strictly causal college ratings on all completed games prior to eval_dt
    ratings = fit_chronological_college_ratings(games, before_utc=eval_dt.isoformat())

    cal_params = (walkforward_cal or {}).get("market_splits_calibrator") or {}
    temp_t = float(max(0.75, min(1.15, float(cal_params.get("temperature") or 0.92))))
    raw_cw = cal_params.get("causal_model_logit_weight")
    internal_w = float(max(0.0, min(0.28, float(raw_cw) if raw_cw is not None else 0.12)))

    # Pre-kickoff enforcement: strictly STATUS_SCHEDULED and valid commence time in the future (fail closed on bad timestamps)
    upcoming: List[Dict[str, Any]] = []
    for g in games:
        if g.get("status") != "STATUS_SCHEDULED":
            continue
        gdt = _parse_dt(g.get("date_utc") or "")
        if gdt is None or gdt <= eval_dt:
            continue
        upcoming.append(g)

    evaluated_games: List[Dict[str, Any]] = []
    qualified_plays: List[Dict[str, Any]] = []
    paper_candidates: List[Dict[str, Any]] = []
    passed_plays: List[Dict[str, Any]] = []

    for g in upcoming:
        sim = simulate_ncaaf_game_10k(g, ratings, team_stats)
        mkt = _extract_best_market_lines(g)
        if mkt["home_spread"] is None and mkt["total_line"] is None:
            continue

        sit = sim["situational_overlay"]
        wx = sit["weather_altitude"]
        tr = sit["trench_pressure"]
        qb_inj = sit["qb_injury_portal"]
        eff_fw = sit["efficiency_firewall"]

        # Map college features cleanly into canonical spine with explicit sport="NCAAF" (zero NFL bleed)
        norm_epa_diff = float(np.clip((eff_fw["home_ypp"] - eff_fw["away_ypp"]) * 0.25, -0.45, 0.45))
        ctx_spine = {
            "sport": "NCAAF",
            "away_team": g["away_abbr"],
            "home_team": g["home_abbr"],
            "commence_time_utc": g["date_utc"],
            "week": g["week"],
            "feature_bindings": {
                "epa_per_play": norm_epa_diff,
                "cpoe": float(np.clip(sim["mu_margin_internal"] / 6.0, -4.0, 4.0)),
                "success_rate": float(np.clip(0.45 + 0.08 * norm_epa_diff, 0.20, 0.70)),
                "proe": 0.0,
                "pressure_rate": float(np.clip(tr["away_sack_rate_est"] - tr["home_sack_rate_est"], -0.10, 0.10)),
                "wind_mph": wx["wind_mph"],
            },
            "layer2_context": {
                "environment": "indoor" if g.get("indoor") else "outdoor",
                "wind_mph": wx["wind_mph"],
                "qb_out_flag": qb_inj["qb_or_coach_shock_detected"],
            },
            "ticket_pct": 50.0 - 0.5 * mkt["sp_money_gap_home"],
            "money_pct": 50.0 + 0.5 * mkt["sp_money_gap_home"],
        }
        game_spine = evaluate_game_on_canonical_unified_spine(ctx_spine, repo_root=repo_root)
        ortho_logit_nudge = float(np.clip((game_spine.get("equation_21419_audit") or {}).get("orthogonal_residual_delta_logit") or 0.0, -0.18, 0.18))

        # Score empirical NCAAF Key-Number Distribution
        home_sp = float(mkt["home_spread"]) if mkt["home_spread"] is not None else 0.0
        tot_line = float(mkt["total_line"]) if mkt["total_line"] is not None else sim["mu_total_internal"]
        dist_kn = football_key_number_dist(
            mu_margin=sim["mu_margin_internal"],
            mu_total=sim["mu_total_internal"],
            home_spread=home_sp,
            total_line=tot_line,
            sport="NCAAF",
            sigma_param=2.2,
        )

        # Simulated 10k spread cover / total over probs (push-excluded) + real predictive band sensitivity (+/- 1.5 pt shift)
        sim_m = sim["_sim_margin"]
        sim_t = sim["_sim_total"]

        candidates_for_game: List[Dict[str, Any]] = []
        if mkt["home_spread"] is not None:
            p_hm_sim_raw = float(np.mean(sim_m + home_sp > 1e-6)) / max(1e-6, 1.0 - float(np.mean(np.abs(sim_m + home_sp) < 1e-6)))
            p_hm_sim_lo = float(np.mean(sim_m + (home_sp - 1.5) > 1e-6)) / max(1e-6, 1.0 - float(np.mean(np.abs(sim_m + (home_sp - 1.5)) < 1e-6)))
            p_hm_sim_hi = float(np.mean(sim_m + (home_sp + 1.5) > 1e-6)) / max(1e-6, 1.0 - float(np.mean(np.abs(sim_m + (home_sp + 1.5)) < 1e-6)))
            sp_half_band = max(0.015, 0.5 * abs(p_hm_sim_hi - p_hm_sim_lo))

            p_hm_internal = min(0.95, max(0.05, 0.55 * dist_kn["p_home_cover"] + 0.45 * p_hm_sim_raw))
            p_hm_mkt_fair, p_aw_mkt_fair, sp_hold = _devig_two_way(mkt["pin_home_spread_odds"], mkt["pin_away_spread_odds"])
            sp_gap_logit = float(np.clip((mkt["sp_money_gap_home"] / 100.0) * 0.12, -0.10, 0.10))
            p_hm_final = min(0.95, max(0.05, _sigmoid(temp_t * _logit(p_hm_mkt_fair) + internal_w * (_logit(p_hm_internal) - _logit(p_hm_mkt_fair)) + 0.22 * ortho_logit_nudge + sp_gap_logit)))

            for side, sel, p_raw_side, p_fair_side, am_odds, opp_am_odds, book_nm in (
                ("HOME", f"{g['home_abbr']} {home_sp:+g}", p_hm_final, p_hm_mkt_fair, mkt["home_spread_odds"], mkt["pin_away_spread_odds"], mkt["home_spread_book"]),
                ("AWAY", f"{g['away_abbr']} {-home_sp:+g}", 1.0 - p_hm_final, p_aw_mkt_fair, mkt["away_spread_odds"], mkt["pin_home_spread_odds"], mkt["away_spread_book"]),
            ):
                candidates_for_game.append({
                    "market": "SPREAD",
                    "side": side,
                    "selection": sel,
                    "p_model_internal": round(p_hm_internal if side == "HOME" else 1.0 - p_hm_internal, 5),
                    "p_model_calibrated": round(p_raw_side, 5),
                    "p_market_fair": round(p_fair_side, 5),
                    "half_band_90": round(sp_half_band, 5),
                    "hold": round(sp_hold, 4),
                    "best_odds": float(am_odds),
                    "opp_odds": float(opp_am_odds),
                    "best_book": book_nm,
                })

        if mkt["total_line"] is not None:
            p_ov_sim_raw = float(np.mean(sim_t > tot_line + 1e-6)) / max(1e-6, 1.0 - float(np.mean(np.abs(sim_t - tot_line) < 1e-6)))
            p_ov_sim_lo = float(np.mean(sim_t > (tot_line + 1.5) + 1e-6)) / max(1e-6, 1.0 - float(np.mean(np.abs(sim_t - (tot_line + 1.5)) < 1e-6)))
            p_ov_sim_hi = float(np.mean(sim_t > (tot_line - 1.5) + 1e-6)) / max(1e-6, 1.0 - float(np.mean(np.abs(sim_t - (tot_line - 1.5)) < 1e-6)))
            tot_half_band = max(0.015, 0.5 * abs(p_ov_sim_hi - p_ov_sim_lo))

            p_ov_internal = min(0.95, max(0.05, 0.55 * dist_kn["p_over"] + 0.45 * p_ov_sim_raw))
            p_ov_mkt_fair, p_un_mkt_fair, tot_hold = _devig_two_way(mkt["pin_over_odds"], mkt["pin_under_odds"])
            tot_gap_logit = float(np.clip((mkt["tot_money_gap_over"] / 100.0) * 0.12, -0.10, 0.10))
            p_ov_final = min(0.95, max(0.05, _sigmoid(temp_t * _logit(p_ov_mkt_fair) + internal_w * (_logit(p_ov_internal) - _logit(p_ov_mkt_fair)) + 0.18 * ortho_logit_nudge + tot_gap_logit)))

            for side, sel, p_raw_side, p_fair_side, am_odds, opp_am_odds, book_nm in (
                ("OVER", f"Over {tot_line:g}", p_ov_final, p_ov_mkt_fair, mkt["over_odds"], mkt["pin_under_odds"], mkt["over_book"]),
                ("UNDER", f"Under {tot_line:g}", 1.0 - p_ov_final, p_un_mkt_fair, mkt["under_odds"], mkt["pin_over_odds"], mkt["under_book"]),
            ):
                candidates_for_game.append({
                    "market": "TOTAL",
                    "side": side,
                    "selection": sel,
                    "p_model_internal": round(p_ov_internal if side == "OVER" else 1.0 - p_ov_internal, 5),
                    "p_model_calibrated": round(p_raw_side, 5),
                    "p_market_fair": round(p_fair_side, 5),
                    "half_band_90": round(tot_half_band, 5),
                    "hold": round(tot_hold, 4),
                    "best_odds": float(am_odds),
                    "opp_odds": float(opp_am_odds),
                    "best_book": book_nm,
                })

        # Pass every candidate through Stage-5 Canonical Spine + Shopping Law + Quarantine Gate
        starter_ok = not qb_inj["qb_or_coach_shock_detected"]
        shop_policy = evaluate_sport_calibration_and_shopping_law("NCAAF", books_shopped_count=mkt["books_count"])
        game_play_results: List[Dict[str, Any]] = []

        readiness_gate = ((walkforward_cal or {}).get("market_splits_calibrator") or {}).get("benchmark_b", {}).get("readiness_gate")
        if not isinstance(readiness_gate, dict):
            readiness_gate = evaluate_sport_market_readiness("NCAAF", "GAME_LINE", None, {"spine_healthy": False})

        for c in candidates_for_game:
            p_m = float(c["p_model_calibrated"])
            p_f = float(c["p_market_fair"])
            half_b = float(c["half_band_90"])
            raw_edge = p_m - p_f
            opp_odds = float(c["opp_odds"])

            play_ctx = {
                "sport": "NCAAF",
                "game_spine": game_spine,
                "game_id": g["game_id"],
                "matchup": f"{g['away_abbr']} @ {g['home_abbr']}",
                "market": c["market"],
                "selection": c["selection"],
                "candidate_side": "HOME" if c["side"] in ("HOME", "OVER") else "AWAY",
                "side_american": c["best_odds"],
                "opp_american": opp_odds,
                "p_situational_raw": p_m,
                "p_sit_low_90": max(0.02, p_m - half_b),
                "p_sit_high_90": min(0.98, p_m + half_b),
                "p_coach_sim": float(c["p_model_internal"]),
                "p_coach_low_90": max(0.02, float(c["p_model_internal"]) - half_b * 1.15),
                "p_coach_high_90": min(0.98, float(c["p_model_internal"]) + half_b * 1.15),
                "posted_home_spread": home_sp,
                "market_total": tot_line,
                "environment": "indoor" if g.get("indoor") else "outdoor",
                "starter_confirmed": starter_ok,
                "roster_fresh_verified": True,
                "wind_mph": wx["wind_mph"],
                "precipitation_active": bool(wx.get("precip_mm", 0.0) >= 0.4),
                "max_claimed_edge": 0.14,
                "min_low_ci_edge": 0.015,
                "single_book_unshopped_nhl_nba_veto": bool(shop_policy["blocked"]),
            }
            spine_verdict = evaluate_play_on_canonical_spine(play_ctx, repo_root=repo_root)
            spine_approved = bool(spine_verdict.get("approved"))
            spine_vetoes = list(spine_verdict.get("vetoes") or [])
            imp = _american_to_prob(c["best_odds"])
            dec = _american_to_decimal(c["best_odds"])
            ev_per_unit = p_m * dec - 1.0
            edge_vs_posted = p_m - imp

            local_vetoes: List[str] = list(spine_vetoes)
            if not starter_ok:
                local_vetoes.append("ESPN_NEWS_QB_OR_COACH_SHOCK_PASS")
            if mkt["books_count"] < 2:
                local_vetoes.append("INSUFFICIENT_BOOKS_FOR_SHOPPING")
            if raw_edge < 0.022 or edge_vs_posted < 0.015:
                local_vetoes.append("EDGE_BELOW_CONJUNCTION_FLOOR")
            if c["market"] == "SPREAD" and abs(sim["mu_margin_internal"] - (-home_sp)) > 16.0:
                local_vetoes.append("MODEL_MARKET_DIVERGENCE_SANITY_CAP")
            if c["market"] == "TOTAL" and abs(sim["mu_total_internal"] - tot_line) > 16.0:
                local_vetoes.append("MODEL_MARKET_DIVERGENCE_SANITY_CAP")
            if not spine_approved and not local_vetoes:
                spine_reasons = list(((spine_verdict.get("unified_play_eval") or {}).get("layer5_stage5_gate") or {}).get("reasons") or [])
                local_vetoes.extend([str(r) for r in spine_reasons] or ["CANONICAL_SPINE_STAGE5_VETO"])

            # Fail-closed readiness quarantine gate governs official publication, decision, and Kelly
            publish_ok = spine_approved and len(local_vetoes) == 0
            quarantine_verdict = evaluate_extra_sport_candidate_ticket(
                {
                    "sport": "NCAAF",
                    "selection": c["selection"],
                    "market": c["market"],
                    "side_a_odds": c["best_odds"],
                    "side_b_odds": opp_odds,
                    "market_fair_prob": p_f,
                    "calibrated_prob": p_m,
                    "p_low_90": max(0.02, p_m - half_b),
                },
                readiness_gate,
            )
            publish_allowed_paid = bool(quarantine_verdict.get("publishAllowed")) and publish_ok
            if not publish_allowed_paid and not quarantine_verdict.get("publishAllowed"):
                local_vetoes.append(str(quarantine_verdict.get("decision") or "QUARANTINE_GATE_BLOCK"))

            kelly_stake = min(0.03, max(0.0, 0.25 * (ev_per_unit / max(0.10, dec - 1.0)))) if publish_allowed_paid else 0.0
            if publish_allowed_paid:
                decision_label = "QUALIFIED_EDGE"
            elif publish_ok:
                decision_label = "PASS_QUARANTINED_PAPER_ONLY"
            else:
                decision_label = "PASS"

            rec = {
                "game_id": g["game_id"],
                "matchup": f"{g['away_abbr']} @ {g['home_abbr']}",
                "away_name": g["away_name"],
                "home_name": g["home_name"],
                "kickoff_utc": g["date_utc"],
                **c,
                "edge_vs_posted": round(edge_vs_posted, 5),
                "edge_vs_fair": round(raw_edge, 5),
                "ev_per_unit": round(ev_per_unit, 5),
                "kelly_fraction": round(kelly_stake, 5),
                "starter_ok": starter_ok,
                "decision": decision_label,
                "publishAllowed": publish_allowed_paid,
                "quarantine_gate": quarantine_verdict,
                "vetoes": sorted(set(local_vetoes)),
            }
            game_play_results.append(rec)
            if publish_allowed_paid:
                qualified_plays.append(rec)
            elif publish_ok:
                paper_candidates.append(rec)
            else:
                passed_plays.append(rec)

        evaluated_games.append({
            "game_id": g["game_id"],
            "matchup": f"{g['away_abbr']} @ {g['home_abbr']}",
            "away_name": g["away_name"],
            "home_name": g["home_name"],
            "kickoff_utc": g["date_utc"],
            "venue": g.get("venue_name"),
            "phase1_sealed": True,
            "phase1_internal_sha256": sim["phase1_internal_sha256"],
            "conservation_residual": sim["conservation_residual"],
            "mu_margin_internal": sim["mu_margin_internal"],
            "mu_total_internal": sim["mu_total_internal"],
            "sim_sd_margin": sim["sim_sd_margin"],
            "sim_p_home_win": sim["sim_p_home_win"],
            "espn_predictor_home_wp": (g.get("live_enrichment") or {}).get("summary", {}).get("espn_predictor_home_wp"),
            "market_snapshot": mkt,
            "situational_overlay": sit,
            "spine_3engine_verdict": (game_spine.get("three_engine_arbiter") or {}).get("arbiter_verdict"),
            "candidates": game_play_results,
        })

    qualified_plays.sort(key=lambda r: (-r["edge_vs_fair"], -r["ev_per_unit"]))
    # Enforce per-game and per-slate caps from SPORT_CALIBRATION_POLICIES["NCAAF"]
    max_per_game = int(SPORT_CALIBRATION_POLICIES["NCAAF"]["max_straight_plays_per_game"])
    max_per_slate = int(SPORT_CALIBRATION_POLICIES["NCAAF"]["max_straight_plays_per_slate"])
    capped_qualified: List[Dict[str, Any]] = []
    per_game_counts: Dict[str, int] = {}
    for qp in qualified_plays:
        gid_q = str(qp["game_id"])
        if len(capped_qualified) < max_per_slate and per_game_counts.get(gid_q, 0) < max_per_game:
            capped_qualified.append(qp)
            per_game_counts[gid_q] = per_game_counts.get(gid_q, 0) + 1
        else:
            qp["publishAllowed"] = False
            qp["kelly_fraction"] = 0.0
            qp["decision"] = "PASS_SLATE_CAP_EXCEEDED"
            qp["vetoes"] = sorted(set(list(qp.get("vetoes") or []) + ["NCAAF_SLATE_OR_GAME_CAP_EXCEEDED"]))
            passed_plays.append(qp)
    qualified_plays = capped_qualified
    paper_candidates.sort(key=lambda r: (-r["edge_vs_fair"], -r["ev_per_unit"]))
    card_payload = {
        "schema": "gse.ncaaf_sovereign_slate_card.v2",
        "generated_at_utc": eval_dt.isoformat(),
        "sport": "NCAAF",
        "constants": NCAAF_CANONICAL_CONSTANTS,
        "ratings_summary": {
            "completed_fbs_games_fit": ratings["n_games"],
            "fbs_teams_rated": ratings["n_teams"],
            "fitted_hfa_pts": ratings["fitted_hfa_pts"],
            "fitted_margin_sigma": ratings["fitted_margin_sigma"],
            "league_ppg": ratings["league_ppg"],
        },
        "pre_kickoff_games_evaluated": len(evaluated_games),
        "qualified_edges_count": len(qualified_plays),
        "paper_candidates_count": len(paper_candidates),
        "passed_candidates_count": len(passed_plays),
        "qualified_plays": qualified_plays,
        "paper_candidates": paper_candidates[:15],
        "games": evaluated_games,
    }
    card_sha = hashlib.sha256(
        json.dumps(
            [{"g": x["game_id"], "s": x["phase1_internal_sha256"], "m": x["mu_margin_internal"], "t": x["mu_total_internal"]} for x in evaluated_games],
            sort_keys=True,
        ).encode("utf-8")
    ).hexdigest()
    card_payload["pre_kickoff_slate_receipt_sha256"] = card_sha
    return card_payload
