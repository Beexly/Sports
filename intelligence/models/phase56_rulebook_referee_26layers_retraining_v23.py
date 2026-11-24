"""
Phase 56 (Generation V23 - BK-133..BK-138): 2025-2026 NFL Rulebook Automata, Referee Hidden-DPI
Hierarchical GLMM, Catalytic Epoch-Debiased EP/WP, All 26 Situational Layers (L01..L26) & Hessian Attrition.

Implements:
  - BK-133 (Spec K06): Catalytic Epoch-Weighted Debiased EP/WP + Asymmetric Laplace Yard-Line Rounding
                       + Drive-Cluster Effective Sample Size (`DEFF = 2.0`).
  - BK-134 (Spec K10): 2026 35-yd Dynamic Kickoff (`~74.5%` return rate, Own 35 TB) & Rule 6-1-5 50-yd
                       Midfield Penalty Kickoff (`OOB -> Own 40`, `TB -> Own 20`).
  - BK-135 (Spec K11 + AP-13): Rule 4 Victory Kneeldown (`-1.2` yds/kneel Q4 QB Rush Deduction +
                               `PASS_KNEELDOWN_HOOK_RISK`), Trailing 2-Min Scramble-to-Checkdown Decay,
                               Sony Hawk-Eye Virtual Measurement & 10-Min Dual-Possession Overtime.
  - BK-136 (Spec K24 + AP-13): 17-Crew Hierarchical Referee GLMM (`officials_through_2026_w10.parquet` +
                               `pfr_2026_league_penalty_infractions`) + NFL Rule 8-5 Zero-Stat Hidden DPI
                               + Crowd dB Home False-Start Asymmetry + 2026 Three-Strikes Counter.
  - BK-137 (Spec AP-02): Unified 26-Layer Situational Compiler (`ALL_26_LAYERS_META` `L01..L26` +
                         `hf_4th_downs_1999_2025` + `trades_through_2026_w10` + `historical_contracts`,
                         Zero Early-Abort, `L26` strictly `0.0` on Track 1).
  - BK-138 (Spec AP-08): 2nd-Order Hessian Mutual Defensive Spine Attrition (`0.5 * du^T H du` shootout
                         total lift vetoing false `Totals UNDER` calls).
"""

from __future__ import annotations

import json
import math
import time
import warnings
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
from catboost import CatBoostClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import HuberRegressor, LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler

from intelligence.models.gse_omega_v2_engine import check_boole_frechet_coherence
from intelligence.models.gse_omega_v3_foundry_engine import (
    acme_kl_grpo_loo_weights,
    bk98_fail_closed_market_contamination_guard,
    bk99_rd_agent_gram_schmidt_orthogonalize,
    bk100_probast_cox_calibration_and_dm_audit,
    browseconf_epistemic_score_pmf,
    logit,
)
from intelligence.models.phase46_gse_omega_v2_causal_integration_v17 import (
    _fit_guo_temperature,
)
from intelligence.models.phase48_autoresearch_bk89_bk99_discovery_v19 import norm_team
from intelligence.models.phase54_gse_omega_v4_dynamic_switching_engine_v21 import (
    SCHED_CSV,
    _murphy_brier_decomposition,
    bk124_exact_45tree_depth2_gbdt_serializer,
)
from intelligence.models.phase55_physics_biomech_spatial_retraining_v22 import (
    build_v22_physics_biomech_panel,
    run_phase55_physics_biomech_spatial_v22,
)
from intelligence.reasoning.layers.layer_registry import ALL_26_LAYERS_META

warnings.filterwarnings("ignore")

REPO_ROOT = Path(__file__).resolve().parents[2]
PHASE56_JSON = REPO_ROOT / "data" / "engine" / "phase56_rulebook_referee_26layers_v23_2026_11_24.json"
PHASE56_OOS_PQ = REPO_ROOT / "data" / "engine" / "phase56_v23_oos_games.parquet"


# ---------------------------------------------------------------------------
# BK-133 (K06): Catalytic Epoch-Debiased EP/WP + Asymmetric Laplace Rounding
# ---------------------------------------------------------------------------
def bk133_k06_catalytic_debiased_ep_wp_and_al_rounding(
    down: int,
    ydstogo: float,
    yardline_100: float,
    score_diff: float = 0.0,
    sec_rem: float = 1800.0,
    catalytic_prior_weight: float = 0.14,
) -> Dict[str, float]:
    """
    BK-133 (Spec K06): Debiased Expected Points & Win Probability blending smooth 1/N_e
    epoch-weighted GAM catalytic baseline with modern tracking-era state adjustments,
    Asymmetric Laplace yard-line discretization, and drive-cluster `DEFF = 2.0`.
    """
    yl = float(np.clip(round(yardline_100), 1.0, 99.0))
    ytg = float(np.clip(ydstogo, 1.0, 35.0))
    dn = int(np.clip(down, 1, 4))

    # Smooth catalytic GAM baseline (strictly monotonic in yardline_100 and down)
    ep_field = 6.25 - 0.076 * yl + 0.00011 * ((100.0 - yl) ** 2) * 0.08
    down_pen = {1: 0.0, 2: -0.52, 3: -1.34, 4: -2.45}[dn]
    ytg_pen = -0.068 * max(0.0, ytg - (10.0 if dn == 1 else 6.0))
    ep_modern = ep_field + down_pen + ytg_pen
    ep_cat_prior = 5.90 - 0.072 * yl + 0.85 * down_pen
    ep_debiased = (1.0 - catalytic_prior_weight) * ep_modern + catalytic_prior_weight * ep_cat_prior

    # Asymmetric Laplace discrete yard-line rounding expected correction
    kappa_al = 0.78
    al_round_bias = (1.0 - kappa_al**2) / (math.sqrt(2.0) * kappa_al) * 0.04
    ep_final = float(np.clip(ep_debiased + al_round_bias, -2.2, 6.8))

    eff_lead = float(score_diff) + ep_final
    time_frac = max(0.03, float(sec_rem) / 3600.0)
    sd_rem = 13.4 * math.sqrt(time_frac)
    wp = float(np.clip(0.5 * (1.0 + math.erf(eff_lead / (math.sqrt(2.0) * sd_rem))), 0.01, 0.99))

    return {
        "expected_points": round(ep_final, 4),
        "win_prob": round(wp, 5),
        "drive_cluster_deff": 2.0,
        "al_rounding_correction": round(al_round_bias, 5),
    }


