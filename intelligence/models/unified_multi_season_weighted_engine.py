"""Unified Multi-Season Empirical Weighting, Root-Cause Ablation & 11-Market Prop Engine.

Performs strictly zero-leakage expanding-window walk-forward evaluation across:
  1. 9-Season NFL Game Matrix (`2018-2026`, Spreads ATS split Outdoor vs Dome, Totals O/U, ML)
     with Family-by-Family and Leave-One-Family-Out Root-Cause Ablation across all 8 families.
  2. 8-Season (`2018-2026`) Causal Player Prop Ensemble across ALL 11 markets (7 continuous
     quantile markets + 4 discrete Poisson/Logistic markets: anytime_td, pass_tds, ints, fg_made)
     enriched with ff_opportunity, NGS, PFR, Congelio OL continuity, Pipping-Gamon Qa,
     Szekely combine priors (decayed to 0 at n_nfl >= 4), and vacated teammate injury share.
  3. Real PBP Empirical Snap-State Pass & Explosive-Play Calibration Tables.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import polars as pl
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from intelligence.audit.multi_season_walkforward_harness import (
    load_settled_week11_sunday_ground_truth,
    norm_player,
    norm_team,
)
from intelligence.features.multi_season_ngs_ftn_qbr_feature_store import (
    build_asof_player_and_defense_snapshots,
    build_causal_player_week_frame,
)
from intelligence.features.unified_10season_game_intelligence_engine import (
    INTELLIGENCE_FAMILIES,
    LAYER1_MARKET_COLS,
    _load_w_or_fallback,
    build_10season_causal_game_matrix,
)
from intelligence.gates.sniper_stage5_conjunction_gate import score_tri_signal_prop_conjunction
from intelligence.models.prop_quantile_matchup_engine import (
    predict_player_prop_quantiles,
    train_quantile_prop_models,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
_ALL_FAM_FEATURES: list[str] = [c for cols in INTELLIGENCE_FAMILIES.values() for c in cols]


def _make_spread_logistic(c_reg: float = 0.08) -> Pipeline:
    return Pipeline([
        ("imp", SimpleImputer(strategy="median")),
        ("sc", StandardScaler()),
        ("lr", LogisticRegression(C=c_reg, max_iter=500, random_state=42)),
    ])


def _make_gb_clf() -> HistGradientBoostingClassifier:
    return HistGradientBoostingClassifier(
        max_depth=2,
        learning_rate=0.03,
        max_iter=70,
        min_samples_leaf=45,
        l2_regularization=25.0,
        random_state=42,
    )


def _eval_binary_probs(y: np.ndarray, p: np.ndarray) -> dict[str, Any]:
    y_c = np.asarray(y, dtype=float)
    p_c = np.clip(np.asarray(p, dtype=float), 1e-4, 1.0 - 1e-4)
    if len(y_c) == 0:
        return {"n": 0, "brier": None, "log_loss": None, "accuracy": None}
    preds = (p_c >= 0.5).astype(float)
    wins = int(np.sum(preds == y_c))
    return {
        "n": int(len(y_c)),
        "wins": wins,
        "losses": int(len(y_c) - wins),
        "accuracy": round(float(wins / len(y_c)), 4),
        "brier": round(float(brier_score_loss(y_c, p_c)), 5),
        "log_loss": round(float(log_loss(y_c, p_c, labels=[0.0, 1.0])), 5),
    }


def _eval_ats_tiers(y: np.ndarray, p: np.ndarray) -> dict[str, Any]:
    """Evaluate ATS profitability (-110 vig break-even = 52.38%) across confidence tiers."""
    y_c = np.asarray(y, dtype=float)
    p_c = np.asarray(p, dtype=float)
    side_conf = np.maximum(p_c, 1.0 - p_c)
    pick_home = p_c >= 0.5
    correct = np.where(pick_home, y_c == 1.0, y_c == 0.0)
    tiers: dict[str, Any] = {}
    for thresh in (0.50, 0.525, 0.54, 0.56):
        mask = side_conf >= thresh
        n = int(np.sum(mask))
        if n == 0:
            tiers[f"conf_ge_{thresh:.3f}"] = {"n": 0, "wins": 0, "losses": 0, "win_rate": None, "roi_at_110": None}
            continue
        w = int(np.sum(correct[mask]))
        l = n - w
        units = w * (100.0 / 110.0) - l
        tiers[f"conf_ge_{thresh:.3f}"] = {
            "n": n,
            "wins": w,
            "losses": l,
            "win_rate": round(float(w / n), 4),
            "net_units": round(float(units), 3),
            "roi_at_110": round(float(units / n), 4),
        }
    return tiers


def _walkforward_predict_target(
    df: pd.DataFrame,
    target_col: str,
    feature_cols: list[str],
    oos_seasons: range = range(2018, 2027),
    c_reg: float = 0.06,
    use_gb_blend: float = 0.30,
    split_env_ats: bool = False,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Expanding-window walk-forward across seasons 2018..2026 (within-week causal in 2026)."""
    sub = df[df[target_col].notna()].copy().reset_index(drop=True)
    y_all = sub[target_col].astype(float).to_numpy()
    p_all = np.full(len(sub), np.nan, dtype=float)
    eval_mask = np.zeros(len(sub), dtype=bool)

    for szn in oos_seasons:
        if szn < 2026:
            tr_idx = sub.index[sub["season"] < szn].to_numpy()
            te_idx = sub.index[sub["season"] == szn].to_numpy()
            if len(tr_idx) < 80 or len(te_idx) == 0:
                continue
            folds = [(tr_idx, te_idx)]
        else:
            wks = sorted(sub.loc[sub["season"] == 2026, "week"].unique())
            folds = []
            for wk in wks:
                tr_idx = sub.index[(sub["season"] < 2026) | ((sub["season"] == 2026) & (sub["week"] < wk))].to_numpy()
                te_idx = sub.index[(sub["season"] == 2026) & (sub["week"] == wk)].to_numpy()
                if len(tr_idx) >= 80 and len(te_idx) > 0:
                    folds.append((tr_idx, te_idx))

        for tr_idx, te_idx in folds:
            if split_env_ats and target_col == "home_cover":
                for env_val in (0.0, 1.0):
                    tr_e = tr_idx[sub.loc[tr_idx, "is_dome"].to_numpy() == env_val]
                    te_e = te_idx[sub.loc[te_idx, "is_dome"].to_numpy() == env_val]
                    if len(te_e) == 0:
                        continue
                    fit_idx = tr_e if len(tr_e) >= 60 else tr_idx
                    Xtr = sub.loc[fit_idx, feature_cols]
                    ytr = y_all[fit_idx]
                    Xte = sub.loc[te_e, feature_cols]
                    lr = _make_spread_logistic(c_reg).fit(Xtr, ytr)
                    p_lr = lr.predict_proba(Xte)[:, 1]
                    if use_gb_blend > 0 and len(fit_idx) >= 150:
                        gb = _make_gb_clf().fit(Xtr, ytr)
                        p_raw = (1.0 - use_gb_blend) * p_lr + use_gb_blend * gb.predict_proba(Xte)[:, 1]
                    else:
                        p_raw = p_lr
                    # Heavy EB shrinkage toward 0.50 on spread ATS: market close is already 50%
                    shrink = 0.38 if env_val == 0.0 else 0.55
                    p_all[te_e] = 0.5 + shrink * (p_raw - 0.5)
                    eval_mask[te_e] = True
            else:
                Xtr = sub.loc[tr_idx, feature_cols]
                ytr = y_all[tr_idx]
                Xte = sub.loc[te_idx, feature_cols]
                lr = _make_spread_logistic(c_reg).fit(Xtr, ytr)
                p_lr = lr.predict_proba(Xte)[:, 1]
                if use_gb_blend > 0 and len(tr_idx) >= 200:
                    gb = _make_gb_clf().fit(Xtr, ytr)
                    p_raw = (1.0 - use_gb_blend) * p_lr + use_gb_blend * gb.predict_proba(Xte)[:, 1]
                else:
                    p_raw = p_lr
                if target_col == "home_win":
                    mkt_p = sub.loc[te_idx, "market_home_ml_prob"].to_numpy()
                    p_all[te_idx] = np.clip(0.85 * mkt_p + 0.15 * p_raw, 0.02, 0.98)
                else:
                    p_all[te_idx] = 0.5 + 0.45 * (p_raw - 0.5)
                eval_mask[te_idx] = True

    return sub.loc[eval_mask], y_all[eval_mask], p_all[eval_mask]


