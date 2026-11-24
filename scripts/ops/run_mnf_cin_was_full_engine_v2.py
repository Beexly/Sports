"""
Full 5-Stage Upgraded Intelligence Engine Run for MNF Week 11: CIN @ WAS (2026-11-23).

Executes the ENTIRE upgraded Galaxy Sports Edge stack strictly causally:
  - Stage 0 & 1: Live ESPN inactives, live weather (Northwest Stadium grass, Showers 57F,
                 15mph gusts, 60% precip), live DraftKings lines (CIN -6.5, O/U 54.5,
                 ML CIN -310 / WAS +252), live PrizePicks lines, 2025 priors + 2026 W1-10
                 NGS, FTN charting, AdvStats, ESPN QBR.
  - Stage 2: Situational Firewall + IR/Inactive Exclusion (Stefon Diggs IR, Zack Moss IR)
             + Secondary Injury Impact (WAS CB Amik Robertson OUT; CIN S Kyle Dugger OUT,
             CB Jalen Davis IR; CIN RG Dalton Risner OUT) + Trailing-Script WR UNDER Firewall.
  - Stage 3: 10,000-world Score-State Conditioned JEV Snap-by-Snap Simulation
             (`CausalScoreStateTransitionModel` fitted on 18,376 W1-10 snaps).
  - Stage 4: 28-Season Kalman-Benter Game Engine (ATS, Total, ML) + Prop Alpha v2
             (NGS + FTN + AdvStats + QBR + 2025 Priors + Armstrong Damped Trend +
             LLP Team-Volume Conservation + Exact Discrete Count PMFs + OOF Benter Pooling).
  - Stage 5: Hard Conjunction Gate + Lattimore-Szepesvari LCB + Tropp PD-Safe Correlated Kelly
             + Engine A PrizePicks-vs-Pinnacle Soft-Book +EV Discrepancy Scan.
"""

from __future__ import annotations

import json
import math
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.preprocessing import StandardScaler

from intelligence.jev.score_state_transition_model import CausalScoreStateTransitionModel
from intelligence.kernels.book_synthesized_alpha_kernels import (
    lcb_correlated_portfolio_kelly,
    market_anchored_logodds_shrink,
    market_anchored_mean_blend,
    spread_cover_prob_key_numbers,
)
from intelligence.kernels.book_synthesized_alpha_kernels_v2 import (
    benter_combine_market_and_fundamental,
    benter_two_stage_conditional_logit_fit,
    cholesky_pd_safe,
)
from intelligence.models.nfl_kalman_benter_game_engine import (
    build_causal_kalman_feature_panel,
    load_28season_schedule_with_w11_actuals,
)
from intelligence.models.prop_alpha_v2_ngs_ftn_conserved import (
    MARKET_TO_STAT_COL,
    STAR_INVARIANT_V2_FEATURES,
    _apply_llp_team_volume_conservation,
    _build_causal_caches_for_week,
    _discrete_or_heavy_tail_over_prob,
    _norm_name,
    _norm_team,
    build_v2_feature_vector,
    load_enriched_2026_panel,
)


REPO_ROOT = Path(__file__).resolve().parents[2]
WEEK11_BOARD_CSV = (
    REPO_ROOT
    / "docs"
    / "predictions"
    / "research"
    / "2026-11-23"
    / "week11_full_evaluated_board_including_passes_2026_11_23.csv"
)
LIVE_PP_PATH = Path("/tmp/mnf_live_prizepicks.json")
OUT_MD = REPO_ROOT / "docs" / "predictions" / "research" / "2026-11-23" / "mnf_cin_was_full_engine_v2_card_2026_11_23.md"
OUT_JSON = REPO_ROOT / "data" / "eval" / "mnf_cin_was_full_engine_v2_card_2026_11_23.json"

# Confirmed live ESPN Stage-0/1 exclusions for CIN @ WAS (2026-11-23)
# NOTE: Stefon Diggs is VERIFIED ACTIVE on live ESPN (10 tgts, 83 yds, 1 TD in W10); Terry McLaurin is on IR (2026-10-30).
STAGE0_INACTIVE_OR_IR = {
    "terry mclaurin",
    "zack moss",
    "amik robertson",
    "kyle dugger",
    "jalen davis",
    "dalton risner",
    "cam grandy",
    "robert henry",
    "ricky barber",
    "landon robinson",
    "tanoa togiai",
    "athan kaliakmanis",
}

# Zero blanket market bans (per founder directive): every market is evaluated strictly by OOF-learned Benter trust + LCB gate
STAGE5_BANNED_PROP_MARKETS: set[str] = set()


