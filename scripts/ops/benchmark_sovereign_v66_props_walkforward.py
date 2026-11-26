#!/usr/bin/env python3
"""Strictly Chronological Walk-Forward OOS Benchmark for Sovereign V66-Props (`BK-579P..BK-586P`).

Evaluates Sovereign V66-Props head-to-head against the legacy Quantile-50 & Tri-Signal Scalar-L2
prop engines across:
  1. 2026 NFL Weeks 4..11 (`train_week < eval_week`; zero future peek; zero bookmaker features in
     Stage 1-4) across 7 offensive prop markets (`rec_yds`, `receptions`, `rush_yds`, `rush_att`,
     `pass_yds`, `pass_comp`, `pass_att`) + 2 discrete IDP count markets (`tackles`, `sacks` via
     `BK-585-Props` Dynamic Bivariate Poisson + EWMA BT).
  2. Real Week 11 Sunday Pinnacle 360 Full-Board OOS Replay (`as_of_week=10`, zero Week 11 data).

Reports exact Brier Score, Log-Loss, Accuracy, Murphy Reliability/Resolution, Adaptive 8-Bin ECE,
and Continuous Reflected Gaussian `SmoothECE` (`BK-583`). Pure 7-bit ASCII.
"""

from __future__ import annotations

import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.audit.multi_season_walkforward_harness import (
    load_settled_week11_sunday_ground_truth,
    norm_player,
    norm_team,
)
from intelligence.features.multi_season_ngs_ftn_qbr_feature_store import (
    build_asof_player_and_defense_snapshots,
    build_causal_player_week_frame,
)
from intelligence.kernels.sovereign_v64_survival_murphy_dc_bt_ukf_and_podcast import (
    bk572_murphy_brier_decomposition_and_adaptive_ece,
)
from intelligence.kernels.sovereign_v66_props_fwl_venn_abers_bivariate_engine import (
    SOVEREIGN_V66_PROPS_POLICY,
    bk585_props_dynamic_bivariate_poisson_and_ewma_bt,
    calibrate_v66_prop_projection,
    raw_quantile50_gaussian_over_prob,
)
from intelligence.kernels.sovereign_v66_venn_abers_beta_fwl_smoothece_snaptiming import (
    bk583_smooth_kernel_ece_and_distance_to_calibration,
)
from intelligence.models.prop_quantile_matchup_engine import (
    PROP_V66_FWL_4BLOCK_SPECS,
    causal_prop_threshold_lines,
    predict_player_prop_quantiles,
    predict_player_prop_v66,
    predict_player_prop_v66_batch,
    train_quantile_prop_models,
    train_v66_fwl_calibrated_prop_models,
)

V66_PROPS_CALIBRATION_OUT_PATH = (
    REPO_ROOT / "data" / "calibration" / "sovereign_v66_props_walkforward_oos_calibration_2026.json"
)
V66_PROPS_FEED_OUT_PATH = (
    REPO_ROOT
    / "brain"
    / "feeds"
    / "2026-11-26"
    / "trainer_feed_sovereign_v66_props_walkforward_2026_11_26.jsonl"
)


def _eval_prob_metrics(probs: Sequence[float], y_bin: Sequence[float]) -> dict[str, Any]:
    p_arr = np.clip(np.asarray(probs, dtype=np.float64), 1e-6, 1.0 - 1e-6)
    y_arr = np.asarray(y_bin, dtype=np.float64)
    n = int(len(y_arr))
    if n == 0:
        return {"n_props": 0}
    base_rate = float(np.clip(np.mean(y_arr), 0.05, 0.95))
    base_arr = np.full(n, base_rate, dtype=np.float64)
    brier = float(np.mean((p_arr - y_arr) ** 2))
    logloss = float(-np.mean(y_arr * np.log(p_arr) + (1.0 - y_arr) * np.log(1.0 - p_arr)))
    acc = float(np.mean((p_arr >= 0.50) == (y_arr >= 0.50)))
    murphy = bk572_murphy_brier_decomposition_and_adaptive_ece(p_arr, y_arr, base_arr, n_bins=8)
    sm = bk583_smooth_kernel_ece_and_distance_to_calibration(p_arr.tolist(), y_arr.tolist())
    return {
        "n_props": n,
        "brier_score": round(brier, 6),
        "brier_skill_score_vs_climatology": murphy["brier_skill_score_vs_baseline"],
        "log_loss": round(logloss, 6),
        "accuracy": round(acc, 5),
        "adaptive_ece_8bin": murphy["adaptive_ece"],
        "smooth_ece": sm["smooth_ece"],
        "laplace_kernel_ce": sm["laplace_kernel_ce"],
        "murphy_reliability": murphy["reliability"],
        "murphy_resolution": murphy["resolution"],
    }


