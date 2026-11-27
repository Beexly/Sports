#!/usr/bin/env python3
"""$0 Local CPU Out-of-Sample Benchmark: Amazon Chronos-2 (120M) & TabPFN v2
vs GSE Negative-Skill Baseline and Regularized Market-Residual Controls.

Evaluates strictly zero-leakage chronological OOS performance on:
  1. data/nflverse/games_harness_rows.jsonl (6,967 games, 1999-2025; OOS = 2024-2025)
  2. data/nflverse/player_stats_weekly_archive.parquet (134,470 rows, 1999-2024; OOS = 2024)

Outputs:
  - data/calibration/chronos2_tabpfn_oos_benchmark_2026_11_26.json
  - docs/engine/research/2026-11-26/CHRONOS2-TABPFN-V2-OOS-BENCHMARK-2026-11-26.md
"""
from __future__ import annotations

import json
import math
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import torch
from lightgbm import LGBMClassifier, LGBMRegressor
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

REPO_ROOT = Path(__file__).resolve().parents[2]
BASELINE_PATH = REPO_ROOT / "data/calibration/market_calibration_heads_2026.json"
GAMES_PATH = REPO_ROOT / "data/nflverse/games_harness_rows.jsonl"
PLAYERS_PATH = REPO_ROOT / "data/nflverse/player_stats_weekly_archive.parquet"

OUT_JSON = REPO_ROOT / "data/calibration/chronos2_tabpfn_oos_benchmark_2026_11_26.json"
OUT_MD = REPO_ROOT / "docs/engine/research/2026-11-26/CHRONOS2-TABPFN-V2-OOS-BENCHMARK-2026-11-26.md"

QUANTILES = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
Z_80 = 2.5631031311  # Phi^-1(0.9) - Phi^-1(0.1)


def _norm_cdf(x: np.ndarray) -> np.ndarray:
    return 0.5 * (1.0 + np.vectorize(math.erf)(x / math.sqrt(2.0)))


def _american_to_prob(odds: float | None) -> float | None:
    if odds is None or odds == 0:
        return None
    o = float(odds)
    return (-o) / ((-o) + 100.0) if o < 0 else 100.0 / (o + 100.0)


def _shin_devig(oa: float | None, ob: float | None) -> tuple[float, bool]:
    imputed = oa is None or ob is None
    if imputed:
        return 0.5, True
    pa = _american_to_prob(oa)
    pb = _american_to_prob(ob)
    if pa is None or pb is None:
        return 0.5, True
    s = pa + pb
    if s <= 1.0 + 1e-12:
        return float(pa / s), False
    lo, hi = 0.0, 0.4999
    for _ in range(40):
        z = 0.5 * (lo + hi)
        denom = max(1e-12, 1.0 - z)
        tot = sum((math.sqrt(max(0.0, z * z + 4.0 * (1.0 - z) * (p * p / s))) - z) / (2.0 * denom) for p in (pa, pb))
        if tot > 1.0:
            lo = z
        else:
            hi = z
    z = 0.5 * (lo + hi)
    denom = max(1e-12, 1.0 - z)
    p1 = (math.sqrt(max(0.0, z * z + 4.0 * (1.0 - z) * (pa * pa / s))) - z) / (2.0 * denom)
    p2 = (math.sqrt(max(0.0, z * z + 4.0 * (1.0 - z) * (pb * pb / s))) - z) / (2.0 * denom)
    return float(p1 / (p1 + p2)), False


def _logit(p: np.ndarray) -> np.ndarray:
    pc = np.clip(p, 1e-4, 1.0 - 1e-4)
    return np.log(pc / (1.0 - pc))


def _ece_10bin(p: np.ndarray, y: np.ndarray) -> float:
    bins = np.linspace(0.0, 1.0, 11)
    ece = 0.0
    n = len(y)
    if n == 0:
        return 0.0
    for i in range(10):
        lo, hi = bins[i], bins[i + 1]
        mask = (p >= lo) & (p <= hi if i == 9 else p < hi)
        if np.any(mask):
            ece += (np.sum(mask) / n) * abs(float(np.mean(y[mask])) - float(np.mean(p[mask])))
    return float(ece)


