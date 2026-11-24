"""
Phase 13: Prop Alpha Engine v3 - Deep PBP Micro-Geometry + Causal Teammate Injury-Vacancy
Graph + QB-Switch Shock + nfl-farm Kneeldown Haircut (BK-16) + Doinkalytics FG Model (BK-17)
+ Walsh & Joshi (2024) Calibration-Optimal Ensemble Stacking (BK-19).

Strictly causal (zero future leakage):
  - Extends Phase 9 v2 (2025 Priors + NGS + FTN + AdvStats + ESPN QBR + LLP Conservation
    BK-06 + Exact Discrete Count PMFs BK-10 + Armstrong Damped Trend BK-13) with:
      1. 100% GSIS-matched PBP micro-geometry (`pbp_2026_w1_w10.parquet`):
         short/deep/middle target splits, red-zone & goal-to-go target/carry shares,
         expected YAC (`xyac_mean_yardage`), and opponent defense short/deep/middle splits.
      2. Causal teammate injury-vacancy redistribution (`injuries_2026.csv`):
         exact target_share & carry_share vacated by teammates listed Out/Doubtful in week W.
      3. Causal QB-switch flag (`schedules_2026.csv`) + nfl-farm Block 1 exact victory-formation
         kneeldown haircut (`-2.27 * p_win` yds) on QB `rush_yds`.
      4. Walsh & Joshi (2024) OOF Brier-minimizing ensemble weight & temperature optimization
         across [Logistic, LightGBM] per market (replaces hardcoded 0.55/0.45 weights).
      5. Doinkalytics (BK-17) weather/grass/red-zone-stall `fg_made` pricer (zero blanket bans).
"""

from __future__ import annotations

import json
import math
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.preprocessing import StandardScaler

from intelligence.kernels.book_synthesized_alpha_kernels import (
    empirical_bayes_hierarchical_shrink,
    market_anchored_logodds_shrink,
    market_anchored_mean_blend,
)
from intelligence.kernels.book_synthesized_alpha_kernels_v2 import negbin_over_prob
from intelligence.kernels.corpus_deep_alpha_kernels_v3 import (
    apply_walsh_joshi_blend,
    doinkalytics_expected_fg_made,
    qb_kneeldown_rush_haircut,
    walsh_joshi_calibration_optimal_blend,
)
from intelligence.models.prop_alpha_v2_ngs_ftn_conserved import (
    MARKET_TO_STAT_COL,
    NFLVERSE_DIR,
    STAR_INVARIANT_V2_FEATURES,
    WEEK11_BOARD_CSV,
    _apply_llp_team_volume_conservation,
    _build_causal_caches_for_week,
    _discrete_or_heavy_tail_over_prob,
    _norm_name,
    _norm_team,
    build_v2_feature_vector,
    load_enriched_2026_panel,
)


V3_EXTRA_FEATURES: List[str] = [
    "pbp_short_tgt_rate",
    "pbp_deep_tgt_rate",
    "pbp_mid_tgt_rate",
    "pbp_rz_tgt_share",
    "pbp_rz_carry_share",
    "pbp_xyac_avg",
    "opp_short_comp_mult",
    "opp_deep_yds_mult",
    "opp_mid_yds_mult",
    "vacated_team_tgt_share",
    "vacated_team_carry_share",
    "qb_changed_flag",
]

STAR_INVARIANT_V3_FEATURES: List[str] = STAR_INVARIANT_V2_FEATURES + V3_EXTRA_FEATURES


