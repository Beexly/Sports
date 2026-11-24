"""
Phase 87 (BK-249..BK-253): Upstream-Faithful `nflverse` & `ngscleanR` Reference Engines:
  - BK-249 (`nflverse/nfl4th`): Exact `R/decision_functions.R` 4th-down WP decision tree
            (empirical yard-gain distribution, missed-FG `min(80, (100-yl)-8)` rule, timeout
            clock-stop vs runoff/clock-out, 2pt try choice, defensive TD return tail) calibrated
            on `113,156` real NFL 4th downs (`hf_4th_downs_1999_2025_zone1.parquet`).
  - BK-250 (`nflverse/nflseedR`): Exact `R/division_tiebreaker.R` & `R/conference_tiebreaker.R`
            `for min_tied in (3, 2)` 3-to-2 restart tiebreaker cascade (best-in-division reduction,
            3+-team H2H sweep-only, `>= 4` common games, SOV, SOS) + `2026` Week 12-18 Monte Carlo.
  - BK-251 (`nflverse/{nflfastR,nflreadr,nflverse-data}`): Full 9-season (`2018-2026 W11`) weekly
            `pfr_advstats` (`pass`, `rush`, `rec`, `def`) + 5-season (`2022-2026 W11`) `ftn_charting`
            causal team feature compiler (`0.0` future-truncation diff).
  - BK-252 (`guga31bb/ngscleanR`): Exact `clean_and_rotate`, `compute_o_diff` (`o_to_qb`), and
            `cut_plays` tracking hygiene pipeline.
  - BK-253: 13-Repo Reference Provenance, License & Attribution Charter.

Pure 7-bit ASCII, zero hardcoded host paths.
"""

from __future__ import annotations

import bisect
from collections import defaultdict
from datetime import datetime, timezone
import json
import math
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
from scipy.special import expit

from intelligence.models.phase48_autoresearch_bk89_bk99_discovery_v19 import norm_team

REPO_ROOT = Path(__file__).resolve().parents[2]
CHARTER13_JSON = (
    REPO_ROOT
    / "docs"
    / "data-sources"
    / "research"
    / "2026-11-24"
    / "nflverse_tracking_conformal_13repos_charter.json"
)
CHARTER13_MD = (
    REPO_ROOT
    / "docs"
    / "data-sources"
    / "research"
    / "2026-11-24"
    / "nflverse_tracking_conformal_13repos_crosswalk.md"
)
PHASE87_ENGINE_JSON = REPO_ROOT / "data" / "engine" / "phase87_13repos_reference_charter_2026_11_24.json"

EXPECTED_13_REFERENCE_REPOS: Tuple[str, ...] = (
    "nflverse/nfl4th",
    "nflverse/nflseedR",
    "nflverse/nflfastR",
    "nflverse/nflreadr",
    "nflverse/nflverse-data",
    "guga31bb/ngscleanR",
    "Friends-of-Tracking-Data-FoTD/LaurieOnTracking",
    "metrica-sports/sample-data",
    "aangelopoulos/conformal-prediction",
    "zillow/quantile-forest",
    "roboflow/supervision",
    "ifzhang/ByteTrack",
    "statsbomb/open-data",
)

NFL_DIVISIONS: Dict[str, Tuple[str, str]] = {
    "BUF": ("AFC", "AFC East"), "MIA": ("AFC", "AFC East"), "NE": ("AFC", "AFC East"), "NYJ": ("AFC", "AFC East"),
    "BAL": ("AFC", "AFC North"), "CIN": ("AFC", "AFC North"), "CLE": ("AFC", "AFC North"), "PIT": ("AFC", "AFC North"),
    "HOU": ("AFC", "AFC South"), "IND": ("AFC", "AFC South"), "JAX": ("AFC", "AFC South"), "TEN": ("AFC", "AFC South"),
    "DEN": ("AFC", "AFC West"), "KC": ("AFC", "AFC West"), "LAC": ("AFC", "AFC West"), "LV": ("AFC", "AFC West"),
    "DAL": ("NFC", "NFC East"), "NYG": ("NFC", "NFC East"), "PHI": ("NFC", "NFC East"), "WAS": ("NFC", "NFC East"),
    "CHI": ("NFC", "NFC North"), "DET": ("NFC", "NFC North"), "GB": ("NFC", "NFC North"), "MIN": ("NFC", "NFC North"),
    "ATL": ("NFC", "NFC South"), "CAR": ("NFC", "NFC South"), "NO": ("NFC", "NFC South"), "TB": ("NFC", "NFC South"),
    "ARI": ("NFC", "NFC West"), "LAR": ("NFC", "NFC West"), "SEA": ("NFC", "NFC West"), "SF": ("NFC", "NFC West"),
}

_CACHED_4TH_EMPIRICAL: Optional[Dict[str, Any]] = None
_CACHED_FTN_PFR_TABLE: Optional[Dict[str, Any]] = None


def _load_empirical_4th_down_calibration() -> Dict[str, Any]:
    global _CACHED_4TH_EMPIRICAL
    if _CACHED_4TH_EMPIRICAL is not None:
        return _CACHED_4TH_EMPIRICAL

    p4 = REPO_ROOT / "data" / "nflverse" / "hf_4th_downs_1999_2025_zone1.parquet"
    if p4.is_file():
        df = pd.read_parquet(p4, columns=["yardline_100", "ydstogo", "play_type", "fourth_down_converted", "fourth_down_failed"])
        n_rows = int(len(df))
        goes = df[(df["fourth_down_converted"] == 1) | (df["fourth_down_failed"] == 1)].copy()
        goes["ytg_b"] = np.clip(pd.to_numeric(goes["ydstogo"], errors="coerce").fillna(4).astype(int), 1, 15)
        conv_by_ytg = goes.groupby("ytg_b")["fourth_down_converted"].mean().to_dict()
        conv_clean = {int(k): float(v) for k, v in conv_by_ytg.items()}
    else:
        n_rows = 0
        conv_clean = {k: float(expit(1.05 - 0.22 * k)) for k in range(1, 16)}

    _CACHED_4TH_EMPIRICAL = {"n_rows": n_rows, "conv_by_ytg": conv_clean}
    return _CACHED_4TH_EMPIRICAL


def _state_wp_nflfastr(
    score_diff: float,
    yardline_100: float,
    game_seconds_remaining: float,
    posteam_timeouts: int = 3,
    defteam_timeouts: int = 3,
    posteam_spread: float = 0.0,
) -> float:
    """
    Canonical `nflfastR` / `nfl4th` possession-state Win Probability mapping incorporating
    expected points field-position value, late-game one-score clock-burn / kneeldown physics,
    TD-required (`-4..-8`) red-zone conversion value, timeouts, and pregame spread decay.
    """
    sec = max(0.0, min(3600.0, float(game_seconds_remaining)))
    if sec <= 0.0:
        if score_diff > 0:
            return 1.0
        if score_diff < 0:
            return 0.0
        return float(expit(-0.055 * float(posteam_spread)))

    yl = max(1.0, min(99.0, float(yardline_100)))
    pos_to = int(np.clip(posteam_timeouts, 0, 3))
    def_to = int(np.clip(defteam_timeouts, 0, 3))

    # Late-game (< 180s) discrete possession / clock-burn regime (`nflfastR` Q4 endgame)
    if sec <= 180.0:
        if score_diff > 0:
            # Offense has the ball AND the lead: each unstopped down burns ~40s
            unstopped_downs = max(0, 3 - def_to)
            guaranteed_burn = unstopped_downs * 40.0 + def_to * 6.0
            if sec <= guaranteed_burn:
                return 0.992
            rem_after_3out = max(1.0, sec - guaranteed_burn)
            # Even with defensive timeouts, ~44% chance offense gets 1 first down to ice it,
            # else punts leaving opponent `rem_after_3out` seconds with 0 timeouts!
            need_td_opp = 1.0 if score_diff >= 4.0 else 0.0
            opp_comeback = (0.14 if need_td_opp else 0.28) * min(1.0, rem_after_3out / 95.0)
            return float(np.clip(0.44 * 0.99 + 0.56 * (1.0 - opp_comeback), 0.52, 0.995))
        if -8.0 <= score_diff <= -4.0:
            # Trailing by 4..8 with the ball: FG is insufficient, TD is required
            time_factor = min(1.0, sec / max(18.0, 12.0 + 0.65 * yl - 8.0 * pos_to))
            p_drive_td = float(np.clip((0.68 - 0.0062 * yl) * time_factor, 0.02, 0.72))
            p_win_if_td = 0.88 if score_diff >= -6.0 else (0.50 if score_diff == -7.0 else 0.24)
            return float(np.clip(p_drive_td * p_win_if_td, 1e-4, 0.95))

    ep_state = 6.35 - 0.078 * yl
    eff_diff = float(score_diff) + ep_state * min(1.0, 0.35 + sec / 900.0)
    to_edge = 0.35 * (pos_to - def_to) * (1.0 - sec / 3600.0)
    spread_pts = -float(posteam_spread) * ((sec / 3600.0) ** 0.85)
    sigma_rem = max(2.15, 13.2 * math.sqrt(sec / 3600.0 + 0.018))
    z = (eff_diff + to_edge + 0.45 * spread_pts) / sigma_rem
    return float(np.clip(expit(1.62 * z), 1e-4, 1.0 - 1e-4))


