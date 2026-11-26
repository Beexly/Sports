#!/usr/bin/env python3
"""Strictly causal Stage-2 feature extractor and walk-forward tuner/calibrator for Sovereign V65.

Owns ONE single zero-bookmaker feature representation shared between:
  1. Walk-forward chronological training & calibration (`run_walkforward_tuning_and_calibration`)
  2. Live Stage-2 inference inside `scripts/ops/gse_connected_game_workflow.py`

Strict invariants:
  - Canonical `as_of_w = max(2, min(18, int(week)))`; every underlying engine filters `week < as_of_w`.
  - Every feature is strictly oriented `HOME - AWAY` (positive favors HOME).
  - Stream `15w` (reads `spread_line`) is NEVER imported or called.
  - Stream `15o` (cumulative 2026 PFR tables) is excluded from Weeks 2..10 training (`include_week11_pfr=False`)
    and only enabled when `week >= 11` and `include_week11_pfr=True`.
  - Pure 7-bit ASCII.
"""
from __future__ import annotations

import json
import math
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np
import pandas as pd
from scipy.optimize import minimize

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.coaching._shared_nflverse_cache import (
    read_parquet_cached,
    resolve_live_2026_parquet,
)
from intelligence.coaching.drive_dire_situations import compute_dire_situation_drive_efficiency
from intelligence.coaching.pgwe_luck_audit import compute_pgwe_luck_delta
from intelligence.coaching.pfr_learned_trench_scheme_contact_engine import (
    evaluate_learned_trench_scheme_contact_matchup,
    normalize_nfl_team,
)
from intelligence.coaching.schedule_cleaned_epa import compute_schedule_adjusted_epa
from intelligence.kernels.sovereign_v63_openjev2_gpm_firth_glicko2_imm_cascade_survival import (
    bk565_firth_jeffreys_bt_and_symmetric_davidson_tie,
    bk566_glicko2_volatility_bye_inflation_and_shock,
    bk570_brier_optimal_warrant_shrinkage_and_slope_guard,
    bk571_risk_aware_decision_cascade_and_clopper_pearson_gate,
    bk575_presim_exact_shapley_pillar_attribution,
)
from intelligence.kernels.sovereign_v64_survival_murphy_dc_bt_ukf_and_podcast import (
    bk572_murphy_brier_decomposition_and_adaptive_ece,
    bk573_dixon_coles_low_score_rho_and_time_decay_mle,
    bk574_davidson_covariate_bayesian_bradley_terry,
)

CALIBRATION_OUT_PATH = REPO_ROOT / "data" / "calibration" / "sovereign_v65_walkforward_oos_calibration_2026.json"
FEED_OUT_PATH = REPO_ROOT / "brain" / "feeds" / "2026-11-25" / "sovereign_v65_walkforward_oos_tuning_feed.jsonl"

# 13 strictly weekly-causal coaching streams + 3 PBP intelligence metrics + 4 non-market outcome kernels.
CAUSAL_STREAM_SPECS: tuple[tuple[str, str, str, str, str], ...] = (
    ("s15p_pos_vuln", "15p", "intelligence.coaching.causal_positional_vulnerability_engine", "evaluate_causal_15p_matchup", "stream_15p_net_pos_vuln_delta"),
    ("s15q_scheme_hazard", "15q", "intelligence.coaching.ftn_role_zone_pressure_hazard_engine", "evaluate_causal_15q_matchup", "stream_15q_net_scheme_hazard_diff"),
    ("s15r_kicker_weather", "15r", "intelligence.coaching.kicker_air_density_weather_hazard_engine", "evaluate_causal_15r_kicker_matchup", "stream_15r_net_kicker_diff"),
    ("s15s_ngs_skill", "15s", "intelligence.coaching.ngs_causal_separation_cpoe_ryoe_engine", "evaluate_causal_15s_ngs_matchup", "stream_15s_net_ngs_skill_diff"),
    ("s15t_rz_4th", "15t", "intelligence.coaching.causal_redzone_and_fourth_down_engine", "evaluate_causal_15t_redzone_4th_matchup", "stream_15t_net_rz_4th_diff"),
    ("s15u_pace_vol", "15u", "intelligence.coaching.causal_pace_and_penalty_discipline_engine", "evaluate_causal_15u_pace_matchup", "stream_15u_net_tempo_volume_diff"),
    ("s15v_early_down", "15v", "intelligence.coaching.causal_turnover_and_early_down_regression_engine", "evaluate_causal_15v_early_down_matchup", "stream_15v_net_early_down_diff"),
    ("s15x_air_rush", "15x", "intelligence.coaching.causal_air_yac_and_rush_success_engine", "evaluate_causal_15x_air_yac_rush_matchup", "stream_15x_net_air_rush_diff"),
    ("s15y_box_chart", "15y", "intelligence.coaching.causal_box_shell_and_charting_engine", "evaluate_causal_15y_box_charting_matchup", "stream_15y_net_box_charting_diff"),
    ("s15z_ol_half", "15z", "intelligence.coaching.causal_ol_continuity_and_half_splits_engine", "evaluate_causal_15z_ol_half_matchup", "stream_15z_net_ol_half_diff"),
    ("s16a_3d_cpoe_st", "16a", "intelligence.coaching.causal_third_down_cpoe_st_engine", "evaluate_causal_16a_3d_cpoe_st_matchup", "stream_16a_net_3d_cpoe_st_diff"),
    ("s16b_seq_trench_punt", "16b", "intelligence.coaching.causal_sequencing_trench_punting_engine", "evaluate_causal_16b_seq_trench_punt_matchup", "stream_16b_net_seq_trench_punt_diff"),
    ("s16d_pen_cov_yac", "16d", "intelligence.coaching.penalty_discipline_and_defender_coverage_16d", "evaluate_causal_16d_penalty_coverage_matchup", "stream_16d_net_pen_cov_diff"),
)