def _load_pbp_micro_and_vacancy_tables(sp: pd.DataFrame) -> Dict[str, Any]:
    """Loads PBP pass/rush geometry, injury reports, and QB-continuity schedules."""
    pbp = pd.read_parquet(
        NFLVERSE_DIR / "pbp_2026_w1_w10.parquet",
        columns=[
            "week", "posteam", "defteam", "play_type", "pass_attempt", "rush_attempt",
            "complete_pass", "receiver_player_id", "rusher_player_id", "passer_player_id",
            "pass_length", "pass_location", "yardline_100", "xyac_mean_yardage",
            "yards_gained", "touchdown", "red_zone" if False else "goal_to_go",
        ],
    ).copy()
    pbp["posteam"] = pbp["posteam"].map(_norm_team)
    pbp["defteam"] = pbp["defteam"].map(_norm_team)
    pbp["is_rz"] = (pd.to_numeric(pbp["yardline_100"], errors="coerce").fillna(99.0) <= 20.0).astype(float)
    pbp["is_short"] = (pbp["pass_length"] == "short").astype(float)
    pbp["is_deep"] = (pbp["pass_length"] == "deep").astype(float)
    pbp["is_mid"] = (pbp["pass_location"] == "middle").astype(float)
    pbp["xyac"] = pd.to_numeric(pbp["xyac_mean_yardage"], errors="coerce").fillna(0.0)
    pbp["yds"] = pd.to_numeric(pbp["yards_gained"], errors="coerce").fillna(0.0)
    pbp["comp"] = pd.to_numeric(pbp["complete_pass"], errors="coerce").fillna(0.0)

    # Map player_id -> name_key strictly from stats_player_week
    id_to_nk = (
        sp[["player_id", "name_key"]]
        .dropna()
        .drop_duplicates(subset=["player_id"])
        .set_index("player_id")["name_key"]
        .to_dict()
    )

    # Injuries table (Out / Doubtful by week & team)
    inj_p = NFLVERSE_DIR / "injuries_2026.csv"
    inj_out_map: Dict[Tuple[int, str], set[str]] = {}
    if inj_p.exists():
        inj = pd.read_csv(inj_p)
        inj["team"] = inj["team"].map(_norm_team)
        inj["week"] = pd.to_numeric(inj["week"], errors="coerce").fillna(0).astype(int)
        inj["name_key"] = inj["full_name"].map(_norm_name)
        bad = inj[inj["report_status"].fillna("").str.strip().isin(["Out", "Doubtful"])]
        for (wk, tm), g in bad.groupby(["week", "team"]):
            inj_out_map[(int(wk), str(tm))] = set(g["name_key"].tolist())

    # QB continuity & team implied win probability from schedules_2026.csv
    sc = pd.read_csv(NFLVERSE_DIR / "schedules_2026.csv")
    sc26 = sc[sc["season"] == 2026].sort_values(["week", "game_id"]).copy()
    sc26["home_team"] = sc26["home_team"].map(_norm_team)
    sc26["away_team"] = sc26["away_team"].map(_norm_team)
    last_qb: Dict[str, str] = {}
    qb_changed_map: Dict[Tuple[int, str], float] = {}
    team_win_prob_map: Dict[Tuple[int, str], float] = {}
    game_wx_map: Dict[Tuple[int, str], Dict[str, Any]] = {}

    for _, g in sc26.iterrows():
        wk = int(g["week"])
        ht, at = str(g["home_team"]), str(g["away_team"])
        hq = str(g.get("home_qb_id") or "")
        aq = str(g.get("away_qb_id") or "")
        qb_changed_map[(wk, ht)] = 1.0 if (hq and ht in last_qb and last_qb[ht] != hq) else 0.0
        qb_changed_map[(wk, at)] = 1.0 if (aq and at in last_qb and last_qb[at] != aq) else 0.0
        if hq:
            last_qb[ht] = hq
        if aq:
            last_qb[at] = aq

        spd = float(g["spread_line"]) if pd.notna(g.get("spread_line")) else 0.0
        p_home_win = float(1.0 / (1.0 + math.exp(-spd / 5.5)))
        team_win_prob_map[(wk, ht)] = p_home_win
        team_win_prob_map[(wk, at)] = 1.0 - p_home_win

        is_dome = str(g.get("roof", "")).lower() in ("dome", "closed")
        is_grass = "grass" in str(g.get("surface", "grass")).lower()
        wind = 0.0 if is_dome else (float(g["wind"]) if pd.notna(g.get("wind")) else 6.0)
        temp = 70.0 if is_dome else (float(g["temp"]) if pd.notna(g.get("temp")) else 62.0)
        tot = float(g["total_line"]) if pd.notna(g.get("total_line")) else 44.5
        game_wx_map[(wk, ht)] = {"wind": wind, "temp": temp, "is_dome": is_dome, "is_grass": is_grass, "imp_pts": 0.5 * (tot + spd)}
        game_wx_map[(wk, at)] = {"wind": wind, "temp": temp, "is_dome": is_dome, "is_grass": is_grass, "imp_pts": 0.5 * (tot - spd)}

    # Team red-zone TD conversion rates by week (for Doinkalytics FG model)
    rz_drives = pbp[pbp["is_rz"] > 0.5].groupby(["week", "posteam"], as_index=False).agg(
        rz_plays=("is_rz", "count"),
        rz_tds=("touchdown", "sum"),
    )

    return {
        "pbp": pbp,
        "id_to_nk": id_to_nk,
        "inj_out_map": inj_out_map,
        "qb_changed_map": qb_changed_map,
        "team_win_prob_map": team_win_prob_map,
        "game_wx_map": game_wx_map,
        "rz_drives": rz_drives,
    }