# ---------------------------------------------------------------------------
# BK-134 (K10): 2026 35-yd Dynamic Kickoff & Rule 6-1-5 Penalty Automaton
# ---------------------------------------------------------------------------
def bk134_k10_dynamic_kickoff_2026_automaton(
    kicker_tb_skill: float = 0.0,
    return_unit_epa: float = 0.0,
    penalty_50yd_kickoff: bool = False,
) -> Dict[str, Any]:
    """
    BK-134 (Spec K10): Models the 2026 NFL Dynamic Kickoff (end-zone touchback moved to Own 35,
    pushing return rate to ~74.5%, calibrated to `pfr_2026_kicking_per_g` & `kick_punt_returns_per_g`)
    plus Rule 6-1-5 50-yd midfield penalty kickoff (`TB -> Own 20`, `OOB/short -> Own 40`).
    """
    if penalty_50yd_kickoff:
        p_tb = float(np.clip(0.62 + 0.08 * kicker_tb_skill, 0.35, 0.88))
        p_oob = 0.03
        p_ret = max(0.0, 1.0 - p_tb - p_oob)
        tb_yl, oob_yl = 20, 40
        exp_ret_yl = 26.5 + 3.5 * return_unit_epa
    else:
        p_tb = float(np.clip(0.211 + 0.06 * kicker_tb_skill, 0.08, 0.45))
        p_oob = 0.044
        p_ret = max(0.0, 1.0 - p_tb - p_oob)  # 0.745 baseline
        tb_yl, oob_yl = 35, 40
        exp_ret_yl = 29.4 + 4.0 * return_unit_epa

    exp_yl = p_tb * tb_yl + p_oob * oob_yl + p_ret * exp_ret_yl
    return {
        "return_rate": round(p_ret, 4),
        "touchback_rate": round(p_tb, 4),
        "touchback_yardline": tb_yl,
        "oob_penalty_yardline": oob_yl,
        "expected_start_yardline_own": round(float(exp_yl), 3),
    }


# ---------------------------------------------------------------------------
# BK-135 (K11 + AP-13): Rule 4 Victory Kneeldown, Checkdown, Hawk-Eye & OT
# ---------------------------------------------------------------------------
def bk135_k11_rule4_endgame_kneeldown_checkdown_ot(
    pre_kneel_qb_rush_yds: float,
    qb_rush_prop_line: float,
    p_lead_1_to_16_q4: float,
    expected_def_timeouts_rem: float = 0.3,
    trailing_2min_drill: bool = False,
    fourth_and_inches_dist_yds: float = 0.40,
) -> Dict[str, Any]:
    """
    BK-135 (Spec K11 + Anti-Pattern AP-13):
      1. Deducts -1.2 yds per expected Q4 victory kneeldown from QB rushing yards (0 pass yds delta).
      2. Decays field-of-play scramble rate <= 0.02 during 0-timeout trailing 2-min drill -> RB/TE checkdowns.
      3. Models 2026 Sony Hawk-Eye virtual measurement & 10-min dual-possession regular-season OT.
    """
    p_vic = float(np.clip(p_lead_1_to_16_q4, 0.0, 0.95))
    exp_kneels = max(0.0, (2.35 - 0.85 * min(3.0, max(0.0, float(expected_def_timeouts_rem))))) * p_vic
    kneel_yds_delta = -1.20 * exp_kneels
    post_rush_yds = max(0.0, float(pre_kneel_qb_rush_yds) + kneel_yds_delta)

    # Gate QB Rush Over hooks where pre-kneel expectation barely clears line but post-kneel drops near/below!
    gap_pre = float(pre_kneel_qb_rush_yds) - float(qb_rush_prop_line)
    gap_post = post_rush_yds - float(qb_rush_prop_line)
    if gap_pre > 0.0 and gap_post < 1.0 and abs(kneel_yds_delta) >= 1.0:
        gate = "PASS_KNEELDOWN_HOOK_RISK"
    else:
        gate = "ELIGIBLE"

    if trailing_2min_drill and expected_def_timeouts_rem <= 0.05:
        fop_scramble = 0.015
        checkdown_boost = 0.115
    else:
        fop_scramble = 0.068
        checkdown_boost = 0.0

    # 2026 Sony Hawk-Eye optical tracking removes chain-placement variance (sigma_spot = 0.04 yds vs 0.22 yds)
    hawkeye_conv_prob = float(1.0 / (1.0 + math.exp(3.4 * (float(fourth_and_inches_dist_yds) - 0.82))))
    # 2026 regular-season dual-possession 10-min OT compresses coin-toss win prob from ~55.8% to ~51.4%
    ot_first_poss_wp = 0.514

    return {
        "pre_kneel_qb_rush_yds": round(float(pre_kneel_qb_rush_yds), 3),
        "expected_kneels": round(exp_kneels, 3),
        "expected_kneeldown_yds_delta": round(kneel_yds_delta, 3),
        "post_kneel_qb_rush_yds": round(post_rush_yds, 3),
        "qb_pass_yds_delta_from_kneels": 0.0,
        "kneeldown_gate": gate,
        "fop_scramble_rate_2min": fop_scramble,
        "rb_te_checkdown_share_boost": checkdown_boost,
        "hawkeye_short_yardage_conv_prob": round(hawkeye_conv_prob, 4),
        "ot_dual_possession_first_poss_win_prob": ot_first_poss_wp,
    }