def _attach_is_away_indicator(df: pd.DataFrame, repo_root: Path) -> pd.DataFrame:
    sched_p = repo_root / "data" / "nflverse" / "schedules_2026.csv"
    if not sched_p.is_file() or df.empty:
        out = df.copy()
        out["is_away"] = 0.0
        return out
    sched = pd.read_csv(sched_p, low_memory=False)
    sched = sched[(sched["season"].isin([2025, 2026])) & (sched["game_type"] == "REG")].copy()
    sched["away_n"] = sched["away_team"].map(norm_team)
    aw_keys = set(zip(sched["season"].astype(int), sched["week"].astype(int), sched["away_n"].astype(str)))
    out = df.copy()
    out["is_away"] = [
        1.0 if (int(s), int(w), str(t)) in aw_keys else 0.0
        for s, w, t in zip(out["season"], out["week"], out["team_n"])
    ]
    return out


def _legacy_scalar_l2_trisignal_probs(
    sub_tr: pd.DataFrame,
    sub_ev: pd.DataFrame,
    tcol: str,
    fcols: Sequence[str],
    ln_tr: np.ndarray,
    ln_ev: np.ndarray,
    q50_over_ev: np.ndarray,
) -> np.ndarray:
    """Reproduce legacy single-scalar-L2 uncalibrated logistic + EWMA + Quantile-50 Tri-Signal."""
    banned_mkt = {"implied_pts", "team_spread", "total_line"}
    cols = [c for c in fcols if c not in banned_mkt and c in sub_tr.columns]
    meds = sub_tr[cols].median().fillna(0.0)
    X_tr = sub_tr[cols].fillna(meds).to_numpy(dtype=np.float64)
    X_ev = sub_ev[cols].fillna(meds).to_numpy(dtype=np.float64)

    szn_tr = pd.to_numeric(sub_tr.get(f"szn_{tcol}"), errors="coerce").fillna(0.0).to_numpy()
    szn_ev = pd.to_numeric(sub_ev.get(f"szn_{tcol}"), errors="coerce").fillna(0.0).to_numpy()
    X_tr = np.column_stack([X_tr, szn_tr - ln_tr])
    X_ev = np.column_stack([X_ev, szn_ev - ln_ev])

    mu = np.mean(X_tr, axis=0)
    sd = np.where(np.std(X_tr, axis=0) < 1e-8, 1.0, np.std(X_tr, axis=0))
    Z_tr = np.clip((X_tr - mu) / sd, -4.0, 4.0)
    Z_ev = np.clip((X_ev - mu) / sd, -4.0, 4.0)
    y_tr = (pd.to_numeric(sub_tr[tcol], errors="coerce").fillna(0.0).to_numpy() > ln_tr).astype(np.float64)

    # Single scalar L2 = 10.0 across all blocks simultaneously (no FWL, no BLL deflation, no Venn-Abers)
    n, d = Z_tr.shape
    w = np.zeros(d, dtype=np.float64)
    b0 = 0.0
    for _ in range(140):
        eta = np.clip(b0 + Z_tr @ w, -25.0, 25.0)
        p = 1.0 / (1.0 + np.exp(-eta))
        err = p - y_tr
        w -= 0.18 * (Z_tr.T @ err + 10.0 * w) / max(1, n)
        b0 -= 0.18 * float(np.mean(err))
    p_scalar_ev = 1.0 / (1.0 + np.exp(-np.clip(b0 + Z_ev @ w, -25.0, 25.0)))

    l3_raw = pd.to_numeric(sub_ev[f"l3_{tcol}"] if f"l3_{tcol}" in sub_ev.columns else np.nan, errors="coerce").to_numpy(dtype=np.float64)
    l3_ev = np.where(np.isnan(l3_raw), szn_ev, l3_raw)
    ewma_z = np.clip((0.60 * l3_ev + 0.40 * szn_ev - ln_ev) / np.maximum(1.5, 0.22 * np.maximum(1.0, ln_ev)), -3.5, 3.5)
    p_ewma_ev = 1.0 / (1.0 + np.exp(-1.35 * ewma_z))
    # Uncalibrated tri-signal linear blend
    return np.clip(0.45 * q50_over_ev + 0.35 * p_scalar_ev + 0.20 * p_ewma_ev, 0.02, 0.98)