def _build_v3_micro_cache_for_week(
    sp: pd.DataFrame,
    v3_tables: Dict[str, Any],
    target_week: int,
) -> Dict[str, Any]:
    """Strictly causal (`week < target_week`) PBP micro-geometry + vacancy cache."""
    tw = int(target_week)
    pbp = v3_tables["pbp"]
    id_to_nk = v3_tables["id_to_nk"]
    sub = pbp[pbp["week"] < tw]

    # 1. Player PBP target geometry (short, deep, middle, red-zone, xyac)
    pass_p = sub[sub["receiver_player_id"].notna()].copy()
    pass_p["nk"] = pass_p["receiver_player_id"].map(id_to_nk)
    pass_p = pass_p[pass_p["nk"].notna()]

    team_rz_tgts = pass_p[pass_p["is_rz"] > 0.5].groupby("posteam")["is_rz"].count().to_dict()
    player_pbp: Dict[str, Dict[str, float]] = {}
    for nk, g in pass_p.groupby("nk", sort=False):
        n_t = float(len(g))
        tm = str(g["posteam"].iloc[-1])
        rz_t = float(g["is_rz"].sum())
        player_pbp[str(nk)] = {
            "short_rate": float(g["is_short"].mean()),
            "deep_rate": float(g["is_deep"].mean()),
            "mid_rate": float(g["is_mid"].mean()),
            "rz_tgt_share": rz_t / max(3.0, float(team_rz_tgts.get(tm, 8.0))),
            "xyac_avg": float(g["xyac"].mean()),
            "n_tgts": n_t,
        }

    # Red-zone carry share for RBs/QBs
    rush_p = sub[sub["rusher_player_id"].notna()].copy()
    rush_p["nk"] = rush_p["rusher_player_id"].map(id_to_nk)
    rush_p = rush_p[rush_p["nk"].notna()]
    team_rz_rush = rush_p[rush_p["is_rz"] > 0.5].groupby("posteam")["is_rz"].count().to_dict()
    for nk, g in rush_p.groupby("nk", sort=False):
        tm = str(g["posteam"].iloc[-1])
        rz_c = float(g["is_rz"].sum())
        ent = player_pbp.setdefault(str(nk), {"short_rate": 0.65, "deep_rate": 0.15, "mid_rate": 0.22, "rz_tgt_share": 0.0, "xyac_avg": 4.2, "n_tgts": 0.0})
        ent["rz_carry_share"] = rz_c / max(3.0, float(team_rz_rush.get(tm, 8.0)))

    # 2. Opponent Defense pass geometry allowed (short comp%, deep yds/att, middle yds/att)
    def_geom: Dict[str, Dict[str, float]] = {}
    sh_df = pass_p[pass_p["is_short"] > 0.5]
    dp_df = pass_p[pass_p["is_deep"] > 0.5]
    md_df = pass_p[pass_p["is_mid"] > 0.5]
    lg_sh_comp = float(sh_df["comp"].mean()) if len(sh_df) else 0.72
    lg_dp_yds = float(dp_df["yds"].mean()) if len(dp_df) else 10.5
    lg_md_yds = float(md_df["yds"].mean()) if len(md_df) else 7.8

    for dt in set(pass_p["defteam"].unique()):
        d_s = sh_df[sh_df["defteam"] == dt]
        d_d = dp_df[dp_df["defteam"] == dt]
        d_m = md_df[md_df["defteam"] == dt]
        s_comp, _ = empirical_bayes_hierarchical_shrink(float(d_s["comp"].mean()) if len(d_s) else lg_sh_comp, float(len(d_s)), lg_sh_comp, 40.0)
        d_yds, _ = empirical_bayes_hierarchical_shrink(float(d_d["yds"].mean()) if len(d_d) else lg_dp_yds, float(len(d_d)), lg_dp_yds, 25.0)
        m_yds, _ = empirical_bayes_hierarchical_shrink(float(d_m["yds"].mean()) if len(d_m) else lg_md_yds, float(len(d_m)), lg_md_yds, 25.0)
        def_geom[str(dt)] = {
            "opp_short_comp_mult": float(np.clip(s_comp / max(0.1, lg_sh_comp), 0.85, 1.15)),
            "opp_deep_yds_mult": float(np.clip(d_yds / max(1.0, lg_dp_yds), 0.75, 1.30)),
            "opp_mid_yds_mult": float(np.clip(m_yds / max(1.0, lg_md_yds), 0.78, 1.25)),
        }

    # 3. Causal Teammate Injury-Vacancy Share for target_week W using strictly `week < W` player shares
    sp_hist = sp[sp["week"] < tw]
    prior_shares = sp_hist.groupby(["team", "name_key"], as_index=False).agg(
        avg_tgt_sh=("target_share", "mean"),
        avg_car_sh=("carry_share", "mean"),
    )
    share_lookup = {
        (str(r["team"]), str(r["name_key"])): (float(r["avg_tgt_sh"]), float(r["avg_car_sh"]))
        for _, r in prior_shares.iterrows()
    }
    team_vac_tgt: Dict[str, float] = {}
    team_vac_car: Dict[str, float] = {}
    for (wk_i, tm_i), out_set in v3_tables["inj_out_map"].items():
        if wk_i != tw:
            continue
        vt = sum(share_lookup.get((tm_i, nk), (0.0, 0.0))[0] for nk in out_set)
        vc = sum(share_lookup.get((tm_i, nk), (0.0, 0.0))[1] for nk in out_set)
        team_vac_tgt[tm_i] = float(np.clip(vt, 0.0, 0.55))
        team_vac_car[tm_i] = float(np.clip(vc, 0.0, 0.65))

    return {
        "player_pbp": player_pbp,
        "def_geom": def_geom,
        "team_vac_tgt": team_vac_tgt,
        "team_vac_car": team_vac_car,
    }