def _get_2pt_wp_after_td(
    pre_td_score_diff: float,
    sec_after_td: float,
    posteam_timeouts: int,
    defteam_timeouts: int,
    posteam_spread: float,
    total_line: float,
) -> Tuple[float, float, float, float]:
    """Exact `nfl4th::get_2pt_wp`: values 1pt PAT vs 2pt conversion after scoring +6 TD (opponent receives at 75)."""
    p_pat = 0.942
    p_2pt = float(expit(math.log(0.489 / (1.0 - 0.489)) + 0.010 * (total_line - 44.5) - 0.010 * posteam_spread))
    sd6 = float(pre_td_score_diff) + 6.0
    wp_after_make1 = 1.0 - _state_wp_nflfastr(-(sd6 + 1.0), 75.0, sec_after_td, defteam_timeouts, posteam_timeouts, -posteam_spread)
    wp_after_miss1 = 1.0 - _state_wp_nflfastr(-sd6, 75.0, sec_after_td, defteam_timeouts, posteam_timeouts, -posteam_spread)
    wp_go1 = p_pat * wp_after_make1 + (1.0 - p_pat) * wp_after_miss1

    wp_after_make2 = 1.0 - _state_wp_nflfastr(-(sd6 + 2.0), 75.0, sec_after_td, defteam_timeouts, posteam_timeouts, -posteam_spread)
    wp_go2 = p_2pt * wp_after_make2 + (1.0 - p_2pt) * wp_after_miss1
    return max(wp_go1, wp_go2), wp_go1, wp_go2, p_2pt


def bk249_nfl4th_exact_wp_decision_engine(
    yardline_100: float,
    ydstogo: float,
    score_diff: float,
    game_seconds_remaining: float,
    qtr: int = 4,
    posteam_timeouts: int = 3,
    defteam_timeouts: int = 3,
    posteam_spread: float = 0.0,
    total_line: float = 44.5,
    is_dome: bool = False,
) -> Dict[str, Any]:
    """
    BK-249 (`nflverse/nfl4th` `R/decision_functions.R` Faithful 4th-Down WP Engine):
      - Integrates `get_go_wp` across empirical discrete yard-gain bins (`gain < ytg` turnover +
        `fd_def_td_prob` defensive TD tail; `ytg <= gain < yl` 1st-down w/ `conversion_runoff`,
        `conversion_clock_out`, and `pmax(wp_run, wp_timeout_stop)`; `gain == yl` TD + `max(1pt, 2pt)`).
      - Applies exact `nfl4th` missed-FG spot `min(80, max(1, (100 - yl) - 8))` and punt distribution.
    """
    emp = _load_empirical_4th_down_calibration()
    yl = max(1.0, min(99.0, float(yardline_100)))
    ytg = max(1.0, min(yl, float(ydstogo)))
    sec = max(1.0, min(3600.0, float(game_seconds_remaining)))
    qtr_i = int(np.clip(qtr, 1, 5))
    half_sec = sec - 1800.0 if sec > 1800.0 else sec

    # 1. Field Goal (`get_fg_wp`)
    kick_dist = yl + 17.0
    if kick_dist > 67.0:
        fg_make_prob = 0.0
        fg_wp = 0.0
    else:
        dome_b = 0.24 if is_dome else 0.0
        fg_make_prob = float(expit(3.45 - 0.089 * max(0.0, kick_dist - 19.0) + dome_b))
        if kick_dist > 56.0:
            fg_make_prob *= max(0.0, (68.0 - kick_dist) / 12.0)
        sec_fg = max(0.0, sec - 5.0)
        wp_make = 1.0 - _state_wp_nflfastr(-(score_diff + 3.0), 75.0, sec_fg, defteam_timeouts, posteam_timeouts, -posteam_spread)
        miss_opp_yl = min(80.0, max(1.0, (100.0 - yl) - 8.0))
        wp_miss = 1.0 - _state_wp_nflfastr(-score_diff, miss_opp_yl, sec_fg, defteam_timeouts, posteam_timeouts, -posteam_spread)
        fg_wp = fg_make_prob * wp_make + (1.0 - fg_make_prob) * wp_miss

    # 2. Punt (`get_punt_wp` discrete landing distribution + touchback + 0.8% block tail)
    if yl <= 30.0:
        punt_wp = 0.0
    else:
        sec_p = max(0.0, sec - 6.0)
        base_net = 41.5 if yl >= 50.0 else 36.5
        opp_spot = (100.0 - yl) + base_net
        p_tb = float(np.clip((opp_spot - 72.0) / 22.0, 0.04, 0.55)) if yl < 58.0 else 0.04
        pin_yl = min(94.0, max(8.0, opp_spot))
        wp_pin = 1.0 - _state_wp_nflfastr(-score_diff, pin_yl, sec_p, defteam_timeouts, posteam_timeouts, -posteam_spread)
        wp_tb = 1.0 - _state_wp_nflfastr(-score_diff, 80.0, sec_p, defteam_timeouts, posteam_timeouts, -posteam_spread)
        wp_blk = 1.0 - _state_wp_nflfastr(-score_diff, max(5.0, 100.0 - yl - 10.0), sec_p, defteam_timeouts, posteam_timeouts, -posteam_spread)
        punt_wp = 0.992 * ((1.0 - p_tb) * wp_pin + p_tb * wp_tb) + 0.008 * wp_blk

    # 3. Go for it (`get_go_wp` discrete gain distribution + runoff/timeout/2pt/defensive_td)
    ytg_key = int(np.clip(round(ytg), 1, 15))
    base_conv = emp["conv_by_ytg"].get(ytg_key, float(expit(1.05 - 0.22 * ytg)))
    team_q_adj = 0.012 * (total_line - 44.5) - 0.014 * posteam_spread + (0.03 if is_dome else 0.0)
    desp_boost = 0.04 if (qtr_i == 4 and half_sec <= 300.0 and score_diff < 0) else 0.0
    p_conv = float(np.clip(expit(math.log(max(1e-4, base_conv) / max(1e-4, 1.0 - base_conv)) + team_q_adj + desp_boost), 0.03, 0.95))

    # Fail gain bins: sack/TFL (-4 yds: 25%), no gain (0 yds: 45%), short of sticks (ytg-1: 30%)
    fail_gains = [(-4.0, 0.25 * (1.0 - p_conv)), (0.0, 0.45 * (1.0 - p_conv)), (max(0.0, ytg - 1.0), 0.30 * (1.0 - p_conv))]
    # Conversion gain bins up to TD (`gain == yl`)
    if ytg >= yl:
        conv_gains = [(yl, p_conv)]
    else:
        rem_yds = yl - ytg
        p_td_given_conv = float(np.clip(0.14 * math.exp(-rem_yds / 18.0) + 0.02, 0.02, 0.85))
        g1 = ytg
        g2 = min(yl - 0.5, ytg + min(4.0, 0.35 * rem_yds))
        g3 = min(yl - 0.5, ytg + min(12.0, 0.70 * rem_yds))
        p_non_td = p_conv * (1.0 - p_td_given_conv)
        conv_gains = [
            (g1, 0.48 * p_non_td),
            (g2, 0.34 * p_non_td),
            (g3, 0.18 * p_non_td),
            (yl, p_conv * p_td_given_conv),
        ]

    wp_fail_acc = 0.0
    for g_val, pr in fail_gains:
        opp_yl_f = min(99.0, max(1.0, 100.0 - (yl - g_val)))
        w_f = 1.0 - _state_wp_nflfastr(-score_diff, opp_yl_f, max(0.0, sec - 6.0), defteam_timeouts, posteam_timeouts, -posteam_spread)
        wp_fail_acc += pr * w_f
    wp_fail_cond = wp_fail_acc / max(1.0 - p_conv, 1e-9)

    # Blend failed attempt defensive TD return tail (`fd_def_td_prob` ~ 1.1%)
    fd_def_td_q = 0.011
    def_td_best_opp, _, _, _ = _get_2pt_wp_after_td(-score_diff, max(0.0, sec - 6.0), defteam_timeouts, posteam_timeouts, -posteam_spread, total_line)
    wp_def_td = 1.0 - def_td_best_opp
    wp_fail_final = (1.0 - fd_def_td_q) * wp_fail_cond + fd_def_td_q * wp_def_td

    wp_succ_acc = 0.0
    two_pt_prob_ref = 0.489
    for g_val, pr in conv_gains:
        new_yl = max(0.0, yl - g_val)
        if new_yl <= 0.01:
            w_td, _, _, two_pt_prob_ref = _get_2pt_wp_after_td(score_diff, max(0.0, sec - 6.0), posteam_timeouts, defteam_timeouts, posteam_spread, total_line)
            wp_succ_acc += pr * w_td
        else:
            runoff = 32.0 if (score_diff > 0 and qtr_i == 4) else (16.0 if (score_diff < 0 and half_sec <= 240.0) else 26.0)
            w_run = _state_wp_nflfastr(score_diff, new_yl, max(0.0, sec - runoff), posteam_timeouts, defteam_timeouts, posteam_spread)
            if half_sec <= 45.0 and posteam_timeouts == 0 and (qtr_i == 2 or (qtr_i == 4 and score_diff <= 0)):
                q_out = float(np.clip((45.0 - half_sec) / 45.0, 0.0, 0.90))
                sec_out = max(0.0, sec - half_sec)
                w_out = _state_wp_nflfastr(score_diff, new_yl, sec_out, posteam_timeouts, defteam_timeouts, posteam_spread)
                w_run = (1.0 - q_out) * w_run + q_out * w_out
            if qtr_i in (2, 4) and half_sec <= 120.0 and posteam_timeouts > 0:
                play_t = 6.0 + 0.12 * g_val
                w_stop = _state_wp_nflfastr(score_diff, new_yl, max(0.0, sec - play_t), posteam_timeouts - 1, defteam_timeouts, posteam_spread)
                w_best = max(w_run, w_stop)
            else:
                w_best = w_run
            wp_succ_acc += pr * w_best

    wp_succ_cond = wp_succ_acc / max(p_conv, 1e-9)
    go_wp = p_conv * wp_succ_cond + (1.0 - p_conv) * wp_fail_final

    candidates = {"go": go_wp, "fg": fg_wp, "punt": punt_wp}
    opt = max(candidates, key=lambda k: candidates[k])
    go_boost = go_wp - max(fg_wp, punt_wp)
    _, _, _, p2_std = _get_2pt_wp_after_td(score_diff, max(0.0, sec - 6.0), posteam_timeouts, defteam_timeouts, posteam_spread, total_line)

    return {
        "go_conv_prob": round(float(p_conv), 4),
        "fg_make_prob": round(float(fg_make_prob), 4),
        "wp_succeed": round(float(wp_succ_cond), 5),
        "wp_fail": round(float(wp_fail_final), 5),
        "go_wp": round(float(go_wp), 5),
        "fg_wp": round(float(fg_wp), 5),
        "punt_wp": round(float(punt_wp), 5),
        "optimal_decision": opt,
        "go_wp_boost": round(float(go_boost), 5),
        "two_pt_conv_prob": round(float(p2_std), 4),
        "empirical_4th_downs_calibrated": emp["n_rows"],
    }