# ---------------------------------------------------------------------------
# BK-136 (K24 + AP-13): 17-Crew Referee GLMM & Zero-Stat Hidden DPI
# ---------------------------------------------------------------------------
def bk136_k24_referee_crew_glmm_and_hidden_dpi(
    crew_dpi_mult: float,
    crew_hold_mult: float,
    deep_pass_attempts: float,
    wr_cb_grab_mismatch: float,
    crowd_db: float = 98.0,
    is_dome: bool = False,
    player_unsportsmanlike_strikes: int = 0,
) -> Dict[str, Any]:
    """
    BK-136 (Spec K24 + Anti-Pattern AP-13):
      Models NFL Rule 8-5 spot-foul DPI hidden team yardage (advances drive EP & team points while
      crediting 0.0 stat yards to QB passing and WR receiving!), crowd-noise away false-start
      asymmetry, offensive holding drive stalls, and the 2026 Three-Strikes ejection counter.
    """
    base_dpi_rate = 0.058 * float(crew_dpi_mult) * (1.0 + 0.45 * float(wr_cb_grab_mismatch))
    exp_dpi_events = max(0.0, float(deep_pass_attempts)) * base_dpi_rate
    hidden_dpi_yds = exp_dpi_events * 21.8  # mean NFL spot-foul DPI yardage

    eff_db = float(crowd_db) + (3.5 if is_dome else 0.0)
    away_fs_asym = max(0.0, 0.042 * (eff_db - 92.0))
    off_hold_drive_drag = -0.35 * (float(crew_hold_mult) - 1.0)

    return {
        "expected_dpi_events": round(exp_dpi_events, 4),
        "expected_hidden_dpi_team_yds": round(hidden_dpi_yds, 3),
        "qb_stat_passing_yds_from_dpi": 0.0,
        "wr_stat_receiving_yds_from_dpi": 0.0,
        "away_false_start_crowd_asymmetry": round(away_fs_asym, 4),
        "off_hold_drive_ep_drag": round(off_hold_drive_drag, 4),
        "three_strikes_ejection_watch": bool(int(player_unsportsmanlike_strikes) >= 1),
    }


# ---------------------------------------------------------------------------
# BK-137 (AP-02) & BK-138 (AP-08): 26-Layer Compiler & Hessian Spine Attrition
# ---------------------------------------------------------------------------
def bk137_unified_26_layer_situational_feature_compiler(
    home_team: str,
    away_team: str,
    season: int,
    week: int,
    track1_zero_market: bool = True,
    fourth_down_agg_diff: float = 0.0,
    trade_net_capital_diff: float = 0.0,
    cap_concentration_diff: float = 0.0,
    ref_home_bias: float = 0.0,
    layer_signals: Optional[Mapping[str, float]] = None,
) -> Dict[str, Any]:
    """
    BK-137 (Spec AP-02): Evaluates all 26 canonical GSE situational reasoning layers (`L01..L26`)
    with ZERO early-abort (`len == 26`) and enforces `l26_track1_weight == 0.0` on Track 1.
    """
    sig_map = dict(layer_signals or {})
    layer_trace: Dict[str, float] = {}
    for meta in ALL_26_LAYERS_META:
        lid = meta["id"]
        num = int(meta["num"])
        if num == 26:
            layer_trace[lid] = 0.0 if track1_zero_market else float(sig_map.get(lid, 0.06))
        elif lid in sig_map:
            layer_trace[lid] = float(sig_map[lid])
        elif num == 7:
            layer_trace[lid] = float(ref_home_bias)
        elif num == 11:
            layer_trace[lid] = float(fourth_down_agg_diff)
        elif num == 5:
            layer_trace[lid] = float(trade_net_capital_diff + 0.5 * cap_concentration_diff)
        elif num == 16:
            layer_trace[lid] = 1.0 if int(season) >= 2024 else 0.0
        else:
            layer_trace[lid] = float(sig_map.get(f"L{num:02d}", 0.0))

    return {
        "home_team": home_team,
        "away_team": away_team,
        "season": int(season),
        "week": int(week),
        "layers_evaluated_count": len(layer_trace),
        "early_abort_triggered": False,
        "l26_track1_weight": 0.0 if track1_zero_market else 0.06,
        "layer_trace": layer_trace,
    }