def _enrich_v3_features(
    fv2: Dict[str, float],
    v3_cache: Dict[str, Any],
    v3_tables: Dict[str, Any],
    name_key: str,
    team: str,
    opp: str,
    target_week: int,
    market: str,
    pos_grp: str,
) -> Dict[str, float]:
    fv = dict(fv2)
    pp = v3_cache["player_pbp"].get(name_key, {})
    dg = v3_cache["def_geom"].get(opp, {})

    fv["pbp_short_tgt_rate"] = float(pp.get("short_rate", 0.68)) - 0.68
    fv["pbp_deep_tgt_rate"] = float(pp.get("deep_rate", 0.18)) - 0.18
    fv["pbp_mid_tgt_rate"] = float(pp.get("mid_rate", 0.22)) - 0.22
    fv["pbp_rz_tgt_share"] = float(pp.get("rz_tgt_share", 0.0))
    fv["pbp_rz_carry_share"] = float(pp.get("rz_carry_share", 0.0))
    fv["pbp_xyac_avg"] = (float(pp.get("xyac_avg", 4.5)) - 4.5) / 2.5
    fv["opp_short_comp_mult"] = float(dg.get("opp_short_comp_mult", 1.0)) - 1.0
    fv["opp_deep_yds_mult"] = float(dg.get("opp_deep_yds_mult", 1.0)) - 1.0
    fv["opp_mid_yds_mult"] = float(dg.get("opp_mid_yds_mult", 1.0)) - 1.0
    fv["vacated_team_tgt_share"] = float(v3_cache["team_vac_tgt"].get(team, 0.0))
    fv["vacated_team_carry_share"] = float(v3_cache["team_vac_car"].get(team, 0.0))
    fv["qb_changed_flag"] = float(v3_tables["qb_changed_map"].get((target_week, team), 0.0))

    # Apply nfl-farm Block 1 exact victory-formation QB kneeldown haircut (-2.27 * p_win) on QB rush_yds!
    if market == "rush_yds" and pos_grp == "QB":
        p_win = float(v3_tables["team_win_prob_map"].get((target_week, team), 0.50))
        haircut = qb_kneeldown_rush_haircut(p_win)
        fv["baseline_proj"] = max(0.5, fv["baseline_proj"] + haircut)

    # Gentle vacancy boost on baseline projection for active skill players when key teammates are Out
    if market in ("rec_yds", "receptions") and fv["vacated_team_tgt_share"] >= 0.12:
        fv["baseline_proj"] *= float(1.0 + 0.35 * fv["vacated_team_tgt_share"])
    elif market in ("rush_yds", "rush_att") and pos_grp == "RB" and fv["vacated_team_carry_share"] >= 0.15:
        fv["baseline_proj"] *= float(1.0 + 0.30 * fv["vacated_team_carry_share"])

    return fv