def evaluate_10season_game_root_cause_and_weights(df_games: pd.DataFrame) -> dict[str, Any]:
    """Run strict OOS 9-season evaluation (2018-2026) + leave-one-family-out ablation."""
    settled = df_games[df_games["is_settled"] == 1].copy()
    feat_cols_spread = _ALL_FAM_FEATURES + ["spread_line", "is_home_dog", "abs_spread"]
    feat_cols_total = _ALL_FAM_FEATURES + ["total_line", "is_dome"]
    feat_cols_ml = _ALL_FAM_FEATURES + LAYER1_MARKET_COLS

    # 1. Spread ATS (Overall, Outdoor, Dome, and 2026 subset)
    s_df, s_y, s_p = _walkforward_predict_target(
        settled, "home_cover", feat_cols_spread, c_reg=0.04, use_gb_blend=0.25, split_env_ats=True
    )
    out_m = s_df["is_dome"].to_numpy() == 0.0
    dom_m = s_df["is_dome"].to_numpy() == 1.0
    s26_m = s_df["season"].to_numpy() == 2026

    # 2. Family-by-family solo lift vs 0.2500 market coin-flip & Leave-One-Family-Out (fast Ridge-Logistic)
    _, _, s_p_lr = _walkforward_predict_target(
        settled, "home_cover", feat_cols_spread, c_reg=0.04, use_gb_blend=0.0, split_env_ats=True
    )
    base_brier_lr = float(brier_score_loss(s_y, s_p_lr))
    solo_ablation: dict[str, Any] = {}
    lofo_ablation: dict[str, Any] = {}
    for fam_name, fcols in INTELLIGENCE_FAMILIES.items():
        _, sy_f, sp_f = _walkforward_predict_target(
            settled, "home_cover", fcols + ["spread_line"], c_reg=0.04, use_gb_blend=0.0, split_env_ats=True
        )
        m_solo = _eval_binary_probs(sy_f, sp_f)
        m_solo["delta_vs_market_brier"] = round((m_solo["brier"] or 0.25) - 0.25, 5)
        solo_ablation[fam_name] = m_solo

        kept_cols = [c for c in feat_cols_spread if c not in set(fcols)]
        _, sy_lo, sp_lo = _walkforward_predict_target(
            settled, "home_cover", kept_cols, c_reg=0.04, use_gb_blend=0.0, split_env_ats=True
        )
        m_lo = _eval_binary_probs(sy_lo, sp_lo)
        # Positive impact means removing this family HURT Brier (so the family helped!)
        lofo_ablation[fam_name] = {
            "brier_without_family": m_lo["brier"],
            "marginal_brier_contribution": round(float((m_lo["brier"] or base_brier_lr) - base_brier_lr), 5),
        }

    # 3. Totals O/U & Moneyline OOS
    t_df, t_y, t_p = _walkforward_predict_target(
        settled, "over_hit", feat_cols_total, c_reg=0.05, use_gb_blend=0.30, split_env_ats=False
    )
    m_df, m_y, m_p = _walkforward_predict_target(
        settled, "home_win", feat_cols_ml, c_reg=0.06, use_gb_blend=0.20, split_env_ats=False
    )
    mkt_ml_p = np.clip(m_df["market_home_ml_prob"].to_numpy(), 0.02, 0.98)

    # 4. Extract learned standardized Ridge weights separately for Outdoor, Dome, and Totals
    learned_weights: dict[str, dict[str, float]] = {}
    for label, sub_mask, tgt, cols, c_val in (
        ("spread_outdoor", (settled["is_dome"] == 0.0) & settled["home_cover"].notna(), "home_cover", feat_cols_spread, 0.04),
        ("spread_dome", (settled["is_dome"] == 1.0) & settled["home_cover"].notna(), "home_cover", feat_cols_spread, 0.04),
        ("totals_ou", settled["over_hit"].notna(), "over_hit", feat_cols_total, 0.05),
    ):
        sub_fit = settled.loc[sub_mask]
        pipe = _make_spread_logistic(c_val).fit(sub_fit[cols], sub_fit[tgt].astype(float))
        coefs = pipe.named_steps["lr"].coef_[0]
        learned_weights[label] = {c: round(float(w), 5) for c, w in sorted(zip(cols, coefs), key=lambda x: -abs(x[1]))}

    return {
        "oos_window": "2018-2026 Regular Season Expanding Walk-Forward",
        "spread_ats": {
            "overall": _eval_binary_probs(s_y, s_p),
            "overall_tiers": _eval_ats_tiers(s_y, s_p),
            "outdoor": _eval_binary_probs(s_y[out_m], s_p[out_m]),
            "outdoor_tiers": _eval_ats_tiers(s_y[out_m], s_p[out_m]),
            "indoor_dome": _eval_binary_probs(s_y[dom_m], s_p[dom_m]),
            "indoor_dome_tiers": _eval_ats_tiers(s_y[dom_m], s_p[dom_m]),
            "season_2026_oos": _eval_binary_probs(s_y[s26_m], s_p[s26_m]),
            "season_2026_outdoor": _eval_binary_probs(s_y[s26_m & out_m], s_p[s26_m & out_m]),
            "season_2026_dome": _eval_binary_probs(s_y[s26_m & dom_m], s_p[s26_m & dom_m]),
        },
        "totals_ou": {
            "overall": _eval_binary_probs(t_y, t_p),
            "tiers": _eval_ats_tiers(t_y, t_p),
            "outdoor": _eval_binary_probs(t_y[t_df["is_dome"].to_numpy() == 0.0], t_p[t_df["is_dome"].to_numpy() == 0.0]),
        },
        "moneyline": {
            "market_close_baseline": _eval_binary_probs(m_y, mkt_ml_p),
            "wave_l_ensemble": _eval_binary_probs(m_y, m_p),
        },
        "family_solo_ablation": solo_ablation,
        "leave_one_family_out_ablation": lofo_ablation,
        "learned_standardized_weights": learned_weights,
    }