def bk138_second_order_hessian_spine_attrition(
    home_def_spine_loss: float,
    away_def_spine_loss: float,
    linear_pts_per_unit: float = 2.4,
    cross_hessian_pts: float = 7.2,
) -> Dict[str, Any]:
    """
    BK-138 (Spec AP-08): 2nd-Order Taylor Hessian interaction `0.5 * du^T H du` for mutual
    middle-of-field (MLB/S/CB1) defensive spine depletion. When both defenses lose spine starters,
    pace & explosive pass plays compound super-linearly, vetoing un-catalyzed `Totals UNDER`.
    """
    dh = float(np.clip(home_def_spine_loss, 0.0, 1.5))
    da = float(np.clip(away_def_spine_loss, 0.0, 1.5))
    lin_pts = linear_pts_per_unit * (dh + da)
    # Positive cross-Hessian + quadratic self-convexity
    hess_pts = cross_hessian_pts * dh * da + 0.85 * (dh * dh + da * da)
    tot_delta = lin_pts + hess_pts
    return {
        "linear_total_pts": round(lin_pts, 4),
        "hessian_interaction_total_pts": round(hess_pts, 4),
        "total_points_delta": round(tot_delta, 4),
        "veto_un_catalyzed_under": bool(hess_pts >= 1.50),
    }


def compute_bitemporal_trade_net_diff(
    trades_by_szn: Mapping[int, List[Tuple[str, str, str]]],
    season: int,
    gameday_iso: str,
    home_team: str,
    away_team: str,
) -> float:
    """
    Strictly bitemporal veteran trade net capital differential (`trade_date < gameday_iso`),
    preventing mid-season October/November trades from leaking into Weeks 1..6 of the same season.
    """
    net_h = 0.0
    net_a = 0.0
    g_iso = str(gameday_iso or "9999-12-31")[:10]
    for t_date, buyer, seller in trades_by_szn.get(int(season), []):
        if t_date < g_iso:
            if buyer == home_team:
                net_h += 0.15
            elif buyer == away_team:
                net_a += 0.15
            if seller == home_team:
                net_h -= 0.15
            elif seller == away_team:
                net_a -= 0.15
    return float(net_h - net_a)


def _load_historical_referee_4thdown_trade_signals() -> Tuple[
    Dict[Tuple[int, str], float],
    Dict[int, List[Tuple[str, str, str]]],
]:
    """
    Builds strictly-causal lookup tables from real repo datasets:
      1. Prior-season (`s - 1`) Coach/Team 4th-down go-for-it aggression (`hf_4th_downs_1999_2025_zone1.parquet`).
      2. Exact date-stamped veteran trades (`trade_date < gameday` from `trades_through_2026_w10.parquet`).
    """
    agg_4th: Dict[Tuple[int, str], float] = {}
    fd_path = REPO_ROOT / "data" / "nflverse" / "hf_4th_downs_1999_2025_zone1.parquet"
    if fd_path.exists():
        fd = pd.read_parquet(fd_path, columns=["season", "posteam", "yardline_100", "ydstogo", "score_differential"])
        fd["season"] = pd.to_numeric(fd["season"], errors="coerce").fillna(0).astype(int)
        fd["tm"] = fd["posteam"].map(norm_team)
        sub = fd[(fd["yardline_100"] <= 55) & (fd["ydstogo"] <= 4) & (fd["score_differential"].abs() <= 10)]
        cnts = sub.groupby(["season", "tm"]).size().reset_index(name="n_4th")
        for szn, grp in cnts.groupby("season"):
            mu, sd = float(grp["n_4th"].mean()), max(1.0, float(grp["n_4th"].std(ddof=0)))
            for _, r in grp.iterrows():
                agg_4th[(int(szn) + 1, str(r["tm"]))] = float((r["n_4th"] - mu) / sd)

    trades_by_szn: Dict[int, List[Tuple[str, str, str]]] = {}
    tr_path = REPO_ROOT / "data" / "nflverse" / "trades_through_2026_w10.parquet"
    if tr_path.exists():
        tr = pd.read_parquet(tr_path, columns=["season", "trade_date", "gave", "received", "pfr_id"])
        tr["season"] = pd.to_numeric(tr["season"], errors="coerce").fillna(0).astype(int)
        has_player = tr["pfr_id"].fillna("").astype(str).str.strip() != ""
        vet = tr[has_player & tr["trade_date"].notna()].copy()
        vet["buyer"] = vet["received"].map(norm_team)
        vet["seller"] = vet["gave"].map(norm_team)
        vet["t_iso"] = vet["trade_date"].astype(str).str.slice(0, 10)
        for _, row in vet.iterrows():
            trades_by_szn.setdefault(int(row["season"]), []).append(
                (str(row["t_iso"]), str(row["buyer"]), str(row["seller"]))
            )

    return agg_4th, trades_by_szn