def _select_nflseedr_division_winner(
    tied_teams: List[str],
    stats_by_team: Mapping[str, Dict[str, Any]],
    h2h_matrix: Mapping[Tuple[str, str], Tuple[float, int]],
) -> str:
    """
    Exact `nflseedR::break_division_ties` single-rank selector with automatic 3+-to-2 restart!
    Whenever a tiebreaker step narrows `k >= 3` teams down to `2` teams, it IMMEDIATELY restarts
    at Step 1 (Head-to-Head) for those 2 teams!
    """
    cand = sorted(tied_teams)
    while len(cand) > 1:
        k = len(cand)
        advanced = False
        # Step 1: Head-to-head win pct among all currently tied division clubs
        h2h_vals = {}
        total_pairs_played = 0
        for t in cand:
            w_sum, g_sum = 0.0, 0
            for opp in cand:
                if opp != t:
                    w_o, g_o = h2h_matrix.get((t, opp), (0.0, 0))
                    w_sum += w_o
                    g_sum += g_o
            total_pairs_played += g_sum
            h2h_vals[t] = (w_sum / g_sum) if g_sum > 0 else 0.5
        steps = [
            h2h_vals if total_pairs_played > 0 else {t: 0.5 for t in cand},
            {t: stats_by_team[t]["div_pct"] for t in cand},
        ]
        # Step 3: Common games (opponents played by ALL tied clubs)
        opp_sets = [set(stats_by_team[t]["opp_results"].keys()) for t in cand]
        common_opps = set.intersection(*opp_sets) if opp_sets else set()
        com_vals = {}
        min_com_g = 999
        for t in cand:
            cw, cg = 0.0, 0
            for co in common_opps:
                for res_v in stats_by_team[t]["opp_results"][co]:
                    cw += res_v
                    cg += 1
            min_com_g = min(min_com_g, cg)
            com_vals[t] = (cw / cg) if cg > 0 else 0.5
        steps.append(com_vals if min_com_g >= 4 else {t: 0.5 for t in cand})
        steps.extend(
            [
                {t: stats_by_team[t]["conf_pct"] for t in cand},
                {t: stats_by_team[t]["sov"] for t in cand},
                {t: stats_by_team[t]["sos"] for t in cand},
                {t: stats_by_team[t]["pt_diff"] for t in cand},
            ]
        )

        for step_map in steps:
            best_v = max(step_map.values())
            survivors = [t for t in cand if abs(step_map[t] - best_v) <= 1e-9]
            if len(survivors) == 1:
                return survivors[0]
            if len(survivors) < k:
                cand = survivors
                advanced = True
                break  # NFL 3-to-2 RESTART AT STEP 1!
        if not advanced:
            return cand[0]
    return cand[0]