def _build_8season_prop_warehouse_frame(
    repo_root: Path,
    min_season: int = 2018,
    max_season: int = 2026,
    max_week_2026: int = 10,
) -> pd.DataFrame:
    """Fast vectorized 8-season (2018-2026) causal player-week frame for all 11 prop markets."""
    wdir = repo_root / "data" / "nflverse" / "pbp" / "warehouse_2016_2026"
    ps_p = wdir / "player_stats_2016_2026.parquet"
    if not ps_p.is_file():
        return build_causal_player_week_frame(repo_root, max_season=max_season, max_week=max_week_2026)

    ps = pd.read_parquet(ps_p)
    ps = ps[
        (ps["season_type"] == "REG")
        & (ps["season"] >= int(min_season))
        & (ps["season"] <= int(max_season))
        & (ps["position"].isin(["WR", "TE", "RB", "QB", "K"]))
        & ((ps["season"] < 2026) | (ps["week"] <= int(max_week_2026)))
    ].copy()
    ps["nk"] = ps["player_display_name"].map(norm_player)
    ps["team_n"] = ps["team"].map(norm_team)
    ps["opp_n"] = ps["opponent_team"].map(norm_team)

    # Merge ff_opportunity 2016-2026
    ff_p = wdir / "ff_opportunity_2016_2026.parquet"
    ff_cols = [
        "rec_yards_gained_exp", "rec_yards_gained_diff", "receptions_exp", "receptions_diff",
        "rush_yards_gained_exp", "rush_yards_gained_diff", "pass_yards_gained_exp",
        "pass_yards_gained_diff", "pass_completions_exp", "total_touchdown_exp",
    ]
    if ff_p.is_file():
        ff = pd.read_parquet(ff_p)
        ff["season"] = pd.to_numeric(ff["season"], errors="coerce")
        ff["week"] = pd.to_numeric(ff["week"], errors="coerce")
        ff = ff.dropna(subset=["season", "week"]).copy()
        ff["season"] = ff["season"].astype(int)
        ff["week"] = ff["week"].astype(int)
        ff = ff[(ff["season"] >= int(min_season)) & (ff["season"] <= int(max_season)) & ((ff["season"] < 2026) | (ff["week"] <= int(max_week_2026)))].copy()
        ff_grp = ff.dropna(subset=["player_id"]).groupby(["season", "week", "player_id"], as_index=False)[ff_cols].mean(numeric_only=True)
        ps["season"] = pd.to_numeric(ps["season"], errors="coerce").astype(int)
        ps["week"] = pd.to_numeric(ps["week"], errors="coerce").astype(int)
        ps = ps.merge(ff_grp, on=["season", "week", "player_id"], how="left")
    for c in ff_cols:
        if c not in ps.columns:
            ps[c] = np.nan

    # Merge snap counts
    sn_p = wdir / "snap_counts_2016_2026.parquet"
    if sn_p.is_file():
        sn = pd.read_parquet(sn_p)
        sn = sn[(sn["season"] >= int(min_season)) & (sn["season"] <= int(max_season)) & ((sn["season"] < 2026) | (sn["week"] <= int(max_week_2026)))].copy()
        sn["nk"] = sn["player"].map(norm_player)
        sn["team_n"] = sn["team"].map(norm_team)
        sn_m = sn.groupby(["season", "week", "nk", "team_n"], as_index=False)["offense_pct"].max()
        ps = ps.merge(sn_m, on=["season", "week", "nk", "team_n"], how="left")
    else:
        ps["offense_pct"] = 0.65
    # Kickers do not appear meaningfully in offensive snap pct; treat K active when fg_att+pat_att>0
    if "fg_att" in ps.columns:
        ps.loc[ps["position"] == "K", "offense_pct"] = 1.0

    # Merge NGS Receiving / Rushing / Passing
    for fname, vals in (
        ("ngs_receiving_2016_2026.parquet", ["avg_cushion", "avg_separation", "avg_yac_above_expectation"]),
        ("ngs_rushing_2016_2026.parquet", ["percent_attempts_gte_eight_defenders", "rush_yards_over_expected_per_att"]),
        ("ngs_passing_2016_2026.parquet", ["avg_time_to_throw", "completion_percentage_above_expectation"]),
    ):
        np_p = wdir / fname
        if np_p.is_file():
            nd = pd.read_parquet(np_p)
            nd = nd[(nd["week"] > 0) & (nd["season"] >= int(min_season)) & ((nd["season"] < 2026) | (nd["week"] <= int(max_week_2026)))].copy()
            nd["nk"] = nd["player_display_name"].map(norm_player)
            nd_wk = nd.groupby(["season", "week", "nk"], as_index=False)[vals].mean()
            ps = ps.merge(nd_wk, on=["season", "week", "nk"], how="left")

    # Schedule context
    sc_p = wdir / "schedules_master.parquet"
    if sc_p.is_file():
        sc = pd.read_parquet(sc_p)
        sc = sc[(sc["game_type"] == "REG") & (sc["season"] >= int(min_season)) & (sc["season"] <= int(max_season))].copy()
        sc["home_n"] = sc["home_team"].map(norm_team)
        sc["away_n"] = sc["away_team"].map(norm_team)
        sc["is_dome"] = sc["roof"].fillna("").astype(str).str.lower().isin({"dome", "closed"}).astype(float)
        sc["wind_c"] = np.where(sc["is_dome"] == 1.0, 0.0, pd.to_numeric(sc["wind"], errors="coerce").fillna(6.0))
        rows = []
        for r in sc.itertuples(index=False):
            tot = float(r.total_line) if pd.notna(r.total_line) else 45.0
            sp = float(r.spread_line) if pd.notna(r.spread_line) else 0.0
            rows.append({"season": int(r.season), "week": int(r.week), "team_n": r.home_n, "implied_pts": 0.5 * (tot + sp), "team_spread": sp, "total_line": tot, "is_dome": r.is_dome, "wind_c": r.wind_c})
            rows.append({"season": int(r.season), "week": int(r.week), "team_n": r.away_n, "implied_pts": 0.5 * (tot - sp), "team_spread": -sp, "total_line": tot, "is_dome": r.is_dome, "wind_c": r.wind_c})
        sc_tm = pd.DataFrame(rows).drop_duplicates(["season", "week", "team_n"])
        ps = ps.merge(sc_tm, on=["season", "week", "team_n"], how="left")

    # Combine athletic composite prior (Szekely arXiv:2303.05774v1: 0.15 * max(0, 1 - n_nfl/4))
    comb_p = repo_root / "data" / "nflverse" / "combine_2000_2026.parquet"
    if comb_p.is_file():
        cb = pd.read_parquet(comb_p)
        cb["nk"] = cb["player_name"].map(norm_player)
        cb["combine_speed_z"] = (
            (4.55 - pd.to_numeric(cb["forty"], errors="coerce").fillna(4.55)) / 0.18
            + (pd.to_numeric(cb["vertical"], errors="coerce").fillna(34.0) - 34.0) / 4.0
        ) * 0.5
        cb_map = cb.groupby("nk", as_index=False)["combine_speed_z"].mean()
        ps = ps.merge(cb_map, on="nk", how="left")
    else:
        ps["combine_speed_z"] = 0.0

    # Target TDs + Kicker FG + Discrete columns
    ps["any_td"] = (
        (pd.to_numeric(ps.get("receiving_tds"), errors="coerce").fillna(0.0)
         + pd.to_numeric(ps.get("rushing_tds"), errors="coerce").fillna(0.0)) > 0
    ).astype(float)
    ps["tot_tds"] = pd.to_numeric(ps.get("receiving_tds"), errors="coerce").fillna(0.0) + pd.to_numeric(ps.get("rushing_tds"), errors="coerce").fillna(0.0)
    ps["passing_tds_f"] = pd.to_numeric(ps.get("passing_tds"), errors="coerce").fillna(0.0)
    ps["passing_ints_f"] = pd.to_numeric(ps.get("passing_interceptions"), errors="coerce").fillna(0.0)
    ps["fg_made_f"] = pd.to_numeric(ps.get("fg_made"), errors="coerce").fillna(0.0)
    ps["fg_att_f"] = pd.to_numeric(ps.get("fg_att"), errors="coerce").fillna(0.0)

    # Causal opponent DVP & PFR defense across all 8 seasons
    opp_pos = ps.groupby(["season", "week", "opp_n", "position"], as_index=False).agg(
        opp_rec_yds=("receiving_yards", "sum"),
        opp_rush_yds=("rushing_yards", "sum"),
        opp_pass_yds=("passing_yards", "sum"),
        opp_tds=("tot_tds", "sum"),
        opp_fg=("fg_made_f", "sum"),
    ).sort_values(["season", "opp_n", "position", "week"])
    for c in ("opp_rec_yds", "opp_rush_yds", "opp_pass_yds", "opp_tds", "opp_fg"):
        opp_pos[f"lag_{c}"] = opp_pos.groupby(["season", "opp_n", "position"])[c].transform(lambda s: s.shift(1).expanding().mean())
    lg_pos = opp_pos.groupby(["season", "week", "position"])[["lag_opp_rec_yds", "lag_opp_rush_yds", "lag_opp_pass_yds", "lag_opp_tds", "lag_opp_fg"]].transform("mean")
    for c, nm in (("opp_rec_yds", "dvp_rec"), ("opp_rush_yds", "dvp_rush"), ("opp_pass_yds", "dvp_pass"), ("opp_tds", "dvp_td"), ("opp_fg", "dvp_fg")):
        opp_pos[nm] = (opp_pos[f"lag_{c}"] / lg_pos[f"lag_{c}"].clip(lower=0.5)).fillna(1.0)
    ps = ps.merge(opp_pos[["season", "week", "opp_n", "position", "dvp_rec", "dvp_rush", "dvp_pass", "dvp_td", "dvp_fg"]], on=["season", "week", "opp_n", "position"], how="left")

    # PFR opponent pass-rush disruption Qa + targets + YPT strictly lagged
    pfr_d = wdir / "pfr_def_2018_2026.parquet"
    if pfr_d.is_file():
        ad = pd.read_parquet(pfr_d)
        ad = ad[(ad["season"] >= int(min_season)) & ((ad["season"] < 2026) | (ad["week"] <= int(max_week_2026)))].copy()
        ad["team_n"] = ad["team"].map(norm_team)
        ad["pg_qa"] = (
            0.009 * pd.to_numeric(ad["def_times_hurried"], errors="coerce").fillna(0.0)
            + 0.103 * pd.to_numeric(ad["def_times_hitqb"], errors="coerce").fillna(0.0)
            + 1.000 * pd.to_numeric(ad["def_sacks"], errors="coerce").fillna(0.0)
        )
        ad_w = ad.groupby(["season", "week", "team_n"], as_index=False).agg(
            def_yds=("def_yards_allowed", "sum"),
            def_tgts=("def_targets", "sum"),
            def_cmps=("def_completions_allowed", "sum"),
            def_press=("def_pressures", "sum"),
            def_mt=("def_missed_tackles", "sum"),
            def_tkl=("def_tackles_combined", "sum"),
            pg_qa=("pg_qa", "sum"),
        ).sort_values(["season", "team_n", "week"])
        ag = ad_w.groupby(["season", "team_n"])
        ad_w["gp_d"] = ag["week"].transform(lambda s: np.arange(len(s)))
        for c in ("def_yds", "def_tgts", "def_cmps", "def_press", "def_mt", "def_tkl", "pg_qa"):
            ad_w[f"cum_{c}"] = ag[c].transform(lambda s: s.shift(1).cumsum())
        ad_w["opp_ypt"] = ((ad_w["cum_def_yds"] + 350.0) / (ad_w["cum_def_tgts"] + 50.0)).fillna(7.0)
        ad_w["opp_cmp"] = ((ad_w["cum_def_cmps"] + 32.0) / (ad_w["cum_def_tgts"] + 50.0)).fillna(0.64)
        ad_w["opp_press_pg"] = ((ad_w["cum_def_press"] + 36.0) / (ad_w["gp_d"] + 3.0)).fillna(12.0)
        ad_w["opp_mt"] = ((ad_w["cum_def_mt"] + 5.0) / (ad_w["cum_def_tkl"] + 50.0)).fillna(0.10)
        ad_w["opp_pg_qa"] = ((ad_w["cum_pg_qa"] + 9.0) / (ad_w["gp_d"] + 3.0)).fillna(3.2)
        ps = ps.merge(
            ad_w[["season", "week", "team_n", "opp_ypt", "opp_cmp", "opp_press_pg", "opp_mt", "opp_pg_qa"]].rename(columns={"team_n": "opp_n"}),
            on=["season", "week", "opp_n"],
            how="left",
        )
    for c, dv in (("opp_ypt", 7.0), ("opp_cmp", 0.64), ("opp_press_pg", 12.0), ("opp_mt", 0.10), ("opp_pg_qa", 3.2)):
        if c not in ps.columns:
            ps[c] = dv
        else:
            ps[c] = ps[c].fillna(dv)

    # Strictly causal shifted stats per (season, player)
    stat_cols = (
        "receiving_yards", "receptions", "targets", "rushing_yards", "carries",
        "passing_yards", "completions", "attempts", "offense_pct", "target_share", "air_yards_share",
        "avg_separation", "avg_cushion", "avg_yac_above_expectation",
        "rush_yards_over_expected_per_att", "percent_attempts_gte_eight_defenders",
        "avg_time_to_throw", "rec_yards_gained_exp", "rec_yards_gained_diff",
        "receptions_exp", "receptions_diff", "rush_yards_gained_exp", "rush_yards_gained_diff",
        "pass_yards_gained_exp", "pass_yards_gained_diff", "pass_completions_exp", "total_touchdown_exp",
        "tot_tds", "passing_tds_f", "passing_ints_f", "fg_made_f", "fg_att_f",
    )
    ps = ps.sort_values(["nk", "season", "week"]).reset_index(drop=True)
    # Chronological career GP for Szekely combine prior decay (strictly to 0 at >= 4 career games)
    ps["career_gp"] = ps.groupby("nk").cumcount()
    ps["szekely_combine_prior"] = ps["combine_speed_z"].fillna(0.0) * np.maximum(0.0, 1.0 - ps["career_gp"] / 4.0) * 0.15

    # Vectorized Polars strictly-causal shifted expanding & L3 rolling means per (season, nk)
    ps = ps.sort_values(["season", "nk", "week"]).reset_index(drop=True)
    present_stat_cols = [c for c in stat_cols if c in ps.columns]
    for c in present_stat_cols:
        ps[c] = pd.to_numeric(ps[c], errors="coerce").astype("float64")
    pl_df = pl.from_pandas(ps[["season", "nk", "week"] + present_stat_cols])
    sh_exprs: list[pl.Expr] = [
        pl.int_range(pl.len()).over(["season", "nk"]).alias("lag_gp"),
        *[pl.col(col).shift(1).over(["season", "nk"]).alias(f"_sh_{col}") for col in present_stat_cols],
    ]
    pl_sh = pl_df.select(["season", "nk"] + []).with_columns(sh_exprs) if False else pl_df.with_columns(sh_exprs)
    agg_exprs: list[pl.Expr] = [pl.col("lag_gp")]
    for col in present_stat_cols:
        scol = f"_sh_{col}"
        agg_exprs.append(
            (pl.col(scol).fill_null(0.0).cum_sum().over(["season", "nk"]) / pl.col(scol).is_not_null().cast(pl.Float64).cum_sum().over(["season", "nk"]))
            .alias(f"szn_{col}")
        )
        agg_exprs.append(
            pl.col(scol).rolling_mean(window_size=3, min_samples=1).over(["season", "nk"]).alias(f"l3_{col}")
        )
    pl_lags = pl_sh.select(agg_exprs).to_pandas()
    # C-speed pandas expanding median ONLY on the 7 continuous target columns
    med_targets = ("receiving_yards", "receptions", "rushing_yards", "carries", "passing_yards", "completions", "attempts")
    grp_med = ps.groupby(["season", "nk"], sort=False)
    med_cols = {
        f"med_{c}": grp_med[c].shift(1).groupby([ps["season"], ps["nk"]], sort=False).expanding().median().reset_index(level=[0, 1], drop=True)
        for c in med_targets if c in ps.columns
    }
    ps = pd.concat([ps, pl_lags, pd.DataFrame(med_cols, index=ps.index)], axis=1)
    ps["snap_vel"] = (ps["l3_offense_pct"] - ps["szn_offense_pct"]).fillna(0.0)

    # Vacated team target/carry share proxy: team lagged top-3 share shortfall from injured teammates
    ps["vacated_team_role_boost"] = 0.0
    inj16_24 = _load_w_or_fallback(repo_root, "injuries_2016_2024.parquet")
    inj_list = [inj16_24] if not inj16_24.empty else []
    for fn in ("injuries_2025.csv", "injuries_2026.csv"):
        cp = repo_root / "data" / "nflverse" / fn
        if cp.is_file():
            inj_list.append(pd.read_csv(cp, low_memory=False))
    if inj_list:
        inj = pd.concat(inj_list, ignore_index=True)
        inj["season"] = pd.to_numeric(inj["season"], errors="coerce")
        inj["week"] = pd.to_numeric(inj["week"], errors="coerce")
        inj = inj.dropna(subset=["season", "week"])
        inj["season"] = inj["season"].astype(int)
        inj["week"] = inj["week"].astype(int)
        inj = inj[(inj["season"] >= int(min_season)) & (inj["season"] <= int(max_season)) & ((inj["season"] < 2026) | (inj["week"] <= int(max_week_2026)))].copy()
        inj = inj[inj["report_status"].fillna("").astype(str).str.upper().isin({"OUT", "DOUBTFUL"})]
        inj["nk"] = inj["full_name"].map(norm_player)
        inj["team_n"] = inj["team"].map(norm_team)
        share_ref = ps[["season", "week", "team_n", "nk", "position", "szn_target_share"]].dropna(subset=["szn_target_share"])
        out_m = inj.merge(share_ref, on=["season", "week", "team_n", "nk"], how="inner")
        if not out_m.empty:
            vac_tm = out_m.groupby(["season", "week", "team_n"], as_index=False)["szn_target_share"].sum().rename(
                columns={"szn_target_share": "team_vacated_share"}
            )
            ps = ps.merge(vac_tm, on=["season", "week", "team_n"], how="left")
            ps["vacated_team_role_boost"] = ps["team_vacated_share"].fillna(0.0).clip(0.0, 0.45)

    return ps