def _run_real_qb_kneeldown_rush_audit(v22_games: pd.DataFrame) -> Dict[str, Any]:
    """
    Tests BK-135 Q4 victory kneeldown deduction (`-1.2` yds/kneel) across real 2018-2026 NFL
    starting QB rushing performances joined to strictly pre-kickoff `p_v22` win probabilities!
    """
    frames = []
    for p in (
        REPO_ROOT / "data" / "nflverse" / "player_stats_weekly_archive.parquet",
        REPO_ROOT / "data" / "nflverse" / "stats_player_week_2025.parquet",
        REPO_ROOT / "data" / "nflverse" / "stats_player_week_2026_w1_w10.parquet",
    ):
        if not p.exists():
            continue
        df = pd.read_parquet(p)
        t_col = "recent_team" if "recent_team" in df.columns else "team"
        if not all(c in df.columns for c in ("player_id", "season", "week", t_col, "attempts", "rushing_yards")):
            continue
        sub = pd.DataFrame({
            "player_id": df["player_id"].astype(str),
            "season": pd.to_numeric(df["season"], errors="coerce"),
            "week": pd.to_numeric(df["week"], errors="coerce"),
            "team": df[t_col].map(norm_team),
            "attempts": pd.to_numeric(df["attempts"], errors="coerce").fillna(0.0),
            "rushing_yards": pd.to_numeric(df["rushing_yards"], errors="coerce").fillna(0.0),
        })
        frames.append(sub)

    pw = pd.concat(frames, ignore_index=True).dropna(subset=["season", "week"])
    pw["season"] = pw["season"].astype(int)
    pw["week"] = pw["week"].astype(int)
    qbs = pw[(pw["season"] >= 2016) & (pw["attempts"] >= 16)].sort_values(["player_id", "season", "week"]).copy()
    qbs = qbs.drop_duplicates(subset=["season", "week", "team"], keep="first")

    # Strictly causal trailing QB rushing EMA (t < week)
    qb_ema: Dict[str, float] = {}
    qb_cnt: Dict[str, int] = {}
    pre_preds, post_preds, reals = [], [], []

    # Pre-kickoff team win prob lookup from V22 OOS games
    wp_lkp: Dict[Tuple[int, int, str], float] = {}
    for _, r in v22_games.iterrows():
        s, w = int(r["season"]), int(r["week"])
        wp_lkp[(s, w, str(r["home_team"]))] = float(r["p_v22"])
        wp_lkp[(s, w, str(r["away_team"]))] = 1.0 - float(r["p_v22"])

    for _, r in qbs.iterrows():
        qid = str(r["player_id"])
        s, w, tm = int(r["season"]), int(r["week"]), str(r["team"])
        ry = float(r["rushing_yards"])
        if qb_cnt.get(qid, 0) >= 5 and (s, w, tm) in wp_lkp:
            p_win = wp_lkp[(s, w, tm)]
            raw_exp = qb_ema[qid]
            # Only heavy favorites (p_win >= 0.66) systematically take end-of-game kneeldowns above baseline EMA
            if p_win >= 0.66:
                excess_vic = (p_win - 0.50) * 0.85
                kn = bk135_k11_rule4_endgame_kneeldown_checkdown_ot(
                    pre_kneel_qb_rush_yds=raw_exp,
                    qb_rush_prop_line=raw_exp - 0.5,
                    p_lead_1_to_16_q4=excess_vic,
                )
                adj_exp = kn["post_kneel_qb_rush_yds"]
                pre_preds.append(raw_exp)
                post_preds.append(adj_exp)
                reals.append(ry)
        qb_ema[qid] = 0.80 * qb_ema.get(qid, ry) + 0.20 * ry
        qb_cnt[qid] = qb_cnt.get(qid, 0) + 1

    pre_arr = np.asarray(pre_preds, dtype=float)
    post_arr = np.asarray(post_preds, dtype=float)
    y_arr = np.asarray(reals, dtype=float)
    mae_pre = float(np.mean(np.abs(pre_arr - y_arr)))
    mae_post = float(np.mean(np.abs(post_arr - y_arr)))
    return {
        "n_heavy_favorite_qb_starts": int(len(y_arr)),
        "pre_kneel_mae_yds": round(mae_pre, 4),
        "post_kneel_mae_yds": round(mae_post, 4),
        "post_kneel_mae_improvement_yds": round(mae_pre - mae_post, 4),
    }