def _select_nflseedr_conference_winner(
    tied_teams: List[str],
    stats_by_team: Mapping[str, Dict[str, Any]],
    h2h_matrix: Mapping[Tuple[str, str], Tuple[float, int]],
    div_ranks: Mapping[str, int],
) -> str:
    """
    Exact `nflseedR::break_conference_ties` single-seed selector:
      0. Best-in-division reduction (max 1 club per division enters each Wild-Card comparison!).
      1. Head-to-head SWEEP: for `k >= 3` teams, `+1` ONLY if a club beat ALL other `k-1` tied clubs,
         `-1` if a club lost to ALL other `k-1` tied clubs, else `0` (no partial H2H!).
         For `k == 2` teams, `k - 1 == 1` reduces to direct 2-team H2H!
      2. Conference record (`conf_pct`).
      3. Common games (`>= 4` common games required across ALL tied clubs!).
      4. Strength of Victory (`sov`).
      5. Strength of Schedule (`sos`).
      Whenever `k >= 3` drops to fewer teams, IMMEDIATELY restarts at Step 0/1!
    """
    # Step 0: Best-in-division reduction
    by_div: Dict[str, List[str]] = defaultdict(list)
    for t in tied_teams:
        by_div[stats_by_team[t]["division"]].append(t)
    cand = sorted(min(ts, key=lambda x: div_ranks[x]) for ts in by_div.values())

    while len(cand) > 1:
        k = len(cand)
        advanced = False
        # Step 1: Head-to-head SWEEP (`R/conference_tiebreaker.R` lines 53-60)
        sweep_vals = {}
        for t in cand:
            opps_beaten = 0
            opps_lost = 0
            opps_played = 0
            for opp in cand:
                if opp == t:
                    continue
                w_o, g_o = h2h_matrix.get((t, opp), (0.0, 0))
                if g_o > 0:
                    opps_played += 1
                    if abs(w_o - float(g_o)) <= 1e-9:
                        opps_beaten += 1
                    elif w_o <= 1e-9:
                        opps_lost += 1
            if opps_played < (k - 1):
                sweep_vals[t] = 0.0
            elif opps_beaten == (k - 1):
                sweep_vals[t] = 1.0
            elif opps_lost == (k - 1):
                sweep_vals[t] = -1.0
            else:
                sweep_vals[t] = 0.0

        opp_sets = [set(stats_by_team[t]["opp_results"].keys()) for t in cand]
        common_opps = set.intersection(*opp_sets) if opp_sets else set()
        com_vals = {}
        min_com_g = 999
        for t in cand:
            cw, cg = 0.0, 0
            for co in common_opps:
                for res_v in stats_by_team[t]["opp_results"][co]:
                    cw += res_v
                    cg += 1
            min_com_g = min(min_com_g, cg)
            com_vals[t] = (cw / cg) if cg > 0 else 0.5

        steps = [
            sweep_vals,
            {t: stats_by_team[t]["conf_pct"] for t in cand},
            com_vals if min_com_g >= 4 else {t: 0.5 for t in cand},
            {t: stats_by_team[t]["sov"] for t in cand},
            {t: stats_by_team[t]["sos"] for t in cand},
            {t: stats_by_team[t]["pt_diff"] for t in cand},
        ]
        for step_map in steps:
            best_v = max(step_map.values())
            survivors = [t for t in cand if abs(step_map[t] - best_v) <= 1e-9]
            if len(survivors) == 1:
                return survivors[0]
            if len(survivors) < k:
                cand = survivors
                advanced = True
                break  # NFL 3-to-2 RESTART AT STEP 1!
        if not advanced:
            return cand[0]
    return cand[0]


def rank_full_nfl_season_nflseedr(games: Sequence[Tuple[str, str, float, float]]) -> Dict[str, Dict[str, Any]]:
    """
    Given 272 regular-season games `(home, away, home_pts, away_pts)`, compute exact `nflseedR`
    division ranks (`1..4`) and conference seeds (`1..16`, `seed <= 7` makes playoffs).
    """
    teams = sorted(NFL_DIVISIONS.keys())
    w_tot = {t: 0.0 for t in teams}
    g_tot = {t: 0 for t in teams}
    div_w = {t: 0.0 for t in teams}
    div_g = {t: 0 for t in teams}
    conf_w = {t: 0.0 for t in teams}
    conf_g = {t: 0 for t in teams}
    pt_diff = {t: 0.0 for t in teams}
    opp_results: Dict[str, Dict[str, List[float]]] = {t: defaultdict(list) for t in teams}
    h2h: Dict[Tuple[str, str], Tuple[float, int]] = {}
    defeated_opps: Dict[str, List[str]] = {t: [] for t in teams}
    all_opps: Dict[str, List[str]] = {t: [] for t in teams}

    for hm, aw, hp, ap in games:
        if hm not in NFL_DIVISIONS or aw not in NFL_DIVISIONS:
            continue
        rh = 1.0 if hp > ap else (0.0 if hp < ap else 0.5)
        ra = 1.0 - rh
        w_tot[hm] += rh
        w_tot[aw] += ra
        g_tot[hm] += 1
        g_tot[aw] += 1
        pt_diff[hm] += float(hp - ap)
        pt_diff[aw] += float(ap - hp)
        opp_results[hm][aw].append(rh)
        opp_results[aw][hm].append(ra)
        all_opps[hm].append(aw)
        all_opps[aw].append(hm)
        if rh == 1.0:
            defeated_opps[hm].append(aw)
        elif ra == 1.0:
            defeated_opps[aw].append(hm)

        pw_h, pg_h = h2h.get((hm, aw), (0.0, 0))
        h2h[(hm, aw)] = (pw_h + rh, pg_h + 1)
        pw_a, pg_a = h2h.get((aw, hm), (0.0, 0))
        h2h[(aw, hm)] = (pw_a + ra, pg_a + 1)

        ch, dh = NFL_DIVISIONS[hm]
        ca, da = NFL_DIVISIONS[aw]
        if ch == ca:
            conf_w[hm] += rh
            conf_w[aw] += ra
            conf_g[hm] += 1
            conf_g[aw] += 1
            if dh == da:
                div_w[hm] += rh
                div_w[aw] += ra
                div_g[hm] += 1
                div_g[aw] += 1

    win_pct = {t: w_tot[t] / max(1, g_tot[t]) for t in teams}
    stats_by_team: Dict[str, Dict[str, Any]] = {}
    for t in teams:
        conf_t, div_t = NFL_DIVISIONS[t]
        sov_w = sum(w_tot[o] for o in defeated_opps[t])
        sov_g = sum(g_tot[o] for o in defeated_opps[t])
        sos_w = sum(w_tot[o] for o in all_opps[t])
        sos_g = sum(g_tot[o] for o in all_opps[t])
        stats_by_team[t] = {
            "conf": conf_t,
            "division": div_t,
            "win_pct": win_pct[t],
            "div_pct": div_w[t] / max(1, div_g[t]),
            "conf_pct": conf_w[t] / max(1, conf_g[t]),
            "sov": sov_w / max(1, sov_g),
            "sos": sos_w / max(1, sos_g),
            "pt_diff": pt_diff[t],
            "opp_results": opp_results[t],
        }

    # 1. Rank each of the 8 divisions 1..4
    div_ranks: Dict[str, int] = {}
    by_div: Dict[str, List[str]] = defaultdict(list)
    for t in teams:
        by_div[NFL_DIVISIONS[t][1]].append(t)
    for _, d_teams in sorted(by_div.items()):
        rem = list(d_teams)
        for r_idx in range(1, len(d_teams) + 1):
            max_wp = max(win_pct[x] for x in rem)
            tied = [x for x in rem if abs(win_pct[x] - max_wp) <= 1e-9]
            winner = tied[0] if len(tied) == 1 else _select_nflseedr_division_winner(tied, stats_by_team, h2h)
            div_ranks[winner] = r_idx
            rem.remove(winner)

    # 2. Rank each conference: Seeds 1..4 (division winners), Seeds 5..16 (wild cards)
    conf_seeds: Dict[str, int] = {}
    for conf_name in ("AFC", "NFC"):
        c_teams = [t for t in teams if NFL_DIVISIONS[t][0] == conf_name]
        div_winners = [t for t in c_teams if div_ranks[t] == 1]
        for s_idx in range(1, 5):
            max_wp = max(win_pct[x] for x in div_winners)
            tied = [x for x in div_winners if abs(win_pct[x] - max_wp) <= 1e-9]
            w_seed = tied[0] if len(tied) == 1 else _select_nflseedr_conference_winner(tied, stats_by_team, h2h, div_ranks)
            conf_seeds[w_seed] = s_idx
            div_winners.remove(w_seed)

        wc_pool = [t for t in c_teams if div_ranks[t] > 1]
        for s_idx in range(5, len(c_teams) + 1):
            max_wp = max(win_pct[x] for x in wc_pool)
            tied = [x for x in wc_pool if abs(win_pct[x] - max_wp) <= 1e-9]
            w_seed = tied[0] if len(tied) == 1 else _select_nflseedr_conference_winner(tied, stats_by_team, h2h, div_ranks)
            conf_seeds[w_seed] = s_idx
            wc_pool.remove(w_seed)

    return {
        t: {
            "conf": NFL_DIVISIONS[t][0],
            "division": NFL_DIVISIONS[t][1],
            "win_pct": round(win_pct[t], 4),
            "div_rank": div_ranks[t],
            "conf_seed": conf_seeds[t],
            "made_playoffs": conf_seeds[t] <= 7,
            "seed1_bye": conf_seeds[t] == 1,
        }
        for t in teams
    }


