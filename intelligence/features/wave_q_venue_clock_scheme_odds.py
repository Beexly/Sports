"""Wave Q: Venue Noise, Clock IQ, Scheme Tells, Multi-Book Overround, OT Early-Pressure & 26-Season OOS Benchmark.

Clean-room Python modules extracted from Wave Q Kaggle datasets:
- `nightlydata/nfl-analytics-open-data` (CC-BY-4.0): stadium crowd noise z-scores & false-start efficacy,
  coach 2-minute drill POE & clock IQ, formation predictability tells (`tell.gun` vs `tell.under`),
  and deserved vs actual score margin gaps.
- `kirkins/nfl-nba-sportsbook-odds`: exact pregame snapshot selection (max distinct books, latest tie-break,
  excluding mirror feeds), two-way overround (`p_a + p_b - 1`), and cross-book point-dispersion range.
- `justindemirtas/offensive-tackle-analysis` (research-learn-only): `<2.5s` early-pressure EPA cliff &
  nested player-level LOOCV baseline audit.
- `kaitoland/nfl-play-by-play-1999-2026-weekly-ml-ready` (CC-BY-4.0): 26-season (`2001-2026`, ~6,400+ games)
  expanding-window walk-forward evaluation combining market lines, Alam aero drag, causal EWMA EPA/luck,
  and H2O-3 causal Target Encoding (`referee`, `coach`, `stadium`).
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from intelligence.features.unified_10season_game_intelligence_engine import h2o_sigmoid_blended_target_encode
from intelligence.models.h2o_superlearner_stacked_ensemble import (
    combine_superlearner_predictions,
    fit_nonnegative_superlearner_weights,
)
from intelligence.models.ocr_extracted_physics_and_trench_equations import aerodynamic_drag_and_weather_suppression
from intelligence.models.unified_multi_season_weighted_engine import _eval_ats_tiers, _eval_binary_probs


def load_nightlydata_venue_noise(base_dir: Path) -> pd.DataFrame:
    p = Path(base_dir) / "loud-venues.csv"
    if not p.is_file():
        return pd.DataFrame()
    df = pd.read_csv(p, low_memory=False)
    for c in ("noise", "fsEff", "toEff", "t3Eff", "pre", "fs", "homeWin", "cover", "z"):
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def load_nightlydata_clock_iq(base_dir: Path) -> pd.DataFrame:
    p = Path(base_dir) / "clock-teams.csv"
    if not p.is_file():
        return pd.DataFrame()
    df = pd.read_csv(p, low_memory=False)
    for c in ("iq", "drill.drives", "drill.pts", "drill.exp", "drill.poe", "burnedPg", "closing.rate"):
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def load_nightlydata_scheme_tells(base_dir: Path) -> pd.DataFrame:
    p = Path(base_dir) / "scheme-teams.csv"
    if not p.is_file():
        return pd.DataFrame()
    df = pd.read_csv(p, low_memory=False)
    for c in ("tell.gun", "tell.under", "tell.gap", "tell.rank", "snaps", "ftnSnaps"):
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def load_nightlydata_deserved_margin_gaps(base_dir: Path) -> pd.DataFrame:
    p = Path(base_dir) / "market-games.csv"
    if not p.is_file():
        return pd.DataFrame()
    df = pd.read_csv(p, low_memory=False)
    for c in ("week", "hs", "as", "line", "real", "deserved", "gap"):
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def american_to_implied_prob(odds: float) -> float:
    o = float(odds)
    if o == 0.0:
        return 0.5
    if o < 0.0:
        return (-o) / (-o + 100.0)
    return 100.0 / (o + 100.0)


def compute_two_way_overround(price_a: float, price_b: float) -> float:
    """Exact two-way sportsbook vig / overround (`p_a + p_b - 1.0`)."""
    return float(american_to_implied_prob(price_a) + american_to_implied_prob(price_b) - 1.0)


def select_comparable_pregame_quotes(df: pd.DataFrame) -> pd.DataFrame:
    """Exact `kirkins/nfl-nba-sportsbook-odds` comparable pregame snapshot selection.

    1. Keep scheduled status (`status == 'scheduled'` when present) with `collected_at < start_time`.
    2. Exclude mirror feeds (`is_mirror == True` / `'true'` / `1` when column exists).
    3. For each `(league, event_id, market)`, pick timestamp with max distinct books (latest capture breaks ties).
    4. Keep snapshots with `>= 2` distinct books.
    """
    if df.empty:
        return df.copy()
    sub = df.copy()
    if "status" in sub.columns:
        sub = sub[sub["status"].astype(str).str.lower() == "scheduled"].copy()
    if "is_mirror" in sub.columns:
        mir = sub["is_mirror"].astype(str).str.lower().isin({"true", "1", "yes"})
        sub = sub[~mir].copy()
    if "collected_at" in sub.columns and "start_time" in sub.columns:
        ct = pd.to_datetime(sub["collected_at"], utc=True, errors="coerce")
        st = pd.to_datetime(sub["start_time"], utc=True, errors="coerce")
        sub = sub[ct.notna() & st.notna() & (ct < st)].copy()
        sub["_ct"] = ct.loc[sub.index]
    else:
        sub["_ct"] = pd.Timestamp.now("UTC")

    if sub.empty:
        return sub

    group_cols = [c for c in ("league", "event_id", "market") if c in sub.columns]
    ts_col = "collected_at" if "collected_at" in sub.columns else "_ct"
    book_col = "book_key" if "book_key" in sub.columns else ("bookmaker" if "bookmaker" in sub.columns else "book")

    counts = (
        sub.groupby(group_cols + [ts_col], as_index=False)
        .agg(_n_books=(book_col, "nunique"), _ts=("_ct", "max"))
        .sort_values(group_cols + ["_n_books", "_ts"], ascending=[True] * len(group_cols) + [False, False])
    )
    winners = counts[counts["_n_books"] >= 2].drop_duplicates(subset=group_cols, keep="first")
    selected = sub.merge(winners[group_cols + [ts_col]], on=group_cols + [ts_col], how="inner")
    return selected.drop(columns=["_ct"], errors="ignore").reset_index(drop=True)


def summarize_sportsbook_vig_and_dispersion(df: pd.DataFrame) -> dict[str, Any]:
    """Compute per-league/market overround book rankings and cross-book spread/total range stats."""
    from intelligence.features.deep_repo_algorithms_wave_r import deduplicate_mirror_books, devig_power, devig_shin

    comp = select_comparable_pregame_quotes(deduplicate_mirror_books(df))
    if comp.empty:
        return {"comparable_quotes": 0, "overround_by_league_market": {}, "line_dispersion": {}}

    p1_col = next((c for c in ("selection_a_american", "price_1", "odds_1", "outcome_1_odds", "home_odds", "over_odds") if c in comp.columns), None)
    p2_col = next((c for c in ("selection_b_american", "price_2", "odds_2", "outcome_2_odds", "away_odds", "under_odds") if c in comp.columns), None)
    book_col = "book_key" if "book_key" in comp.columns else ("bookmaker" if "bookmaker" in comp.columns else "book")

    if "selection_a_implied_probability" in comp.columns and "selection_b_implied_probability" in comp.columns:
        pa_s = pd.to_numeric(comp["selection_a_implied_probability"], errors="coerce")
        pb_s = pd.to_numeric(comp["selection_b_implied_probability"], errors="coerce")
        comp = comp[pa_s.notna() & pb_s.notna()].copy()
        comp["_overround"] = (pa_s.loc[comp.index] + pb_s.loc[comp.index] - 1.0).astype(float)
        comp["_pow_a"] = [devig_power(float(a), float(b))[0] for a, b in zip(pa_s.loc[comp.index], pb_s.loc[comp.index])]
        comp["_shin_a"] = [devig_shin(float(a), float(b))[0] for a, b in zip(pa_s.loc[comp.index], pb_s.loc[comp.index])]
    elif "overround_pct" in comp.columns:
        comp = comp[comp["overround_pct"].notna()].copy()
        comp["_overround"] = pd.to_numeric(comp["overround_pct"], errors="coerce") / 100.0
    elif p1_col and p2_col:
        comp = comp[comp[p1_col].notna() & comp[p2_col].notna()].copy()
        comp["_overround"] = [
            compute_two_way_overround(float(a), float(b)) for a, b in zip(comp[p1_col], comp[p2_col])
        ]
    else:
        comp["_overround"] = np.nan

    vig_summary: dict[str, list[dict[str, Any]]] = {}
    if "league" in comp.columns and "market" in comp.columns and comp["_overround"].notna().any():
        for (lg, mkt), grp in comp.groupby(["league", "market"]):
            rows = []
            for bk, bgrp in grp.groupby(book_col):
                ov = bgrp["_overround"].dropna()
                if ov.empty:
                    continue
                rows.append({
                    "book": str(bk),
                    "quotes": int(len(ov)),
                    "mean_overround_pct": round(float(ov.mean() * 100.0), 3),
                    "median_overround_pct": round(float(ov.median() * 100.0), 3),
                })
            rows.sort(key=lambda x: x["mean_overround_pct"])
            vig_summary[f"{lg}::{mkt}"] = rows[:6]

    disp_summary: dict[str, dict[str, Any]] = {}
    line_col = next((c for c in ("point_1", "line", "point", "spread_or_total") if c in comp.columns), None)
    if line_col and "league" in comp.columns and "market" in comp.columns and "event_id" in comp.columns:
        sub_l = comp[comp[line_col].notna()].copy()
        sub_l["_line_num"] = pd.to_numeric(sub_l[line_col], errors="coerce")
        sub_l = sub_l[sub_l["_line_num"].notna()]
        for (lg, mkt), grp in sub_l.groupby(["league", "market"]):
            if str(mkt).lower() == "moneyline":
                continue
            ranges = grp.groupby("event_id")["_line_num"].agg(lambda s: float(s.max() - s.min()))
            if len(ranges):
                disp_summary[f"{lg}::{mkt}"] = {
                    "compared_events": int(len(ranges)),
                    "events_with_diff_lines": int((ranges > 1e-6).sum()),
                    "median_range_pts": round(float(ranges.median()), 3),
                    "max_range_pts": round(float(ranges.max()), 3),
                }

    return {
        "comparable_quotes": int(len(comp)),
        "comparable_events": int(comp["event_id"].nunique()) if "event_id" in comp.columns else 0,
        "overround_by_league_market": vig_summary,
        "line_dispersion": disp_summary,
    }


def summarize_ot_early_pressure_analysis(ot_dir: Path) -> dict[str, Any]:
    """Summarize `justindemirtas/offensive-tackle-analysis` early-pressure EPA cliff & LOOCV results."""
    d = Path(ot_dir)
    p34 = d / "OT_EPA_EarlyPressure_Player_Summary_34.csv"
    p5 = d / "OT_Phase5_Predictive_Model_Results.csv"
    out: dict[str, Any] = {"ok": False}
    if not p34.is_file():
        return out
    df34 = pd.read_csv(p34, low_memory=False)
    out = {
        "ok": True,
        "n_tackles_charted": int(len(df34)),
        "total_assessed_snaps": int(pd.to_numeric(df34["assessed"], errors="coerce").sum()),
        "mean_pressure_rate": round(float(pd.to_numeric(df34["pressure_rate"], errors="coerce").mean()), 5),
        "mean_early_pressure_rate_2p5s": round(float(pd.to_numeric(df34["early_pressure_rate_2p5s"], errors="coerce").mean()), 5),
        "mean_early_pressure_share_2p5s": round(float(pd.to_numeric(df34["early_pressure_share_2p5s"], errors="coerce").mean()), 5),
        "mean_epa_pressure_minus_clean": round(float(pd.to_numeric(df34["epa_pressure_minus_clean"], errors="coerce").mean()), 5),
    }
    if p5.is_file():
        df5 = pd.read_csv(p5, low_memory=False)
        sub = df5[df5["outcome"] == "Assessed pressure rate"][["feature_family", "LOOCV_RMSE", "exposure_weighted_RMSE"]].head(6)
        out["loocv_pressure_rate_benchmark"] = sub.to_dict(orient="records")
    return out


def _causal_ewma_vec(s: pd.Series, prior: float = 0.0, prior_weight: float = 4.0, span: int = 6) -> pd.Series:
    vals = pd.to_numeric(s, errors="coerce")
    sh = vals.shift(1)
    ew = sh.ewm(span=span, min_periods=1).mean()
    cnt = sh.expanding().count().fillna(0.0)
    w = cnt / (cnt + prior_weight)
    return (w * ew.fillna(prior) + (1.0 - w) * prior).astype(float)


def run_25season_kaitoland_walkforward_benchmark(kaitoland_dir: Path) -> dict[str, Any]:
    """Run strictly causal expanding-window walk-forward over 26 NFL seasons (`2001-2026`, `kaitoland`)."""
    d = Path(kaitoland_dir)
    gp = d / "games.csv"
    tgp = d / "team_games.csv"
    if not (gp.is_file() and tgp.is_file()):
        return {"ok": False, "reason": "kaitoland_csvs_missing"}

    games = pd.read_csv(gp, low_memory=False)
    tg = pd.read_csv(tgp, low_memory=False)
    games["season"] = pd.to_numeric(games["season"], errors="coerce")
    games["week"] = pd.to_numeric(games["week"], errors="coerce")
    games = games[
        (games["game_type"] == "REG")
        & (games["season"] >= 1999)
        & (games["season"] <= 2026)
        & games["spread_line"].notna()
        & games["total_line"].notna()
        & games["home_score"].notna()
        & games["away_score"].notna()
    ].copy()
    games["season"] = games["season"].astype(int)
    games["week"] = games["week"].astype(int)
    games = games.sort_values(["season", "week", "game_id"]).reset_index(drop=True)

    # Causal team stats from team_games
    tg["season"] = pd.to_numeric(tg["season"], errors="coerce").astype(int)
    tg["week"] = pd.to_numeric(tg["week"], errors="coerce").astype(int)
    tg = tg.sort_values(["team", "season", "week"]).reset_index(drop=True)
    for col in ("off_epa_per_play", "def_epa_per_play", "pass_epa_per_play", "rush_epa_per_play", "turnover_margin", "pass_rate", "success_rate"):
        if col not in tg.columns:
            tg[col] = 0.0
    tgrp = tg.groupby("team")
    tg["lag_off_epa"] = tgrp["off_epa_per_play"].transform(lambda s: _causal_ewma_vec(s, 0.0, 5.0, 6))
    tg["lag_def_epa"] = tgrp["def_epa_per_play"].transform(lambda s: _causal_ewma_vec(s, 0.0, 5.0, 6))
    tg["lag_pass_epa"] = tgrp["pass_epa_per_play"].transform(lambda s: _causal_ewma_vec(s, 0.0, 5.0, 6))
    tg["lag_to_margin"] = tgrp["turnover_margin"].transform(lambda s: _causal_ewma_vec(s, 0.0, 5.0, 5))
    tg["lag_pass_rate"] = tgrp["pass_rate"].transform(lambda s: _causal_ewma_vec(s, 0.56, 4.0, 6))
    tg["lag_succ"] = tgrp["success_rate"].transform(lambda s: _causal_ewma_vec(s, 0.44, 5.0, 6))

    hm_cols = tg[["game_id", "team", "lag_off_epa", "lag_def_epa", "lag_pass_epa", "lag_to_margin", "lag_pass_rate", "lag_succ"]].rename(
        columns={
            "team": "home_team",
            "lag_off_epa": "hm_off_epa", "lag_def_epa": "hm_def_epa", "lag_pass_epa": "hm_pass_epa",
            "lag_to_margin": "hm_to", "lag_pass_rate": "hm_pr", "lag_succ": "hm_succ",
        }
    )
    aw_cols = tg[["game_id", "team", "lag_off_epa", "lag_def_epa", "lag_pass_epa", "lag_to_margin", "lag_pass_rate", "lag_succ"]].rename(
        columns={
            "team": "away_team",
            "lag_off_epa": "aw_off_epa", "lag_def_epa": "aw_def_epa", "lag_pass_epa": "aw_pass_epa",
            "lag_to_margin": "aw_to", "lag_pass_rate": "aw_pr", "lag_succ": "aw_succ",
        }
    )
    df = games.merge(hm_cols, on=["game_id", "home_team"], how="left").merge(aw_cols, on=["game_id", "away_team"], how="left")

    df["spread_line"] = pd.to_numeric(df["spread_line"], errors="coerce")
    df["total_line"] = pd.to_numeric(df["total_line"], errors="coerce")
    df["home_score"] = pd.to_numeric(df["home_score"], errors="coerce")
    df["away_score"] = pd.to_numeric(df["away_score"], errors="coerce")
    df["margin_vs_spread"] = (df["home_score"] - df["away_score"]) - df["spread_line"]
    df["total_vs_line"] = (df["home_score"] + df["away_score"]) - df["total_line"]
    df["home_cover"] = np.where(df["margin_vs_spread"].abs() > 1e-6, (df["margin_vs_spread"] > 0).astype(float), np.nan)
    df["over_hit"] = np.where(df["total_vs_line"].abs() > 1e-6, (df["total_vs_line"] > 0).astype(float), np.nan)
    df["is_dome"] = df["roof"].fillna("").astype(str).str.lower().isin({"dome", "closed"}).astype(float)
    df["temp_clean"] = np.where(df["is_dome"] == 1.0, 70.0, pd.to_numeric(df["temp"], errors="coerce").fillna(58.0))
    df["wind_clean"] = np.where(df["is_dome"] == 1.0, 0.0, pd.to_numeric(df["wind"], errors="coerce").fillna(7.0))

    # Causal H2O-3 target encoding (ref, coach, stadium) + Alam aero drag
    ref_h: dict[str, list[tuple[float, float]]] = {}
    c_ats_h: dict[str, list[float]] = {}
    c_ovr_h: dict[str, list[float]] = {}
    stad_h: dict[str, list[float]] = {}
    aero_pass, aero_kick, aero_drop, ref_cov, ref_ovr, c_ats_d, c_ovr_s, st_ovr = [], [], [], [], [], [], [], []
    for r in df.itertuples(index=False):
        wx = aerodynamic_drag_and_weather_suppression(float(r.temp_clean), float(r.wind_clean), roof="dome" if float(r.is_dome) == 1.0 else "outdoors")
        aero_pass.append(wx["passing_suppression_index"])
        aero_kick.append(wx["kicking_difficulty_index"])
        aero_drop.append(wx["expected_total_drop_pts"])

        rn = str(getattr(r, "referee", "") or "").strip().lower()
        rh = ref_h.get(rn, [])
        rc = [x[0] for x in rh if not math.isnan(x[0])]
        ro = [x[1] for x in rh if not math.isnan(x[1])]
        ref_cov.append(h2o_sigmoid_blended_target_encode(len(rc), sum(rc), 0.5, 12.0, 18.0) - 0.5)
        ref_ovr.append(h2o_sigmoid_blended_target_encode(len(ro), sum(ro), 0.5, 12.0, 18.0) - 0.5)

        hc = str(getattr(r, "home_coach", "") or "").strip().lower()
        ac = str(getattr(r, "away_coach", "") or "").strip().lower()
        c_ats_d.append(
            h2o_sigmoid_blended_target_encode(len(c_ats_h.get(hc, [])), sum(c_ats_h.get(hc, [])), 0.5, 16.0, 24.0)
            - h2o_sigmoid_blended_target_encode(len(c_ats_h.get(ac, [])), sum(c_ats_h.get(ac, [])), 0.5, 16.0, 24.0)
        )
        c_ovr_s.append(
            (h2o_sigmoid_blended_target_encode(len(c_ovr_h.get(hc, [])), sum(c_ovr_h.get(hc, [])), 0.5, 16.0, 24.0) - 0.5)
            + (h2o_sigmoid_blended_target_encode(len(c_ovr_h.get(ac, [])), sum(c_ovr_h.get(ac, [])), 0.5, 16.0, 24.0) - 0.5)
        )
        sid = str(getattr(r, "stadium_id", "") or "").strip().upper()
        st_ovr.append(h2o_sigmoid_blended_target_encode(len(stad_h.get(sid, [])), sum(stad_h.get(sid, [])), 0.5, 20.0, 25.0) - 0.5)

        hc_v = float(r.home_cover) if pd.notna(r.home_cover) else float("nan")
        ov_v = float(r.over_hit) if pd.notna(r.over_hit) else float("nan")
        if rn:
            ref_h.setdefault(rn, []).append((hc_v, ov_v))
        if not math.isnan(hc_v):
            if hc: c_ats_h.setdefault(hc, []).append(hc_v)
            if ac: c_ats_h.setdefault(ac, []).append(1.0 - hc_v)
        if not math.isnan(ov_v):
            if hc: c_ovr_h.setdefault(hc, []).append(ov_v)
            if ac: c_ovr_h.setdefault(ac, []).append(ov_v)
            if sid: stad_h.setdefault(sid, []).append(ov_v)

    df["net_epa_diff"] = (df["hm_off_epa"].fillna(0) - df["hm_def_epa"].fillna(0)) - (df["aw_off_epa"].fillna(0) - df["aw_def_epa"].fillna(0))
    df["succ_diff"] = df["hm_succ"].fillna(0.44) - df["aw_succ"].fillna(0.44)
    df["to_luck_diff"] = df["hm_to"].fillna(0) - df["aw_to"].fillna(0)
    df["rest_diff"] = pd.to_numeric(df.get("home_rest"), errors="coerce").fillna(7.0) - pd.to_numeric(df.get("away_rest"), errors="coerce").fillna(7.0)
    df["short_week_diff"] = (pd.to_numeric(df.get("away_rest"), errors="coerce").fillna(7.0) <= 5.0).astype(float) - (pd.to_numeric(df.get("home_rest"), errors="coerce").fillna(7.0) <= 5.0).astype(float)
    df["div_game"] = pd.to_numeric(df.get("div_game"), errors="coerce").fillna(0.0)
    df["abs_spread"] = df["spread_line"].abs()
    df["is_home_dog"] = (df["spread_line"] < 0).astype(float)
    df["aero_pass"] = aero_pass
    df["aero_kick"] = aero_kick
    df["aero_drop"] = aero_drop
    df["ref_cov"] = ref_cov
    df["ref_ovr"] = ref_ovr
    df["c_ats_d"] = c_ats_d
    df["c_ovr_s"] = c_ovr_s
    df["st_ovr"] = st_ovr

    sp_cols = ["spread_line", "is_home_dog", "abs_spread", "is_dome", "net_epa_diff", "to_luck_diff", "rest_diff", "short_week_diff", "div_game", "ref_cov", "c_ats_d"]
    tot_cols = ["total_line", "is_dome", "aero_pass", "aero_kick", "aero_drop", "net_epa_diff", "to_luck_diff", "rest_diff", "div_game", "ref_ovr", "c_ovr_s", "st_ovr"]

    def _wf_superlearner(target_col: str, cols: list[str], shrink: float) -> dict[str, Any]:
        sub = df[df[target_col].notna()].copy().reset_index(drop=True)
        y = sub[target_col].astype(float).to_numpy()
        base_oof = np.full((len(sub), 3), np.nan, dtype=float)
        meta_p = np.full(len(sub), np.nan, dtype=float)
        ev_mask = np.zeros(len(sub), dtype=bool)
        for szn in range(2001, 2027):
            tr = sub.index[sub["season"] < szn].to_numpy()
            te = sub.index[sub["season"] == szn].to_numpy()
            if len(tr) < 120 or len(te) == 0:
                continue
            prior_m = ev_mask.copy()
            w = fit_nonnegative_superlearner_weights(base_oof[prior_m], y[prior_m]) if int(np.sum(prior_m)) >= 120 else np.full(3, 1.0 / 3.0)
            Xtr, ytr, Xte = sub.loc[tr, cols], y[tr], sub.loc[te, cols]
            mods = [
                Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler()), ("lr", LogisticRegression(C=0.04, max_iter=400, random_state=42))]),
                Pipeline([("imp", SimpleImputer(strategy="median")), ("rf", RandomForestClassifier(n_estimators=100, max_depth=4, min_samples_leaf=40, random_state=42))]),
                HistGradientBoostingClassifier(max_depth=2, learning_rate=0.025, max_iter=60, min_samples_leaf=50, l2_regularization=35.0, random_state=42),
            ]
            fp = np.zeros((len(te), 3), dtype=float)
            for j, m in enumerate(mods):
                fp[:, j] = 0.5 + shrink * (m.fit(Xtr, ytr).predict_proba(Xte)[:, 1] - 0.5)
            base_oof[te] = fp
            meta_p[te] = combine_superlearner_predictions(fp, w, metalearner_transform="none")
            ev_mask[te] = True

        ev = sub.loc[ev_mask].reset_index(drop=True)
        yv, pv = y[ev_mask], meta_p[ev_mask]
        out_m = ev["is_dome"].to_numpy() == 0.0
        dom_m = ev["is_dome"].to_numpy() == 1.0
        return {
            "seasons": "2001-2026",
            "overall": _eval_binary_probs(yv, pv),
            "overall_tiers": _eval_ats_tiers(yv, pv),
            "outdoor": _eval_binary_probs(yv[out_m], pv[out_m]),
            "outdoor_tiers": _eval_ats_tiers(yv[out_m], pv[out_m]),
            "dome": _eval_binary_probs(yv[dom_m], pv[dom_m]),
        }

    return {
        "ok": True,
        "games_1999_2026": int(len(df)),
        "spread_ats_26season": _wf_superlearner("home_cover", sp_cols, 0.40),
        "totals_ou_26season": _wf_superlearner("over_hit", tot_cols, 0.45),
    }