def _eval_binary_metrics(p: np.ndarray, y: np.ndarray, p_mkt: np.ndarray, base_brier: float) -> dict[str, Any]:
    pc = np.clip(p, 1e-4, 1.0 - 1e-4)
    brier = float(np.mean((pc - y) ** 2))
    brier_mkt = float(np.mean((np.clip(p_mkt, 1e-4, 1.0 - 1e-4) - y) ** 2))
    logloss = float(-np.mean(y * np.log(pc) + (1.0 - y) * np.log(1.0 - pc)))
    ece = _ece_10bin(pc, y)
    bss_base = 1.0 - (brier / base_brier) if base_brier > 0 else 0.0
    bss_mkt = 1.0 - (brier / brier_mkt) if brier_mkt > 0 else 0.0

    # Selected slice (+3.5% to +12.0% edge band over market)
    edge = np.abs(pc - p_mkt)
    sel_mask = (edge >= 0.035) & (edge <= 0.120)
    sel_n = int(np.sum(sel_mask))
    if sel_n > 0:
        p_sel = np.where(pc[sel_mask] >= p_mkt[sel_mask], pc[sel_mask], 1.0 - pc[sel_mask])
        y_sel = np.where(pc[sel_mask] >= p_mkt[sel_mask], y[sel_mask], 1.0 - y[sel_mask])
        sel_ece = float(abs(float(np.mean(y_sel)) - float(np.mean(p_sel))))
        sel_acc = float(np.mean(y_sel))
    else:
        sel_ece = None
        sel_acc = None

    return {
        "n": int(len(y)),
        "brier": round(brier, 5),
        "brier_market_close": round(brier_mkt, 5),
        "bss_vs_base_rate": round(bss_base, 5),
        "bss_vs_market_close": round(bss_mkt, 5),
        "ece_10bin": round(ece, 5),
        "logloss": round(logloss, 5),
        "selected_slice_n": sel_n,
        "selected_slice_ece": round(sel_ece, 5) if sel_ece is not None else None,
        "selected_slice_win_rate": round(sel_acc, 5) if sel_acc is not None else None,
    }