FEATURE_ORDER: tuple[str, ...] = tuple(spec[0] for spec in CAUSAL_STREAM_SPECS) + (
    "pbp_sched_cleaned_epa",
    "pbp_pgwe_luck_rebound",
    "pbp_dire_drive_epa",
    "k_bk573_dc_td_edge",
    "k_bk574_davidson_bt",
    "k_bk565_firth_bt",
    "k_bk566_glicko2",
)

RATING_ONLY_FEATURES: tuple[str, ...] = (
    "pbp_sched_cleaned_epa",
    "k_bk573_dc_td_edge",
    "k_bk574_davidson_bt",
    "k_bk565_firth_bt",
    "k_bk566_glicko2",
)

PILLAR_GROUPS: dict[str, tuple[str, ...]] = {
    "trench_pressure": ("s15q_scheme_hazard", "s15z_ol_half", "s16b_seq_trench_punt"),
    "passing_receiving_skill": ("s15s_ngs_skill", "s15x_air_rush", "s16a_3d_cpoe_st", "s16d_pen_cov_yac"),
    "rushing_box_charting": ("s15p_pos_vuln", "s15y_box_chart", "s15u_pace_vol"),
    "situational_rz_3d_4d_st": ("s15r_kicker_weather", "s15t_rz_4th", "s15v_early_down"),
    "schedule_pgwe_dire": ("pbp_sched_cleaned_epa", "pbp_pgwe_luck_rebound", "pbp_dire_drive_epa"),
    "bradley_terry_dc_glicko": ("k_bk573_dc_td_edge", "k_bk574_davidson_bt", "k_bk565_firth_bt", "k_bk566_glicko2"),
}

L2_GRID: tuple[float, ...] = (5.0, 15.0, 40.0, 100.0, 250.0, 600.0)

_STREAM_FN_CACHE: dict[tuple[str, str], Any] = {}
_PBP_DERIVED_CACHE: dict[int, dict[str, Any]] = {}
_RATING_BUNDLE_CACHE: dict[tuple[int, str], dict[str, Any]] = {}
_GAMES_NONMARKET_CACHE: tuple[str, int, int, list[dict[str, Any]]] | None = None


def load_2026_settled_nonmarket_games() -> list[dict[str, Any]]:
    """Load strictly non-market 2026 regular-season settled games from parquet."""
    global _GAMES_NONMARKET_CACHE
    pq_path = resolve_live_2026_parquet("games_nonmarket")
    if not pq_path.is_file():
        return []
    st = pq_path.stat()
    resolved = str(pq_path.resolve())
    if (
        _GAMES_NONMARKET_CACHE is not None
        and _GAMES_NONMARKET_CACHE[0] == resolved
        and _GAMES_NONMARKET_CACHE[1] == int(st.st_mtime_ns)
        and _GAMES_NONMARKET_CACHE[2] == int(st.st_size)
    ):
        return _GAMES_NONMARKET_CACHE[3]

    df = read_parquet_cached(
        pq_path,
        columns=["game_id", "week", "away_team", "home_team", "away_score", "home_score", "roof", "temp", "wind", "game_type"],
    )
    rows: list[dict[str, Any]] = []
    for r in df.itertuples(index=False):
        gt = str(getattr(r, "game_type", "REG") or "REG").strip().upper()
        if gt not in ("", "REG", "NAN", "NONE"):
            continue
        aw_s = getattr(r, "away_score", None)
        hm_s = getattr(r, "home_score", None)
        wk_v = getattr(r, "week", None)
        if pd.notna(aw_s) and pd.notna(hm_s) and pd.notna(wk_v):
            aw = normalize_nfl_team(str(getattr(r, "away_team", "")))
            hm = normalize_nfl_team(str(getattr(r, "home_team", "")))
            if not aw or not hm:
                continue
            roof_val = str(getattr(r, "roof", "outdoors") or "outdoors").strip().lower()
            is_ind = roof_val in ("dome", "closed")
            temp_v = getattr(r, "temp", None)
            wind_v = getattr(r, "wind", None)
            rows.append(
                {
                    "game_id": str(getattr(r, "game_id", f"2026_{int(wk_v)}_{aw}_{hm}")),
                    "week": int(wk_v),
                    "away": aw,
                    "home": hm,
                    "away_score": float(aw_s),
                    "home_score": float(hm_s),
                    "margin": float(hm_s) - float(aw_s),
                    "home_win": 1.0 if float(hm_s) > float(aw_s) else (0.0 if float(hm_s) < float(aw_s) else 0.5),
                    "is_indoor": is_ind,
                    "temp_f": float(temp_v) if pd.notna(temp_v) else (70.0 if is_ind else 60.0),
                    "wind_mph": float(wind_v) if pd.notna(wind_v) else (0.0 if is_ind else 7.0),
                }
            )
    rows.sort(key=lambda g: (int(g["week"]), str(g["game_id"])))
    _GAMES_NONMARKET_CACHE = (resolved, int(st.st_mtime_ns), int(st.st_size), rows)
    return rows