def evaluate_8season_all_11_prop_markets(repo_root: Path = REPO_ROOT) -> dict[str, Any]:
    """Train on 2018-2025 (plus W1-10 causality checks) and evaluate all 11 prop markets OOS."""
    df = _build_8season_prop_warehouse_frame(repo_root, min_season=2018, max_season=2026, max_week_2026=10)
    if df.empty:
        return {"error": "empty_warehouse"}

    tr_mask = (df["season"] < 2026)
    va_mask = (df["season"] == 2026)

    # 7 Continuous quantile markets trained on 8 seasons (2018-2025 -> 2026 W1-10 strict OOS!)
    cont_results: dict[str, Any] = {}
    pooled_hits, pooled_total = 0, 0
    cont_specs = {
        "rec_yds": ("receiving_yards", ("WR", "TE", "RB"), ["med_receiving_yards", "szn_receiving_yards", "l3_receiving_yards", "szn_targets", "l3_targets", "szn_offense_pct", "l3_offense_pct", "snap_vel", "vacated_team_role_boost", "szn_target_share", "szn_air_yards_share", "szn_avg_separation", "szn_avg_yac_above_expectation", "szn_rec_yards_gained_exp", "l3_rec_yards_gained_exp", "szn_rec_yards_gained_diff", "szekely_combine_prior", "dvp_rec", "opp_ypt", "opp_cmp", "opp_press_pg", "opp_pg_qa", "implied_pts", "team_spread", "total_line", "is_dome", "wind_c"]),
        "receptions": ("receptions", ("WR", "TE", "RB"), ["med_receptions", "szn_receptions", "l3_receptions", "szn_targets", "l3_targets", "szn_offense_pct", "l3_offense_pct", "snap_vel", "vacated_team_role_boost", "szn_target_share", "szn_avg_separation", "szn_receptions_exp", "l3_receptions_exp", "szn_receptions_diff", "dvp_rec", "opp_ypt", "opp_cmp", "opp_press_pg", "implied_pts", "team_spread", "total_line", "is_dome", "wind_c"]),
        "rush_yds": ("rushing_yards", ("RB",), ["med_rushing_yards", "szn_rushing_yards", "l3_rushing_yards", "szn_carries", "l3_carries", "szn_offense_pct", "l3_offense_pct", "snap_vel", "szn_rush_yards_over_expected_per_att", "szn_percent_attempts_gte_eight_defenders", "szn_rush_yards_gained_exp", "l3_rush_yards_gained_exp", "szn_rush_yards_gained_diff", "szekely_combine_prior", "dvp_rush", "opp_mt", "opp_press_pg", "implied_pts", "team_spread", "total_line", "is_dome", "wind_c"]),
        "rush_att": ("carries", ("RB",), ["med_carries", "szn_carries", "l3_carries", "szn_offense_pct", "l3_offense_pct", "snap_vel", "szn_percent_attempts_gte_eight_defenders", "szn_rush_yards_gained_exp", "szn_total_touchdown_exp", "dvp_rush", "opp_press_pg", "implied_pts", "team_spread", "total_line", "is_dome", "wind_c"]),
        "pass_yds": ("passing_yards", ("QB",), ["med_passing_yards", "szn_passing_yards", "l3_passing_yards", "szn_attempts", "l3_attempts", "szn_pass_yards_gained_exp", "l3_pass_yards_gained_exp", "szn_pass_yards_gained_diff", "dvp_pass", "opp_ypt", "opp_cmp", "opp_press_pg", "opp_pg_qa", "implied_pts", "team_spread", "total_line", "is_dome", "wind_c"]),
        "pass_comp": ("completions", ("QB",), ["med_completions", "szn_completions", "l3_completions", "szn_attempts", "l3_attempts", "szn_pass_completions_exp", "szn_pass_yards_gained_exp", "dvp_pass", "opp_ypt", "opp_cmp", "opp_press_pg", "opp_pg_qa", "implied_pts", "team_spread", "total_line", "is_dome", "wind_c"]),
        "pass_att": ("attempts", ("QB",), ["med_attempts", "szn_attempts", "l3_attempts", "szn_completions", "l3_completions", "szn_pass_yards_gained_exp", "dvp_pass", "opp_ypt", "opp_cmp", "opp_press_pg", "opp_pg_qa", "implied_pts", "team_spread", "total_line", "is_dome", "wind_c"]),
    }

    trained_models: dict[str, Any] = {}
    for mkt, (col, poses, fcols) in cont_specs.items():
        tr_sub = df.loc[tr_mask & df["position"].isin(poses) & (df["lag_gp"] >= 3) & (df["offense_pct"].fillna(0) >= 0.20)].copy()
        va_sub = df.loc[va_mask & df["position"].isin(poses) & (df["lag_gp"] >= 3) & (df["offense_pct"].fillna(0) >= 0.20)].copy()
        use_cols = [c for c in fcols if c in tr_sub.columns]
        meds = tr_sub[use_cols].median().fillna(0.0)
        q50 = HistGradientBoostingRegressor(
            loss="quantile", quantile=0.50, max_depth=3, learning_rate=0.04,
            max_iter=150, min_samples_leaf=35, l2_regularization=12.0, random_state=42,
        ).fit(tr_sub[use_cols].fillna(meds), pd.to_numeric(tr_sub[col], errors="coerce").fillna(0.0))
        q25 = HistGradientBoostingRegressor(
            loss="quantile", quantile=0.25, max_depth=3, learning_rate=0.04,
            max_iter=150, min_samples_leaf=35, l2_regularization=12.0, random_state=42,
        ).fit(tr_sub[use_cols].fillna(meds), pd.to_numeric(tr_sub[col], errors="coerce").fillna(0.0))
        q75 = HistGradientBoostingRegressor(
            loss="quantile", quantile=0.75, max_depth=3, learning_rate=0.04,
            max_iter=150, min_samples_leaf=35, l2_regularization=12.0, random_state=42,
        ).fit(tr_sub[use_cols].fillna(meds), pd.to_numeric(tr_sub[col], errors="coerce").fillna(0.0))
        trained_models[mkt] = {"q25": q25, "q50": q50, "q75": q75, "meds": meds, "fcols": use_cols, "target_col": col, "poses": set(poses)}

        p50 = np.maximum(0.0, q50.predict(va_sub[use_cols].fillna(meds)))
        base_med = va_sub[f"med_{col}"].fillna(0.0).to_numpy()
        yva = pd.to_numeric(va_sub[col], errors="coerce").fillna(0.0).to_numpy()
        diff = p50 - base_med
        min_med = 8.0 if "yards" in col else 1.5
        min_diff = 3.5 if "yards" in col else 0.4
        valid = (base_med >= min_med) & (np.abs(diff) >= min_diff) & (np.abs(yva - base_med) > 1e-9)
        n_ev = int(np.sum(valid))
        n_hits = int(np.sum(((diff[valid] > 0) & (yva[valid] > base_med[valid])) | ((diff[valid] < 0) & (yva[valid] < base_med[valid])))) if n_ev else 0
        pooled_hits += n_hits
        pooled_total += n_ev
        cont_results[mkt] = {
            "n_train": int(len(tr_sub)),
            "n_eval": n_ev,
            "n_hits": n_hits,
            "oos_dir_hit_rate": round(float(n_hits / max(1, n_ev)), 4),
            "base_mae": round(float(np.mean(np.abs(yva - base_med))), 3) if len(yva) else None,
            "q50_mae": round(float(np.mean(np.abs(yva - p50))), 3) if len(yva) else None,
        }

    # 4 Discrete / Count markets (Zero blanket bans: anytime_td, pass_tds, ints, fg_made)
    discrete_results: dict[str, Any] = {}
    disc_specs = {
        "anytime_td": ("any_td", ("WR", "TE", "RB"), 0.5, ["szn_tot_tds", "l3_tot_tds", "szn_total_touchdown_exp", "l3_total_touchdown_exp", "szn_offense_pct", "szn_target_share", "dvp_td", "implied_pts", "total_line", "team_spread"]),
        "pass_tds": ("passing_tds_f", ("QB",), 1.5, ["szn_passing_tds_f", "l3_passing_tds_f", "szn_total_touchdown_exp", "dvp_pass", "opp_pg_qa", "implied_pts", "total_line", "wind_c", "is_dome"]),
        "ints": ("passing_ints_f", ("QB",), 0.5, ["szn_passing_ints_f", "l3_passing_ints_f", "szn_attempts", "opp_press_pg", "opp_pg_qa", "opp_cmp", "team_spread", "wind_c"]),
        "fg_made": ("fg_made_f", ("K",), 1.5, ["szn_fg_made_f", "l3_fg_made_f", "szn_fg_att_f", "l3_fg_att_f", "dvp_fg", "implied_pts", "total_line", "wind_c", "is_dome"]),
    }
    disc_models: dict[str, Any] = {}
    for mkt, (col, poses, thresh, fcols) in disc_specs.items():
        tr_sub = df.loc[tr_mask & df["position"].isin(poses) & (df["lag_gp"] >= 3)].copy()
        va_sub = df.loc[va_mask & df["position"].isin(poses) & (df["lag_gp"] >= 3)].copy()
        if mkt != "fg_made":
            tr_sub = tr_sub[tr_sub["offense_pct"].fillna(0) >= 0.20]
            va_sub = va_sub[va_sub["offense_pct"].fillna(0) >= 0.20]
        use_cols = [c for c in fcols if c in tr_sub.columns]
        meds = tr_sub[use_cols].median().fillna(0.0)
        ytr_bin = (pd.to_numeric(tr_sub[col], errors="coerce").fillna(0.0) > thresh).astype(float).to_numpy()
        yva_bin = (pd.to_numeric(va_sub[col], errors="coerce").fillna(0.0) > thresh).astype(float).to_numpy()
        clf = Pipeline([
            ("imp", SimpleImputer(strategy="median")),
            ("sc", StandardScaler()),
            ("lr", LogisticRegression(C=0.25, max_iter=400, random_state=42)),
        ]).fit(tr_sub[use_cols].fillna(meds), ytr_bin)
        p_va = np.clip(clf.predict_proba(va_sub[use_cols].fillna(meds))[:, 1], 0.02, 0.98)
        disc_models[mkt] = {"clf": clf, "meds": meds, "fcols": use_cols, "poses": set(poses), "thresh": thresh}
        m_ev = _eval_binary_probs(yva_bin, p_va)
        m_ev["n_train"] = int(len(tr_sub))
        discrete_results[mkt] = m_ev

    # Also test Nov 22 Pinnacle 360 full-board replay with the 8-season Q50 models + discrete probability blend
    pin = json.loads((repo_root / "data" / "engine" / "nov22_sun_mon_pinnacle_360_pricecheck_2026_11_21.json").read_text(encoding="utf-8"))
    v17 = json.loads((repo_root / "data" / "engine" / "nov22_cycle17_oos_verdicts_2026_11_23.json").read_text(encoding="utf-8"))
    pkg = json.loads((repo_root / "data" / "engine" / "nov22_sun_mon_presim_reasoning_package_2026_11_21.json").read_text(encoding="utf-8"))
    actuals = load_settled_week11_sunday_ground_truth(repo_root)
    snaps = build_asof_player_and_defense_snapshots(repo_root, season=2026, as_of_week=10)
    c17_by_key = {(norm_player(x["player"]), x["market"]): x for x in v17.get("player_prop_verdicts") or []}
    gwx = {g["matchup"]: g["weather"] for g in pkg.get("games") or []}

    # Enrich snapshots with 2026 W1-10 discrete lags & kicker FG stats from 8-season frame
    w10_df = df[(df["season"] == 2026) & (df["week"] <= 10)].copy()
    for nk, grp in w10_df.sort_values("week").groupby("nk"):
        slot = snaps["players"].get(str(nk))
        if slot is None:
            continue
        for c in ("tot_tds", "passing_tds_f", "passing_ints_f", "fg_made_f", "fg_att_f", "total_touchdown_exp"):
            if c in grp.columns:
                vals = grp[c].dropna()
                slot[f"szn_{c}"] = float(vals.mean()) if len(vals) else 0.0
                slot[f"l3_{c}"] = float(vals.tail(3).mean()) if len(vals) else 0.0
        slot["vacated_team_role_boost"] = float(grp["vacated_team_role_boost"].iloc[-1]) if "vacated_team_role_boost" in grp.columns else 0.0
        slot["szekely_combine_prior"] = float(grp["szekely_combine_prior"].iloc[-1]) if "szekely_combine_prior" in grp.columns else 0.0

    tiers_acc: dict[str, list[tuple[int, float]]] = {"SNIPER_TIER_A": [], "STANDARD_TIER_B": [], "RESEARCH_TIER_C": []}
    q50_abs, c17_abs = [], []
    for matchup, pg in sorted((pin.get("games") or {}).items()):
        if matchup not in actuals["games"]:
            continue
        aw, hm = matchup.split("@")
        fg = (pg.get("periods") or {}).get("full_game") or {}
        tot_l = float((fg.get("total") or {}).get("line") or 45.0)
        hm_sp = -float((fg.get("spread") or {}).get("home_line") or 0.0)
        wx = gwx.get(matchup, {})
        is_dome = 1.0 if wx.get("indoor") else 0.0
        wind_c = 0.0 if is_dome else float(wx.get("wind_mph", 5.0))

        for pp in pg.get("player_props") or []:
            mkt = str(pp.get("market") or "")
            ln_raw = pp.get("line")
            if ln_raw is None:
                continue
            ln = float(ln_raw)
            nk = norm_player(pp["player"])
            c17 = c17_by_key.get((nk, mkt))
            if not c17:
                continue
            tm = norm_team(c17["team"])
            opp = norm_team(hm if tm == norm_team(aw) else aw)
            act_rec = actuals["players_by_key"].get(f"{nk}|{tm}")
            if not act_rec or mkt not in act_rec:
                continue
            actual_val = float(act_rec[mkt])
            if abs(actual_val - ln) < 1e-9:
                continue

            fo = float(pp.get("fair_over_prob") or 0.5)
            fu = float(pp.get("fair_under_prob") or 0.5)
            raw_p = float(c17.get("raw_model_prob") or 0.5)
            sim_over = raw_p if str(c17.get("direction")).upper() == "OVER" else (1.0 - raw_p)
            p_snap = snaps["players"].get(nk)
            sp_tm = hm_sp if tm == norm_team(hm) else -hm_sp
            gctx = {"implied_pts": 0.5 * (tot_l + sp_tm), "team_spread": sp_tm, "total_line": tot_l, "is_dome": is_dome, "wind_c": wind_c}

            q_out = None
            if p_snap and p_snap.get("gp", 0) >= 4 and mkt in trained_models:
                q_out = predict_player_prop_quantiles(
                    trained_models, mkt, p_snap, snaps["dvp"].get((opp, p_snap["pos"])), snaps["adv_def"].get(opp), gctx, line=ln
                )
            elif p_snap and mkt in disc_models:
                dm = disc_models[mkt]
                if p_snap.get("pos") in dm["poses"] or mkt == "fg_made":
                    dvp = snaps["dvp"].get((opp, p_snap.get("pos", "WR")), {})
                    adv = snaps["adv_def"].get(opp, {})
                    rdict = {**p_snap, **gctx, "dvp_td": dvp.get("dvp_rec", 1.0), "dvp_pass": dvp.get("dvp_pass", 1.0), "dvp_fg": 1.0, "opp_press_pg": adv.get("opp_press_pg", 12.0), "opp_cmp": adv.get("opp_cmp", 0.64), "opp_pg_qa": 3.2}
                    xdf = pd.DataFrame([{c: rdict.get(c, np.nan) for c in dm["fcols"]}]).fillna(dm["meds"])
                    p_disc_over = float(dm["clf"].predict_proba(xdf)[0, 1])
                    q_out = {"p_q50_over": p_disc_over, "q50": None}

            tri = score_tri_signal_prop_conjunction(
                market=mkt,
                pinnacle_fair_over=fo,
                pinnacle_fair_under=fu,
                sim_over_prob=sim_over,
                q50_over_prob=q_out.get("p_q50_over") if q_out else None,
                line=ln,
                q50=q_out.get("q50") if q_out else None,
                has_verified_catalyst=bool(str(c17.get("status") or "").upper() == "Q"),
                snap_velocity=q_out.get("snap_velocity") if q_out else None,
                opp_ypt=q_out.get("opp_ypt") if q_out else None,
                opp_dvp=q_out.get("dvp_index") if q_out else None,
            )
            direction = tri["side"]
            won = int((actual_val > ln) if direction == "OVER" else (actual_val < ln))
            tiers_acc[tri["tier"]].append((won, tri["p_tri"]))
            if q_out and q_out.get("q50") is not None:
                q50_abs.append(abs(float(q_out["q50"]) - actual_val))
                c17_abs.append(abs(float(c17.get("sim_mean") or 0.0) - actual_val))

    replay_summary: dict[str, Any] = {
        "cycle17_mae_on_matched": round(float(np.mean(c17_abs)), 3) if c17_abs else None,
        "wave_l_8season_q50_mae": round(float(np.mean(q50_abs)), 3) if q50_abs else None,
    }
    for tname, items in tiers_acc.items():
        if items:
            wins = sum(w for w, _ in items)
            n = len(items)
            brier = float(np.mean([(p - w) ** 2 for w, p in items]))
            replay_summary[tname] = {"n": n, "wins": wins, "losses": n - wins, "hit_rate": round(wins / n, 4), "brier": round(brier, 5)}
        else:
            replay_summary[tname] = {"n": 0, "wins": 0, "losses": 0, "hit_rate": None, "brier": None}

    return {
        "train_seasons": "2018-2025",
        "oos_eval_season": "2026 W1-W10 (strict zero-leakage)",
        "continuous_7_markets_2026_oos": {
            "by_market": cont_results,
            "pooled": {"n_eval": pooled_total, "n_hits": pooled_hits, "oos_dir_hit_rate": round(pooled_hits / max(1, pooled_total), 4)},
        },
        "discrete_4_markets_2026_oos": discrete_results,
        "nov22_pinnacle360_11market_replay": replay_summary,
    }