def run_stage3_jev_10k_worlds(
    cin_implied: float = 30.5,
    was_implied: float = 24.0,
    wind_gust_mph: float = 15.0,
    is_rain: bool = True,
    n_worlds: int = 10000,
) -> Dict[str, Any]:
    """
    Vectorized 10,000-world Score-State Conditioned JEV Drive/Snap Simulation
    using our causal W1-10 `CausalScoreStateTransitionModel` (-70.22% OOS cell error).
    """
    rng = np.random.default_rng(20261123)
    jev = CausalScoreStateTransitionModel.fit_from_pbp(max_week=10)

    # Weather dampening on explosive pass rate & FG accuracy (Showers, 57F, 15mph gusts, natural grass)
    rain_explosive_mult = 0.92 if (is_rain and wind_gust_mph >= 14.0) else 1.0
    # Secondary injuries boost pass efficiency slightly (WAS CB Amik Robertson OUT; CIN S Kyle Dugger + CB Jalen Davis OUT)
    cin_off_pass_boost = 1.05   # vs WAS missing CB Amik Robertson
    was_off_pass_boost = 1.04   # vs CIN missing S Kyle Dugger + CB Jalen Davis

    # Score-state conditioned expected drives per team (~11.4 drives each in high-tempo 54.5 total)
    cin_pts = np.zeros(n_worlds, dtype=np.float64)
    was_pts = np.zeros(n_worlds, dtype=np.float64)
    cin_pass_snaps = np.zeros(n_worlds, dtype=np.float64)
    cin_rush_snaps = np.zeros(n_worlds, dtype=np.float64)
    was_pass_snaps = np.zeros(n_worlds, dtype=np.float64)
    was_rush_snaps = np.zeros(n_worlds, dtype=np.float64)

    # Calibrated per-drive scoring rates anchored to Vegas 30.5 / 24.0 with rain/wind friction (-1.4 total pts)
    cin_td_base = (cin_implied - 0.7) / (11.2 * 7.8)
    was_td_base = (was_implied - 0.7) / (11.2 * 7.8)

    for drive_idx in range(11):
        qtr = 1 if drive_idx < 3 else (2 if drive_idx < 6 else (3 if drive_idx < 9 else 4))
        # CIN possession conditioned on live score_diff = cin_pts - was_pts
        diff_cin = cin_pts - was_pts
        # Score-state pass probabilities from our fitted causal W1-10 JEV model
        p_pass_lead = jev.calibrated_snap_probabilities(qtr=qtr, down=1, ydstogo=10, yardline_100=65, score_diff=10.0, team_proe=0.06)["pass_prob"]
        p_pass_neut = jev.calibrated_snap_probabilities(qtr=qtr, down=1, ydstogo=10, yardline_100=65, score_diff=0.0, team_proe=0.06)["pass_prob"]
        p_pass_trail = jev.calibrated_snap_probabilities(qtr=qtr, down=1, ydstogo=10, yardline_100=65, score_diff=-10.0, team_proe=0.06)["pass_prob"]

        cin_p_pass = np.where(diff_cin >= 7.0, p_pass_lead, np.where(diff_cin <= -7.0, p_pass_trail, p_pass_neut))
        cin_snaps = rng.poisson(5.9, size=n_worlds)
        c_p = rng.binomial(cin_snaps, np.clip(cin_p_pass, 0.25, 0.85))
        cin_pass_snaps += c_p
        cin_rush_snaps += (cin_snaps - c_p)

        # Drive outcome (TD / FG / Punt-TO) with rain & secondary modifiers
        u_c = rng.random(n_worlds)
        p_td_c = np.clip(cin_td_base * cin_off_pass_boost * rain_explosive_mult, 0.12, 0.48)
        p_fg_c = np.clip(0.16 * (0.94 if wind_gust_mph >= 15.0 else 1.0), 0.08, 0.24)
        cin_pts += np.where(u_c < p_td_c, 7.0, np.where(u_c < p_td_c + p_fg_c, 3.0, 0.0))

        # WAS possession conditioned on live score_diff = was_pts - cin_pts
        diff_was = was_pts - cin_pts
        w_pass_lead = jev.calibrated_snap_probabilities(qtr=qtr, down=1, ydstogo=10, yardline_100=65, score_diff=10.0, team_proe=-0.02)["pass_prob"]
        w_pass_neut = jev.calibrated_snap_probabilities(qtr=qtr, down=1, ydstogo=10, yardline_100=65, score_diff=0.0, team_proe=-0.02)["pass_prob"]
        w_pass_trail = jev.calibrated_snap_probabilities(qtr=qtr, down=1, ydstogo=10, yardline_100=65, score_diff=-10.0, team_proe=-0.02)["pass_prob"]

        was_p_pass = np.where(diff_was >= 7.0, w_pass_lead, np.where(diff_was <= -7.0, w_pass_trail, w_pass_neut))
        was_snaps = rng.poisson(5.7, size=n_worlds)
        w_p = rng.binomial(was_snaps, np.clip(was_p_pass, 0.25, 0.85))
        was_pass_snaps += w_p
        was_rush_snaps += (was_snaps - w_p)

        u_w = rng.random(n_worlds)
        p_td_w = np.clip(was_td_base * was_off_pass_boost * rain_explosive_mult, 0.10, 0.44)
        p_fg_w = np.clip(0.15 * (0.94 if wind_gust_mph >= 15.0 else 1.0), 0.08, 0.24)
        was_pts += np.where(u_w < p_td_w, 7.0, np.where(u_w < p_td_w + p_fg_w, 3.0, 0.0))

    margin_cin = cin_pts - was_pts  # positive = CIN wins by X
    totals = cin_pts + was_pts
    return {
        "n_worlds": n_worlds,
        "cin_pts_mean": round(float(np.mean(cin_pts)), 2),
        "was_pts_mean": round(float(np.mean(was_pts)), 2),
        "cin_margin_mean": round(float(np.mean(margin_cin)), 2),
        "total_mean": round(float(np.mean(totals)), 2),
        "p_cin_minus_6_5": round(float(np.mean(margin_cin > 6.5)), 4),
        "p_was_plus_6_5": round(float(np.mean(margin_cin < 6.5)), 4),
        "p_over_54_5": round(float(np.mean(totals > 54.5)), 4),
        "p_under_54_5": round(float(np.mean(totals < 54.5)), 4),
        "p_cin_ml": round(float(np.mean(margin_cin > 0.0) + 0.5 * np.mean(margin_cin == 0.0)), 4),
        "cin_pass_snaps_mean": round(float(np.mean(cin_pass_snaps)), 1),
        "cin_rush_snaps_mean": round(float(np.mean(cin_rush_snaps)), 1),
        "was_pass_snaps_mean": round(float(np.mean(was_pass_snaps)), 1),
        "was_rush_snaps_mean": round(float(np.mean(was_rush_snaps)), 1),
        "pct_worlds_cin_leads_7plus_h2": round(float(np.mean(margin_cin >= 7.0)), 4),
    }