def _run_idp_count_walkforward_oos(repo_root: Path, eval_weeks: Sequence[int]) -> dict[str, dict[str, list[float]]]:
    """Evaluate `tackles` and `sacks` discrete IDP counts on 2026 Weeks 4..11 via BK-585-Props."""
    p25 = repo_root / "data" / "nflverse" / "stats_player_week_2025.parquet"
    p26 = repo_root / "data" / "nflverse" / "pbp" / "w11_w12_live" / "stats_player_week_2026.parquet"
    if not p26.is_file():
        return {}
    parts = [pd.read_parquet(p26)]
    if p25.is_file():
        parts.insert(0, pd.read_parquet(p25))
    idp = pd.concat(parts, ignore_index=True)
    idp = idp[
        (idp["season_type"] == "REG")
        & (idp["position"].isin(["LB", "ILB", "OLB", "MLB", "DE", "DT", "NT", "CB", "S", "FS", "SS", "DB", "DL"]))
    ].copy()
    idp["nk"] = idp["player_display_name"].map(norm_player)
    idp["team_n"] = idp["team"].map(norm_team)
    idp["opp_n"] = idp["opponent_team"].map(norm_team)
    solo = pd.to_numeric(idp.get("def_tackles_solo"), errors="coerce").fillna(0.0)
    ast = pd.to_numeric(idp.get("def_tackle_assists"), errors="coerce").fillna(0.0)
    idp["tackles"] = solo + ast
    idp["sacks"] = pd.to_numeric(idp.get("def_sacks"), errors="coerce").fillna(0.0)
    idp = idp.sort_values(["nk", "season", "week"]).reset_index(drop=True)
    idp["lag_gp"] = idp.groupby(["season", "nk"], sort=False).cumcount()

    sh = idp.groupby(["season", "nk"], sort=False)[["tackles", "sacks"]].shift(1)
    g_sh = sh.groupby([idp["season"], idp["nk"]], sort=False)
    idp["szn_tackles"] = g_sh["tackles"].expanding().mean().reset_index(level=[0, 1], drop=True).sort_index()
    idp["szn_sacks"] = g_sh["sacks"].expanding().mean().reset_index(level=[0, 1], drop=True).sort_index()

    traces: dict[str, dict[str, list[float]]] = {
        "tackles": {"y": [], "q50_raw": [], "trisig_raw": [], "fwl_bll": [], "beta": [], "cvap": [], "v66_pool": []},
        "sacks": {"y": [], "q50_raw": [], "trisig_raw": [], "fwl_bll": [], "beta": [], "cvap": [], "v66_pool": []},
    }

    for mkt, min_szn, fixed_line_mode in (("tackles", 3.5, False), ("sacks", 0.30, True)):
        for w in eval_weeks:
            tr = idp[((idp["season"] == 2025) | ((idp["season"] == 2026) & (idp["week"] < w))) & (idp["lag_gp"] >= 3) & (idp[f"szn_{mkt}"] >= min_szn)].copy()
            ev = idp[(idp["season"] == 2026) & (idp["week"] == w) & (idp["lag_gp"] >= 3) & (idp[f"szn_{mkt}"] >= min_szn)].copy()
            if len(tr) < 50 or len(ev) < 10:
                continue

            prior_m = float(tr[f"szn_{mkt}"].median())
            ln_tr = np.full(len(tr), 0.5) if fixed_line_mode else (np.floor(0.55 * tr[f"szn_{mkt}"].to_numpy() + 0.45 * prior_m) + 0.5)
            ln_ev = np.full(len(ev), 0.5) if fixed_line_mode else (np.floor(0.55 * ev[f"szn_{mkt}"].to_numpy() + 0.45 * prior_m) + 0.5)

            # Build causal player history lookup strictly `< w`
            hist_before = idp[(idp["season"] == 2025) | ((idp["season"] == 2026) & (idp["week"] < w))]
            hist_by_nk: dict[str, list[float]] = {}
            for nk_k, vals in hist_before.groupby("nk", sort=False)[mkt]:
                hist_by_nk[str(nk_k)] = vals.tail(8).tolist()

            # Calibration scores on tail 35% of `tr`
            n_cal = max(30, int(0.35 * len(tr)))
            tr_cal = tr.iloc[-n_cal:].reset_index(drop=True)
            ln_cal = ln_tr[-n_cal:]
            y_cal = (tr_cal[mkt].to_numpy() > ln_cal).astype(float).tolist()
            cal_biv_probs: list[float] = []
            for idx_r, r in enumerate(tr_cal.itertuples(index=False)):
                szn_v = float(getattr(r, f"szn_{mkt}"))
                biv_c = bk585_props_dynamic_bivariate_poisson_and_ewma_bt(
                    player_count_history=[szn_v, szn_v],
                    opp_allowed_count_history=[prior_m],
                    line=float(ln_cal[idx_r]),
                )
                cal_biv_probs.append(biv_c["p_bivariate_count_over"])

            ev_biv_probs: list[float] = []
            ev_q50_raw: list[float] = []
            ev_tri_raw: list[float] = []
            for idx_r, r in enumerate(ev.itertuples(index=False)):
                szn_v = float(getattr(r, f"szn_{mkt}"))
                ph = hist_by_nk.get(str(r.nk)) or [szn_v]
                biv_q = bk585_props_dynamic_bivariate_poisson_and_ewma_bt(
                    player_count_history=ph,
                    opp_allowed_count_history=[prior_m],
                    line=float(ln_ev[idx_r]),
                )
                ev_biv_probs.append(biv_q["p_bivariate_count_over"])
                # Legacy uncalibrated Gaussian IQR approximation on count mean
                iqr_approx = max(0.45, 0.38 * max(0.8, szn_v))
                z_g = (szn_v - float(ln_ev[idx_r])) / iqr_approx
                p_g = float(np.clip(0.5 * (1.0 + math.erf(z_g / math.sqrt(2.0))), 0.03, 0.97))
                ev_q50_raw.append(p_g)
                ev_tri_raw.append(float(np.clip(0.65 * p_g + 0.35 * (1.0 / (1.0 + math.exp(-1.5 * z_g))), 0.03, 0.97)))

            folds_c = [int((i * 4) // max(1, len(cal_biv_probs))) for i in range(len(cal_biv_probs))]
            cal_res = calibrate_v66_prop_projection(
                cal_raw_probs=cal_biv_probs,
                cal_over_labels=y_cal,
                query_raw_probs=ev_biv_probs,
                cal_fold_weeks=folds_c,
            )
            y_ev = (ev[mkt].to_numpy() > ln_ev).astype(float).tolist()
            traces[mkt]["y"].extend(y_ev)
            traces[mkt]["q50_raw"].extend(ev_q50_raw)
            traces[mkt]["trisig_raw"].extend(ev_tri_raw)
            traces[mkt]["fwl_bll"].extend(ev_biv_probs)
            traces[mkt]["beta"].extend(cal_res["monotone_beta"]["p_calibrated"])
            traces[mkt]["cvap"].extend(cal_res["venn_abers"]["p_calibrated"])
            traces[mkt]["v66_pool"].extend(cal_res["p_over_pooled"])
    return traces


def _run_week11_pinnacle_360_oos_replay(repo_root: Path, df_all: pd.DataFrame) -> dict[str, Any]:
    """Compare Sovereign V66-Props vs Legacy Quantile-50 / Tri-Signal on Nov 22 W11 Pinnacle 360 (`as_of_week=10`)."""
    pin_p = repo_root / "data" / "engine" / "nov22_sun_mon_pinnacle_360_pricecheck_2026_11_21.json"
    v17_p = repo_root / "data" / "engine" / "nov22_cycle17_oos_verdicts_2026_11_23.json"
    pkg_p = repo_root / "data" / "engine" / "nov22_sun_mon_presim_reasoning_package_2026_11_21.json"
    if not (pin_p.is_file() and v17_p.is_file() and pkg_p.is_file()):
        return {"available": False}

    df_w10 = df_all[(df_all["season"] == 2025) | ((df_all["season"] == 2026) & (df_all["week"] <= 10))].copy()
    q_models = train_quantile_prop_models(df_w10)
    v66_models = train_v66_fwl_calibrated_prop_models(df_w10)
    snaps = build_asof_player_and_defense_snapshots(repo_root, season=2026, as_of_week=10)

    pin = json.loads(pin_p.read_text(encoding="utf-8"))
    v17 = json.loads(v17_p.read_text(encoding="utf-8"))
    pkg = json.loads(pkg_p.read_text(encoding="utf-8"))
    actuals = load_settled_week11_sunday_ground_truth(repo_root)
    c17_by_key = {(norm_player(x["player"]), x["market"]): x for x in v17.get("player_prop_verdicts") or []}
    gwx = {g["matchup"]: g["weather"] for g in pkg.get("games") or []}

    y_list: list[float] = []
    q50_list: list[float] = []
    c17_raw_list: list[float] = []
    v66_list: list[float] = []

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
            if ln_raw is None or mkt not in v66_models or mkt not in q_models:
                continue
            ln = float(ln_raw)
            nk = norm_player(pp["player"])
            c17 = c17_by_key.get((nk, mkt))
            p_snap = snaps["players"].get(nk)
            if not c17 or not p_snap or p_snap.get("gp", 0) < 3:
                continue
            tm = norm_team(c17["team"])
            opp = norm_team(hm if tm == norm_team(aw) else aw)
            act_rec = actuals["players_by_key"].get(f"{nk}|{tm}")
            if not act_rec or mkt not in act_rec:
                continue
            actual_val = float(act_rec[mkt])
            if abs(actual_val - ln) < 1e-9:
                continue

            sp_tm = hm_sp if tm == norm_team(hm) else -hm_sp
            gctx = {
                "implied_pts": 0.5 * (tot_l + sp_tm),
                "team_spread": sp_tm,
                "total_line": tot_l,
                "is_dome": is_dome,
                "wind_c": wind_c,
                "is_away": 1.0 if tm == norm_team(aw) else 0.0,
            }
            q_out = predict_player_prop_quantiles(
                q_models, mkt, p_snap, snaps["dvp"].get((opp, p_snap["pos"])), snaps["adv_def"].get(opp), gctx, line=ln
            )
            v66_out = predict_player_prop_v66(
                v66_models, mkt, p_snap, snaps["dvp"].get((opp, p_snap["pos"])), snaps["adv_def"].get(opp), gctx, line=ln
            )
            if not q_out or not v66_out:
                continue
            raw_c17 = float(c17.get("raw_model_prob") or 0.5)
            sim_over = raw_c17 if str(c17.get("direction")).upper() == "OVER" else (1.0 - raw_c17)

            y_list.append(1.0 if actual_val > ln else 0.0)
            q50_list.append(float(q_out["p_q50_over"]))
            c17_raw_list.append(float(np.clip(sim_over, 0.02, 0.98)))
            v66_list.append(float(v66_out["p_v66_over"]))

    if not y_list:
        return {"available": False}
    return {
        "available": True,
        "as_of_week": 10,
        "eval_slate": "2026 Week 11 Sunday Pinnacle 360",
        "n_matched_props": len(y_list),
        "legacy_cycle17_raw": _eval_prob_metrics(c17_raw_list, y_list),
        "legacy_quantile50_raw": _eval_prob_metrics(q50_list, y_list),
        "sovereign_v66_props": _eval_prob_metrics(v66_list, y_list),
    }


def run_v66_props_walkforward_benchmark(write_outputs: bool = True) -> dict[str, Any]:
    df_raw = build_causal_player_week_frame(REPO_ROOT, max_season=2026, max_week=11)
    df_all = _attach_is_away_indicator(df_raw, REPO_ROOT)
    eval_weeks = [4, 5, 6, 7, 8, 9, 10, 11]

    by_mkt_traces: dict[str, dict[str, list[float]]] = {
        mkt: {"y": [], "q50_raw": [], "trisig_raw": [], "fwl_bll": [], "beta": [], "cvap": [], "v66_pool": []}
        for mkt in PROP_V66_FWL_4BLOCK_SPECS
    }
    fwl_diag_sample: dict[str, Any] = {}

    for w in eval_weeks:
        tr_df = df_all[(df_all["season"] == 2025) | ((df_all["season"] == 2026) & (df_all["week"] < w))].copy()
        ev_df = df_all[(df_all["season"] == 2026) & (df_all["week"] == w)].copy()
        # Fail-closed causality assertion: zero Week >= w rows in training
        max_tr_2026_w = int(tr_df[tr_df["season"] == 2026]["week"].max()) if not tr_df[tr_df["season"] == 2026].empty else 0
        assert max_tr_2026_w < w, f"CAUSALITY_VIOLATION: train week {max_tr_2026_w} >= eval week {w}"

        legacy_models = train_quantile_prop_models(tr_df)
        v66_bundles = train_v66_fwl_calibrated_prop_models(tr_df)
        if w == 11:
            fwl_diag_sample = {m: b["fwl_diagnostics"] for m, b in v66_bundles.items()}

        for mkt, bspec in PROP_V66_FWL_4BLOCK_SPECS.items():
            if mkt not in legacy_models or mkt not in v66_bundles:
                continue
            tcol = bspec["target_col"]
            poses = bspec["poses"]
            min_med = 8.0 if "yards" in tcol else 1.5

            sub_ev = ev_df[
                (ev_df["position"].isin(poses))
                & (ev_df["lag_gp"] >= 3)
                & (ev_df["offense_pct"].fillna(0.0) >= 0.20)
                & (pd.to_numeric(ev_df[f"med_{tcol}"], errors="coerce").fillna(0.0) >= min_med)
            ].reset_index(drop=True)
            if sub_ev.empty:
                continue

            sub_tr_m = tr_df[
                (tr_df["position"].isin(poses))
                & (tr_df["lag_gp"] >= 3)
                & (tr_df["offense_pct"].fillna(0.0) >= 0.20)
                & (pd.to_numeric(tr_df[f"med_{tcol}"], errors="coerce").fillna(0.0) >= min_med)
            ].reset_index(drop=True)

            prior_m = float(v66_bundles[mkt]["pos_prior_mean"])
            ln_ev = causal_prop_threshold_lines(sub_ev, tcol, prior_m)
            ln_tr = causal_prop_threshold_lines(sub_tr_m, tcol, prior_m)
            y_ev = (pd.to_numeric(sub_ev[tcol], errors="coerce").fillna(0.0).to_numpy() > ln_ev).astype(np.float64)

            # 1. Legacy Quantile-50 uncalibrated IQR-Gaussian probability
            lspec = legacy_models[mkt]
            X_leg = sub_ev[lspec["fcols"]].fillna(lspec["meds"])
            q25 = np.maximum(0.0, lspec["q25"].predict(X_leg))
            q50 = np.maximum(q25, lspec["q50"].predict(X_leg))
            q75 = np.maximum(q50 + 0.5, lspec["q75"].predict(X_leg))
            q50_probs = np.array(
                [
                    raw_quantile50_gaussian_over_prob(float(q25[i]), float(q50[i]), float(q75[i]), float(ln_ev[i]))[
                        "p_q50_raw_over"
                    ]
                    for i in range(len(sub_ev))
                ],
                dtype=np.float64,
            )

            # 2. Legacy Scalar-L2 + EWMA + Quantile-50 Tri-Signal uncalibrated probability
            tri_probs = _legacy_scalar_l2_trisignal_probs(
                sub_tr_m, sub_ev, tcol, lspec["fcols"], ln_tr, ln_ev, q50_probs
            )

            # 3. Sovereign V66-Props (`4-Block FWL + BLL + CVAP + Monotone Beta`)
            v66_pred = predict_player_prop_v66_batch(v66_bundles, mkt, sub_ev, ln_ev)
            if not v66_pred:
                continue

            by_mkt_traces[mkt]["y"].extend(y_ev.tolist())
            by_mkt_traces[mkt]["q50_raw"].extend(q50_probs.tolist())
            by_mkt_traces[mkt]["trisig_raw"].extend(tri_probs.tolist())
            by_mkt_traces[mkt]["fwl_bll"].extend(v66_pred["fwl_raw_over_probs"])
            by_mkt_traces[mkt]["beta"].extend(v66_pred["monotone_beta_over_probs"])
            by_mkt_traces[mkt]["cvap"].extend(v66_pred["venn_abers_over_probs"])
            by_mkt_traces[mkt]["v66_pool"].extend(v66_pred["v66_pooled_over_probs"])

    # Append discrete IDP count markets (`tackles`, `sacks`)
    idp_traces = _run_idp_count_walkforward_oos(REPO_ROOT, eval_weeks)
    for mkt_i, tr_i in idp_traces.items():
        if tr_i["y"]:
            by_mkt_traces[mkt_i] = tr_i

    # Aggregate pooled & per-market metrics
    pooled: dict[str, list[float]] = {
        "y": [], "q50_raw": [], "trisig_raw": [], "fwl_bll": [], "beta": [], "cvap": [], "v66_pool": []
    }
    by_market_metrics: dict[str, Any] = {}
    for mkt, tr_m in by_mkt_traces.items():
        if not tr_m["y"]:
            continue
        for k in pooled:
            pooled[k].extend(tr_m[k])
        by_market_metrics[mkt] = {
            "n_props": len(tr_m["y"]),
            "legacy_quantile50_uncalibrated": _eval_prob_metrics(tr_m["q50_raw"], tr_m["y"]),
            "legacy_trisignal_scalar_l2": _eval_prob_metrics(tr_m["trisig_raw"], tr_m["y"]),
            "v66_props_cvap_beta_pool": _eval_prob_metrics(tr_m["v66_pool"], tr_m["y"]),
        }

    head_to_head = {
        "legacy_quantile50_uncalibrated": _eval_prob_metrics(pooled["q50_raw"], pooled["y"]),
        "legacy_trisignal_scalar_l2": _eval_prob_metrics(pooled["trisig_raw"], pooled["y"]),
        "v66_props_4block_fwl_bll": _eval_prob_metrics(pooled["fwl_bll"], pooled["y"]),
        "v66_props_monotone_beta": _eval_prob_metrics(pooled["beta"], pooled["y"]),
        "v66_props_cross_venn_abers": _eval_prob_metrics(pooled["cvap"], pooled["y"]),
        "v66_props_cvap_beta_geometric_pool": _eval_prob_metrics(pooled["v66_pool"], pooled["y"]),
    }

    q50_m = head_to_head["legacy_quantile50_uncalibrated"]
    tri_m = head_to_head["legacy_trisignal_scalar_l2"]
    v66_m = head_to_head["v66_props_cvap_beta_geometric_pool"]

    deltas = {
        "brier_bps_vs_quantile50": round((v66_m["brier_score"] - q50_m["brier_score"]) * 10000.0, 2),
        "brier_bps_vs_trisignal_scalar_l2": round((v66_m["brier_score"] - tri_m["brier_score"]) * 10000.0, 2),
        "logloss_delta_vs_quantile50": round(v66_m["log_loss"] - q50_m["log_loss"], 6),
        "logloss_delta_vs_trisignal_scalar_l2": round(v66_m["log_loss"] - tri_m["log_loss"], 6),
        "adaptive_ece_pct_reduction_vs_quantile50": round(
            100.0 * (1.0 - v66_m["adaptive_ece_8bin"] / max(1e-6, q50_m["adaptive_ece_8bin"])), 2
        ),
        "adaptive_ece_pct_reduction_vs_trisignal_scalar_l2": round(
            100.0 * (1.0 - v66_m["adaptive_ece_8bin"] / max(1e-6, tri_m["adaptive_ece_8bin"])), 2
        ),
        "smooth_ece_pct_reduction_vs_quantile50": round(
            100.0 * (1.0 - v66_m["smooth_ece"] / max(1e-6, q50_m["smooth_ece"])), 2
        ),
        "smooth_ece_pct_reduction_vs_trisignal_scalar_l2": round(
            100.0 * (1.0 - v66_m["smooth_ece"] / max(1e-6, tri_m["smooth_ece"])), 2
        ),
    }

    pinnacle_w11_replay = _run_week11_pinnacle_360_oos_replay(REPO_ROOT, df_all)

    payload = {
        "schema_version": "sovereign_v66_props.walkforward_oos.v1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "policy": SOVEREIGN_V66_PROPS_POLICY,
        "walkforward_window": {
            "train_prior_seasons": [2025],
            "eval_2026_weeks": eval_weeks,
            "strict_train_lt_eval_week": True,
            "zero_bookmaker_features_in_stage1_to_4": True,
            "total_oos_prop_evaluations": len(pooled["y"]),
            "markets_evaluated": list(by_market_metrics.keys()),
        },
        "pooled_head_to_head": head_to_head,
        "v66_props_improvement_summary": deltas,
        "by_market": by_market_metrics,
        "week11_fwl_4block_diagnostics": fwl_diag_sample,
        "week11_pinnacle_360_real_line_replay": pinnacle_w11_replay,
    }

    if write_outputs:
        V66_PROPS_CALIBRATION_OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        V66_PROPS_CALIBRATION_OUT_PATH.write_text(
            json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8"
        )
        V66_PROPS_FEED_OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        feed_record = {
            "event_type": "sovereign_v66_props_walkforward_oos_calibration",
            "timestamp_utc": payload["generated_at_utc"],
            "kernel_range": "BK-579P..BK-586P",
            "total_oos_props": len(pooled["y"]),
            "v66_props_brier": v66_m["brier_score"],
            "legacy_q50_brier": q50_m["brier_score"],
            "legacy_trisignal_brier": tri_m["brier_score"],
            "v66_props_adaptive_ece": v66_m["adaptive_ece_8bin"],
            "v66_props_smooth_ece": v66_m["smooth_ece"],
            "deltas": deltas,
        }
        V66_PROPS_FEED_OUT_PATH.write_text(
            json.dumps(feed_record, ensure_ascii=True) + "\n", encoding="utf-8"
        )

    return payload


if __name__ == "__main__":
    report = run_v66_props_walkforward_benchmark(write_outputs=True)
    print(json.dumps({
        "total_oos_prop_evaluations": report["walkforward_window"]["total_oos_prop_evaluations"],
        "pooled_head_to_head": report["pooled_head_to_head"],
        "v66_props_improvement_summary": report["v66_props_improvement_summary"],
        "week11_pinnacle_360_real_line_replay": report["week11_pinnacle_360_real_line_replay"],
    }, indent=2))