def _evaluate_w11_doinkalytics_fg_made(w11_df: pd.DataFrame, v3_tables: Dict[str, Any]) -> Dict[str, Any]:
    """Evaluates Doinkalytics (BK-17) strictly OOS on Week 11 Pinnacle `fg_made` props (zero blanket bans)."""
    fg_df = w11_df[
        (w11_df["source_board"] == "CYCLE17_1_PROPS")
        & (w11_df["market"].str.lower() == "fg_made")
        & (w11_df["would_have_outcome"].isin(["WON", "LOST", "PUSH"]))
    ].copy()
    if len(fg_df) == 0:
        return {"n": 0, "wins": 0, "losses": 0, "win_pct": 0.0, "net_units_vig": 0.0, "brier": 0.25}

    rz = v3_tables["rz_drives"]
    rz_sub = rz[rz["week"] < 11]
    rz_rate_map: Dict[str, float] = {}
    for tm, g in rz_sub.groupby("posteam"):
        rate = float(g["rz_tds"].sum()) / max(1.0, float(g["rz_plays"].sum()) / 3.2)
        rz_rate_map[str(tm)] = float(np.clip(rate, 0.40, 0.72))

    wins = losses = 0
    pnl = 0.0
    brier_list = []
    for _, r in fg_df.iterrows():
        tm = _norm_team(r["team"])
        line = float(r["line"])
        actual = float(r["actual_value"])
        lean_tok = str(r["lean_or_selection"]).strip().split()
        lean = lean_tok[0].upper() if lean_tok else "OVER"
        fair_raw = float(r["fair_prob"])
        fair_over = fair_raw if lean == "OVER" else (1.0 - fair_raw)
        wx = v3_tables["game_wx_map"].get((11, tm), {"wind": 6.0, "temp": 62.0, "is_dome": False, "is_grass": True, "imp_pts": 22.0})
        dk = doinkalytics_expected_fg_made(
            team_implied_pts=wx["imp_pts"],
            team_rz_td_rate=rz_rate_map.get(tm, 0.57),
            wind_mph=wx["wind"],
            temp_f=wx["temp"],
            is_dome=wx["is_dome"],
            is_grass=wx["is_grass"],
        )
        p_raw_over = negbin_over_prob(dk["expected_fg_made"], line, dispersion_alpha=0.10)
        p_post_over = float(market_anchored_logodds_shrink(p_raw_over, fair_over, trust_weight=0.25)["p_post"])
        side = "OVER" if p_post_over >= fair_over else "UNDER"
        p_side = p_post_over if side == "OVER" else (1.0 - p_post_over)
        fair_side = fair_over if side == "OVER" else (1.0 - fair_over)
        if actual == line:
            continue
        won = (side == "OVER" and actual > line) or (side == "UNDER" and actual < line)
        wins += int(won)
        losses += int(not won)
        brier_list.append((p_side - (1.0 if won else 0.0)) ** 2)
        p_vig = min(0.92, fair_side * 1.045)
        b = max(0.10, (1.0 / p_vig) - 1.0)
        pnl += b if won else -1.0

    n = wins + losses
    return {
        "n": n,
        "wins": wins,
        "losses": losses,
        "win_pct": round(100.0 * wins / max(1, n), 2),
        "net_units_vig": round(pnl, 2),
        "roi_pct": round(100.0 * pnl / max(1, n), 2),
        "brier": round(float(np.mean(brier_list)), 5) if brier_list else 0.25,
    }