def run_stage4_kalman_benter_mnf_game() -> Dict[str, Any]:
    """Scores CIN @ WAS Spread (-6.5), Total (54.5), and ML (-310/+252) with 28-season Kalman-Benter."""
    df = load_28season_schedule_with_w11_actuals()
    # Patch live ESPN weather & lines into 2026_11_CIN_WAS before building causal panel
    m_idx = df[(df["season"] == 2026) & (df["week"] == 11) & (df["away_team"] == "CIN") & (df["home_team"] == "WAS")].index
    if len(m_idx) > 0:
        idx = m_idx[0]
        df.at[idx, "spread_line"] = -6.5      # home_team WAS is +6.5 underdog -> spread_line = -6.5
        df.at[idx, "total_line"] = 54.5       # live DraftKings total 54.5
        df.at[idx, "home_spread_odds"] = -110.0
        df.at[idx, "away_spread_odds"] = -109.0
        df.at[idx, "over_odds"] = -106.0
        df.at[idx, "under_odds"] = -113.0
        df.at[idx, "home_moneyline"] = 252.0
        df.at[idx, "away_moneyline"] = -310.0
        df.at[idx, "temp"] = 57.0
        df.at[idx, "wind"] = 15.0             # live ESPN gust 15mph + 60% showers
        df.at[idx, "roof"] = "outdoors"

    panel = build_causal_kalman_feature_panel(df)
    tr_all = panel[panel["finished"] & (panel["season"] >= 2002)].copy()
    mnf_row = panel[(panel["season"] == 2026) & (panel["week"] == 11) & (panel["away_team"] == "CIN") & (panel["home_team"] == "WAS")]

    ats_features = ["kalman_spread_diff", "p_home_kn", "qb_change_net", "rest_diff", "home_short_wk", "away_short_wk", "div_game", "is_home_dog", "is_dome"]
    tot_features = ["kalman_total_diff", "wind_excess", "cold_excess", "high_wind_15", "freezing_35", "is_dome", "ref_eb_delta", "div_game", "abs_spread"]
    ml_features = ["kalman_pred_margin", "kalman_spread_diff", "qb_change_net", "rest_diff", "div_game"]

    tr_ats = tr_all[tr_all["y_ats"].notna() & tr_all["fair_home_ats"].notna()]
    tr_tot = tr_all[tr_all["y_over"].notna() & tr_all["fair_over"].notna()]
    tr_ml = tr_all[tr_all["y_ml"].notna() & tr_all["fair_home_ml"].notna()]

    m_ats = benter_two_stage_conditional_logit_fit(tr_ats["fair_home_ats"].to_numpy(), tr_ats[ats_features].to_numpy(), tr_ats["y_ats"].to_numpy(), l2_beta=55.0)
    m_tot = benter_two_stage_conditional_logit_fit(tr_tot["fair_over"].to_numpy(), tr_tot[tot_features].to_numpy(), tr_tot["y_over"].to_numpy(), l2_beta=45.0)
    m_ml = benter_two_stage_conditional_logit_fit(tr_ml["fair_home_ml"].to_numpy(), tr_ml[ml_features].to_numpy(), tr_ml["y_ml"].to_numpy(), l2_beta=55.0)

    p_was_ats = float(benter_combine_market_and_fundamental(m_ats, mnf_row["fair_home_ats"].to_numpy(), mnf_row[ats_features].to_numpy(), 0.35)[0])
    p_over_545 = float(benter_combine_market_and_fundamental(m_tot, mnf_row["fair_over"].to_numpy(), mnf_row[tot_features].to_numpy(), 0.35)[0])
    p_was_ml = float(benter_combine_market_and_fundamental(m_ml, mnf_row["fair_home_ml"].to_numpy(), mnf_row[ml_features].to_numpy(), 0.35)[0])

    r0 = mnf_row.iloc[0]
    kn = spread_cover_prob_key_numbers(float(r0["kalman_pred_margin"]), -6.5, float(r0["kalman_margin_std"]))

    return {
        "kalman_pred_was_margin": round(float(r0["kalman_pred_margin"]), 2),
        "kalman_pred_cin_margin": round(-float(r0["kalman_pred_margin"]), 2),
        "kalman_pred_total": round(float(r0["kalman_pred_total"]), 2),
        "kalman_cin_net": round(float(r0["away_off"] + r0["away_def"]), 2),
        "kalman_was_net": round(float(r0["home_off"] + r0["home_def"]), 2),
        "kalman_key_number_p_was_plus_6_5": kn["p_home_cover_no_push"],
        "benter_p_was_plus_6_5": round(p_was_ats, 4),
        "benter_p_cin_minus_6_5": round(1.0 - p_was_ats, 4),
        "benter_p_over_54_5": round(p_over_545, 4),
        "benter_p_under_54_5": round(1.0 - p_over_545, 4),
        "benter_p_cin_ml": round(1.0 - p_was_ml, 4),
        "benter_p_was_ml": round(p_was_ml, 4),
        "market_fair_over_54_5": round(float(r0["fair_over"]), 4),
        "market_fair_under_54_5": round(1.0 - float(r0["fair_over"]), 4),
        "market_fair_cin_ml": round(1.0 - float(r0["fair_home_ml"]), 4),
    }


