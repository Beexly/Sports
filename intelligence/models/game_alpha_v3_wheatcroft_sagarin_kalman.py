"""
Phase 12: Game-Line Alpha Engine v3
Fuses 28-Season Kalman State-Space (BK-08) + Bill Benter Conditional Logit (BK-09)
+ Wheatcroft (2020 JQAS) Cumulative Outcome Deviation Overreaction Fade (BK-14)
+ Pelechrinis-Winston-Sagarin (2018) Schedule-Adjusted Pass/Rush EPA Ridge (BK-15)
+ Turnover-Luck Regression + Walsh & Joshi (2024) Calibration-Optimal Stacking (BK-19).

Strictly causal (zero future leakage):
  - Across 1999-2026 (7,426 finished games), computes rolling 5-game Wheatcroft COD
    (realized wins vs pre-game market win probability) + ATS streak luck BEFORE each game.
  - Across 2025-2026 team-week EPA (`stats_team_week_2025.parquet` + `stats_team_week_2026_w1_w10.parquet`),
    solves causal Ridge Schedule-Adjusted Pass EPA, Rush EPA, and Fumble-Luck Regression
    strictly using `week < target_week`.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd

from intelligence.kernels.book_synthesized_alpha_kernels import AdaptiveHedgeEnsemble
from intelligence.kernels.book_synthesized_alpha_kernels_v2 import (
    benter_combine_market_and_fundamental,
    benter_two_stage_conditional_logit_fit,
)
from intelligence.kernels.corpus_deep_alpha_kernels_v3 import (
    apply_walsh_joshi_blend,
    fit_schedule_adjusted_epa_ridge,
    walsh_joshi_calibration_optimal_blend,
    wheatcroft_cumulative_outcome_deviation,
)
from intelligence.models.nfl_kalman_benter_game_engine import (
    _american_to_implied,
    _american_win_payout,
    _norm_team,
    build_causal_kalman_feature_panel,
    load_28season_schedule_with_w11_actuals,
)


REPO_ROOT = Path(__file__).resolve().parents[2]
NFLVERSE_DIR = REPO_ROOT / "data" / "nflverse"


def enrich_panel_with_wheatcroft_cod(panel: pd.DataFrame, window: int = 5) -> pd.DataFrame:
    """
    Causal chronological pass adding Wheatcroft (2020) Cumulative Outcome Deviation (COD)
    for both Straight-Up Wins (vs ML close) and ATS Covers (vs 50% fair) over the last `window` games.
    """
    df = panel.copy()
    su_hist: Dict[str, List[Tuple[float, float]]] = {}
    ats_hist: Dict[str, List[Tuple[float, float]]] = {}
    margin_resid_hist: Dict[str, List[float]] = {}

    home_cod_z = np.zeros(len(df), dtype=np.float64)
    away_cod_z = np.zeros(len(df), dtype=np.float64)
    cod_diff_fade = np.zeros(len(df), dtype=np.float64)
    ats_cod_diff_fade = np.zeros(len(df), dtype=np.float64)
    margin_overreact_diff = np.zeros(len(df), dtype=np.float64)

    for i, r in df.iterrows():
        ht = str(r["home_team"])
        at = str(r["away_team"])

        h_su = su_hist.get(ht, [])[-window:]
        a_su = su_hist.get(at, [])[-window:]
        hc = wheatcroft_cumulative_outcome_deviation([x[0] for x in h_su], [x[1] for x in h_su], n_sim=256, seed=100 + i)
        ac = wheatcroft_cumulative_outcome_deviation([x[0] for x in a_su], [x[1] for x in a_su], n_sim=256, seed=200 + i)

        h_at = ats_hist.get(ht, [])[-window:]
        a_at = ats_hist.get(at, [])[-window:]
        hc_a = wheatcroft_cumulative_outcome_deviation([x[0] for x in h_at], [x[1] for x in h_at], n_sim=256, seed=300 + i)
        ac_a = wheatcroft_cumulative_outcome_deviation([x[0] for x in a_at], [x[1] for x in a_at], n_sim=256, seed=400 + i)

        h_mr = float(np.mean(margin_resid_hist.get(ht, [0.0])[-window:]))
        a_mr = float(np.mean(margin_resid_hist.get(at, [0.0])[-window:]))

        home_cod_z[i] = hc["cod_z"]
        away_cod_z[i] = ac["cod_z"]
        # Positive `cod_diff_fade` = away ran hotter than market than home -> fade away / back home
        cod_diff_fade[i] = ac["cod_z"] - hc["cod_z"]
        ats_cod_diff_fade[i] = ac_a["cod_z"] - hc_a["cod_z"]
        margin_overreact_diff[i] = a_mr - h_mr

        # Strictly post-game updates
        if bool(r["finished"]):
            if pd.notna(r["y_ml"]) and pd.notna(r["fair_home_ml"]):
                p_h = float(r["fair_home_ml"])
                y_h = float(r["y_ml"])
                su_hist.setdefault(ht, []).append((y_h, p_h))
                su_hist.setdefault(at, []).append((1.0 - y_h, 1.0 - p_h))
            if pd.notna(r["y_ats"]):
                y_a = float(r["y_ats"])
                ats_hist.setdefault(ht, []).append((y_a, 0.50))
                ats_hist.setdefault(at, []).append((1.0 - y_a, 0.50))
            if pd.notna(r["actual_margin"]) and pd.notna(r["spread_line"]):
                res_m = float(r["actual_margin"]) - float(r["spread_line"])
                margin_resid_hist.setdefault(ht, []).append(res_m)
                margin_resid_hist.setdefault(at, []).append(-res_m)

    df["home_cod_z"] = home_cod_z
    df["away_cod_z"] = away_cod_z
    df["wheatcroft_cod_fade"] = cod_diff_fade
    df["wheatcroft_ats_cod_fade"] = ats_cod_diff_fade
    df["margin_overreact_fade"] = margin_overreact_diff
    return df


def compute_causal_schedule_adjusted_epa_2025_2026(panel: pd.DataFrame) -> pd.DataFrame:
    """
    Computes strictly causal Pelechrinis-Winston-Sagarin (2018) Ridge Schedule-Adjusted
    Pass EPA, Rush EPA, and Turnover-Luck Regression across 2025-2026 using
    `stats_team_week_2025.parquet` & `stats_team_week_2026_w1_w10.parquet`.
    """
    frames = []
    for fname, szn in (("stats_team_week_2025.parquet", 2025), ("stats_team_week_2026_w1_w10.parquet", 2026)):
        p = NFLVERSE_DIR / fname
        if p.exists():
            t = pd.read_parquet(p).copy()
            t["season"] = szn
            t["team"] = t["team"].map(_norm_team)
            t["opponent_team"] = t["opponent_team"].map(_norm_team)
            frames.append(t)
    if not frames:
        return panel

    tw = pd.concat(frames, ignore_index=True)
    for col in ("passing_epa", "rushing_epa", "attempts", "carries", "sacks_suffered", "sack_fumbles", "sack_fumbles_lost", "rushing_fumbles", "rushing_fumbles_lost", "receiving_fumbles", "receiving_fumbles_lost", "passing_interceptions"):
        if col not in tw.columns:
            tw[col] = 0.0
        tw[col] = pd.to_numeric(tw[col], errors="coerce").fillna(0.0)

    tw["dropbacks"] = np.maximum(1.0, tw["attempts"] + tw["sacks_suffered"])
    tw["pass_epa_pp"] = tw["passing_epa"] / tw["dropbacks"]
    tw["rush_epa_pp"] = tw["rushing_epa"] / np.maximum(1.0, tw["carries"])
    tw["tot_fumbles"] = tw["sack_fumbles"] + tw["rushing_fumbles"] + tw["receiving_fumbles"]
    tw["fumbles_lost"] = tw["sack_fumbles_lost"] + tw["rushing_fumbles_lost"] + tw["receiving_fumbles_lost"]
    # Positive fumble_luck_deficit = team lost MORE fumbles than 50% expected (unlucky -> positive regression!)
    tw["fumble_luck_deficit"] = tw["fumbles_lost"] - 0.50 * tw["tot_fumbles"]

    df = panel.copy()
    adj_pass_diff = np.zeros(len(df), dtype=np.float64)
    adj_rush_diff = np.zeros(len(df), dtype=np.float64)
    adj_epa_net_resid = np.zeros(len(df), dtype=np.float64)
    fumble_luck_diff = np.zeros(len(df), dtype=np.float64)

    # Cache per (season, week) strictly using rows with (season < s) or (season == s and week < w)
    cache: Dict[Tuple[int, int], Tuple[Dict[str, Tuple[float, float]], Dict[str, Tuple[float, float]], Dict[str, float]]] = {}
    for idx, r in df[df["season"].isin([2025, 2026])].iterrows():
        szn = int(r["season"])
        wk = int(r["week"])
        key = (szn, wk)
        if key not in cache:
            hist = tw[(tw["season"] < szn) | ((tw["season"] == szn) & (tw["week"] < wk))]
            if len(hist) >= 32:
                # Weight current season 2.5x vs prior season
                pass_m = []
                rush_m = []
                for _, hr in hist.iterrows():
                    wt = 2.5 if int(hr["season"]) == szn else 0.7
                    pass_m.append((str(hr["team"]), str(hr["opponent_team"]), float(hr["pass_epa_pp"]), wt))
                    rush_m.append((str(hr["team"]), str(hr["opponent_team"]), float(hr["rush_epa_pp"]), wt))
                p_rat = fit_schedule_adjusted_epa_ridge(pass_m, l2_alpha=10.0)
                r_rat = fit_schedule_adjusted_epa_ridge(rush_m, l2_alpha=10.0)
                cur_hist = hist[hist["season"] == szn]
                fl_map = cur_hist.groupby("team")["fumble_luck_deficit"].mean().to_dict() if len(cur_hist) else {}
                cache[key] = (p_rat, r_rat, fl_map)
            else:
                cache[key] = ({}, {}, {})

        p_rat, r_rat, fl_map = cache[key]
        ht = str(r["home_team"])
        at = str(r["away_team"])
        ho_p, hd_p = p_rat.get(ht, (0.0, 0.0))
        ao_p, ad_p = p_rat.get(at, (0.0, 0.0))
        ho_r, hd_r = r_rat.get(ht, (0.0, 0.0))
        ao_r, ad_r = r_rat.get(at, (0.0, 0.0))

        p_edge = (ho_p - ad_p) - (ao_p - hd_p)
        r_edge = (ho_r - ad_r) - (ao_r - hd_r)
        # Convert weighted Pass (72%) + Rush (28%) adj-EPA edge into expected points (~64 plays) minus closing spread
        epa_pts = 64.0 * (0.72 * p_edge + 0.28 * r_edge)
        spd = float(r["spread_line"]) if pd.notna(r["spread_line"]) else 0.0

        adj_pass_diff[idx] = p_edge
        adj_rush_diff[idx] = r_edge
        adj_epa_net_resid[idx] = epa_pts - spd
        fumble_luck_diff[idx] = float(fl_map.get(ht, 0.0)) - float(fl_map.get(at, 0.0))

    df["sagarin_adj_pass_epa_diff"] = adj_pass_diff
    df["sagarin_adj_rush_epa_diff"] = adj_rush_diff
    df["sagarin_epa_spread_resid"] = adj_epa_net_resid
    df["fumble_luck_reg_diff"] = fumble_luck_diff
    return df


def run_game_alpha_v3_ablation() -> Dict[str, Any]:
    raw_df = load_28season_schedule_with_w11_actuals()
    panel = build_causal_kalman_feature_panel(raw_df)
    panel = enrich_panel_with_wheatcroft_cod(panel, window=5)
    panel = compute_causal_schedule_adjusted_epa_2025_2026(panel)

    # Compare Phase 8 v2 features vs Phase 12 v3 (+ Wheatcroft COD Overreaction) across 2020-2025 (1,660 games)
    v2_ats_feats = ["kalman_spread_diff", "p_home_kn", "qb_change_net", "rest_diff", "home_short_wk", "away_short_wk", "div_game", "is_home_dog", "is_dome"]
    v3_ats_feats = v2_ats_feats + ["wheatcroft_cod_fade", "wheatcroft_ats_cod_fade", "margin_overreact_fade"]

    def _run_wf(target_col: str, fair_col: str, feats: List[str], oos_szns: List[int], l2_beta: float = 65.0) -> Dict[str, Any]:
        valid = panel[panel["finished"] & panel[target_col].notna() & panel[fair_col].notna() & (panel["season"] >= 2002)].copy()
        p_mod, p_mkt, ys = [], [], []
        sel_w = sel_l = 0
        sel_pnl = 0.0
        for vs in oos_szns:
            tr = valid[valid["season"] < vs]
            va = valid[valid["season"] == vs]
            if len(tr) < 400 or len(va) == 0:
                continue
            # Walsh & Joshi (2024) calibration-optimal split: fit Benter on earlier seasons, optimize blend on last 2 train seasons
            tr_inner = tr[tr["season"] < vs - 2]
            tr_cal = tr[tr["season"] >= vs - 2]
            m_inner = benter_two_stage_conditional_logit_fit(tr_inner[fair_col].to_numpy(), tr_inner[feats].to_numpy(), tr_inner[target_col].to_numpy(), l2_beta=l2_beta)
            p_cal_b = benter_combine_market_and_fundamental(m_inner, tr_cal[fair_col].to_numpy(), tr_cal[feats].to_numpy(), 0.35)
            wj = walsh_joshi_calibration_optimal_blend(
                [tr_cal[fair_col].to_numpy(), p_cal_b],
                tr_cal[target_col].to_numpy(),
                l2_uniform=0.05,
            )
            m_full = benter_two_stage_conditional_logit_fit(tr[fair_col].to_numpy(), tr[feats].to_numpy(), tr[target_col].to_numpy(), l2_beta=l2_beta)
            p_va_b = benter_combine_market_and_fundamental(m_full, va[fair_col].to_numpy(), va[feats].to_numpy(), 0.35)
            p_va = apply_walsh_joshi_blend([va[fair_col].to_numpy(), p_va_b], wj["weights"], wj["temperature"])

            for i, (_, r) in enumerate(va.iterrows()):
                pm = float(p_va[i])
                pf = float(r[fair_col])
                y = float(r[target_col])
                p_mod.append(pm)
                p_mkt.append(pf)
                ys.append(y)
                if pm - 0.5238 >= 0.015:
                    sel_w += int(y == 1.0)
                    sel_l += int(y == 0.0)
                    sel_pnl += _american_win_payout(r.get("home_spread_odds")) if y == 1.0 else -1.0
                elif (1.0 - pm) - 0.5238 >= 0.015:
                    sel_w += int(y == 0.0)
                    sel_l += int(y == 1.0)
                    sel_pnl += _american_win_payout(r.get("away_spread_odds")) if y == 0.0 else -1.0

        pa, fa, ya = np.array(p_mod), np.array(p_mkt), np.array(ys)
        bm = float(np.mean((pa - ya) ** 2))
        bf = float(np.mean((fa - ya) ** 2))
        lm = float(-np.mean(ya * np.log(np.clip(pa, 1e-9, 1 - 1e-9)) + (1 - ya) * np.log(np.clip(1 - pa, 1e-9, 1 - 1e-9))))
        lf = float(-np.mean(ya * np.log(np.clip(fa, 1e-9, 1 - 1e-9)) + (1 - ya) * np.log(np.clip(1 - fa, 1e-9, 1 - 1e-9))))
        n_sel = sel_w + sel_l
        return {
            "n_games": int(len(ya)),
            "brier_model": round(bm, 5),
            "brier_close": round(bf, 5),
            "brier_delta": round(bm - bf, 5),
            "logloss_model": round(lm, 5),
            "logloss_close": round(lf, 5),
            "logloss_delta": round(lm - lf, 5),
            "selective_wl": f"{sel_w}-{sel_l}",
            "selective_win_pct": round(100.0 * sel_w / max(1, n_sel), 2),
            "selective_net_units": round(sel_pnl, 2),
            "selective_roi_pct": round(100.0 * sel_pnl / max(1, n_sel), 2),
        }

    ats_20_25_v2 = _run_wf("y_ats", "fair_home_ats", v2_ats_feats, [2020, 2021, 2022, 2023, 2024, 2025])
    ats_20_25_v3 = _run_wf("y_ats", "fair_home_ats", v3_ats_feats, [2020, 2021, 2022, 2023, 2024, 2025])
    ats_2026_v3 = _run_wf("y_ats", "fair_home_ats", v3_ats_feats, [2026])

    # Direct empirical test of Wheatcroft COD extreme overreaction fade across 2002-2026 (n=6,200+ games)
    hist_ats = panel[panel["finished"] & panel["y_ats"].notna() & (panel["season"].between(2002, 2026))]
    extreme_away_hot = hist_ats[hist_ats["wheatcroft_cod_fade"] >= 1.8]  # away ran very hot -> fade away (back home)
    extreme_home_hot = hist_ats[hist_ats["wheatcroft_cod_fade"] <= -1.8] # home ran very hot -> fade home (back away)
    fade_wins = int((extreme_away_hot["y_ats"] == 1.0).sum() + (extreme_home_hot["y_ats"] == 0.0).sum())
    fade_n = int(len(extreme_away_hot) + len(extreme_home_hot))

    # Direct empirical test of Sagarin Schedule-Adjusted EPA Residual in 2025-2026 (Weeks 4-11)
    s2526 = panel[panel["finished"] & panel["y_ats"].notna() & (panel["season"].isin([2025, 2026])) & (panel["week"] >= 4)]
    pos_epa_side = s2526[s2526["sagarin_epa_spread_resid"].abs() >= 3.0]
    epa_hits = int(
        ((pos_epa_side["sagarin_epa_spread_resid"] > 0) & (pos_epa_side["y_ats"] == 1.0)).sum()
        + ((pos_epa_side["sagarin_epa_spread_resid"] < 0) & (pos_epa_side["y_ats"] == 0.0)).sum()
    )
    epa_n = int(len(pos_epa_side))

    return {
        "schema": "gse.game_alpha_v3_wheatcroft_sagarin_kalman.v3",
        "ats_2020_2025_v2_walsh_joshi": ats_20_25_v2,
        "ats_2020_2025_v3_plus_wheatcroft": ats_20_25_v3,
        "ats_2026_w1_11_v3_plus_wheatcroft": ats_2026_v3,
        "empirical_wheatcroft_extreme_cod_fade_2002_2026": {
            "n_games": fade_n,
            "wins": fade_wins,
            "losses": fade_n - fade_wins,
            "win_pct": round(100.0 * fade_wins / max(1, fade_n), 2),
        },
        "empirical_sagarin_adj_epa_resid_ge_3pts_2025_2026": {
            "n_games": epa_n,
            "wins": epa_hits,
            "losses": epa_n - epa_hits,
            "win_pct": round(100.0 * epa_hits / max(1, epa_n), 2),
        },
    }


if __name__ == "__main__":
    print(json.dumps(run_game_alpha_v3_ablation(), indent=2))