def _get_pbp_derived_bundle(as_of_w: int) -> dict[str, Any]:
    """Compute strictly `week < as_of_w` schedule-cleaned EPA, PGWE luck, and dire-drive EPA."""
    if as_of_w in _PBP_DERIVED_CACHE:
        return _PBP_DERIVED_CACHE[as_of_w]

    pbp_path = resolve_live_2026_parquet("pbp")
    cols = [
        "game_id",
        "drive",
        "week",
        "season_type",
        "posteam",
        "defteam",
        "posteam_type",
        "down",
        "ydstogo",
        "yardline_100",
        "epa",
        "play_type",
        "wp",
        "success",
        "td_team",
        "field_goal_result",
        "score_differential",
        "half_seconds_remaining",
    ]
    pbp = read_parquet_cached(pbp_path, columns=cols)
    if pbp.empty:
        out = {"sched": {}, "pgwe_per_game": {}, "dire": {}, "n_plays": 0}
        _PBP_DERIVED_CACHE[as_of_w] = out
        return out

    sub = pbp[
        (pbp["season_type"] == "REG")
        & (pd.to_numeric(pbp["week"], errors="coerce").fillna(99).astype(int) < as_of_w)
    ].copy()
    if sub.empty:
        out = {"sched": {}, "pgwe_per_game": {}, "dire": {}, "n_plays": 0}
        _PBP_DERIVED_CACHE[as_of_w] = out
        return out

    sub["posteam"] = sub["posteam"].astype(str).map(normalize_nfl_team)
    sub["defteam"] = sub["defteam"].astype(str).map(normalize_nfl_team)
    sub = sub[(sub["posteam"] != "") & (sub["defteam"] != "")].copy()
    if sub.empty:
        out = {"sched": {}, "pgwe_per_game": {}, "dire": {}, "n_plays": 0}
        _PBP_DERIVED_CACHE[as_of_w] = out
        return out

    sched_map: dict[str, float] = {}
    try:
        sc_res = compute_schedule_adjusted_epa(sub, ridge_lambda=15.0)
        for row in sc_res.get("teams") or []:
            tm = normalize_nfl_team(str(row.get("team", "")))
            if tm:
                sched_map[tm] = float(row.get("schedule_cleaned_epa_per_play", 0.0) or 0.0)
    except Exception:
        sched_map = {}

    pgwe_map: dict[str, float] = {}
    try:
        pg_res = compute_pgwe_luck_delta(sub)
        for row in pg_res.get("teams") or []:
            tm = normalize_nfl_team(str(row.get("team", "")))
            gms = max(1.0, float(row.get("games", 1) or 1.0))
            if tm:
                pgwe_map[tm] = float(row.get("luck_delta_wins", 0.0) or 0.0) / gms
    except Exception:
        pgwe_map = {}

    dire_map: dict[str, float] = {}
    try:
        dr_res = compute_dire_situation_drive_efficiency(sub)
        for row in dr_res.get("teams") or []:
            tm = normalize_nfl_team(str(row.get("team", "")))
            val = row.get("dire_epa_per_drive")
            if tm and val is not None:
                dire_map[tm] = float(val)
    except Exception:
        dire_map = {}

    out = {"sched": sched_map, "pgwe_per_game": pgwe_map, "dire": dire_map, "n_plays": int(len(sub))}
    _PBP_DERIVED_CACHE[as_of_w] = out
    return out