def build_causal_game_frame() -> tuple[pd.DataFrame, dict[str, list[dict[str, float]]]]:
    raw = [json.loads(l) for l in GAMES_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]
    raw.sort(key=lambda r: (int(r["season"]), int(r["week"]), str(r.get("gameday", "")), str(r["gameId"])))

    team_hist: dict[str, list[dict[str, float]]] = defaultdict(list)
    rows: list[dict[str, Any]] = []
    oos_histories: dict[str, list[dict[str, float]]] = {}

    def _agg_team(hist: list[dict[str, float]]) -> dict[str, float]:
        if not hist:
            return {"pf_8": 21.5, "pa_8": 21.5, "margin_8": 0.0, "win_8": 0.5, "gp": 0.0}
        last = hist[-8:]
        return {
            "pf_8": float(np.mean([h["pf"] for h in last])),
            "pa_8": float(np.mean([h["pa"] for h in last])),
            "margin_8": float(np.mean([h["pf"] - h["pa"] for h in last])),
            "win_8": float(np.mean([1.0 if h["pf"] > h["pa"] else 0.0 for h in last])),
            "gp": float(len(hist)),
        }

    for g in raw:
        season = int(g["season"])
        home = str(g["homeTeam"])
        away = str(g["awayTeam"])
        hs = float(g["homeScore"])
        as_ = float(g["awayScore"])
        margin = hs - as_
        tot = hs + as_
        sp_line = float(g["spreadLineHome"]) if g.get("spreadLineHome") is not None else 0.0
        tot_line = float(g["totalLine"]) if g.get("totalLine") is not None else 43.0

        p_ml, ml_imp = _shin_devig(g.get("homeMoneyline"), g.get("awayMoneyline"))
        p_sp, sp_imp = _shin_devig(g.get("homeSpreadOdds"), g.get("awaySpreadOdds"))
        p_tot, tot_imp = _shin_devig(g.get("overOdds"), g.get("underOdds"))

        h_st = _agg_team(team_hist[home])
        a_st = _agg_team(team_hist[away])

        # Expected implied team scores from spread/total (market Layer 1)
        exp_home_pts = 0.5 * (tot_line + sp_line)
        exp_away_pts = 0.5 * (tot_line - sp_line)

        if season >= 2024:
            oos_histories[f"{g['gameId']}_HOME"] = list(team_hist[home][-32:])
            oos_histories[f"{g['gameId']}_AWAY"] = list(team_hist[away][-32:])

        ml_y = None if margin == 0 else (1.0 if margin > 0 else 0.0)
        sp_diff = margin - sp_line
        sp_y = None if abs(sp_diff) < 1e-9 else (1.0 if sp_diff > 0 else 0.0)
        tot_diff = tot - tot_line
        tot_y = None if abs(tot_diff) < 1e-9 else (1.0 if tot_diff > 0 else 0.0)

        rows.append({
            "gameId": str(g["gameId"]),
            "season": season,
            "week": int(g["week"]),
            "divGame": float(g.get("divGame", 0)),
            "spreadLineHome": sp_line,
            "totalLine": tot_line,
            "exp_home_pts": exp_home_pts,
            "exp_away_pts": exp_away_pts,
            "h_pf8": h_st["pf_8"],
            "h_pa8": h_st["pa_8"],
            "h_margin8": h_st["margin_8"],
            "h_win8": h_st["win_8"],
            "a_pf8": a_st["pf_8"],
            "a_pa8": a_st["pa_8"],
            "a_margin8": a_st["margin_8"],
            "a_win8": a_st["win_8"],
            "margin_diff_8": h_st["margin_8"] - a_st["margin_8"],
            "pace_sum_8": h_st["pf_8"] + h_st["pa_8"] + a_st["pf_8"] + a_st["pa_8"],
            "p_mkt_ml": p_ml,
            "ml_imp": ml_imp,
            "p_mkt_sp": p_sp,
            "sp_imp": sp_imp,
            "p_mkt_tot": p_tot,
            "tot_imp": tot_imp,
            "y_ml": ml_y,
            "y_sp": sp_y,
            "y_tot": tot_y,
            "actual_margin": margin,
            "actual_total": tot,
        })

        team_hist[home].append({"pf": hs, "pa": as_, "is_home": 1.0, "exp_pts": exp_home_pts, "tot_line": tot_line})
        team_hist[away].append({"pf": as_, "pa": hs, "is_home": 0.0, "exp_pts": exp_away_pts, "tot_line": tot_line})

    return pd.DataFrame(rows), oos_histories