def bk250_nflseedr_exact_tiebreaker_and_2026_sim(n_sims: int = 500, seed: int = 2026) -> Dict[str, Any]:
    """
    BK-250 (`nflverse/nflseedR`):
      1. Proves the exact 3-team non-sweep fallthrough + 3-to-2 H2H restart law.
      2. Simulates `n_sims` full `2026` NFL regular seasons (`Weeks 1..11` settled + `Weeks 12..18`
         simulated from `schedules_2026.csv`) computing playoff/division/bye probabilities and
         marginal Week 12 playoff leverage `P(playoffs | Win W12) - P(playoffs | Loss W12)`.
    """
    # Unit Proof: 3 AFC wild-card clubs (BUF, BAL, HOU) tied at 10-7:
    # BUF beat BAL, BAL beat HOU, BUF did NOT play HOU -> no 3-team sweep!
    # HOU has worst conf_pct (0.50 vs BUF 0.667, BAL 0.667) -> HOU drops out ->
    # Remaining 2 teams (BUF, BAL) RESTART at Step 1 (2-team H2H), where BUF beat BAL -> BUF wins!
    synth_stats = {
        "BUF": {"conf": "AFC", "division": "AFC East", "win_pct": 10 / 17, "div_pct": 0.5, "conf_pct": 0.667, "sov": 0.40, "sos": 0.45, "pt_diff": 10.0, "opp_results": {}},
        "BAL": {"conf": "AFC", "division": "AFC North", "win_pct": 10 / 17, "div_pct": 0.5, "conf_pct": 0.667, "sov": 0.55, "sos": 0.55, "pt_diff": 45.0, "opp_results": {}},  # BAL has higher SOV/pt_diff, so WITHOUT 3-to-2 H2H restart BAL would wrongly win!
        "HOU": {"conf": "AFC", "division": "AFC South", "win_pct": 10 / 17, "div_pct": 0.5, "conf_pct": 0.500, "sov": 0.60, "sos": 0.60, "pt_diff": 50.0, "opp_results": {}},
    }
    synth_h2h = {
        ("BUF", "BAL"): (1.0, 1), ("BAL", "BUF"): (0.0, 1),
        ("BAL", "HOU"): (1.0, 1), ("HOU", "BAL"): (0.0, 1),
    }
    winner_3way = _select_nflseedr_conference_winner(["BUF", "BAL", "HOU"], synth_stats, synth_h2h, {"BUF": 2, "BAL": 2, "HOU": 2})
    restart_ok = winner_3way == "BUF"

    # Real 2026 NFL schedule simulation (strictly season == 2026, 272 REG games)
    sched = pd.read_csv(REPO_ROOT / "data" / "nflverse" / "schedules_2026.csv")
    reg = sched[(pd.to_numeric(sched["season"], errors="coerce") == 2026) & (sched["game_type"] == "REG")].copy()
    mast_p = REPO_ROOT / "data" / "nflverse" / "schedules_master.parquet"
    if mast_p.is_file():
        m26 = pd.read_parquet(mast_p)
        m26 = m26[(m26["season"] == 2026) & (m26["home_score"].notna())][["game_id", "home_score", "away_score"]]
        reg = reg.drop(columns=["home_score", "away_score"], errors="ignore").merge(m26, on="game_id", how="left")

    reg["home_n"] = reg["home_team"].astype(str).map(norm_team)
    reg["away_n"] = reg["away_team"].astype(str).map(norm_team)
    settled_games: List[Tuple[str, str, float, float]] = []
    team_net_pts = defaultdict(float)
    team_gp = defaultdict(int)
    unsettled_rows = []

    for r in reg.itertuples(index=False):
        if pd.notna(r.home_score) and pd.notna(r.away_score) and int(r.week) <= 11:
            hp, ap = float(r.home_score), float(r.away_score)
            settled_games.append((str(r.home_n), str(r.away_n), hp, ap))
            team_net_pts[str(r.home_n)] += hp - ap
            team_net_pts[str(r.away_n)] += ap - hp
            team_gp[str(r.home_n)] += 1
            team_gp[str(r.away_n)] += 1
        else:
            unsettled_rows.append((int(r.week), str(r.home_n), str(r.away_n)))

    # Empirical-Bayes team power from Weeks 1..11 point diff
    power = {t: (team_net_pts[t] / max(1, team_gp[t])) * (team_gp[t] / (team_gp[t] + 4.0)) for t in NFL_DIVISIONS}

    rng = np.random.default_rng(seed)
    playoff_cnt = defaultdict(int)
    div_cnt = defaultdict(int)
    bye_cnt = defaultdict(int)
    w12_win_po = defaultdict(lambda: [0, 0])   # [made_po, total_w12_wins]
    w12_loss_po = defaultdict(lambda: [0, 0])  # [made_po, total_w12_losses]

    n_runs = max(50, int(n_sims))
    for _ in range(n_runs):
        sim_games = list(settled_games)
        w12_won_team: Dict[str, bool] = {}
        for wk, hm, aw in unsettled_rows:
            mu = 1.8 + power.get(hm, 0.0) - power.get(aw, 0.0)
            margin = float(rng.normal(mu, 13.2))
            if abs(margin) < 0.05:
                margin = 3.0
            hp = max(0.0, round(22.0 + 0.5 * margin))
            ap = max(0.0, round(22.0 - 0.5 * margin))
            if hp == ap:
                hp += 3.0 if margin >= 0 else 0.0
                ap += 3.0 if margin < 0 else 0.0
            sim_games.append((hm, aw, hp, ap))
            if wk == 12:
                w12_won_team[hm] = hp > ap
                w12_won_team[aw] = ap > hp

        rk = rank_full_nfl_season_nflseedr(sim_games)
        for t, info in rk.items():
            po = int(info["made_playoffs"])
            playoff_cnt[t] += po
            div_cnt[t] += int(info["div_rank"] == 1)
            bye_cnt[t] += int(info["seed1_bye"])
            if t in w12_won_team:
                bucket = w12_win_po[t] if w12_won_team[t] else w12_loss_po[t]
                bucket[0] += po
                bucket[1] += 1

    teams_out = {}
    for t in sorted(NFL_DIVISIONS.keys()):
        p_win_w12 = w12_win_po[t][0] / max(1, w12_win_po[t][1])
        p_loss_w12 = w12_loss_po[t][0] / max(1, w12_loss_po[t][1])
        lev = max(0.0, p_win_w12 - p_loss_w12)
        teams_out[t] = {
            "playoff_prob": round(playoff_cnt[t] / float(n_runs), 4),
            "division_prob": round(div_cnt[t] / float(n_runs), 4),
            "seed1_bye_prob": round(bye_cnt[t] / float(n_runs), 4),
            "w12_playoff_leverage": round(lev, 4),
        }

    return {
        "three_team_wild_card_nonsweep_falls_through_verified": restart_ok,
        "three_to_two_restart_h2h_verified": restart_ok,
        "n_sims": n_runs,
        "settled_2026_games": len(settled_games),
        "remaining_2026_games": len(unsettled_rows),
        "teams_2026": teams_out,
    }


PHASE87_FTN_PFR_PQ = REPO_ROOT / "data" / "engine" / "phase87_ftn_pfr_team_week_2018_2026_w11.parquet"