def evaluate_prop_alpha_v3_oos() -> Dict[str, Any]:
    os.environ["OMP_NUM_THREADS"] = "1"
    bundle = load_enriched_2026_panel()
    sp = bundle["sp"]
    priors_2025 = bundle["priors_2025"]
    v3_tables = _load_pbp_micro_and_vacancy_tables(sp)

    week_caches_v2 = {wk: _build_causal_caches_for_week(bundle, wk) for wk in range(4, 12)}
    week_caches_v3 = {wk: _build_v3_micro_cache_for_week(sp, v3_tables, wk) for wk in range(4, 12)}

    w11_df = pd.read_csv(WEEK11_BOARD_CSV)
    fg_doink_res = _evaluate_w11_doinkalytics_fg_made(w11_df, v3_tables)

    w11_props = w11_df[
        (w11_df["source_board"] == "CYCLE17_1_PROPS")
        & (w11_df["would_have_outcome"].isin(["WON", "LOST", "PUSH"]))
    ].copy()

    parsed_w11 = []
    for _, row in w11_props.iterrows():
        mkt = str(row.get("market", "") or "").strip().lower()
        if mkt not in MARKET_TO_STAT_COL:
            continue
        player = str(row.get("entity_or_player", "") or "").strip()
        lean_tok = str(row.get("lean_or_selection", "") or "").strip().split()
        lean = lean_tok[0].upper() if lean_tok else "OVER"
        if lean not in ("OVER", "UNDER"):
            lean = "OVER"
        try:
            line = float(row["line"])
            actual = float(row["actual_value"])
            if not (math.isfinite(line) and math.isfinite(actual)):
                continue
        except Exception:
            continue
        fair_raw = float(row.get("fair_prob", 0.50)) if pd.notna(row.get("fair_prob")) else 0.50
        fair_over = fair_raw if lean == "OVER" else (1.0 - fair_raw)
        c17_proj = float(row.get("model_mean", line)) if pd.notna(row.get("model_mean")) else line
        teams = [_norm_team(x) for x in str(row.get("matchup", "") or "").split("@")]
        away_t, home_t = (teams[0], teams[1]) if len(teams) == 2 else ("", "")
        nk = _norm_name(player)
        tm = _norm_team(row.get("team", ""))
        if not tm:
            ph = sp[sp["name_key"] == nk]
            if len(ph) == 0:
                continue
            tm = str(ph.iloc[-1]["team"])
        opp = home_t if tm == away_t else (away_t if tm == home_t else "")
        parsed_w11.append({
            "player": player, "name_key": nk, "team": tm, "opp": opp,
            "market": mkt, "line": line, "actual": actual,
            "fair_over": float(np.clip(fair_over, 0.05, 0.95)),
            "c17_proj": c17_proj, "c17_outcome": str(row.get("would_have_outcome", "")),
        })
    w11_parsed_df = pd.DataFrame(parsed_w11)

    mw_summary: Dict[str, Any] = {}
    w11_scored_rows: List[Dict[str, Any]] = []
    market_w11_summary: Dict[str, Any] = {}

    for market, stat_col in MARKET_TO_STAT_COL.items():
        pos_filter = (
            ("QB",) if market in ("pass_yds", "pass_att", "pass_comp", "pass_tds", "ints")
            else ("RB", "QB") if market in ("rush_yds", "rush_att")
            else ("WR", "TE", "RB")
        )
        rows_tr = []
        for wk in range(4, 11):
            c2 = week_caches_v2[wk]
            c3 = week_caches_v3[wk]
            sp_wk = sp[(sp["week"] == wk) & (sp["pos_grp"].isin(pos_filter))]
            for _, pr in sp_wk.iterrows():
                nk = str(pr["name_key"])
                tm = str(pr["team"])
                opp = str(pr["opponent_team"])
                pos_g = str(pr["pos_grp"])
                fv2 = build_v2_feature_vector(c2, priors_2025, nk, tm, opp, wk, market)
                if fv2 is None:
                    continue
                if market in ("rec_yds", "receptions") and fv2["eb_prior_mean"] < 1.2:
                    continue
                if market in ("rush_yds", "rush_att") and fv2["eb_prior_mean"] < 2.0:
                    continue
                if market in ("pass_yds", "pass_att", "pass_comp") and fv2["eb_prior_mean"] < 6.0:
                    continue
                fv3 = _enrich_v3_features(fv2, c3, v3_tables, nk, tm, opp, wk, market, pos_g)
                actual = float(pr[stat_col])
                rows_tr.append({"week": wk, "name_key": nk, "team": tm, "actual": actual, "y_over_prior": 1.0 if actual > fv3["eb_prior_mean"] else 0.0, **fv3})

        df_tr = pd.DataFrame(rows_tr)
        if len(df_tr) < 40:
            continue

        # Multi-week OOF (Weeks 6..10) + Walsh & Joshi (2024) Calibration-Optimal Ensemble Learning (BK-19)
        oof_lr_l, oof_gb_l, oof_y_l = [], [], []
        mw_naive_err, mw_v3_err = [], []
        for val_wk in range(6, 11):
            st_ = df_tr[df_tr["week"] < val_wk]
            sv_ = df_tr[df_tr["week"] == val_wk].copy()
            if len(st_) < 30 or len(sv_) < 5:
                continue
            Xtr = st_[STAR_INVARIANT_V3_FEATURES].to_numpy(dtype=np.float64)
            Xva = sv_[STAR_INVARIANT_V3_FEATURES].to_numpy(dtype=np.float64)
            y_cls_tr = st_["y_over_prior"].to_numpy(dtype=np.float64)

            sc_ = StandardScaler()
            Xtr_s = sc_.fit_transform(Xtr)
            Xva_s = sc_.transform(Xva)

            reg = Ridge(alpha=75.0).fit(Xtr_s, (st_["actual"] - st_["baseline_proj"]).to_numpy())
            sv_["mu_raw"] = np.maximum(0.05, sv_["baseline_proj"].to_numpy() + 0.48 * reg.predict(Xva_s))
            sv_ = _apply_llp_team_volume_conservation(sv_, market, "mu_raw", "mu_conserved")

            lr = LogisticRegression(C=0.10, max_iter=300).fit(Xtr_s, y_cls_tr)
            gb = LGBMClassifier(
                n_estimators=45, learning_rate=0.04, max_depth=3, num_leaves=6,
                min_child_samples=max(12, len(st_) // 18), subsample=0.8, colsample_bytree=0.70,
                reg_lambda=12.0, random_state=42, n_jobs=1, verbose=-1,
            ).fit(Xtr, y_cls_tr)

            oof_lr_l.extend(lr.predict_proba(Xva_s)[:, 1].tolist())
            oof_gb_l.extend(gb.predict_proba(Xva)[:, 1].tolist())
            oof_y_l.extend(sv_["y_over_prior"].to_numpy().tolist())

            act_va = sv_["actual"].to_numpy(dtype=np.float64)
            mw_naive_err.extend(np.abs(sv_["w_mean_26"].to_numpy() - act_va).tolist())
            mw_v3_err.extend(np.abs(sv_["mu_conserved"].to_numpy() - act_va).tolist())

        # Walsh & Joshi (2024) OOF Brier-minimizing stacking weights & temperature
        if len(oof_y_l) >= 20:
            wj = walsh_joshi_calibration_optimal_blend(
                [np.array(oof_lr_l), np.array(oof_gb_l)],
                np.array(oof_y_l),
                l2_uniform=0.03,
            )
            base_brier = float(np.mean((np.mean(oof_y_l) - np.array(oof_y_l)) ** 2))
            bss = (base_brier - wj["oof_brier"]) / max(1e-6, base_brier)
            learned_trust = float(np.clip(0.22 + 1.8 * max(0.0, bss), 0.18, 0.42))
        else:
            wj = {"weights": [0.55, 0.45], "temperature": 1.0, "oof_brier": 0.25}
            base_brier, bss, learned_trust = 0.25, 0.0, 0.22

        mw_summary[market] = {
            "n_oof_w6_w10": len(mw_v3_err),
            "mae_naive": round(float(np.mean(mw_naive_err)), 3) if mw_naive_err else 0.0,
            "mae_v3_conserved": round(float(np.mean(mw_v3_err)), 3) if mw_v3_err else 0.0,
            "wj_weights": wj["weights"],
            "wj_temp": wj["temperature"],
            "oof_brier": wj["oof_brier"],
            "base_brier": round(base_brier, 5),
            "learned_trust": round(learned_trust, 4),
        }

        # Fit final causal Weeks 4-10 models -> score Week 11 Pinnacle OOS
        X_all = df_tr[STAR_INVARIANT_V3_FEATURES].to_numpy(dtype=np.float64)
        sc_all = StandardScaler()
        X_all_s = sc_all.fit_transform(X_all)
        reg_all = Ridge(alpha=75.0).fit(X_all_s, (df_tr["actual"] - df_tr["baseline_proj"]).to_numpy())
        lr_all = LogisticRegression(C=0.10, max_iter=300).fit(X_all_s, df_tr["y_over_prior"].to_numpy())
        gb_all = LGBMClassifier(
            n_estimators=55, learning_rate=0.04, max_depth=3, num_leaves=6,
            min_child_samples=max(12, len(df_tr) // 18), subsample=0.8, colsample_bytree=0.70,
            reg_lambda=12.0, random_state=42, n_jobs=1, verbose=-1,
        ).fit(X_all, df_tr["y_over_prior"].to_numpy())
        base_over = float(np.clip(df_tr["y_over_prior"].mean(), 0.35, 0.65))

        w11_mkt = w11_parsed_df[w11_parsed_df["market"] == market].copy()
        if len(w11_mkt) == 0:
            continue

        c2_11, c3_11 = week_caches_v2[11], week_caches_v3[11]
        feat_rows = []
        for _, pr in w11_mkt.iterrows():
            fv2 = build_v2_feature_vector(c2_11, priors_2025, pr["name_key"], pr["team"], pr["opp"], 11, market)
            if fv2 is None:
                continue
            pos_g = c2_11["player"].get(pr["name_key"], {}).get("pos_grp", "WR")
            fv3 = _enrich_v3_features(fv2, c3_11, v3_tables, pr["name_key"], pr["team"], pr["opp"], 11, market, pos_g)
            feat_rows.append({**pr.to_dict(), **fv3})
        if not feat_rows:
            continue

        w11_f = pd.DataFrame(feat_rows)
        X11 = w11_f[STAR_INVARIANT_V3_FEATURES].to_numpy(dtype=np.float64)
        X11_s = sc_all.transform(X11)
        w11_f["mu_raw"] = np.maximum(0.05, w11_f["baseline_proj"].to_numpy() + 0.48 * reg_all.predict(X11_s))
        w11_f = _apply_llp_team_volume_conservation(w11_f, market, "mu_raw", "mu_conserved")

        p_cls_11 = apply_walsh_joshi_blend(
            [lr_all.predict_proba(X11_s)[:, 1], gb_all.predict_proba(X11)[:, 1]],
            wj["weights"],
            wj["temperature"],
        )

        c17_w = c17_l = v3_w = v3_l = 0
        mae_c17_l, mae_v3_l = [], []
        for idx_i, (_, r) in enumerate(w11_f.iterrows()):
            line = float(r["line"])
            actual = float(r["actual"])
            fair_over = float(r["fair_over"])
            mu_cons = float(r["mu_conserved"])
            eff_std = float(r["eff_std"])
            gp = int(r["healthy_gp"])
            mu_anc = float(market_anchored_mean_blend(mu_cons, line, model_precision_weight=learned_trust)["mu_post"])

            p_ctx = float(p_cls_11[idx_i])
            ctx_delta = math.log(p_ctx / (1.0 - p_ctx)) - math.log(base_over / (1.0 - base_over))
            p_pmf_over = _discrete_or_heavy_tail_over_prob(market, mu_anc, line, eff_std)
            pmf_delta = math.log(p_pmf_over / (1.0 - p_pmf_over)) - math.log(fair_over / (1.0 - fair_over))

            tot_delta = float(np.clip(0.75 * ctx_delta + 0.25 * np.clip(pmf_delta, -0.35, 0.35), -0.60, 0.60))
            p_raw_over = 1.0 / (1.0 + math.exp(-(math.log(fair_over / (1.0 - fair_over)) + tot_delta)))
            p_post_over = float(market_anchored_logodds_shrink(p_raw_over, fair_over, trust_weight=learned_trust)["p_post"])

            side = "OVER" if p_post_over >= fair_over else "UNDER"
            p_side = p_post_over if side == "OVER" else (1.0 - p_post_over)
            fair_side = fair_over if side == "OVER" else (1.0 - fair_over)
            edge = p_side - fair_side

            if actual == line:
                outcome = "PUSH"
            elif (side == "OVER" and actual > line) or (side == "UNDER" and actual < line):
                outcome = "WON"
                v3_w += 1
            else:
                outcome = "LOST"
                v3_l += 1

            if r["c17_outcome"] == "WON":
                c17_w += 1
            elif r["c17_outcome"] == "LOST":
                c17_l += 1
            mae_c17_l.append(abs(float(r["c17_proj"]) - actual))
            mae_v3_l.append(abs(mu_anc - actual))

            w11_scored_rows.append({
                "player": r["player"], "team": r["team"], "market": market,
                "side": side, "p_side": round(p_side, 4), "fair_side": round(fair_side, 4),
                "edge": round(edge, 4), "outcome": outcome,
            })

        market_w11_summary[market] = {
            "n_matched": len(mae_v3_l),
            "mae_c17": round(float(np.mean(mae_c17_l)), 3),
            "mae_v3_anc": round(float(np.mean(mae_v3_l)), 3),
            "c17_wl": f"{c17_w}-{c17_l}",
            "c17_pct": round(100.0 * c17_w / max(1, c17_w + c17_l), 2),
            "v3_wl": f"{v3_w}-{v3_l}",
            "v3_pct": round(100.0 * v3_w / max(1, v3_w + v3_l), 2),
        }

    sdf = pd.DataFrame(w11_scored_rows)
    graded = sdf[sdf["outcome"].isin(["WON", "LOST"])].copy()

    def _wl(sub: pd.DataFrame) -> Dict[str, Any]:
        if len(sub) == 0:
            return {"n": 0, "wins": 0, "losses": 0, "win_pct": 0.0, "net_units_vig": 0.0, "roi_pct": 0.0}
        w = int((sub["outcome"] == "WON").sum())
        l = int((sub["outcome"] == "LOST").sum())
        pnl = 0.0
        for _, row_s in sub.iterrows():
            fp = float(np.clip(row_s["fair_side"], 0.15, 0.85))
            p_vig = min(0.92, fp * 1.045)
            b = max(0.10, (1.0 / p_vig) - 1.0)
            pnl += b if row_s["outcome"] == "WON" else -1.0
        return {
            "n": w + l, "wins": w, "losses": l,
            "win_pct": round(100.0 * w / max(1, w + l), 2),
            "net_units_vig": round(pnl, 2),
            "roi_pct": round(100.0 * pnl / max(1, w + l), 2),
        }

    tiers = {
        label: _wl(graded[(graded["p_side"] >= lo) & (graded["p_side"] < hi)])
        for label, lo, hi in [("<45%", 0.0, 0.45), ("45_52%", 0.45, 0.52), ("52_58%", 0.52, 0.58), ("58%+", 0.58, 1.01)]
    }
    tier_52plus = _wl(graded[graded["p_side"] >= 0.52])
    y_bin = (graded["outcome"] == "WON").astype(float).to_numpy()
    p_bin = graded["p_side"].to_numpy(dtype=np.float64)
    brier_v3 = float(np.mean((p_bin - y_bin) ** 2)) if len(y_bin) else 0.25

    return {
        "schema": "gse.prop_alpha_v3_pbp_vacancy_calibrated.v3",
        "multiweek_w6_w10_markets_improved": f"{sum(1 for v in mw_summary.values() if v['mae_v3_conserved'] < v['mae_naive'])}/{len(mw_summary)}",
        "multiweek_by_market": mw_summary,
        "w11_doinkalytics_fg_made": fg_doink_res,
        "w11_brier_v3": round(brier_v3, 5),
        "w11_full_board_v3": _wl(graded),
        "w11_52plus_combined": tier_52plus,
        "w11_tiers": tiers,
        "w11_by_market": market_w11_summary,
    }


if __name__ == "__main__":
    res = evaluate_prop_alpha_v3_oos()
    print(json.dumps({
        "multiweek_markets_improved": res["multiweek_w6_w10_markets_improved"],
        "w11_brier_v3": res["w11_brier_v3"],
        "w11_full_board_v3": res["w11_full_board_v3"],
        "w11_52plus_combined": res["w11_52plus_combined"],
        "w11_tiers": res["w11_tiers"],
        "w11_doinkalytics_fg_made": res["w11_doinkalytics_fg_made"],
    }, indent=2))
    print("\n--- W11 OOS BY MARKET (C17 vs V3) ---")
    for m, d in sorted(res["w11_by_market"].items()):
        print(f"{m:11s} | n={d['n_matched']:3d} | C17:{d['c17_wl']:7s} ({d['c17_pct']:5.1f}%) -> V3:{d['v3_wl']:7s} ({d['v3_pct']:5.1f}%) | MAE C17:{d['mae_c17']:6.3f} -> V3:{d['mae_v3_anc']:6.3f}")