def run_chronos2_games_forecast(df_oos: pd.DataFrame, oos_histories: dict[str, list[dict[str, float]]], pipe: Any) -> dict[str, np.ndarray]:
    """Run Amazon Chronos-2 multivariate + covariates 1-step-ahead forecasting on OOS 2024-2025 games."""
    inputs: list[dict[str, Any]] = []
    valid_indices: list[int] = []

    for idx, row in df_oos.iterrows():
        gid = row["gameId"]
        h_hist = oos_histories.get(f"{gid}_HOME", [])
        a_hist = oos_histories.get(f"{gid}_AWAY", [])
        if len(h_hist) < 8 or len(a_hist) < 8:
            continue
        min_len = min(len(h_hist), len(a_hist))
        hh = h_hist[-min_len:]
        aa = a_hist[-min_len:]

        # Multivariate 2-variate target: [home_team_pts_scored, away_team_pts_scored]
        target = np.vstack([
            np.array([x["pf"] for x in hh], dtype=np.float32),
            np.array([x["pf"] for x in aa], dtype=np.float32),
        ])
        past_cov = {
            "home_exp_pts": np.array([x["exp_pts"] for x in hh], dtype=np.float32),
            "away_exp_pts": np.array([x["exp_pts"] for x in aa], dtype=np.float32),
            "tot_line": np.array([0.5 * (x["tot_line"] + y["tot_line"]) for x, y in zip(hh, aa)], dtype=np.float32),
        }
        fut_cov = {
            "home_exp_pts": np.array([float(row["exp_home_pts"])], dtype=np.float32),
            "away_exp_pts": np.array([float(row["exp_away_pts"])], dtype=np.float32),
            "tot_line": np.array([float(row["totalLine"])], dtype=np.float32),
        }
        inputs.append({"target": target, "past_covariates": past_cov, "future_covariates": fut_cov})
        valid_indices.append(idx)

    q_list, _ = pipe.predict_quantiles(
        inputs,
        prediction_length=1,
        quantile_levels=QUANTILES,
        batch_size=64,
    )

    n = len(df_oos)
    pos_map = {orig_idx: pos for pos, orig_idx in enumerate(df_oos.index)}
    p_ml = np.array(df_oos["p_mkt_ml"].values, dtype=np.float64)
    p_sp = np.array(df_oos["p_mkt_sp"].values, dtype=np.float64)
    p_tot = np.array(df_oos["p_mkt_tot"].values, dtype=np.float64)

    for v_idx, q_tensor in zip(valid_indices, q_list):
        q_arr = q_tensor.detach().cpu().numpy()  # (2, 1, 9)
        mu_h = float(q_arr[0, 0, 4])
        sd_h = max(3.0, float((q_arr[0, 0, 8] - q_arr[0, 0, 0]) / Z_80))
        mu_a = float(q_arr[1, 0, 4])
        sd_a = max(3.0, float((q_arr[1, 0, 8] - q_arr[1, 0, 0]) / Z_80))

        sd_comb = math.sqrt(sd_h ** 2 + sd_a ** 2)
        mu_diff = mu_h - mu_a
        mu_sum = mu_h + mu_a

        p_pos = pos_map[v_idx]
        sp_line = float(df_oos.loc[v_idx, "spreadLineHome"])
        tot_line = float(df_oos.loc[v_idx, "totalLine"])

        p_ml[p_pos] = float(_norm_cdf(np.array([mu_diff / sd_comb]))[0])
        p_sp[p_pos] = float(_norm_cdf(np.array([(mu_diff - sp_line) / sd_comb]))[0])
        p_tot[p_pos] = float(_norm_cdf(np.array([(mu_sum - tot_line) / sd_comb]))[0])

    return {"MONEYLINE": p_ml, "SPREAD": p_sp, "TOTAL": p_tot}