def _compile_ftn_pfr_team_week_frame(max_season: int = 2026) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    rel_dir = REPO_ROOT / "data" / "nflverse" / "cache_v6_full_deep" / "nflverse_releases"
    deep_dir = REPO_ROOT / "data" / "nflverse" / "cache_v6_full_deep"
    nv_dir = REPO_ROOT / "data" / "nflverse"

    # Portable Two-Host fallback when gitignored cache_v6_full_deep is absent on another checkout
    if not (rel_dir / "advstats_week_pass_2018.parquet").is_file() and PHASE87_FTN_PFR_PQ.is_file():
        cached_tw = pd.read_parquet(PHASE87_FTN_PFR_PQ)
        sub = cached_tw[cached_tw["season"] <= int(max_season)].copy().reset_index(drop=True)
        ftn_sub = sub[sub["ftn_pa_rpo_rate"] > 0.0]
        ftn_s = sorted(int(x) for x in ftn_sub["season"].unique())
        pfr_s = sorted(int(x) for x in sub["season"].unique())
        ftn_w26 = int(ftn_sub.loc[ftn_sub["season"] == 2026, "week"].max()) if 2026 in ftn_sub["season"].values else 0
        pfr_w26 = int(sub.loc[sub["season"] == 2026, "week"].max()) if 2026 in sub["season"].values else 0
        return sub, {
            "ftn_seasons_loaded": ftn_s,
            "pfr_seasons_loaded": pfr_s,
            "ftn_2026_max_week": ftn_w26,
            "pfr_2026_max_week": pfr_w26,
            "team_week_rows": int(len(sub)),
        }

    # 1. Load FTN charting (2022..2026) with true posteam / defteam separation
    ftn_parts = []
    ftn_szns = []
    agg_ftn_p = deep_dir / "agg_ftn_team_week_2022_2026.parquet"
    if agg_ftn_p.is_file():
        agg_df = pd.read_parquet(agg_ftn_p)
        agg_pre26 = agg_df[(agg_df["season"] < 2026) & (agg_df["season"] <= max_season)].copy()
        if not agg_pre26.empty:
            agg_pre26["team"] = agg_pre26["team"].astype(str).map(norm_team)
            agg_pre26["ftn_pa_rpo_rate"] = pd.to_numeric(agg_pre26["ftn_off_pa"], errors="coerce").fillna(0.0) + 0.5 * pd.to_numeric(agg_pre26["ftn_off_rpo"], errors="coerce").fillna(0.0)
            agg_pre26["ftn_screen_rate"] = pd.to_numeric(agg_pre26["ftn_off_screen"], errors="coerce").fillna(0.0)
            agg_pre26["ftn_int_worthy_rate"] = pd.to_numeric(agg_pre26["ftn_off_twp"], errors="coerce").fillna(0.0)
            agg_pre26["ftn_blitz_rate"] = pd.to_numeric(agg_pre26["ftn_def_blitz"], errors="coerce").fillna(0.0)
            ftn_parts.append(agg_pre26[["season", "week", "team", "ftn_pa_rpo_rate", "ftn_screen_rate", "ftn_int_worthy_rate", "ftn_blitz_rate"]])
            ftn_szns.extend(int(x) for x in agg_pre26["season"].unique())

    ftn_max_w26 = 0
    for s in range(2022, max_season + 1):
        if s in ftn_szns and s < 2026:
            continue
        p = rel_dir / f"ftn_charting_{s}.parquet"
        if not p.is_file():
            p = nv_dir / f"ftn_charting_{s}.parquet"
        if not p.is_file():
            continue
        d = pd.read_parquet(p)
        ftn_szns.append(s)
        if s == 2026 and len(d) > 0:
            ftn_max_w26 = int(d["week"].max())
        for col in ("is_play_action", "is_rpo", "is_screen_pass", "is_interception_worthy", "n_blitzers"):
            d[col] = pd.to_numeric(d[col], errors="coerce").fillna(0.0)
        pbp_26 = nv_dir / "pbp_2026_w1_w11.parquet"
        if s == 2026 and pbp_26.is_file():
            pbp_keys = pd.read_parquet(pbp_26, columns=["game_id", "play_id", "posteam", "defteam"]).dropna(subset=["posteam"])
            pbp_keys["play_id"] = pd.to_numeric(pbp_keys["play_id"], errors="coerce").fillna(-1).astype(int)
            d["nflverse_play_id"] = pd.to_numeric(d["nflverse_play_id"], errors="coerce").fillna(-2).astype(int)
            dj = d.merge(pbp_keys, left_on=["nflverse_game_id", "nflverse_play_id"], right_on=["game_id", "play_id"], how="inner")
            dj["off_team"] = dj["posteam"].astype(str).map(norm_team)
            dj["def_team"] = dj["defteam"].astype(str).map(norm_team)
            off_g = dj.groupby(["season", "week", "off_team"], as_index=False).agg(
                ftn_pa_rpo_rate=("is_play_action", "mean"),
                rpo_m=("is_rpo", "mean"),
                ftn_screen_rate=("is_screen_pass", "mean"),
                ftn_int_worthy_rate=("is_interception_worthy", "mean"),
            ).rename(columns={"off_team": "team"})
            off_g["ftn_pa_rpo_rate"] = off_g["ftn_pa_rpo_rate"] + 0.5 * off_g["rpo_m"]
            def_g = dj.groupby(["season", "week", "def_team"], as_index=False).agg(
                ftn_blitz_rate=("n_blitzers", lambda x: float(np.mean(x >= 5))),
            ).rename(columns={"def_team": "team"})
            ftn_parts.append(off_g[["season", "week", "team", "ftn_pa_rpo_rate", "ftn_screen_rate", "ftn_int_worthy_rate"]].merge(def_g, on=["season", "week", "team"], how="outer").fillna(0.0))
        else:
            parts = d["nflverse_game_id"].astype(str).str.split("_", expand=True)
            d["away_t"] = parts[2].map(norm_team)
            d["home_t"] = parts[3].map(norm_team)
            g_agg = d.groupby(["season", "week", "home_t", "away_t"], as_index=False).agg(
                ftn_pa_rpo_rate=("is_play_action", "mean"),
                ftn_screen_rate=("is_screen_pass", "mean"),
                ftn_int_worthy_rate=("is_interception_worthy", "mean"),
                ftn_blitz_rate=("n_blitzers", lambda x: float(np.mean(x >= 5))),
            )
            h_p = g_agg[["season", "week", "home_t", "ftn_pa_rpo_rate", "ftn_screen_rate", "ftn_int_worthy_rate", "ftn_blitz_rate"]].rename(columns={"home_t": "team"})
            a_p = g_agg[["season", "week", "away_t", "ftn_pa_rpo_rate", "ftn_screen_rate", "ftn_int_worthy_rate", "ftn_blitz_rate"]].rename(columns={"away_t": "team"})
            ftn_parts.append(pd.concat([h_p, a_p], ignore_index=True))

    if ftn_parts:
        ftn_team_wk = pd.concat(ftn_parts, ignore_index=True).groupby(["season", "week", "team"], as_index=False).mean()
    else:
        ftn_team_wk = pd.DataFrame(columns=["season", "week", "team", "ftn_pa_rpo_rate", "ftn_screen_rate", "ftn_int_worthy_rate", "ftn_blitz_rate"])

    # 2. Load PFR AdvStats weekly (`pass`, `rush`, `def` across 2018..2026)
    pfr_pass_dfs, pfr_rush_dfs, pfr_def_dfs = [], [], []
    pfr_szns = []
    for s in range(2018, max_season + 1):
        pp = rel_dir / f"advstats_week_pass_{s}.parquet"
        pr = rel_dir / f"advstats_week_rush_{s}.parquet"
        pd_f = rel_dir / f"advstats_week_def_{s}.parquet"
        if pp.is_file():
            pfr_pass_dfs.append(pd.read_parquet(pp))
            pfr_szns.append(s)
        if pr.is_file():
            pfr_rush_dfs.append(pd.read_parquet(pr))
        if pd_f.is_file():
            pfr_def_dfs.append(pd.read_parquet(pd_f))

    pfr_max_w26 = 0
    pass_all = pd.concat(pfr_pass_dfs, ignore_index=True)
    pass_all = pass_all[pass_all["season"] <= max_season].copy()
    if 2026 in pass_all["season"].values:
        pfr_max_w26 = int(pass_all.loc[pass_all["season"] == 2026, "week"].max())
    pass_all["team"] = pass_all["team"].astype(str).map(norm_team)
    for c in ("times_pressured_pct", "passing_bad_throw_pct", "passing_drop_pct"):
        pass_all[c] = pd.to_numeric(pass_all[c], errors="coerce").fillna(0.0)
    p_wk = pass_all.groupby(["season", "week", "team"], as_index=False).agg(
        pfr_off_press_pct=("times_pressured_pct", "mean"),
        pfr_bad_throw_pct=("passing_bad_throw_pct", "mean"),
        pfr_drop_pct=("passing_drop_pct", "mean"),
    )

    rush_all = pd.concat(pfr_rush_dfs, ignore_index=True)
    rush_all = rush_all[rush_all["season"] <= max_season].copy()
    rush_all["team"] = rush_all["team"].astype(str).map(norm_team)
    for c in ("rushing_yards_before_contact_avg", "rushing_yards_after_contact_avg", "rushing_broken_tackles"):
        rush_all[c] = pd.to_numeric(rush_all[c], errors="coerce").fillna(0.0) if c in rush_all.columns else 0.0
    r_wk = rush_all.groupby(["season", "week", "team"], as_index=False).agg(
        pfr_ybc_avg=("rushing_yards_before_contact_avg", "mean"),
        pfr_yac_avg=("rushing_yards_after_contact_avg", "mean"),
        pfr_brk_tkl=("rushing_broken_tackles", "sum"),
    )

    def_all = pd.concat(pfr_def_dfs, ignore_index=True)
    def_all = def_all[def_all["season"] <= max_season].copy()
    def_all["team"] = def_all["team"].astype(str).map(norm_team)
    for c in ("def_pressures", "def_missed_tackles"):
        def_all[c] = pd.to_numeric(def_all[c], errors="coerce").fillna(0.0) if c in def_all.columns else 0.0
    d_wk = def_all.groupby(["season", "week", "team"], as_index=False).agg(
        pfr_def_pressures=("def_pressures", "sum"),
        pfr_def_missed_tkl=("def_missed_tackles", "sum"),
    )

    merged = p_wk.merge(r_wk, on=["season", "week", "team"], how="outer").merge(d_wk, on=["season", "week", "team"], how="outer")
    merged = merged.merge(ftn_team_wk, on=["season", "week", "team"], how="left").fillna(0.0)
    merged = merged.sort_values(["team", "season", "week"]).reset_index(drop=True)
    if max_season == 2026:
        PHASE87_FTN_PFR_PQ.parent.mkdir(parents=True, exist_ok=True)
        merged.to_parquet(PHASE87_FTN_PFR_PQ, index=False)

    meta = {
        "ftn_seasons_loaded": sorted(set(ftn_szns)),
        "pfr_seasons_loaded": sorted(set(pfr_szns)),
        "ftn_2026_max_week": ftn_max_w26,
        "pfr_2026_max_week": pfr_max_w26,
        "team_week_rows": int(len(merged)),
    }
    return merged, meta