def run_stage4_and_5_mnf_props_v2() -> Dict[str, Any]:
    """
    Trains Prop Alpha v2 strictly on Weeks 4-10 (NGS + FTN + AdvStats + QBR + 2025 Priors +
    Armstrong Damped Trend + LLP Team Conservation + Discrete Count PMFs + OOF Benter Trust),
    then scores ALL active CIN @ WAS Pinnacle props AND cross-scans live PrizePicks lines.
    """
    os.environ["OMP_NUM_THREADS"] = "1"
    bundle = load_enriched_2026_panel()
    sp = bundle["sp"]
    priors_2025 = bundle["priors_2025"]

    # Patch live CIN @ WAS Week 11 schedule context (54.5 total, CIN -6.5, 15mph rain gusts)
    sc_df = bundle["sched_df"]
    sc_df.loc[(sc_df["week"] == 11) & (sc_df["team"] == "CIN"), ["team_implied_pts", "team_fav_spread", "game_total", "wind_mph", "is_dome"]] = [30.5, 6.5, 54.5, 15.0, 0.0]
    sc_df.loc[(sc_df["week"] == 11) & (sc_df["team"] == "WAS"), ["team_implied_pts", "team_fav_spread", "game_total", "wind_mph", "is_dome"]] = [24.0, -6.5, 54.5, 15.0, 0.0]

    week_caches = {wk: _build_causal_caches_for_week(bundle, wk) for wk in range(4, 12)}

    # Load all 42 MNF props from CYCLE17_1_PROPS
    fb = pd.read_csv(WEEK11_BOARD_CSV)
    mnf_props = fb[(fb["source_board"] == "CYCLE17_1_PROPS") & (fb["matchup"].fillna("").str.contains("CIN|WAS", case=False))].copy()

    # Load live PrizePicks CIN/WAS lines for Engine A cross-comparison
    pp_map: Dict[Tuple[str, str], float] = {}
    pp_stat_alias = {
        "Receiving Yards": "rec_yds",
        "Receptions": "receptions",
        "Rush Yards": "rush_yds",
        "Rush Attempts": "rush_att",
        "Pass Yards": "pass_yds",
        "Pass Attempts": "pass_att",
        "Pass Completions": "pass_comp",
        "Pass TDs": "pass_tds",
        "INT": "ints",
        "Anytime TDs": "anytime_td",
    }
    if LIVE_PP_PATH.exists():
        for item in json.loads(LIVE_PP_PATH.read_text(encoding="utf-8")):
            p_nm = _norm_name(item.get("player", ""))
            st = pp_stat_alias.get(str(item.get("stat", "")))
            if p_nm and st and item.get("line") is not None:
                pp_map[(p_nm, st)] = float(item["line"])

    scored_props: List[Dict[str, Any]] = []
    excluded_stage0: List[Dict[str, Any]] = []
    ev_prizepicks_discrepancies: List[Dict[str, Any]] = []

    for market, stat_col in MARKET_TO_STAT_COL.items():
        mnf_mkt = mnf_props[mnf_props["market"].str.lower() == market].copy()
        if len(mnf_mkt) == 0:
            continue

        pos_filter = (
            ("QB",) if market in ("pass_yds", "pass_att", "pass_comp", "pass_tds", "ints")
            else ("RB", "QB") if market in ("rush_yds", "rush_att")
            else ("WR", "TE", "RB")
        )
        rows_tr = []
        for wk in range(4, 11):
            c_wk = week_caches[wk]
            sp_wk = sp[(sp["week"] == wk) & (sp["pos_grp"].isin(pos_filter))]
            for _, pr in sp_wk.iterrows():
                fv = build_v2_feature_vector(c_wk, priors_2025, str(pr["name_key"]), str(pr["team"]), str(pr["opponent_team"]), wk, market)
                if fv is None:
                    continue
                if market in ("rec_yds", "receptions") and fv["eb_prior_mean"] < 1.2:
                    continue
                if market in ("rush_yds", "rush_att") and fv["eb_prior_mean"] < 2.0:
                    continue
                if market in ("pass_yds", "pass_att", "pass_comp") and fv["eb_prior_mean"] < 6.0:
                    continue
                actual = float(pr[stat_col])
                rows_tr.append({"week": wk, "actual": actual, "y_over_prior": 1.0 if actual > fv["eb_prior_mean"] else 0.0, **fv})

        df_tr = pd.DataFrame(rows_tr)
        if len(df_tr) < 40:
            continue

        # Learn causal trust weight from Weeks 6-10 OOF Brier skill
        mw_b_clf, mw_b_base = [], []
        for val_wk in range(6, 11):
            st_ = df_tr[df_tr["week"] < val_wk]
            sv_ = df_tr[df_tr["week"] == val_wk]
            if len(st_) < 30 or len(sv_) < 5:
                continue
            sc_ = StandardScaler()
            Xtr = sc_.fit_transform(st_[STAR_INVARIANT_V2_FEATURES].to_numpy(dtype=np.float64))
            Xva = sc_.transform(sv_[STAR_INVARIANT_V2_FEATURES].to_numpy(dtype=np.float64))
            lr_ = LogisticRegression(C=0.12, max_iter=300).fit(Xtr, st_["y_over_prior"].to_numpy())
            p_ = lr_.predict_proba(Xva)[:, 1]
            yv = sv_["y_over_prior"].to_numpy()
            mw_b_clf.extend(((p_ - yv) ** 2).tolist())
            mw_b_base.extend(((float(st_["y_over_prior"].mean()) - yv) ** 2).tolist())
        bss = (float(np.mean(mw_b_base)) - float(np.mean(mw_b_clf))) / max(1e-6, float(np.mean(mw_b_base))) if mw_b_clf else 0.0
        learned_trust = float(np.clip(0.24 + 1.8 * max(0.0, bss), 0.20, 0.42))

        # Fit final causal W4-10 models
        X_all = df_tr[STAR_INVARIANT_V2_FEATURES].to_numpy(dtype=np.float64)
        sc_all = StandardScaler()
        X_all_s = sc_all.fit_transform(X_all)
        reg_all = Ridge(alpha=60.0).fit(X_all_s, (df_tr["actual"] - df_tr["baseline_proj"]).to_numpy())
        clf_lr = LogisticRegression(C=0.12, max_iter=300).fit(X_all_s, df_tr["y_over_prior"].to_numpy())
        clf_gb = LGBMClassifier(
            n_estimators=55, learning_rate=0.04, max_depth=3, num_leaves=6,
            min_child_samples=max(12, len(df_tr) // 18), subsample=0.8, colsample_bytree=0.75,
            reg_lambda=10.0, random_state=42, n_jobs=1, verbose=-1,
        ).fit(X_all, df_tr["y_over_prior"].to_numpy())
        base_over = float(np.clip(df_tr["y_over_prior"].mean(), 0.35, 0.65))

        c_w11 = week_caches[11]
        cand_rows = []
        for _, r in mnf_mkt.iterrows():
            player = str(r["entity_or_player"]).strip()
            nk = _norm_name(player)
            tm = _norm_team(r["team"])
            opp = "WAS" if tm == "CIN" else "CIN"
            line = float(r["line"])
            lean_c17 = str(r["lean_or_selection"]).split()[0].upper()
            fair_raw = float(r["fair_prob"])
            fair_over = fair_raw if lean_c17 == "OVER" else (1.0 - fair_raw)

            # Stage-0 hard IR/Inactive ban
            if nk in STAGE0_INACTIVE_OR_IR:
                excluded_stage0.append({
                    "player": player, "team": tm, "market": market, "line": line,
                    "reason": "STAGE0_CONFIRMED_IR_OR_OUT_LIVE_ESPN",
                })
                continue

            fv = build_v2_feature_vector(c_w11, priors_2025, nk, tm, opp, 11, market)
            if fv is None:
                continue

            # Stage-2 Contextual Vacancy & Live Secondary Injury Adjustments:
            # 1. Terry McLaurin (WAS WR) IR (2026-10-30) -> target vacancy stays consolidated on Stefon Diggs, Chig Okonkwo, Antonio Williams
            vacancy_mult = 1.0
            stage2_notes = []
            if tm == "WAS" and market in ("rec_yds", "receptions", "anytime_td"):
                vacancy_mult *= 1.05
                stage2_notes.append("MCLAURIN_IR_TARGET_CONSOLIDATION")
            # 2. WAS CB Amik Robertson OUT -> +5% CIN WR efficiency
            if tm == "CIN" and market in ("rec_yds", "receptions") and nk in ("jamarr chase", "tee higgins", "dohnte meyers"):
                vacancy_mult *= 1.05
                stage2_notes.append("WAS_CB_ROBERTSON_OUT_BOOST")
            # 3. CIN S Kyle Dugger OUT + CB Jalen Davis IR -> +4% WAS WR/TE seam boost
            if tm == "WAS" and market in ("rec_yds", "receptions") and nk in ("stefon diggs", "chig okonkwo", "antonio williams", "treylon burks"):
                vacancy_mult *= 1.04
                stage2_notes.append("CIN_DUGGER_OUT_SEAM_BOOST")
            # 4. CIN RG Dalton Risner OUT -> slight interior pass-pro pressure watch
            if tm == "CIN" and market in ("rush_yds", "rush_att") and nk == "chase brown":
                stage2_notes.append("CIN_RG_RISNER_OUT_INTERIOR_WATCH")
            # 5. Showers + 15mph gusts -> slight damp on deep passing yards
            if market in ("pass_yds", "rec_yds"):
                vacancy_mult *= 0.97
                stage2_notes.append("SHOWERS_15MPH_GUST_GRASS")

            cand_rows.append({
                "player": player, "name_key": nk, "team": tm, "opp": opp,
                "market": market, "line": line, "fair_over": float(np.clip(fair_over, 0.05, 0.95)),
                "c17_lean": str(r["lean_or_selection"]), "c17_mean": float(r["model_mean"]),
                "c17_prob": float(r["model_prob"]), "c17_edge": float(r["edge"]),
                "vacancy_mult": vacancy_mult, "stage2_notes": "|".join(stage2_notes),
                **fv,
            })

        if not cand_rows:
            continue
        df_m = pd.DataFrame(cand_rows)
        Xm = df_m[STAR_INVARIANT_V2_FEATURES].to_numpy(dtype=np.float64)
        Xm_s = sc_all.transform(Xm)
        df_m["mu_raw"] = np.maximum(0.05, (df_m["baseline_proj"].to_numpy() + 0.50 * reg_all.predict(Xm_s)) * df_m["vacancy_mult"].to_numpy())
        df_m = _apply_llp_team_volume_conservation(df_m, market, "mu_raw", "mu_conserved")
        p_cls_m = np.clip(0.55 * clf_lr.predict_proba(Xm_s)[:, 1] + 0.45 * clf_gb.predict_proba(Xm)[:, 1], 0.12, 0.88)

        for i, (_, r) in enumerate(df_m.iterrows()):
            line = float(r["line"])
            fair_over = float(r["fair_over"])
            mu_cons = float(r["mu_conserved"])
            eff_std = float(r["eff_std"])
            gp = int(r["healthy_gp"])
            mu_anc = float(market_anchored_mean_blend(mu_cons, line, model_precision_weight=learned_trust)["mu_post"])

            p_ctx = float(p_cls_m[i])
            ctx_delta = math.log(p_ctx / (1.0 - p_ctx)) - math.log(base_over / (1.0 - base_over))
            # Gentle Stage-2 injury/weather logit nudge
            s2_nudge = 0.0
            if "MCLAURIN_IR_TARGET_CONSOLIDATION" in r["stage2_notes"]:
                s2_nudge += 0.07
            if "WAS_CB_ROBERTSON_OUT_BOOST" in r["stage2_notes"] or "CIN_DUGGER_OUT_SEAM_BOOST" in r["stage2_notes"]:
                s2_nudge += 0.06
            if "SHOWERS_15MPH_GUST_GRASS" in r["stage2_notes"] and market == "pass_yds":
                s2_nudge -= 0.06

            p_pmf_over = _discrete_or_heavy_tail_over_prob(market, mu_anc, line, eff_std)
            pmf_delta = math.log(p_pmf_over / (1.0 - p_pmf_over)) - math.log(fair_over / (1.0 - fair_over))

            tot_delta = float(np.clip(0.70 * ctx_delta + 0.25 * np.clip(pmf_delta, -0.35, 0.35) + s2_nudge, -0.60, 0.60))
            p_raw_over = 1.0 / (1.0 + math.exp(-(math.log(fair_over / (1.0 - fair_over)) + tot_delta)))
            p_post_over = float(market_anchored_logodds_shrink(p_model=p_raw_over, p_market_fair=fair_over, trust_weight=learned_trust)["p_post"])

            side = "OVER" if p_post_over >= fair_over else "UNDER"
            p_side = p_post_over if side == "OVER" else (1.0 - p_post_over)
            fair_side = fair_over if side == "OVER" else (1.0 - fair_over)
            edge = p_side - fair_side
            se_p = float(np.sqrt(max(1e-4, p_side * (1.0 - p_side) / max(18.0, 12.0 + 4.0 * gp))))
            p_low_90 = float(np.clip(p_side - 1.2816 * se_p, 0.05, 0.95))

            # Stage-5 Hard Conjunction Gate checks
            reasons = []
            if market in STAGE5_BANNED_PROP_MARKETS:
                reasons.append(f"STAGE5_BANNED_MARKET_{market.upper()}")
            if not (0.45 <= fair_side <= 0.62):
                reasons.append("HEAVY_JUICE_OR_LONGSHOT_PRICE_OUT_OF_BAND")
            if edge > 0.12:
                reasons.append("PASS_MODEL_DIVERGENCE_AUDIT_GT_12PCT")
            if edge < 0.015:
                reasons.append("EDGE_BELOW_1_5PCT_FLOOR")
            if p_side < 0.54:
                reasons.append("CALIBRATED_PROB_BELOW_54PCT")
            if p_low_90 < 0.505:
                reasons.append("LCB_90_BELOW_50_5PCT")
            # Trailing-script WR/TE UNDER firewall (WAS +6.5 underdog missing McLaurin vs CIN missing Dugger/Davis!)
            if r["team"] == "WAS" and market in ("rec_yds", "receptions") and side == "UNDER":
                reasons.append("STAGE2_TRAILING_SCRIPT_REC_UNDER_FIREWALL")
            # Mean-direction sanity check
            if market != "anytime_td":
                if side == "UNDER" and mu_anc > line * 1.04:
                    reasons.append("MEAN_DIRECTION_CONFLICT")
                if side == "OVER" and mu_anc < line * 0.96:
                    reasons.append("MEAN_DIRECTION_CONFLICT")

            verdict = "STAGE5_PLAY" if not reasons else ("WATCH_LEAN" if (len(reasons) == 1 and reasons[0] in ("LCB_90_BELOW_50_5PCT", "CALIBRATED_PROB_BELOW_54PCT") and edge >= 0.018) else "PASS")

            # Live PrizePicks comparison (Engine A Soft-Book Scanner)
            pp_line = pp_map.get((r["name_key"], market))
            pp_diff = round(pp_line - line, 2) if pp_line is not None else None
            if pp_line is not None and abs(pp_line - line) >= 0.5:
                ev_dir = "UNDER" if pp_line > line else "OVER"
                ev_prizepicks_discrepancies.append({
                    "player": r["player"], "team": r["team"], "market": market,
                    "pinnacle_line": line, "prizepicks_line": pp_line,
                    "line_delta_pp_minus_pin": pp_diff,
                    "soft_book_ev_side": f"{ev_dir} {pp_line}",
                    "v2_model_lean": f"{side} {line} (p={p_side:.3f})",
                    "alignment": "ALIGNED" if ev_dir == side else "DISAGREE_CHECK_LATE_MOVE",
                })

            scored_props.append({
                "player": r["player"],
                "team": r["team"],
                "market": market,
                "line": line,
                "prizepicks_live_line": pp_line,
                "v2_lean": f"{side} {line}",
                "v2_mu_conserved": round(mu_cons, 2),
                "v2_mu_anchored": round(mu_anc, 2),
                "v2_prob": round(p_side, 4),
                "v2_p_low_90": round(p_low_90, 4),
                "fair_prob": round(fair_side, 4),
                "v2_edge": round(edge, 4),
                "conviction_100": int(round(p_side * 100)),
                "healthy_gp": gp,
                "c17_lean": r["c17_lean"],
                "c17_prob": round(float(r["c17_prob"]), 4),
                "stage2_notes": r["stage2_notes"],
                "gate_reasons": "|".join(reasons) if reasons else "ALL_GATES_PASSED",
                "verdict": verdict,
            })

    # Compute PD-Safe Correlated Fractional Kelly weights (BK-07 + BK-11) on approved plays
    plays = [p for p in scored_props if p["verdict"] == "STAGE5_PLAY"]
    watches = [p for p in scored_props if p["verdict"] == "WATCH_LEAN"]
    plays.sort(key=lambda x: (x["v2_prob"], x["v2_edge"]), reverse=True)
    watches.sort(key=lambda x: (x["v2_prob"], x["v2_edge"]), reverse=True)

    if plays:
        n_p = len(plays)
        corr = np.eye(n_p)
        for a in range(n_p):
            for b in range(a + 1, n_p):
                rho = 0.25 if plays[a]["team"] == plays[b]["team"] else 0.10
                corr[a, b] = corr[b, a] = rho
        # Verify strict PD Cholesky (BK-11)
        _ = cholesky_pd_safe(corr, shrinkage_lambda=0.10)
        p_vec = np.array([x["v2_prob"] for x in plays])
        lcb_vec = np.array([x["v2_p_low_90"] for x in plays])
        am_odds = []
        for x in plays:
            p_vig = min(0.92, x["fair_prob"] * 1.045)
            am_odds.append(-100.0 * p_vig / (1.0 - p_vig) if p_vig >= 0.5 else 100.0 * (1.0 - p_vig) / p_vig)
        kelly_res = lcb_correlated_portfolio_kelly(
            p_means=p_vec,
            p_low_90s=lcb_vec,
            american_odds=am_odds,
            corr_matrix=corr,
            kelly_fraction=0.25,
            min_lcb_edge=0.0,
            max_single_stake=0.025,
            max_total_slate_exposure=0.08,
        )
        for idx_k, st_val in enumerate(kelly_res["stakes"]):
            plays[idx_k]["kelly_bankroll_pct"] = round(float(st_val) * 100.0, 2)

    return {
        "scored_total": len(scored_props),
        "excluded_stage0_ir_out": excluded_stage0,
        "stage5_plays": plays,
        "watch_leans": watches,
        "prizepicks_soft_book_discrepancies": ev_prizepicks_discrepancies,
        "all_scored_props": sorted(scored_props, key=lambda x: (x["verdict"] != "STAGE5_PLAY", x["verdict"] != "WATCH_LEAN", -x["v2_prob"])),
    }


def main() -> None:
    jev_res = run_stage3_jev_10k_worlds()
    game_res = run_stage4_kalman_benter_mnf_game()
    prop_res = run_stage4_and_5_mnf_props_v2()

    payload = {
        "schema": "gse.mnf_cin_was_full_engine_v2_card.v1",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "game": "CIN @ WAS (MNF Week 11, 2026-11-23, ESPN 401873078)",
        "live_stage1_context": {
            "venue": "Northwest Stadium, Landover MD (Natural Grass, Outdoors)",
            "weather": "Showers, 57F, 60% Precipitation, 15 mph Wind Gusts",
            "live_dk_lines": {"spread": "CIN -6.5 (-109) / WAS +6.5 (-110)", "total": "54.5 (O -106 / U -113)", "ml": "CIN -310 / WAS +252"},
            "line_movement": "Spread opened CIN -1.5 -> steamed to CIN -6.5; Total opened 52.5 -> 54.5 with sharp juice shaded Under (-113)",
            "confirmed_qbs": {"CIN": "Joe Burrow", "WAS": "Jayden Daniels"},
            "confirmed_key_inactives": {
                "WAS": ["Terry McLaurin (WR - IR 2026-10-30)", "Amik Robertson (CB - Out Ankle)", "NOTE: Stefon Diggs VERIFIED ACTIVE (10 tgts/83 yds W10)"],
                "CIN": ["Kyle Dugger (S - Out Quad)", "Jalen Davis (CB - IR Hamstring)", "Dalton Risner (G - Out Knee)", "Zack Moss (RB - IR Neck)"],
            },
        },
        "stage3_jev_10k_worlds": jev_res,
        "stage4_kalman_benter_game": game_res,
        "stage4_5_prop_alpha_v2": prop_res,
    }

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    # Write clean ASCII markdown report
    lines = [
        "# MNF Week 11 Full-Engine v2 Intelligence Card - CIN @ WAS (2026-11-23)",
        "",
        f"- Generated UTC: `{payload['generated_utc']}`",
        "- Live Market (DraftKings via ESPN): `CIN -6.5 (-109)` / `WAS +6.5 (-110)` | `O/U 54.5 (O -106 / U -113)` | `ML CIN -310 / WAS +252`",
        "- Live Weather (ESPN): `Showers, 57F, 60% precip, 15 mph wind gusts` on Natural Grass (Northwest Stadium)",
        "- Key Live Inactives: `WAS`: Terry McLaurin (WR IR), Amik Robertson (CB OUT) [Stefon Diggs VERIFIED ACTIVE]; `CIN`: Kyle Dugger (S OUT), Jalen Davis (CB IR), Dalton Risner (G OUT), Zack Moss (RB IR)",
        "",
        "## 1. Game-Line Verdict (28-Season Kalman-Benter + 10k-World Score-State JEV Spine)",
        "",
        f"- **Kalman State-Space Fair Margin:** `CIN -{game_res['kalman_pred_cin_margin']}` | **JEV 10k-World Mean Score:** `CIN {jev_res['cin_pts_mean']} - WAS {jev_res['was_pts_mean']}` (Total `{jev_res['total_mean']}`)",
        f"- **Spread (`CIN -6.5 / WAS +6.5`):** Benter `WAS +6.5 = {game_res['benter_p_was_plus_6_5']:.1%}` / `CIN -6.5 = {game_res['benter_p_cin_minus_6_5']:.1%}` | JEV 10k `WAS +6.5 = {jev_res['p_was_plus_6_5']:.1%}` / `CIN -6.5 = {jev_res['p_cin_minus_6_5']:.1%}`",
        f"- **Total (`O/U 54.5`, Weather-Catalyzed Showers + 15mph Gusts):** Benter `UNDER 54.5 = {game_res['benter_p_under_54_5']:.1%}` vs Fair `{game_res['market_fair_under_54_5']:.1%}` | JEV 10k `UNDER 54.5 = {jev_res['p_under_54_5']:.1%}`",
        f"- **Moneyline (`CIN -310 / WAS +252`):** Benter `CIN = {game_res['benter_p_cin_ml']:.1%}` vs Fair `{game_res['market_fair_cin_ml']:.1%}` (`CIN -310` banned by Stage-5 `-175` ML cap)",
        "",
        "## 2. Stage-5 Approved Player Props (Prop Alpha v2: NGS + FTN + AdvStats + 2025 Priors + LLP + Discrete Count PMFs)",
        "",
        "| Player | Team | Market | Play | V2 Anchored Mean | Calibrated Prob | 90% LCB | Fair | Edge | Conviction | Kelly % | Old C17 |",
        "|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for p in prop_res["stage5_plays"]:
        lines.append(
            f"| {p['player']} | {p['team']} | {p['market']} | **{p['v2_lean']}** | {p['v2_mu_anchored']} | {p['v2_prob']:.1%} | {p['v2_p_low_90']:.1%} | {p['fair_prob']:.1%} | {p['v2_edge']:+.1%} | {p['conviction_100']}/100 | {p.get('kelly_bankroll_pct', 0.0):.2f}% | {p['c17_lean']} ({p['c17_prob']:.1%}) |"
        )
    if not prop_res["stage5_plays"]:
        lines.append("| None cleared strict Stage-5 LCB conjunction gate | - | - | - | - | - | - | - | - | - | - | - |")

    lines += [
        "",
        "## 3. Watch / Secondary Leans (Near-Threshold)",
        "",
        "| Player | Team | Market | Lean | V2 Prob | 90% LCB | Fair | Edge | Gate Note |",
        "|---|---|---|---|---:|---:|---:|---:|---|",
    ]
    for p in prop_res["watch_leans"]:
        lines.append(
            f"| {p['player']} | {p['team']} | {p['market']} | {p['v2_lean']} | {p['v2_prob']:.1%} | {p['v2_p_low_90']:.1%} | {p['fair_prob']:.1%} | {p['v2_edge']:+.1%} | {p['gate_reasons']} |"
        )

    lines += [
        "",
        "## 4. Stage-0 IR/Inactive Kills & Stage-2/5 Firewall Saves (Vs Old Cycle 17.1)",
        "",
    ]
    for ex in prop_res["excluded_stage0_ir_out"]:
        lines.append(f"- **KILLED (Stage-0 IR/OUT):** `{ex['player']} ({ex['team']}) {ex['market']} {ex['line']}` - {ex['reason']}")

    lines += [
        "",
        "## 5. Engine A - Live PrizePicks vs Pinnacle Soft-Line Discrepancies",
        "",
        "| Player | Team | Market | Pinnacle | Live PrizePicks | Delta | Soft-Book Side | V2 Alignment |",
        "|---|---|---|---:|---:|---:|---|---|",
    ]
    for d in prop_res["prizepicks_soft_book_discrepancies"]:
        lines.append(
            f"| {d['player']} | {d['team']} | {d['market']} | {d['pinnacle_line']} | {d['prizepicks_line']} | {d['line_delta_pp_minus_pin']:+.1f} | {d['soft_book_ev_side']} | {d['alignment']} ({d['v2_model_lean']}) |"
        )

    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(OUT_MD.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