def run_player_weekly_benchmark(pipe: Any) -> dict[str, Any]:
    cols = [
        "player_id", "player_display_name", "position", "season", "week",
        "passing_yards", "rushing_yards", "receiving_yards", "fantasy_points",
        "attempts", "carries", "targets",
    ]
    df = pd.read_parquet(PLAYERS_PATH, columns=cols)
    df = df[df["position"].isin(["QB", "RB", "WR", "TE"])].copy()
    df = df.sort_values(["player_id", "season", "week"]).reset_index(drop=True)

    # Causal rolling features per player
    for c in ("passing_yards", "rushing_yards", "receiving_yards", "fantasy_points", "attempts", "carries", "targets"):
        df[c] = df[c].fillna(0.0).astype(float)
        df[f"lag1_{c}"] = df.groupby("player_id")[c].shift(1)
        df[f"ewm_{c}"] = df.groupby("player_id")[c].transform(lambda s: s.shift(1).ewm(alpha=0.35, min_periods=1).mean())

    df["prior_games"] = df.groupby("player_id").cumcount()
    df_train = df[(df["season"] <= 2023) & (df["prior_games"] >= 8)].dropna(subset=["lag1_fantasy_points"]).copy()
    df_oos_all = df[(df["season"] == 2024) & (df["prior_games"] >= 8)].dropna(subset=["lag1_fantasy_points"]).copy()

    # Deterministic stratified evaluation slice of 320 player-weeks (80 per position) for fast CPU Chronos-2
    rng = np.random.RandomState(42)
    eval_slices = []
    for pos in ("QB", "RB", "WR", "TE"):
        sub = df_oos_all[df_oos_all["position"] == pos]
        take = min(80, len(sub))
        chosen = rng.choice(sub.index.values, size=take, replace=False)
        eval_slices.append(df.loc[chosen])
    df_eval = pd.concat(eval_slices).sort_index()

    # Build Chronos-2 multivariate history inputs for the 320 eval rows
    grouped_players = {pid: grp.reset_index(drop=True) for pid, grp in df[df["player_id"].isin(df_eval["player_id"].unique())].groupby("player_id")}
    target_by_pos = {"QB": "passing_yards", "RB": "rushing_yards", "WR": "receiving_yards", "TE": "receiving_yards"}

    results: dict[str, Any] = {"eval_n": int(len(df_eval)), "total_2024_eligible_n": int(len(df_oos_all)), "tasks": {}}
    feat_cols = ["week", "prior_games", "lag1_fantasy_points", "ewm_fantasy_points", "lag1_attempts", "ewm_attempts", "lag1_carries", "ewm_carries", "lag1_targets", "ewm_targets", "lag1_passing_yards", "ewm_passing_yards", "lag1_rushing_yards", "ewm_rushing_yards", "lag1_receiving_yards", "ewm_receiving_yards"]

    # 1. Fantasy Points across all 320 eval player-weeks
    for task_name, pos_filter, target_col in [
        ("fantasy_points_all", ["QB", "RB", "WR", "TE"], "fantasy_points"),
        ("passing_yards_qb", ["QB"], "passing_yards"),
        ("rushing_yards_rb", ["RB"], "rushing_yards"),
        ("receiving_yards_wr_te", ["WR", "TE"], "receiving_yards"),
    ]:
        tr_sub = df_train[df_train["position"].isin(pos_filter)]
        ev_sub = df_eval[df_eval["position"].isin(pos_filter)]
        y_true = ev_sub[target_col].to_numpy(dtype=np.float64)

        # Baseline 1: Causal EWMA
        y_ewma = ev_sub[f"ewm_{target_col}"].to_numpy(dtype=np.float64)

        # Baseline 2: LightGBM quantile / point
        lgb_med = LGBMRegressor(objective="quantile", alpha=0.5, n_estimators=120, learning_rate=0.05, max_depth=4, random_state=42, verbose=-1)
        lgb_p10 = LGBMRegressor(objective="quantile", alpha=0.1, n_estimators=120, learning_rate=0.05, max_depth=4, random_state=42, verbose=-1)
        lgb_p90 = LGBMRegressor(objective="quantile", alpha=0.9, n_estimators=120, learning_rate=0.05, max_depth=4, random_state=42, verbose=-1)
        lgb_med.fit(tr_sub[feat_cols], tr_sub[target_col])
        lgb_p10.fit(tr_sub[feat_cols], tr_sub[target_col])
        lgb_p90.fit(tr_sub[feat_cols], tr_sub[target_col])
        y_lgb = lgb_med.predict(ev_sub[feat_cols])
        lgb_lo = lgb_p10.predict(ev_sub[feat_cols])
        lgb_hi = lgb_p90.predict(ev_sub[feat_cols])

        # Chronos-2 multivariate + covariates
        c_inputs = []
        for row in ev_sub.itertuples(index=False):
            p_df = grouped_players[row.player_id]
            hist = p_df[(p_df["season"] < row.season) | ((p_df["season"] == row.season) & (p_df["week"] < row.week))].tail(32)
            tgt = np.vstack([
                hist[target_col].to_numpy(dtype=np.float32),
                hist["fantasy_points"].to_numpy(dtype=np.float32),
            ])
            cov_past = {
                "week": hist["week"].to_numpy(dtype=np.float32),
                "vol": (hist["attempts"] + hist["carries"] + hist["targets"]).to_numpy(dtype=np.float32),
            }
            cov_fut = {
                "week": np.array([float(row.week)], dtype=np.float32),
                "vol": np.array([float(getattr(row, "ewm_attempts") + getattr(row, "ewm_carries") + getattr(row, "ewm_targets"))], dtype=np.float32),
            }
            c_inputs.append({"target": tgt, "past_covariates": cov_past, "future_covariates": cov_fut})

        t_c0 = time.perf_counter()
        q_list, _ = pipe.predict_quantiles(c_inputs, prediction_length=1, quantile_levels=QUANTILES, batch_size=64)
        c_ms = (time.perf_counter() - t_c0) * 1000.0
        c_p10 = np.array([float(q[0, 0, 0]) for q in q_list], dtype=np.float64)
        c_p50 = np.array([float(q[0, 0, 4]) for q in q_list], dtype=np.float64)
        c_p90 = np.array([float(q[0, 0, 8]) for q in q_list], dtype=np.float64)

        def _pinball(yt: np.ndarray, yp: np.ndarray, q: float) -> float:
            diff = yt - yp
            return float(np.mean(np.maximum(q * diff, (q - 1.0) * diff)))

        results["tasks"][task_name] = {
            "n": int(len(ev_sub)),
            "ewma": {
                "mae": round(float(np.mean(np.abs(y_true - y_ewma))), 4),
                "rmse": round(float(np.sqrt(np.mean((y_true - y_ewma) ** 2))), 4),
            },
            "lightgbm": {
                "mae": round(float(np.mean(np.abs(y_true - y_lgb))), 4),
                "rmse": round(float(np.sqrt(np.mean((y_true - y_lgb) ** 2))), 4),
                "pinball_avg": round((_pinball(y_true, lgb_lo, 0.1) + _pinball(y_true, y_lgb, 0.5) + _pinball(y_true, lgb_hi, 0.9)) / 3.0, 4),
                "coverage_80pct": round(float(np.mean((y_true >= lgb_lo) & (y_true <= lgb_hi))), 4),
            },
            "chronos2_120m": {
                "mae": round(float(np.mean(np.abs(y_true - c_p50))), 4),
                "rmse": round(float(np.sqrt(np.mean((y_true - c_p50) ** 2))), 4),
                "pinball_avg": round((_pinball(y_true, c_p10, 0.1) + _pinball(y_true, c_p50, 0.5) + _pinball(y_true, c_p90, 0.9)) / 3.0, 4),
                "coverage_80pct": round(float(np.mean((y_true >= c_p10) & (y_true <= c_p90))), 4),
                "cpu_latency_ms": round(c_ms, 2),
            },
        }
    return results