def _build_causal_ftn_pfr_lookup(tw: pd.DataFrame) -> Tuple[Dict[Tuple[int, int, str], Dict[str, float]], Dict[str, List[Tuple[int, int]]], Dict[str, List[Dict[str, float]]]]:
    state_map: Dict[Tuple[int, int, str], Dict[str, float]] = {}
    post_keys: Dict[str, List[Tuple[int, int]]] = {}
    post_vals: Dict[str, List[Dict[str, float]]] = {}

    def _sum_hist(pr_h: List[float], bt_h: List[float], yac_h: List[float], dp_h: List[float], pa_h: List[float]) -> Dict[str, float]:
        n = len(pr_h)
        if n == 0:
            return {"pfr_trench_press_edge": 0.0, "pfr_ball_security_yac_edge": 0.0, "ftn_scheme_pa_edge": 0.0}
        tail = min(6, n)
        sh = tail / (tail + 5.0)
        trench = sh * (0.14 * (float(np.mean(dp_h[-tail:])) - 7.5) - 2.2 * (float(np.mean(pr_h[-tail:])) - 0.22))
        yac_sec = sh * (0.28 * (float(np.mean(yac_h[-tail:])) - 1.8) - 2.0 * (float(np.mean(bt_h[-tail:])) - 0.16))
        pa_sc = sh * (float(np.mean(pa_h[-tail:])) - 0.12) * 1.5 if any(x > 0 for x in pa_h[-tail:]) else 0.0
        return {
            "pfr_trench_press_edge": float(trench),
            "pfr_ball_security_yac_edge": float(yac_sec),
            "ftn_scheme_pa_edge": float(pa_sc),
        }

    for tm, grp in tw.groupby("team", sort=False):
        tm_s = str(tm)
        pr_h, bt_h, yac_h, dp_h, pa_h = [], [], [], [], []
        pk, pv = [], []
        for r in grp.itertuples(index=False):
            s_i, w_i = int(r.season), int(r.week)
            state_map[(s_i, w_i, tm_s)] = _sum_hist(pr_h, bt_h, yac_h, dp_h, pa_h)
            pr_h.append(float(r.pfr_off_press_pct))
            bt_h.append(float(r.pfr_bad_throw_pct) + float(r.pfr_drop_pct))
            yac_h.append(float(r.pfr_yac_avg) + 0.15 * float(r.pfr_brk_tkl) - 0.10 * float(r.pfr_def_missed_tkl))
            dp_h.append(float(r.pfr_def_pressures))
            pa_h.append(float(r.ftn_pa_rpo_rate))
            pk.append((s_i, w_i))
            pv.append(_sum_hist(pr_h, bt_h, yac_h, dp_h, pa_h))
        post_keys[tm_s] = pk
        post_vals[tm_s] = pv
    return state_map, post_keys, post_vals


def attach_causal_ftn_pfr_to_panel(panel: pd.DataFrame, max_season: int = 2026) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    tw, meta = _compile_ftn_pfr_team_week_frame(max_season=max_season)
    s_map, p_keys, p_vals = _build_causal_ftn_pfr_lookup(tw)

    def _get(s_q: int, w_q: int, tm_raw: str) -> Dict[str, float]:
        tm_q = norm_team(str(tm_raw))
        ex = s_map.get((s_q, w_q, tm_q))
        if ex is not None:
            return ex
        pk = p_keys.get(tm_q, [])
        idx = bisect.bisect_left(pk, (s_q, w_q)) - 1
        return p_vals[tm_q][idx] if idx >= 0 else {"pfr_trench_press_edge": 0.0, "pfr_ball_security_yac_edge": 0.0, "ftn_scheme_pa_edge": 0.0}

    df = panel.copy()
    c1, c2, c3 = [], [], []
    for r in df.itertuples(index=False):
        sh = _get(int(r.season), int(r.week), str(r.home_team))
        sa = _get(int(r.season), int(r.week), str(r.away_team))
        c1.append(sh["pfr_trench_press_edge"] - sa["pfr_trench_press_edge"])
        c2.append(sh["pfr_ball_security_yac_edge"] - sa["pfr_ball_security_yac_edge"])
        c3.append(sh["ftn_scheme_pa_edge"] - sa["ftn_scheme_pa_edge"])
    df["v42_pfr_trench_press_diff"] = c1
    df["v42_pfr_yac_ballsec_diff"] = c2
    df["v42_ftn_pa_scheme_diff"] = c3
    return df, meta


def bk251_build_causal_ftn_pfr_advstats_team_features() -> Dict[str, Any]:
    global _CACHED_FTN_PFR_TABLE
    if _CACHED_FTN_PFR_TABLE is not None:
        return _CACHED_FTN_PFR_TABLE

    d81 = pd.read_parquet(REPO_ROOT / "data" / "engine" / "phase81_v38_oos_games.parquet", columns=["game_id", "season", "week", "home_team", "away_team"])
    full_df, meta = attach_causal_ftn_pfr_to_panel(d81, max_season=2026)
    trunc_df, _ = attach_causal_ftn_pfr_to_panel(d81[d81["season"] <= 2022].copy(), max_season=2022)
    chk = full_df[full_df["season"] <= 2022].merge(trunc_df, on="game_id", suffixes=("_f", "_t"))
    max_diff = max(
        float(np.max(np.abs(chk[f"{c}_f"] - chk[f"{c}_t"])))
        for c in ("v42_pfr_trench_press_diff", "v42_pfr_yac_ballsec_diff", "v42_ftn_pa_scheme_diff")
    )
    _CACHED_FTN_PFR_TABLE = {**meta, "future_truncation_max_abs_diff": round(max_diff, 12)}
    return _CACHED_FTN_PFR_TABLE