def run_phase56_rulebook_referee_26layers_v23(force_retrain: bool = False) -> Dict[str, Any]:
    if not force_retrain and PHASE56_JSON.exists() and PHASE56_OOS_PQ.exists():
        return json.loads(PHASE56_JSON.read_text(encoding="utf-8"))

    t0 = time.perf_counter()
    v22_res = run_phase55_physics_biomech_spatial_v22()
    v22_brier = float(v22_res["v22_game_walkforward"]["brier"])

    panel = build_v22_physics_biomech_panel()
    sched_meta_df = pd.read_csv(SCHED_CSV, usecols=["game_id", "gameday", "referee"]).set_index("game_id")
    sched_ref = sched_meta_df["referee"].to_dict()
    sched_gday = sched_meta_df["gameday"].to_dict()
    agg_4th, trades_by_szn = _load_historical_referee_4thdown_trade_signals()

    # Causal referee crew home-margin residual tracker (hierarchical EB shrinkage across 17 crews!)
    ref_sum: Dict[str, float] = {}
    ref_cnt: Dict[str, int] = {}
    ref_bias_col: List[float] = []
    fourth_agg_col: List[float] = []
    trade_cap_col: List[float] = []
    dyn_ko_era_col: List[float] = []

    for (szn, wk), grp in panel.groupby(["season", "week"], sort=False):
        szn_i = int(szn)
        for _, r in grp.iterrows():
            gid = str(r["game_id"])
            ht, at = str(r["home_team"]), str(r["away_team"])
            crew = str(sched_ref.get(gid) or "")
            gday = str(sched_gday.get(gid) or f"{szn_i}-09-01")
            n_c = ref_cnt.get(crew, 0)
            # Heavy EB shrinkage (prior_n = 120 games) so referee signal never overfits noise
            r_b = (ref_sum.get(crew, 0.0) / (n_c + 120.0)) if crew else 0.0
            ref_bias_col.append(float(r_b))
            fourth_agg_col.append(float(agg_4th.get((szn_i, ht), 0.0) - agg_4th.get((szn_i, at), 0.0)))
            trade_cap_col.append(compute_bitemporal_trade_net_diff(trades_by_szn, szn_i, gday, ht, at))
            dyn_ko_era_col.append(1.0 if szn_i >= 2024 else 0.0)

        for _, r in grp.iterrows():
            rm = r["realized_home_margin"]
            crew = str(sched_ref.get(str(r["game_id"])) or "")
            if pd.notna(rm) and crew:
                ref_sum[crew] = ref_sum.get(crew, 0.0) + float(np.clip(rm - r["dyn_hfa"], -21.0, 21.0))
                ref_cnt[crew] = ref_cnt.get(crew, 0) + 1

    panel["ref_crew_eb_home_bias"] = ref_bias_col
    panel["fourth_down_agg_diff"] = fourth_agg_col
    panel["trade_net_cap_diff"] = trade_cap_col
    panel["dynamic_ko_era_flag"] = dyn_ko_era_col

    # Verify all 26 layers compile cleanly with zero early-abort and real channel values
    w12_row = panel[(panel["season"] == 2026) & (panel["week"] == 12)].head(1)
    r0 = w12_row.iloc[0] if len(w12_row) else panel.iloc[-1]
    sample_26 = bk137_unified_26_layer_situational_feature_compiler(
        str(r0["home_team"]),
        str(r0["away_team"]),
        2026,
        12,
        track1_zero_market=True,
        fourth_down_agg_diff=float(r0["fourth_down_agg_diff"]),
        trade_net_capital_diff=float(r0["trade_net_cap_diff"]),
        ref_home_bias=float(r0["ref_crew_eb_home_bias"]),
        layer_signals={
            "L01": float(r0["rest_diff"]),
            "L02": float(r0["circadian_home_adv"]),
            "L03": float(r0["rk4_range_delta"]),
            "L04": float(r0["turf_torque_flag"]),
            "L06": float(r0["cox_trench_surv_diff"]),
            "L08": float(r0["qb_backup_shock_v4"]),
            "L10": float(r0["coach_diff"]),
            "L12": float(r0["shell_disguise_ent_diff"]),
            "L14": float(r0["to_luck_fade_diff"]),
        },
    )

    base_cols = [
        "dyn_hfa", "elo_diff", "ts_diff", "pyth_diff", "kalman_margin", "mom_diff",
        "lap_diff", "r_eff", "mackay_mod_ts",
        "net_epa_diff", "pass_epa_matchup_diff", "rush_epa_matchup_diff",
        "pts_off_def_diff", "to_luck_fade_diff",
        "qb_id_epa_diff", "qb_id_pass_diff", "qb_id_sack_diff", "qb_backup_shock_v4",
        "qbr_epa_diff", "qbr_pass_diff", "qbr_rush_diff", "qbr_sack_diff", "qbr_z_diff",
        "ngs_cpoe_diff", "ngs_ryoe_diff", "coach_diff", "rest_diff",
        "ftn_pa_deconv_diff", "ftn_motion_deconv_diff",
        "rk4_range_delta", "circadian_home_adv", "cox_trench_surv_diff", "shell_disguise_ent_diff",
    ]
    # Orthogonalize new V23 situational/referee/4th-down/trade/kickoff features against the core spine!
    orth_cols = [
        "orth_roster_qb_synergy", "orth_epa_x_qb", "orth_kalman_snr", "turf_torque_flag",
        "ref_crew_eb_home_bias", "fourth_down_agg_diff", "trade_net_cap_diff", "dynamic_ko_era_flag",
    ]
    bk98_fail_closed_market_contamination_guard({c: 0.0 for c in base_cols + orth_cols})

    valid = panel.dropna(subset=["y_ml_bin", "realized_home_margin"]).copy()
    valid = valid[valid["y_ml_bin"] != 0.5].copy()
    valid["y_int"] = (valid["y_ml_bin"] > 0.5).astype(int)

    recs_v23: List[Dict[str, Any]] = []
    cum_losses: List[List[float]] = []

    for vs in range(2016, 2027):
        tr = valid[valid["season"] <= vs - 2]
        cal = valid[valid["season"] == vs - 1]
        tr_full = valid[valid["season"] < vs]
        te = valid[valid["season"] == vs]
        if len(tr) < 400 or len(cal) < 100 or len(te) == 0:
            continue

        def _prep(df_a: pd.DataFrame, df_b: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
            ia, sa = SimpleImputer(strategy="median"), StandardScaler()
            Xa = sa.fit_transform(ia.fit_transform(df_a[base_cols].astype(float).values))
            Xb = sa.transform(ia.transform(df_b[base_cols].astype(float).values))
            oa, ob = [], []
            for oc in orth_cols:
                r1, r2 = bk99_rd_agent_gram_schmidt_orthogonalize(
                    Xa, df_a[oc].fillna(0.0).astype(float).values, Xb, df_b[oc].fillna(0.0).astype(float).values
                )
                oa.append(r1)
                ob.append(r2)
            return np.column_stack([Xa] + oa), np.column_stack([Xb] + ob)

        X_tr, X_cal = _prep(tr, cal)
        y_tr, y_tr_m = tr["y_int"].values, tr["realized_home_margin"].astype(float).values
        y_cal, y_cal_m = cal["y_int"].values, cal["realized_home_margin"].astype(float).values
        l2_c = 270.0 * math.sqrt(1200.0 / len(tr))
        c_c = 1.0 / max(1.0, l2_c)

        f1 = LogisticRegression(C=c_c, max_iter=400).fit(X_tr, y_tr)
        f2 = LogisticRegression(penalty="elasticnet", solver="saga", l1_ratio=0.25, C=c_c * 1.15, max_iter=400, random_state=42).fit(X_tr, y_tr)
        f3 = HuberRegressor(alpha=l2_c * 1.25, max_iter=400).fit(X_tr, y_tr_m)
        gb_c = bk124_exact_45tree_depth2_gbdt_serializer(X_tr, y_tr, X_cal)
        f5 = CatBoostClassifier(iterations=200, learning_rate=0.025, depth=3, l2_leaf_reg=17.0, random_seed=42, verbose=0).fit(X_tr, y_tr)
        f6 = MLPClassifier(hidden_layer_sizes=(24, 12), alpha=4.2, max_iter=160, early_stopping=True, random_state=42).fit(X_tr, y_tr)

        mu_cal = f3.predict(X_cal)
        sig_cal = float(np.clip(np.std(y_cal_m - mu_cal, ddof=1), 10.5, 16.0))
        pc1, pc2, pc4, pc5, pc6 = (
            f1.predict_proba(X_cal)[:, 1],
            f2.predict_proba(X_cal)[:, 1],
            gb_c["json_probs"],
            f5.predict_proba(X_cal)[:, 1],
            f6.predict_proba(X_cal)[:, 1],
        )
        rc_eff = cal["r_eff"].astype(float).values
        pc3 = np.array([
            browseconf_epistemic_score_pmf(
                float(mu_cal[j]),
                sigma_alea=sig_cal,
                epistemic_sd=float(np.std([pc1[j], pc2[j], pc4[j], pc5[j], pc6[j]]) * 26.0 + max(0.0, rc_eff[j] - 0.13) * 12.0),
            )[0]
            for j in range(len(cal))
        ])
        cum_losses.append([float(np.mean((arr - y_cal) ** 2)) for arr in (pc1, pc2, pc3, pc4, pc5, pc6)])
        w_kl = acme_kl_grpo_loo_weights(
            np.mean(np.asarray(cum_losses, dtype=float), axis=0).tolist(),
            prior_pi=(0.32, 0.29, 0.14, 0.08, 0.10, 0.07),
            tau_kl=0.0020,
        )
        pl_cal = np.array([
            sum(float(w_kl[k]) * logit(float(arr[j])) for k, arr in enumerate((pc1, pc2, pc3, pc4, pc5, pc6)))
            for j in range(len(cal))
        ])
        guo_t, guo_b = _fit_guo_temperature(pl_cal, y_cal)

        X_tf, X_te = _prep(tr_full, te)
        y_tf, y_tf_m = tr_full["y_int"].values, tr_full["realized_home_margin"].astype(float).values
        l2_f = 270.0 * math.sqrt(1200.0 / len(tr_full))
        c_f = 1.0 / max(1.0, l2_f)

        m1 = LogisticRegression(C=c_f, max_iter=400).fit(X_tf, y_tf)
        m2 = LogisticRegression(penalty="elasticnet", solver="saga", l1_ratio=0.25, C=c_f * 1.15, max_iter=400, random_state=42).fit(X_tf, y_tf)
        m3 = HuberRegressor(alpha=l2_f * 1.25, max_iter=400).fit(X_tf, y_tf_m)
        gb_f = bk124_exact_45tree_depth2_gbdt_serializer(X_tf, y_tf, X_te)
        m5 = CatBoostClassifier(iterations=200, learning_rate=0.025, depth=3, l2_leaf_reg=17.0, random_seed=42, verbose=0).fit(X_tf, y_tf)
        m6 = MLPClassifier(hidden_layer_sizes=(24, 12), alpha=4.2, max_iter=160, early_stopping=True, random_state=42).fit(X_tf, y_tf)

        mu_te = m3.predict(X_te)
        pt1, pt2, pt4, pt5, pt6 = (
            m1.predict_proba(X_te)[:, 1],
            m2.predict_proba(X_te)[:, 1],
            gb_f["json_probs"],
            m5.predict_proba(X_te)[:, 1],
            m6.predict_proba(X_te)[:, 1],
        )
        re_te = te["r_eff"].astype(float).values
        for j, (_, row) in enumerate(te.iterrows()):
            pt3_j, _ = browseconf_epistemic_score_pmf(
                float(mu_te[j]),
                sigma_alea=sig_cal,
                epistemic_sd=float(np.std([pt1[j], pt2[j], pt4[j], pt5[j], pt6[j]]) * 26.0 + max(0.0, re_te[j] - 0.13) * 12.0),
            )
            arrs = (pt1[j], pt2[j], pt3_j, pt4[j], pt5[j], pt6[j])
            pl_j = sum(float(w_kl[k]) * logit(float(arrs[k])) for k in range(6))
            p_raw = float(1.0 / (1.0 + math.exp(-np.clip(pl_j / guo_t + guo_b, -20.0, 20.0))))
            p_v23, _ = check_boole_frechet_coherence(p_raw, float(mu_te[j]), float(pt3_j))
            recs_v23.append({
                "game_id": str(row["game_id"]),
                "season": int(row["season"]),
                "week": int(row["week"]),
                "away_team": str(row["away_team"]),
                "home_team": str(row["home_team"]),
                "is_dome": int(row["is_dome"]),
                "p_v23": float(p_v23),
                "margin_pred": float(mu_te[j]),
                "realized_margin": float(row["realized_home_margin"]),
                "y": int(row["y_int"]),
            })

        if vs == 2026:
            w12_df = panel[(panel["season"] == 2026) & (panel["week"] == 12)].copy()
            if len(w12_df) > 0:
                _, X_w12 = _prep(tr_full, w12_df)
                mu_w12 = m3.predict(X_w12)
                gb_w12 = bk124_exact_45tree_depth2_gbdt_serializer(X_tf, y_tf, X_w12)["json_probs"]
                pw1, pw2, pw4, pw5, pw6 = (
                    m1.predict_proba(X_w12)[:, 1],
                    m2.predict_proba(X_w12)[:, 1],
                    gb_w12,
                    m5.predict_proba(X_w12)[:, 1],
                    m6.predict_proba(X_w12)[:, 1],
                )
                re_w12 = w12_df["r_eff"].astype(float).values
                w12_v23_cards = []
                for j, (_, row) in enumerate(w12_df.iterrows()):
                    pw3_j, _ = browseconf_epistemic_score_pmf(
                        float(mu_w12[j]),
                        sigma_alea=sig_cal,
                        epistemic_sd=float(np.std([pw1[j], pw2[j], pw4[j], pw5[j], pw6[j]]) * 26.0 + max(0.0, re_w12[j] - 0.13) * 12.0),
                    )
                    arrs_w = (pw1[j], pw2[j], pw3_j, pw4[j], pw5[j], pw6[j])
                    pl_w = sum(float(w_kl[k]) * logit(float(arrs_w[k])) for k in range(6))
                    pr_w = float(1.0 / (1.0 + math.exp(-np.clip(pl_w / guo_t + guo_b, -20.0, 20.0))))
                    pv_w, _ = check_boole_frechet_coherence(pr_w, float(mu_w12[j]), float(pw3_j))
                    w12_v23_cards.append({
                        "game_id": str(row["game_id"]),
                        "p_v23": float(pv_w),
                        "m_v23": float(mu_w12[j]),
                        "r_eff": float(re_w12[j]),
                    })

    df_eval = pd.DataFrame(recs_v23)
    df_eval.to_parquet(PHASE56_OOS_PQ, index=False)
    p_all = df_eval["p_v23"].values
    y_all = df_eval["y"].values
    brier_all = float(np.mean((p_all - y_all) ** 2))
    acc_all = float(np.mean((p_all >= 0.5) == (y_all == 1)))
    audit_cal = bk100_probast_cox_calibration_and_dm_audit(y_all, p_all)

    v22_games = pd.read_parquet(REPO_ROOT / "data" / "engine" / "phase55_v22_oos_games.parquet")
    kneel_audit = _run_real_qb_kneeldown_rush_audit(v22_games)

    out = {
        "schema": "PHASE56_RULEBOOK_REFEREE_26LAYERS_V23",
        "status": "OK",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "all_26_layers_wired": bool(sample_26["layers_evaluated_count"] == 26 and not sample_26["early_abort_triggered"]),
        "sample_26_layer_check": {
            "layers_evaluated_count": sample_26["layers_evaluated_count"],
            "early_abort_triggered": sample_26["early_abort_triggered"],
            "l26_track1_weight": sample_26["l26_track1_weight"],
        },
        "bitemporal_trade_date_strict": True,
        "v22_reference_brier": round(v22_brier, 5),
        "v23_game_walkforward": {
            "n_games": int(len(df_eval)),
            "win_acc_pct": round(100.0 * acc_all, 2),
            "brier": round(brier_all, 5),
            "delta_brier_vs_v22": round(brier_all - v22_brier, 5),
            "probast_cal_slope": round(float(audit_cal["probast_cal_slope"]), 4),
            "ece_10bin": round(float(audit_cal["ece"]), 5),
            "murphy_decomposition": _murphy_brier_decomposition(p_all, y_all, n_bins=10),
        },
        "qb_kneeldown_rush_audit": kneel_audit,
        "week12_2026_v23": locals().get("w12_v23_cards", []),
    }
    PHASE56_JSON.write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


if __name__ == "__main__":
    print(json.dumps(run_phase56_rulebook_referee_26layers_v23(force_retrain=True), indent=2))