def main() -> None:
    t_start = time.perf_counter()
    baseline = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))
    df_games, oos_histories = build_causal_game_frame()
    df_train = df_games[df_games["season"] <= 2023].copy()
    df_oos = df_games[df_games["season"] >= 2024].copy()

    from chronos import Chronos2Pipeline
    t_load = time.perf_counter()
    pipe = Chronos2Pipeline.from_pretrained("amazon/chronos-2", device_map="cpu")
    chronos_load_s = round(time.perf_counter() - t_load, 2)

    t_cg = time.perf_counter()
    chronos_game_probs = run_chronos2_games_forecast(df_oos, oos_histories, pipe)
    chronos_games_s = round(time.perf_counter() - t_cg, 2)

    # Probe TabPFN v2 honestly (do not bypass license token requirement)
    tabpfn_status: dict[str, Any] = {"available": False, "error": None}
    try:
        from tabpfn import TabPFNClassifier
        clf_probe = TabPFNClassifier(device="cpu", n_estimators=4)
        xp = np.random.RandomState(0).randn(30, 3)
        yp = (xp[:, 0] > 0).astype(int)
        clf_probe.fit(xp, yp)
        tabpfn_status = {"available": True, "error": None}
    except Exception as exc:
        tabpfn_status = {"available": False, "error": f"{exc.__class__.__name__}: {str(exc).splitlines()[0]}"}

    feat_cols = ["divGame", "spreadLineHome", "totalLine", "h_pf8", "h_pa8", "h_margin8", "a_pf8", "a_pa8", "a_margin8", "margin_diff_8", "pace_sum_8"]
    markets_cfg = [
        ("MONEYLINE", "y_ml", "p_mkt_ml", "ml_imp"),
        ("SPREAD", "y_sp", "p_mkt_sp", "sp_imp"),
        ("TOTAL", "y_tot", "p_mkt_tot", "tot_imp"),
    ]

    games_report: dict[str, Any] = {}
    for mkt, y_col, mkt_col, imp_col in markets_cfg:
        base_head = baseline["heads"][mkt]
        base_brier = float(base_head["brier_baseline"])

        tr_m = df_train[df_train[y_col].notna() & (~df_train[imp_col] if mkt == "MONEYLINE" else True)].copy()
        oos_m = df_oos[df_oos[y_col].notna() & (~df_oos[imp_col] if mkt == "MONEYLINE" else True)].copy()

        y_tr = tr_m[y_col].to_numpy(dtype=float)
        y_oos = oos_m[y_col].to_numpy(dtype=float)
        pm_tr = tr_m[mkt_col].to_numpy(dtype=float)
        pm_oos = oos_m[mkt_col].to_numpy(dtype=float)

        X_tr = np.column_stack([_logit(pm_tr), tr_m[feat_cols].to_numpy(dtype=float)])
        X_oos = np.column_stack([_logit(pm_oos), oos_m[feat_cols].to_numpy(dtype=float)])

        scaler = StandardScaler()
        X_tr_s = scaler.fit_transform(X_tr)
        X_oos_s = scaler.transform(X_oos)

        lr = LogisticRegression(C=0.05, max_iter=500)
        lr.fit(X_tr_s, y_tr)
        p_lr = lr.predict_proba(X_oos_s)[:, 1]

        lgb = LGBMClassifier(n_estimators=80, learning_rate=0.03, max_depth=3, num_leaves=7, min_child_samples=50, reg_lambda=5.0, random_state=42, verbose=-1)
        lgb.fit(X_tr, y_tr)
        p_lgb = lgb.predict_proba(X_oos)[:, 1]

        # Chronos-2 predictions aligned to oos_m indices
        oos_pos = [df_oos.index.get_loc(ix) for ix in oos_m.index]
        p_chr_raw = chronos_game_probs[mkt][oos_pos]
        # Also evaluate 50/50 market-anchored Chronos-2 blend
        p_chr_blend = 0.5 * pm_oos + 0.5 * p_chr_raw

        mkt_metrics = _eval_binary_metrics(pm_oos, y_oos, pm_oos, base_brier)
        lr_metrics = _eval_binary_metrics(p_lr, y_oos, pm_oos, base_brier)
        lgb_metrics = _eval_binary_metrics(p_lgb, y_oos, pm_oos, base_brier)
        chr_raw_metrics = _eval_binary_metrics(p_chr_raw, y_oos, pm_oos, base_brier)
        chr_blend_metrics = _eval_binary_metrics(p_chr_blend, y_oos, pm_oos, base_brier)

        tabpfn_metrics: dict[str, Any] = {"status": "BLOCKED_LICENSE_TOKEN_REQUIRED", "error": tabpfn_status["error"], "verdict": "UNVERIFIED_BLOCKED"}
        if tabpfn_status["available"]:
            from tabpfn import TabPFNClassifier
            clf = TabPFNClassifier(device="cpu", n_estimators=4, random_state=42)
            clf.fit(X_tr[-1024:], y_tr[-1024:])
            p_tab = clf.predict_proba(X_oos)[:, 1]
            tabpfn_metrics = _eval_binary_metrics(p_tab, y_oos, pm_oos, base_brier)
            tabpfn_metrics["verdict"] = "PASS_PROMOTE" if (tabpfn_metrics["bss_vs_base_rate"] > 0 and tabpfn_metrics["bss_vs_market_close"] > 0) else "FALSIFIED_DO_NOT_PROMOTE"

        def _verdict(m: dict[str, Any]) -> str:
            return "PASS_PROMOTE" if (m["bss_vs_base_rate"] > float(base_head["skill"]) and m["bss_vs_market_close"] > 0.0005) else "FALSIFIED_DO_NOT_PROMOTE"

        games_report[mkt] = {
            "gse_baseline_head": base_head,
            "sharp_market_close": mkt_metrics,
            "logistic_market_residual": {**lr_metrics, "verdict": _verdict(lr_metrics)},
            "lightgbm_market_residual": {**lgb_metrics, "verdict": _verdict(lgb_metrics)},
            "chronos2_120m_raw": {**chr_raw_metrics, "verdict": _verdict(chr_raw_metrics)},
            "chronos2_120m_market_blend": {**chr_blend_metrics, "verdict": _verdict(chr_blend_metrics)},
            "tabpfn_v2": tabpfn_metrics,
        }

    players_report = run_player_weekly_benchmark(pipe)
    total_s = round(time.perf_counter() - t_start, 2)

    payload = {
        "schema_version": "gse.chronos2_tabpfn_oos_benchmark.2026_11_26",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "hardware": f"CPU-only (torch {torch.__version__})",
        "chronos2_load_seconds": chronos_load_s,
        "chronos2_games_seconds": chronos_games_s,
        "total_runtime_seconds": total_s,
        "tabpfn_v2_status": tabpfn_status,
        "games_oos_2024_2025": games_report,
        "player_weekly_oos_2024": players_report,
    }

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")

    # Build concise pure-ASCII Markdown report
    lines = [
        "# Chronos-2 (120M) & TabPFN v2 OOS CPU Benchmark (2026-11-26)",
        "",
        f"- **Hardware:** CPU-only (`torch {torch.__version__}`), `$0` local compute, total runtime `{total_s}s`",
        f"- **Chronos-2 (`amazon/chronos-2`):** Loaded in `{chronos_load_s}s`, OOS games inference `{chronos_games_s}s`",
        f"- **TabPFN v2 (`tabpfn 10.3.0`):** `available={tabpfn_status['available']}` ({tabpfn_status['error'] or 'OK'})",
        "",
        "## 1. Games Harness OOS Holdout (`2024-2025`, pushes excluded)",
        "",
        "| Market | Model | OOS n | Brier | BSS vs Base | BSS vs Close | 10-bin ECE | LogLoss | Verdict |",
        "|---|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for mkt in ("MONEYLINE", "SPREAD", "TOTAL"):
        g = games_report[mkt]
        bh = g["gse_baseline_head"]
        lines.append(f"| {mkt} | GSE Current Head (`{bh['method']}`) | {bh['sample_size']} | {bh['brier']:.4f} | {bh['skill']:+.4f} | n/a | n/a | n/a | NEGATIVE_SKILL_BASELINE |")
        for label, key in [
            ("Sharp Shin Close", "sharp_market_close"),
            ("Logistic Residual", "logistic_market_residual"),
            ("LightGBM Residual", "lightgbm_market_residual"),
            ("Chronos-2 120M Raw", "chronos2_120m_raw"),
            ("Chronos-2 120M + Market 50/50", "chronos2_120m_market_blend"),
        ]:
            m = g[key]
            verd = m.get("verdict", "LAYER1_BENCHMARK")
            lines.append(
                f"| {mkt} | {label} | {m['n']} | {m['brier']:.5f} | {m['bss_vs_base_rate']:+.5f} | {m['bss_vs_market_close']:+.5f} | {m['ece_10bin']:.5f} | {m['logloss']:.5f} | {verd} |"
            )

    lines.extend([
        "",
        "## 2. Player Weekly OOS Benchmark (`2024`, `n=320` stratified player-weeks, `prior_games >= 8`)",
        "",
        "| Task | n | EWMA MAE | LightGBM MAE | Chronos-2 MAE | LightGBM 80% Cov | Chronos-2 80% Cov | Chronos-2 Pinball |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for tname, td in players_report["tasks"].items():
        lines.append(
            f"| {tname} | {td['n']} | {td['ewma']['mae']:.3f} | {td['lightgbm']['mae']:.3f} | {td['chronos2_120m']['mae']:.3f} | {td['lightgbm']['coverage_80pct']:.3f} | {td['chronos2_120m']['coverage_80pct']:.3f} | {td['chronos2_120m']['pinball_avg']:.3f} |"
        )

    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"ok": True, "runtime_s": total_s, "tabpfn_available": tabpfn_status["available"]}))


if __name__ == "__main__":
    main()