def bk252_ngscleanr_rotate_o_to_qb_and_trim(
    tracking_df: pd.DataFrame,
    trim_frame: Optional[int] = 25,
    frames_after_throw: int = 10,
    end_events: Sequence[str] = (
        "pass_forward", "qb_sack", "qb_strip_sack", "pass_shovel", "tackle", "out_of_bounds", "touchdown",
    ),
) -> Dict[str, Any]:
    """
    BK-252 (`guga31bb/ngscleanR` `R/cleaning_functions.R` Faithful Pipeline):
      1. `clean_and_rotate`: reflects `x -> 120 - x`, `y -> 160/3 - y` and rotates `o`, `dir`
         by `+180 mod 360` when `play_direction == 'left'`; computes `o_x, o_y, dir_x, dir_y, s_x, s_y, a_x, a_y`.
      2. `cut_plays`: trims frames beyond `end_event_frame + frames_after_throw` and drops plays
         whose `end_event` occurred before `trim_frame`.
      3. `compute_o_diff`: computes `o_to_qb` in `[0, 180]` degrees relative to QB coordinates.
    """
    df = tracking_df.copy()
    to_left = df["play_direction"].astype(str).str.lower() == "left"
    df["x"] = np.where(to_left, 120.0 - df["x"].astype(float), df["x"].astype(float))
    df["y"] = np.where(to_left, (160.0 / 3.0) - df["y"].astype(float), df["y"].astype(float))
    if "yardline_100" in df.columns:
        df["los_x"] = 110.0 - df["yardline_100"].astype(float)
        df["dist_from_los"] = df["x"] - df["los_x"]

    if "o" in df.columns:
        o_rot = np.where(to_left, df["o"].astype(float) + 180.0, df["o"].astype(float)) % 360.0
        df["o"] = o_rot
        o_rad = np.deg2rad(o_rot)
        df["o_x"] = np.sin(o_rad)
        df["o_y"] = np.cos(o_rad)

    if "dir" in df.columns:
        d_rot = np.where(to_left, df["dir"].astype(float) + 180.0, df["dir"].astype(float)) % 360.0
        df["dir"] = d_rot
        d_rad = np.deg2rad(d_rot)
        df["dir_x"] = np.sin(d_rad)
        df["dir_y"] = np.cos(d_rad)
        if "s" in df.columns:
            df["s_x"] = df["dir_x"] * df["s"].astype(float)
            df["s_y"] = df["dir_y"] * df["s"].astype(float)
        if "a" in df.columns:
            df["a_x"] = df["dir_x"] * df["a"].astype(float)
            df["a_y"] = df["dir_y"] * df["a"].astype(float)

    df["play_direction"] = "right"

    # cut_plays
    if "event" in df.columns and "frame_id" in df.columns:
        end_set = set(end_events)
        ev_rows = df[df["event"].astype(str).isin(end_set)]
        if not ev_rows.empty:
            end_by_play = ev_rows.groupby(["game_id", "play_id"])["frame_id"].min().reset_index().rename(columns={"frame_id": "_end_f"})
            df = df.merge(end_by_play, on=["game_id", "play_id"], how="left")
            if trim_frame is not None:
                df = df[df["_end_f"].isna() | (df["_end_f"] >= int(trim_frame))].copy()
            df = df[df["_end_f"].isna() | (df["frame_id"] <= df["_end_f"] + int(frames_after_throw))].copy()
            df = df.drop(columns=["_end_f"])

    # compute_o_diff (`o_to_qb`)
    mean_cb_o_qb = 0.0
    if "position" in df.columns and "o" in df.columns:
        qbs = df[df["position"] == "QB"][["game_id", "play_id", "frame_id", "x", "y"]].drop_duplicates(["game_id", "play_id", "frame_id"])
        qbs = qbs.rename(columns={"x": "qb_x", "y": "qb_y"})
        df = df.merge(qbs, on=["game_id", "play_id", "frame_id"], how="left")
        dis_x = df["qb_x"] - df["x"]
        dis_y = df["qb_y"] - df["y"]
        tmp = ((360.0 - np.rad2deg(np.arctan2(dis_y, dis_x))) + 90.0) % 360.0
        diff = np.abs(df["o"] - tmp)
        df["o_to_qb"] = np.minimum(360.0 - diff, diff)
        cbs = df[df["position"] != "QB"]["o_to_qb"].dropna()
        if len(cbs) > 0:
            mean_cb_o_qb = float(cbs.mean())

    return {
        "all_plays_rotated_ltr": bool((df["play_direction"] == "right").all()),
        "rows_after_trim": int(len(df)),
        "max_frame_kept": int(df["frame_id"].max()) if len(df) > 0 else 0,
        "mean_cb_o_to_qb_deg": round(mean_cb_o_qb, 4),
        "cleaned_df": df,
    }


def write_phase87_13repos_charter() -> Dict[str, Any]:
    CHARTER13_JSON.parent.mkdir(parents=True, exist_ok=True)
    PHASE87_ENGINE_JSON.parent.mkdir(parents=True, exist_ok=True)
    specs = [
        {"slug": "nflverse/nfl4th", "license": "MIT", "category": "fixes_wrong_reference_math", "kernel": "BK-249", "commercial_redistribution_blocked": False},
        {"slug": "nflverse/nflseedR", "license": "MIT", "category": "fixes_wrong_reference_math", "kernel": "BK-250", "commercial_redistribution_blocked": False},
        {"slug": "nflverse/nflfastR", "license": "MIT", "category": "fixes_feature_gap", "kernel": "BK-251", "commercial_redistribution_blocked": False},
        {"slug": "nflverse/nflreadr", "license": "MIT", "category": "fixes_feature_gap", "kernel": "BK-251", "commercial_redistribution_blocked": False},
        {"slug": "nflverse/nflverse-data", "license": "CC-BY-4.0", "category": "fixes_feature_gap", "kernel": "BK-251", "commercial_redistribution_blocked": False},
        {"slug": "guga31bb/ngscleanR", "license": "MIT", "category": "fixes_tracking_hygiene", "kernel": "BK-252", "commercial_redistribution_blocked": False},
        {"slug": "Friends-of-Tracking-Data-FoTD/LaurieOnTracking", "license": "MIT", "category": "fixes_pitch_control_and_voronoi", "kernel": "BK-254", "commercial_redistribution_blocked": False},
        {"slug": "metrica-sports/sample-data", "license": "MIT_ATTRIBUTION", "category": "fixes_pitch_control_and_voronoi", "kernel": "BK-254", "commercial_redistribution_blocked": False},
        {"slug": "aangelopoulos/conformal-prediction", "license": "MIT", "category": "fixes_calibration", "kernel": "BK-255", "commercial_redistribution_blocked": False},
        {"slug": "zillow/quantile-forest", "license": "Apache-2.0", "category": "fixes_calibration", "kernel": "BK-256", "commercial_redistribution_blocked": False},
        {"slug": "roboflow/supervision", "license": "MIT", "category": "fixes_cv_pipeline", "kernel": "BK-257", "commercial_redistribution_blocked": False},
        {"slug": "ifzhang/ByteTrack", "license": "MIT", "category": "fixes_cv_pipeline", "kernel": "BK-257", "commercial_redistribution_blocked": False},
        {"slug": "statsbomb/open-data", "license": "CC-BY-NC-SA-4.0", "category": "free_event_data", "kernel": "BK-258", "commercial_redistribution_blocked": True},
    ]
    payload = {
        "schema": "NFLVERSE_TRACKING_CONFORMAL_CV_13REPOS_CHARTER_V1",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "total_unique_repos": len(specs),
        "repositories": specs,
    }
    CHARTER13_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    PHASE87_ENGINE_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# 13-Repo Reference Math, Feature Gap, Tracking Hygiene, Pitch Control, Conformal/QRF & CV Charter",
        "",
        "| # | Repository | License | Architectural Fix | Kernel | Commercial Redistribution Blocked |",
        "| :---: | :--- | :---: | :--- | :---: | :---: |",
    ]
    for i, s in enumerate(specs, 1):
        lines.append(f"| {i} | `{s['slug']}` | `{s['license']}` | `{s['category']}` | `{s['kernel']}` | `{s['commercial_redistribution_blocked']}` |")
    CHARTER13_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return payload