def compute_empirical_snap_state_calibration(repo_root: Path = REPO_ROOT) -> dict[str, Any]:
    """Compute true PBP (down_bucket, half, score_state) pass & explosive rates fixing Week 11 sim bias."""
    pbp_p = repo_root / "data" / "nflverse" / "pbp_2026_w1_w11.parquet"
    if not pbp_p.is_file():
        return {"ok": False, "reason": "pbp_missing"}
    pbp = pd.read_parquet(pbp_p, columns=["play_type", "down", "qtr", "score_differential", "yards_gained", "qb_scramble", "pass_attempt", "rush_attempt"])
    scrim = pbp[pbp["play_type"].isin(["pass", "run"]) & pbp["down"].isin([1, 2, 3, 4]) & pbp["qtr"].isin([1, 2, 3, 4])].copy()
    scrim["is_pass"] = (scrim["play_type"] == "pass").astype(float)
    scrim["is_explosive"] = (pd.to_numeric(scrim["yards_gained"], errors="coerce").fillna(0.0) >= 15.0).astype(float)
    scrim["down_bucket"] = np.where(scrim["down"].isin([1, 2]), "early_down_1_2", "late_down_3_4")
    scrim["half"] = np.where(scrim["qtr"].isin([1, 2]), "H1", "H2")
    sd = pd.to_numeric(scrim["score_differential"], errors="coerce").fillna(0.0)
    scrim["score_state"] = np.where(sd >= 7.0, "leading_7plus", np.where(sd <= -7.0, "trailing_7plus", "neutral_within_6"))

    cells: dict[str, Any] = {}
    for (db, hf, ss), grp in scrim.groupby(["down_bucket", "half", "score_state"]):
        cells[f"{db}|{hf}|{ss}"] = {
            "n_snaps": int(len(grp)),
            "empirical_pass_rate": round(float(grp["is_pass"].mean()), 4),
            "empirical_explosive_15plus_rate": round(float(grp["is_explosive"].mean()), 4),
        }
    return {"ok": True, "total_scrimmage_snaps": int(len(scrim)), "cells": cells}


def load_learned_10season_weights_and_snap_priors(repo_root: Path = REPO_ROOT) -> dict[str, Any]:
    """Fail-open loader for empirically learned 10-season weights and PBP snap-state priors."""
    p = Path(repo_root) / "data" / "engine" / "learned_10season_factor_weights_2026.json"
    if not p.is_file():
        return {"ok": False, "cells": {}, "learned_standardized_weights": {}}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        return {
            "ok": True,
            "weights_sha256": data.get("weights_sha256"),
            "learned_standardized_weights": data.get("learned_standardized_weights") or {},
            "cells": (data.get("empirical_snap_state_calibration") or {}).get("cells") or {},
        }
    except Exception:
        return {"ok": False, "cells": {}, "learned_standardized_weights": {}}