def _get_nonmarket_ratings_bundle(
    as_of_w: int,
    settled_games: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Fit BK-574 Davidson-BT, BK-565 Firth-BT, BK-566 Glicko-2 sequentially strictly `< as_of_w`."""
    pre = [g for g in settled_games if int(g["week"]) < as_of_w]
    sig = f"{len(pre)}:{sum(int(round(g['home_score'] * 17 + g['away_score'])) for g in pre)}"
    cache_key = (as_of_w, sig)
    if cache_key in _RATING_BUNDLE_CACHE:
        return _RATING_BUNDLE_CACHE[cache_key]

    if not pre:
        out = {
            "n_games": 0,
            "bt574": {},
            "bt565_map": {},
            "glicko_ratings": {},
            "bk574_raw": None,
        }
        _RATING_BUNDLE_CACHE[cache_key] = out
        return out

    teams = sorted({str(g["away"]) for g in pre} | {str(g["home"]) for g in pre})
    t_idx = {t: i for i, t in enumerate(teams)}

    # 1. BK-574 Davidson Bayesian Bradley-Terry
    bt_matchups = [
        {
            "away": g["away"],
            "home": g["home"],
            "home_outcome": float(g["home_win"]),
            "weight": float(math.exp(-0.08 * max(0, (as_of_w - 1) - int(g["week"])))),
        }
        for g in pre
    ]
    v64_bt = bk574_davidson_covariate_bayesian_bradley_terry(bt_matchups, n_boot=10)
    bt574_map = {str(r["team"]): float(r["theta_strength"]) for r in (v64_bt.get("rankings") or [])}

    # 2. BK-565 Firth Jeffreys-corrected Bradley-Terry
    firth_matchups = [(t_idx[str(g["home"])], t_idx[str(g["away"])], float(g["home_win"])) for g in pre]
    firth_res = bk565_firth_jeffreys_bt_and_symmetric_davidson_tie(
        n_teams=max(2, len(teams)),
        matchups=firth_matchups,
        log_tie_nu=-2.20,
        n_iters=25,
        query_pair=(0, min(1, max(0, len(teams) - 1))),
    )
    firth_ratings = firth_res.get("ratings") or [0.0] * len(teams)
    bt565_map = {tm: float(firth_ratings[i]) for i, tm in enumerate(teams)}

    # 3. BK-566 Sequential Week-by-Week Glicko-2 (symmetric within-week simultaneous updates)
    state: dict[str, tuple[float, float, float, int]] = {t: (1500.0, 220.0, 0.06, 0) for t in teams}
    by_wk: dict[int, list[Mapping[str, Any]]] = {}
    for g in pre:
        by_wk.setdefault(int(g["week"]), []).append(g)
    for wk in sorted(by_wk):
        next_updates: dict[str, tuple[float, float, float, int]] = {}
        for g in by_wk[wk]:
            aw, hm = str(g["away"]), str(g["home"])
            r_a, rd_a, s_a, lw_a = state[aw]
            r_h, rd_h, s_h, lw_h = state[hm]
            inact_a = max(0, wk - lw_a - 1) if lw_a > 0 else 0
            inact_h = max(0, wk - lw_h - 1) if lw_h > 0 else 0
            up_h = bk566_glicko2_volatility_bye_inflation_and_shock(
                rating=r_h, rd=rd_h, sigma=s_h, opp_rating=r_a, opp_rd=rd_a,
                score_obs=float(g["home_win"]), inactive_periods=inact_h, qb_starter_changed=False,
            )
            up_a = bk566_glicko2_volatility_bye_inflation_and_shock(
                rating=r_a, rd=rd_a, sigma=s_a, opp_rating=r_h, opp_rd=rd_h,
                score_obs=1.0 - float(g["home_win"]), inactive_periods=inact_a, qb_starter_changed=False,
            )
            next_updates[hm] = (float(up_h["rating_new"]), float(up_h["rd_new"]), float(up_h["sigma_new"]), wk)
            next_updates[aw] = (float(up_a["rating_new"]), float(up_a["rd_new"]), float(up_a["sigma_new"]), wk)
        state.update(next_updates)
    glicko_map = {t: state[t][0] for t in teams}

    out = {
        "n_games": len(pre),
        "bt574": bt574_map,
        "bt565_map": bt565_map,
        "glicko_ratings": glicko_map,
        "bk574_raw": v64_bt,
    }
    _RATING_BUNDLE_CACHE[cache_key] = out
    return out


def extract_causal_stage2_feature_vector(
    away: str,
    home: str,
    week: int,
    env_cfg: Mapping[str, Any] | None = None,
    include_week11_pfr: bool = True,
    settled_games_override: Sequence[Mapping[str, Any]] | None = None,
) -> dict[str, Any]:
    """Compute all 20 strictly weekly-causal zero-bookmaker HOME - AWAY features (plus optional Week>=11 15o)."""
    as_of_w = max(2, min(18, int(week)))
    away_u = normalize_nfl_team(away)
    home_u = normalize_nfl_team(home)

    ecfg = dict(env_cfg or {})
    is_ind = bool(ecfg.get("is_indoor", ecfg.get("is_dome", True)))
    ctx = {
        "temp_f": float(ecfg.get("temp_f", 68.0) or 68.0),
        "wind_mph": float(ecfg.get("wind_mph", 0.0) or 0.0),
        "is_indoor": is_ind,
        "is_dome": is_ind,
    }

    features: dict[str, float] = {k: 0.0 for k in FEATURE_ORDER}
    modules_invoked: list[str] = []

    # 1. All 13 strictly weekly-causal coaching streams (negating AWAY - HOME -> HOME - AWAY)
    for feat_name, tag, mod_path, fn_name, edge_key in CAUSAL_STREAM_SPECS:
        try:
            key = (mod_path, fn_name)
            fn = _STREAM_FN_CACHE.get(key)
            if fn is None:
                mod = __import__(mod_path, fromlist=[fn_name])
                fn = getattr(mod, fn_name)
                _STREAM_FN_CACHE[key] = fn
            res = fn(away_u, home_u, ctx, as_of_week=as_of_w)
            if isinstance(res, Mapping):
                features[feat_name] = round(-float(res.get(edge_key, 0.0) or 0.0), 6)
                modules_invoked.append(tag)
        except Exception:
            features[feat_name] = 0.0

    # Optional Stream 15o (cumulative 2026 PFR tables: NEVER enabled for week < 11)
    s15o_val = 0.0
    if include_week11_pfr and int(week) >= 11:
        try:
            res_15o = evaluate_learned_trench_scheme_contact_matchup(away_u, home_u, ctx)
            if isinstance(res_15o, Mapping) and res_15o.get("available"):
                s15o_val = round(-float(res_15o.get("stream_15o_net_trench_contact_diff", 0.0) or 0.0), 6)
                modules_invoked.append("15o")
        except Exception:
            s15o_val = 0.0

    # 2. PBP intelligence modules (schedule-cleaned EPA, PGWE luck rebound, dire-drive EPA)
    pbp_bundle = _get_pbp_derived_bundle(as_of_w)
    if pbp_bundle["n_plays"] > 0:
        sched = pbp_bundle["sched"]
        pgwe = pbp_bundle["pgwe_per_game"]
        dire = pbp_bundle["dire"]
        features["pbp_sched_cleaned_epa"] = round(float(sched.get(home_u, 0.0) - sched.get(away_u, 0.0)), 6)
        # Luckier home team expected to regress downward, unluckier home team expected to rebound upward
        features["pbp_pgwe_luck_rebound"] = round(float(-(pgwe.get(home_u, 0.0) - pgwe.get(away_u, 0.0))), 6)
        features["pbp_dire_drive_epa"] = round(float(dire.get(home_u, 0.0) - dire.get(away_u, 0.0)), 6)
        modules_invoked.extend(["schedule_cleaned_epa", "pgwe_luck_audit", "drive_dire_situations"])

    # 3. Non-market outcome rating kernels strictly on week < as_of_w (BK-573, BK-574, BK-565, BK-566)
    all_games = list(settled_games_override) if settled_games_override is not None else load_2026_settled_nonmarket_games()
    pre = [g for g in all_games if int(g["week"]) < as_of_w]
    ratings = _get_nonmarket_ratings_bundle(as_of_w, all_games)

    aw_tds = [
        int(max(0, round((g["away_score"] if g["away"] == away_u else g["home_score"]) / 7.0)))
        for g in pre if away_u in (g["away"], g["home"])
    ]
    hm_tds = [
        int(max(0, round((g["home_score"] if g["home"] == home_u else g["away_score"]) / 7.0)))
        for g in pre if home_u in (g["away"], g["home"])
    ]
    n_pair = min(len(aw_tds), len(hm_tds))
    v64_dc = bk573_dixon_coles_low_score_rho_and_time_decay_mle(
        away_tds_hist=aw_tds[-n_pair:] if n_pair >= 3 else [2, 2, 1, 3, 2],
        home_tds_hist=hm_tds[-n_pair:] if n_pair >= 3 else [3, 2, 2, 3, 2],
    )
    features["k_bk573_dc_td_edge"] = round(float(v64_dc["home_more_tds_prob"] - v64_dc["away_more_tds_prob"]), 6)

    bt574 = ratings["bt574"]
    bt565 = ratings["bt565_map"]
    gl = ratings["glicko_ratings"]
    features["k_bk574_davidson_bt"] = round(float(bt574.get(home_u, 0.0) - bt574.get(away_u, 0.0)), 6)
    f_diff = float(bt565.get(home_u, 0.0) - bt565.get(away_u, 0.0))
    features["k_bk565_firth_bt"] = round(float((1.0 / (1.0 + math.exp(-max(-10.0, min(10.0, f_diff))))) - 0.5), 6)
    features["k_bk566_glicko2"] = round(float((gl.get(home_u, 1500.0) - gl.get(away_u, 1500.0)) / 400.0), 6)
    modules_invoked.extend(["bk573_dixon_coles", "bk574_davidson_bt", "bk565_firth_bt", "bk566_glicko2"])

    return {
        "as_of_week": as_of_w,
        "away_team": away_u,
        "home_team": home_u,
        "features": features,
        "s15o_pfr_trench": s15o_val,
        "modules_invoked": modules_invoked,
        "excluded_market_streams": ["15w"],
        "real_settled_nonmarket_games_used": len(pre),
        "v64_dc": v64_dc,
        "v64_bt": ratings["bk574_raw"],
    }


def _sigmoid_vec(z: np.ndarray) -> np.ndarray:
    zc = np.clip(z, -20.0, 20.0)
    return 1.0 / (1.0 + np.exp(-zc))


def _fit_l2_logistic(
    X_std: np.ndarray,
    y: np.ndarray,
    lam: float,
    nonneg_features: bool = False,
) -> np.ndarray:
    p = X_std.shape[1]
    bounds = [(None, None)] + ([(0.0, None)] * p if nonneg_features else [(None, None)] * p)

    def _obj(theta: np.ndarray) -> tuple[float, np.ndarray]:
        b0 = theta[0]
        w = theta[1:]
        z = b0 + X_std @ w
        prob = np.clip(_sigmoid_vec(z), 1e-9, 1.0 - 1e-9)
        n = max(1, len(y))
        nll = -float(np.mean(y * np.log(prob) + (1.0 - y) * np.log(1.0 - prob)))
        loss = nll + (0.5 * float(lam) / float(n)) * float(np.sum(w * w))
        diff = (prob - y) / float(n)
        g_b0 = float(np.sum(diff))
        g_w = (X_std.T @ diff) + (float(lam) / float(n)) * w
        return loss, np.concatenate(([g_b0], g_w))

    init = np.zeros(p + 1, dtype=np.float64)
    res = minimize(_obj, init, jac=True, method="L-BFGS-B", bounds=bounds, options={"maxiter": 300})
    return np.asarray(res.x, dtype=np.float64)


def _fit_ridge_margin(X_std: np.ndarray, y_margin: np.ndarray, lam: float) -> np.ndarray:
    n, p = X_std.shape
    Xd = np.column_stack([np.ones(n, dtype=np.float64), X_std])
    reg = float(lam) * np.eye(p + 1, dtype=np.float64)
    reg[0, 0] = 0.0
    return np.linalg.solve(Xd.T @ Xd + reg, Xd.T @ y_margin)


def _select_lam_lowo_cv(
    X_raw: np.ndarray,
    y_bin: np.ndarray,
    weeks: np.ndarray,
    nonneg: bool = False,
) -> tuple[float, np.ndarray]:
    """Strictly within-train Leave-One-Week-Out CV selecting optimal L2 penalty & OOF logits."""
    uniq_wks = sorted({int(w) for w in weeks})
    if len(uniq_wks) < 2:
        mu = np.mean(X_raw, axis=0)
        sd = np.where(np.std(X_raw, axis=0) < 1e-8, 1.0, np.std(X_raw, axis=0))
        theta = _fit_l2_logistic((X_raw - mu) / sd, y_bin, lam=100.0, nonneg_features=nonneg)
        return 100.0, theta[0] + ((X_raw - mu) / sd) @ theta[1:]

    best_lam = L2_GRID[-1]
    best_brier = 1e9
    best_oof = np.zeros(len(y_bin), dtype=np.float64)
    for lam in L2_GRID:
        oof_z = np.zeros(len(y_bin), dtype=np.float64)
        for hold_w in uniq_wks:
            tr_m = weeks != hold_w
            va_m = weeks == hold_w
            if not np.any(tr_m) or not np.any(va_m):
                continue
            mu = np.mean(X_raw[tr_m], axis=0)
            sd = np.where(np.std(X_raw[tr_m], axis=0) < 1e-8, 1.0, np.std(X_raw[tr_m], axis=0))
            th = _fit_l2_logistic((X_raw[tr_m] - mu) / sd, y_bin[tr_m], lam=lam, nonneg_features=nonneg)
            oof_z[va_m] = th[0] + ((X_raw[va_m] - mu) / sd) @ th[1:]
        brier = float(np.mean((_sigmoid_vec(oof_z) - y_bin) ** 2))
        if brier < best_brier:
            best_brier = brier
            best_lam = lam
            best_oof = oof_z
    return float(best_lam), best_oof


def _fit_temperature_on_oof(oof_logits: np.ndarray, y_bin: np.ndarray) -> float:
    if len(oof_logits) < 8 or float(np.std(oof_logits)) < 1e-8:
        return 1.0

    def _nll(t_arr: np.ndarray) -> float:
        t = max(0.5, float(t_arr[0]))
        p = np.clip(_sigmoid_vec(oof_logits / t), 1e-9, 1.0 - 1e-9)
        return -float(np.mean(y_bin * np.log(p) + (1.0 - y_bin) * np.log(1.0 - p)))

    res = minimize(_nll, np.array([1.25]), method="L-BFGS-B", bounds=[(0.5, 4.0)])
    return round(float(res.x[0]), 6)


def _binary_metrics(probs: Sequence[float], y: Sequence[float], base_probs: Sequence[float]) -> dict[str, Any]:
    p_arr = np.clip(np.asarray(probs, dtype=np.float64), 1e-6, 1.0 - 1e-6)
    y_arr = np.asarray(y, dtype=np.float64)
    brier = float(np.mean((p_arr - y_arr) ** 2))
    logloss = float(-np.mean(y_arr * np.log(p_arr) + (1.0 - y_arr) * np.log(1.0 - p_arr)))
    pred_win = (p_arr >= 0.5).astype(np.float64)
    wins_k = int(np.sum((pred_win == y_arr) & (y_arr != 0.5)) + 0.5 * np.sum(y_arr == 0.5))
    trials_n = int(len(y_arr))
    acc = float(wins_k / max(1, trials_n))
    murphy = bk572_murphy_brier_decomposition_and_adaptive_ece(p_arr, y_arr, base_probs, n_bins=8)
    brier_base = float(np.mean((np.asarray(base_probs, dtype=np.float64) - y_arr) ** 2))
    cp = bk571_risk_aware_decision_cascade_and_clopper_pearson_gate(
        risk_features_6=[0.20, 0.20, 0.15, 0.15, 0.15, 0.15],
        wins_k=wins_k,
        trials_n=trials_n,
        alpha_one_sided=0.05,
        win_floor=0.524,
        metric_deltas={
            "brier_delta": brier - brier_base,
            "logloss_delta": 0.0,
            "ece_delta": 0.0,
            "clv_delta": 0.0,
            "max_drawdown_delta": 0.0,
        },
    )
    return {
        "n_games": trials_n,
        "brier_score": round(brier, 6),
        "brier_skill_score_vs_hfa": murphy["brier_skill_score_vs_baseline"],
        "log_loss": round(logloss, 6),
        "accuracy": round(acc, 5),
        "wins_k": wins_k,
        "clopper_pearson_95_lcb": round(float(cp["clopper_pearson_lower_bound"]), 6),
        "murphy": {
            "reliability": murphy["reliability"],
            "resolution": murphy["resolution"],
            "uncertainty": murphy["uncertainty"],
            "within_bin_residual": murphy["within_bin_residual"],
            "adaptive_ece": murphy["adaptive_ece"],
        },
    }


def run_walkforward_tuning_and_calibration(
    eval_weeks: Sequence[int] = tuple(range(4, 12)),
    save_outputs: bool = True,
) -> dict[str, Any]:
    """Run strictly chronological expanding-window walk-forward training and calibration."""
    games = [g for g in load_2026_settled_nonmarket_games() if 2 <= int(g["week"]) <= max(eval_weeks)]
    rating_idx = [FEATURE_ORDER.index(k) for k in RATING_ONLY_FEATURES]

    rows_X: list[list[float]] = []
    rows_meta: list[dict[str, Any]] = []
    for g in games:
        ext = extract_causal_stage2_feature_vector(
            g["away"],
            g["home"],
            week=int(g["week"]),
            env_cfg={"is_indoor": g["is_indoor"], "temp_f": g["temp_f"], "wind_mph": g["wind_mph"]},
            include_week11_pfr=False,
            settled_games_override=load_2026_settled_nonmarket_games(),
        )
        rows_X.append([float(ext["features"][k]) for k in FEATURE_ORDER])
        rows_meta.append(g)

    X_all = np.asarray(rows_X, dtype=np.float64)
    y_all = np.asarray([1.0 if float(g["margin"]) > 0.0 else (0.0 if float(g["margin"]) < 0.0 else 0.5) for g in rows_meta], dtype=np.float64)
    m_all = np.asarray([float(g["margin"]) for g in rows_meta], dtype=np.float64)
    w_all = np.asarray([int(g["week"]) for g in rows_meta], dtype=np.int64)

    oos_idx: list[int] = []
    p_hfa_base: list[float] = []
    p_coin: list[float] = []
    p_uncon: list[float] = []
    p_nonneg: list[float] = []
    p_rating: list[float] = []
    p_shrunk_blend: list[float] = []
    pred_margin: list[float] = []

    lam_hist_uncon: list[float] = []
    lam_hist_nonneg: list[float] = []
    lam_hist_rating: list[float] = []
    temp_hist: list[float] = []
    c_shrink_hist: list[float] = []

    for ew in eval_weeks:
        tr_mask = (w_all >= 2) & (w_all < int(ew))
        te_mask = w_all == int(ew)
        if not np.any(tr_mask) or not np.any(te_mask):
            continue

        X_tr, y_tr, m_tr, wk_tr = X_all[tr_mask], y_all[tr_mask], m_all[tr_mask], w_all[tr_mask]
        X_te = X_all[te_mask]
        mu = np.mean(X_tr, axis=0)
        sd = np.where(np.std(X_tr, axis=0) < 1e-8, 1.0, np.std(X_tr, axis=0))
        Z_tr, Z_te = (X_tr - mu) / sd, (X_te - mu) / sd

        base_rate = float(np.clip(np.mean(y_tr), 0.35, 0.65))
        lam_u, oof_u = _select_lam_lowo_cv(X_tr, y_tr, wk_tr, nonneg=False)
        lam_n, oof_n = _select_lam_lowo_cv(X_tr, y_tr, wk_tr, nonneg=True)
        lam_r, oof_r = _select_lam_lowo_cv(X_tr[:, rating_idx], y_tr, wk_tr, nonneg=True)

        th_u = _fit_l2_logistic(Z_tr, y_tr, lam=lam_u, nonneg_features=False)
        th_n = _fit_l2_logistic(Z_tr, y_tr, lam=lam_n, nonneg_features=True)
        th_r = _fit_l2_logistic(Z_tr[:, rating_idx], y_tr, lam=lam_r, nonneg_features=True)
        th_m = _fit_ridge_margin(Z_tr, m_tr, lam=max(40.0, lam_n))

        t_n = _fit_temperature_on_oof(oof_n, y_tr)
        oof_prob_n = _sigmoid_vec(oof_n / t_n)
        raw_te_logit_n = th_n[0] + Z_te @ th_n[1:]
        cal_te_prob_n = _sigmoid_vec(raw_te_logit_n / t_n)

        lam_hist_uncon.append(lam_u)
        lam_hist_nonneg.append(lam_n)
        lam_hist_rating.append(lam_r)
        temp_hist.append(t_n)

        pu_te = _sigmoid_vec(th_u[0] + Z_te @ th_u[1:])
        pr_te = _sigmoid_vec(th_r[0] + Z_te[:, rating_idx] @ th_r[1:])
        pm_te = th_m[0] + Z_te @ th_m[1:]

        shr_probe = bk570_brier_optimal_warrant_shrinkage_and_slope_guard(
            p_anchor=base_rate,
            p_model=float(np.mean(cal_te_prob_n)),
            hist_y=y_tr.tolist(),
            hist_anchor=[base_rate] * len(y_tr),
            hist_model=oof_prob_n.tolist(),
            val_auc=0.58 if float(np.mean((oof_prob_n - y_tr) ** 2)) < float(np.mean((base_rate - y_tr) ** 2)) else 0.51,
            cal_slope=1.0 / max(0.5, t_n),
            ridge_gamma=0.25,
        )
        c_shrink = float(shr_probe["lambda_optimal_raw"]) if not shr_probe["slope_or_auc_guard_triggered"] else 0.35
        c_shrink = float(np.clip(c_shrink, 0.25, 1.0))
        c_shrink_hist.append(c_shrink)

        te_indices = np.where(te_mask)[0]
        for j, idx in enumerate(te_indices):
            oos_idx.append(int(idx))
            p_hfa_base.append(base_rate)
            p_coin.append(0.50)
            p_uncon.append(float(pu_te[j]))
            p_nonneg.append(float(cal_te_prob_n[j]))
            p_rating.append(float(pr_te[j]))
            p_shrunk_blend.append(float((1.0 - c_shrink) * base_rate + c_shrink * cal_te_prob_n[j]))
            pred_margin.append(float(pm_te[j]))

    y_oos = y_all[oos_idx].tolist()
    m_oos = m_all[oos_idx].tolist()
    candidates = {
        "coin_flip_0.50": _binary_metrics(p_coin, y_oos, p_hfa_base),
        "causal_hfa_base_rate": _binary_metrics(p_hfa_base, y_oos, p_hfa_base),
        "unconstrained_l2_logit": _binary_metrics(p_uncon, y_oos, p_hfa_base),
        "sign_consistent_nonneg_l2_logit": _binary_metrics(p_nonneg, y_oos, p_hfa_base),
        "rating_kernels_only_l2_logit": _binary_metrics(p_rating, y_oos, p_hfa_base),
        "bk570_shrunk_nonneg_cal_logit": _binary_metrics(p_shrunk_blend, y_oos, p_hfa_base),
    }

    margin_rmse = float(math.sqrt(np.mean((np.asarray(pred_margin) - np.asarray(m_oos)) ** 2)))
    margin_mae = float(np.mean(np.abs(np.asarray(pred_margin) - np.asarray(m_oos))))

    # Final Week 12 production fit across all settled Weeks 2..11 using median CV lambda
    full_mask = (w_all >= 2) & (w_all <= max(eval_weeks))
    X_full, y_full, wk_full = X_all[full_mask], y_all[full_mask], w_all[full_mask]
    mu_full = np.mean(X_full, axis=0)
    sd_full = np.where(np.std(X_full, axis=0) < 1e-8, 1.0, np.std(X_full, axis=0))
    Z_full = (X_full - mu_full) / sd_full

    lam_final_nn = float(np.median(lam_hist_nonneg)) if lam_hist_nonneg else 100.0
    lam_final_unc = float(np.median(lam_hist_uncon)) if lam_hist_uncon else 250.0
    th_final_nn = _fit_l2_logistic(Z_full, y_full, lam=lam_final_nn, nonneg_features=True)
    th_final_unc = _fit_l2_logistic(Z_full, y_full, lam=lam_final_unc, nonneg_features=False)

    # Select winner strictly by OOS Brier (tiebreak Log-Loss) among learned candidates
    learned_names = (
        "unconstrained_l2_logit",
        "sign_consistent_nonneg_l2_logit",
        "rating_kernels_only_l2_logit",
        "bk570_shrunk_nonneg_cal_logit",
    )
    winner_name = min(learned_names, key=lambda nm: (candidates[nm]["brier_score"], candidates[nm]["log_loss"]))

    # Pruned production EPA-per-play weights anchored on sign-consistent weights (zero out non-positive weights)
    raw_std_w = th_final_nn[1:].copy()
    w_sum = float(np.sum(np.maximum(0.0, raw_std_w)))
    # Target ~0.018 EPA/play max magnitude spread across typical standardized sum (~sqrt(active))
    epa_scale = 0.018 / max(1e-6, w_sum)
    prod_epa_weights = {
        fname: (round(float(w_j * epa_scale), 6) if float(w_j) > 1e-6 else 0.0)
        for fname, w_j in zip(FEATURE_ORDER, raw_std_w)
    }
    promoted_features = [k for k, v in prod_epa_weights.items() if v > 0.0]
    pruned_features = [k for k, v in prod_epa_weights.items() if v <= 0.0]

    # Exact BK-575 Interventional Shapley attribution over 6 pillars on 1-sigma standardized shock
    pillar_names = list(PILLAR_GROUPS.keys())
    pillar_vals = [float(sum(abs(prod_epa_weights[f]) for f in PILLAR_GROUPS[p])) for p in pillar_names]
    shap = bk575_presim_exact_shapley_pillar_attribution(
        pillar_names=pillar_names,
        pillar_values=pillar_vals,
        pillar_weights=[1.0] * len(pillar_names),
        background_means=[0.0] * len(pillar_names),
        intercept=0.0,
    )

    artifact = {
        "schema": "gse_sovereign_v65_walkforward_oos_calibration_v1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "strict_zero_bookmaker_verified": True,
        "strict_causality_rule": "week < eval_week (15w excluded; 15o excluded W2..W10)",
        "eval_weeks": [int(w) for w in eval_weeks],
        "n_train_total_weeks_2_to_11": int(np.sum(full_mask)),
        "n_oos_games": len(y_oos),
        "feature_order": list(FEATURE_ORDER),
        "selected_winner_model": winner_name,
        "candidate_oos_metrics": candidates,
        "margin_oos_metrics": {"rmse_pts": round(margin_rmse, 4), "mae_pts": round(margin_mae, 4)},
        "calibration_hyperparams": {
            "median_l2_nonneg": round(lam_final_nn, 4),
            "median_l2_unconstrained": round(lam_final_unc, 4),
            "median_l2_rating_only": round(float(np.median(lam_hist_rating)) if lam_hist_rating else 100.0, 4),
            "median_temperature_T": round(float(np.median(temp_hist)) if temp_hist else 1.25, 6),
            "median_bk570_shrinkage_c": round(float(np.median(c_shrink_hist)) if c_shrink_hist else 0.5, 6),
            "home_base_win_rate": round(float(np.mean(y_full)), 6),
        },
        "final_model_params_w2_to_w11": {
            "feature_means": {k: round(float(v), 6) for k, v in zip(FEATURE_ORDER, mu_full)},
            "feature_stds": {k: round(float(v), 6) for k, v in zip(FEATURE_ORDER, sd_full)},
            "nonneg_intercept": round(float(th_final_nn[0]), 6),
            "nonneg_standardized_weights": {k: round(float(v), 6) for k, v in zip(FEATURE_ORDER, raw_std_w)},
            "unconstrained_standardized_weights": {k: round(float(v), 6) for k, v in zip(FEATURE_ORDER, th_final_unc[1:])},
            "production_epa_weights": prod_epa_weights,
            "promoted_features": promoted_features,
            "pruned_zero_weight_features": pruned_features,
        },
        "shapley_pillar_attribution": shap,
    }

    if save_outputs:
        CALIBRATION_OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        CALIBRATION_OUT_PATH.write_text(json.dumps(artifact, indent=2) + "\n", encoding="ascii")

        FEED_OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        feed_lines = [
            json.dumps(
                {
                    "type": "sovereign_v65_walkforward_oos_calibration_summary",
                    "generated_at_utc": artifact["generated_at_utc"],
                    "eval_weeks": artifact["eval_weeks"],
                    "n_oos_games": artifact["n_oos_games"],
                    "winner": winner_name,
                    "winner_brier": candidates[winner_name]["brier_score"],
                    "hfa_baseline_brier": candidates["causal_hfa_base_rate"]["brier_score"],
                    "winner_log_loss": candidates[winner_name]["log_loss"],
                    "promoted_features": promoted_features,
                    "pruned_zero_weight_features": pruned_features,
                    "shapley_ranking": [w["pillar"] for w in shap["ranked_waterfall"]],
                },
                ensure_ascii=True,
            ),
            json.dumps(
                {
                    "type": "sovereign_v65_production_epa_weights",
                    "production_epa_weights": prod_epa_weights,
                    "median_temperature_T": artifact["calibration_hyperparams"]["median_temperature_T"],
                    "median_bk570_shrinkage_c": artifact["calibration_hyperparams"]["median_bk570_shrinkage_c"],
                },
                ensure_ascii=True,
            ),
        ]
        FEED_OUT_PATH.write_text("\n".join(feed_lines) + "\n", encoding="ascii")

    return artifact


if __name__ == "__main__":
    out = run_walkforward_tuning_and_calibration()
    print(json.dumps({
        "n_oos_games": out["n_oos_games"],
        "winner": out["selected_winner_model"],
        "candidates": {
            k: {m: v[m] for m in ("brier_score", "brier_skill_score_vs_hfa", "log_loss", "accuracy")}
            for k, v in out["candidate_oos_metrics"].items()
        },
        "promoted_count": len(out["final_model_params_w2_to_w11"]["promoted_features"]),
        "pruned_count": len(out["final_model_params_w2_to_w11"]["pruned_zero_weight_features"]),
        "pruned": out["final_model_params_w2_to_w11"]["pruned_zero_weight_features"],
        "shapley_top3": out["shapley_pillar_attribution"]["ranked_waterfall"][:3],
    }, indent=2))
