"""
Phase 8: 28-Season (1999-2026) Kalman State-Space + Bill Benter Conditional Logit
+ Weather/QB-Continuity/Referee/Rest NFL Game-Line Intelligence Engine.

Strictly causal walk-forward across ALL 3 game markets:
  1. ATS (Spreads): Kalman Off/Def state-space (BK-08) + QB-continuity shock +
     rest/divisional + NFL Key-Number PMF (BK-03) + Benter Conditional Logit (BK-09)
  2. Totals (Weather/Pace/Ref-Catalyzed): Kalman Off/Def scoring state + real wind_mph,
     freezing temp, dome turf, EB-shrunk referee scoring bias + Benter Conditional Logit
  3. Moneyline (Win Probability): De-vigged closing ML + Kalman net rating + QB shock +
     rest + Benter Conditional Logit

Also runs strictly causal 2026 W1-W11 OOS verification and produces a shadow-mode
(fail-closed) Week 12 Diagnostic Card for all 16 games in `schedules_2026.csv`.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from intelligence.kernels.book_synthesized_alpha_kernels import (
    AdaptiveHedgeEnsemble,
    empirical_bayes_hierarchical_shrink,
    spread_cover_prob_key_numbers,
)
from intelligence.kernels.book_synthesized_alpha_kernels_v2 import (
    AdaptiveConformalIntervalTracker,
    KalmanNFLStateSpaceFilter,
    benter_combine_market_and_fundamental,
    benter_two_stage_conditional_logit_fit,
)


REPO_ROOT = Path(__file__).resolve().parents[2]
SCHEDULES_CSV = REPO_ROOT / "data" / "nflverse" / "schedules_2026.csv"
W11_ACTUALS_JSON = REPO_ROOT / "data" / "nflverse" / "week11_sunday_actuals_2026_11_22.json"
W11_TNF_JSON = REPO_ROOT / "docs" / "predictions" / "research" / "2026-11-19" / "tnf_ind_hou_week11_live_grade_2026_11_19.json"

TEAM_ALIAS = {"JAC": "JAX", "WSH": "WAS", "LA": "LAR", "OAK": "LV", "SD": "LAC", "STL": "LAR"}


def _norm_team(tm: Any) -> str:
    s = str(tm or "").upper().strip()
    return TEAM_ALIAS.get(s, s)


def _american_to_implied(odds: Any, default_prob: float = 0.5238095) -> float:
    try:
        v = float(odds)
    except (TypeError, ValueError):
        return default_prob
    if not math.isfinite(v) or v == 0.0:
        return default_prob
    if v < 0:
        return abs(v) / (abs(v) + 100.0)
    return 100.0 / (v + 100.0)


def _devig_two_way(odds_a: Any, odds_b: Any, default_a: float = 0.50) -> float:
    pa = _american_to_implied(odds_a, default_a)
    pb = _american_to_implied(odds_b, 1.0 - default_a)
    tot = pa + pb
    if tot <= 0.0:
        return default_a
    return float(np.clip(pa / tot, 0.02, 0.98))


def _american_win_payout(odds: Any, default_odds: float = -110.0) -> float:
    try:
        v = float(odds)
        if not math.isfinite(v) or v == 0.0:
            v = default_odds
    except (TypeError, ValueError):
        v = default_odds
    return 100.0 / abs(v) if v < 0 else v / 100.0


def load_28season_schedule_with_w11_actuals() -> pd.DataFrame:
    """Loads 1999-2026 schedules and patches in verified 2026 Week 11 final scores."""
    df = pd.read_csv(SCHEDULES_CSV).copy()
    df["home_team"] = df["home_team"].map(_norm_team)
    df["away_team"] = df["away_team"].map(_norm_team)
    df["season"] = pd.to_numeric(df["season"], errors="coerce").fillna(0).astype(int)
    df["week"] = pd.to_numeric(df["week"], errors="coerce").fillna(0).astype(int)

    # Hydrate 2026 Week 11 final scores if missing from schedules_2026.csv
    w11_scores: Dict[Tuple[str, str], Tuple[float, float]] = {}
    if W11_ACTUALS_JSON.exists():
        raw = json.loads(W11_ACTUALS_JSON.read_text(encoding="utf-8"))
        games_obj = raw.get("games", {})
        games_iter = games_obj.values() if isinstance(games_obj, dict) else games_obj
        for g in games_iter:
            if not isinstance(g, dict):
                continue
            at = _norm_team(g.get("away_team"))
            ht = _norm_team(g.get("home_team"))
            if g.get("away_score") is not None and g.get("home_score") is not None:
                w11_scores[(at, ht)] = (float(g["away_score"]), float(g["home_score"]))
    if W11_TNF_JSON.exists():
        raw_t = json.loads(W11_TNF_JSON.read_text(encoding="utf-8"))
        sc = raw_t.get("final_score", {})
        if "IND" in sc and "HOU" in sc:
            w11_scores[("IND", "HOU")] = (float(sc["IND"]), float(sc["HOU"]))

    for idx, r in df[(df["season"] == 2026) & (df["week"] == 11)].iterrows():
        key = (str(r["away_team"]), str(r["home_team"]))
        if pd.isna(r["home_score"]) and key in w11_scores:
            a_sc, h_sc = w11_scores[key]
            df.at[idx, "away_score"] = a_sc
            df.at[idx, "home_score"] = h_sc
            df.at[idx, "result"] = h_sc - a_sc
            df.at[idx, "total"] = h_sc + a_sc

    return df.sort_values(["season", "week", "gameday", "game_id"]).reset_index(drop=True)


def build_causal_kalman_feature_panel(df: pd.DataFrame) -> pd.DataFrame:
    """
    Single strictly causal chronological pass over 1999-2026 NFL games.
    Extracts pre-game Kalman ratings, QB-switch flags, weather catalysts,
    EB-shrunk referee total bias, rest/short-week/divisional, and key-number probs
    BEFORE calling `kalman.update_after_game(...)`.
    """
    kalman = KalmanNFLStateSpaceFilter()
    ref_totals_delta: Dict[str, List[float]] = {}
    rows: List[Dict[str, Any]] = []

    for _, r in df.iterrows():
        season = int(r["season"])
        week = int(r["week"])
        ht = str(r["home_team"])
        at = str(r["away_team"])
        is_neutral = str(r.get("location", "Home")).strip().lower() == "neutral"
        h_qb = None if pd.isna(r.get("home_qb_id")) else str(r["home_qb_id"])
        a_qb = None if pd.isna(r.get("away_qb_id")) else str(r["away_qb_id"])

        # 1. Pre-game Kalman prediction (strictly causal)
        kp = kalman.predict_game(
            home_team=ht,
            away_team=at,
            season=season,
            home_qb_id=h_qb,
            away_qb_id=a_qb,
            is_neutral=is_neutral,
        )

        # 2. Pre-game market lines & de-vigged fair probs
        spread_line = float(r["spread_line"]) if pd.notna(r.get("spread_line")) else float("nan")
        total_line = float(r["total_line"]) if pd.notna(r.get("total_line")) else float("nan")
        fair_home_ats = _devig_two_way(r.get("home_spread_odds"), r.get("away_spread_odds"), 0.50)
        fair_over = _devig_two_way(r.get("over_odds"), r.get("under_odds"), 0.50)
        fair_home_ml = _devig_two_way(r.get("home_moneyline"), r.get("away_moneyline"), 0.50)

        # 3. Weather, roof, rest, divisional, referee catalysts
        roof = str(r.get("roof", "")).strip().lower()
        is_dome = 1.0 if roof in ("dome", "closed") else 0.0
        wind = 0.0 if is_dome > 0.5 else (float(r["wind"]) if pd.notna(r.get("wind")) else 6.0)
        temp = 70.0 if is_dome > 0.5 else (float(r["temp"]) if pd.notna(r.get("temp")) else 60.0)
        high_wind_15 = 1.0 if (is_dome < 0.5 and wind >= 15.0) else 0.0
        freezing_35 = 1.0 if (is_dome < 0.5 and temp <= 35.0) else 0.0
        wind_excess = max(0.0, wind - 10.0) * (1.0 - is_dome)
        cold_excess = max(0.0, 45.0 - temp) * (1.0 - is_dome) / 15.0

        h_rest = float(r["home_rest"]) if pd.notna(r.get("home_rest")) else 7.0
        a_rest = float(r["away_rest"]) if pd.notna(r.get("away_rest")) else 7.0
        rest_diff = float(np.clip(h_rest - a_rest, -7.0, 7.0))
        home_short_wk = 1.0 if h_rest <= 5.0 else 0.0
        away_short_wk = 1.0 if a_rest <= 5.0 else 0.0
        div_game = 1.0 if pd.notna(r.get("div_game")) and float(r["div_game"]) > 0 else 0.0

        # EB-shrunk referee total delta (strictly prior games)
        ref = str(r.get("referee", "")).strip()
        ref_hist = ref_totals_delta.get(ref, [])
        ref_mean_delta = float(np.mean(ref_hist)) if ref_hist else 0.0
        ref_eb_delta, _ = empirical_bayes_hierarchical_shrink(
            observed_mean=ref_mean_delta,
            n_obs=float(len(ref_hist)),
            prior_mean=0.0,
            prior_strength_k=45.0,
        )

        # Kalman vs Market discrepancies + NFL Key-Number cover probability
        kalman_spread_diff = (kp["pred_margin"] - spread_line) if math.isfinite(spread_line) else 0.0
        kalman_total_diff = (kp["pred_total"] - total_line) if math.isfinite(total_line) else 0.0
        p_home_kn = (
            float(spread_cover_prob_key_numbers(kp["pred_margin"], spread_line, kp["margin_std"])["p_home_cover_no_push"])
            if math.isfinite(spread_line)
            else 0.50
        )

        # Realized targets (NaN for unplayed Week 12+ games)
        finished = pd.notna(r.get("home_score")) and pd.notna(r.get("away_score"))
        home_score = float(r["home_score"]) if finished else float("nan")
        away_score = float(r["away_score"]) if finished else float("nan")
        actual_margin = (home_score - away_score) if finished else float("nan")
        actual_total = (home_score + away_score) if finished else float("nan")

        if finished and math.isfinite(spread_line):
            if actual_margin > spread_line:
                y_ats = 1.0
            elif actual_margin < spread_line:
                y_ats = 0.0
            else:
                y_ats = float("nan")  # push
        else:
            y_ats = float("nan")

        if finished and math.isfinite(total_line):
            if actual_total > total_line:
                y_over = 1.0
            elif actual_total < total_line:
                y_over = 0.0
            else:
                y_over = float("nan")
        else:
            y_over = float("nan")

        if finished:
            y_ml = 1.0 if actual_margin > 0 else (0.0 if actual_margin < 0 else float("nan"))
        else:
            y_ml = float("nan")

        rows.append({
            "game_id": str(r["game_id"]),
            "season": season,
            "week": week,
            "home_team": ht,
            "away_team": at,
            "finished": finished,
            "spread_line": spread_line,
            "total_line": total_line,
            "home_spread_odds": r.get("home_spread_odds"),
            "away_spread_odds": r.get("away_spread_odds"),
            "over_odds": r.get("over_odds"),
            "under_odds": r.get("under_odds"),
            "home_moneyline": r.get("home_moneyline"),
            "away_moneyline": r.get("away_moneyline"),
            "fair_home_ats": fair_home_ats,
            "fair_over": fair_over,
            "fair_home_ml": fair_home_ml,
            "kalman_pred_margin": kp["pred_margin"],
            "kalman_pred_total": kp["pred_total"],
            "kalman_margin_std": kp["margin_std"],
            "kalman_spread_diff": kalman_spread_diff,
            "kalman_total_diff": kalman_total_diff,
            "p_home_kn": p_home_kn,
            "home_off": kp["home_off"],
            "home_def": kp["home_def"],
            "away_off": kp["away_off"],
            "away_def": kp["away_def"],
            "home_qb_changed": kp["home_qb_changed"],
            "away_qb_changed": kp["away_qb_changed"],
            "qb_change_net": kp["away_qb_changed"] - kp["home_qb_changed"],
            "uncertainty_sum": kp["uncertainty_sum"],
            "is_dome": is_dome,
            "wind_mph": wind,
            "temp_f": temp,
            "high_wind_15": high_wind_15,
            "freezing_35": freezing_35,
            "wind_excess": wind_excess,
            "cold_excess": cold_excess,
            "rest_diff": rest_diff,
            "home_short_wk": home_short_wk,
            "away_short_wk": away_short_wk,
            "div_game": div_game,
            "ref_eb_delta": ref_eb_delta,
            "abs_spread": abs(spread_line) if math.isfinite(spread_line) else 0.0,
            "is_home_dog": 1.0 if (math.isfinite(spread_line) and spread_line < 0.0) else 0.0,
            "y_ats": y_ats,
            "y_over": y_over,
            "y_ml": y_ml,
            "actual_margin": actual_margin,
            "actual_total": actual_total,
        })

        # 4. Strictly post-game Kalman & Referee posterior update
        if finished:
            kalman.update_after_game(
                home_team=ht,
                away_team=at,
                season=season,
                home_score=home_score,
                away_score=away_score,
                home_qb_id=h_qb,
                away_qb_id=a_qb,
                is_neutral=is_neutral,
            )
            if ref and math.isfinite(total_line):
                ref_totals_delta.setdefault(ref, []).append(actual_total - total_line)

    return pd.DataFrame(rows)


def _eval_binary_market_walkforward(
    panel: pd.DataFrame,
    target_col: str,
    fair_col: str,
    feature_cols: List[str],
    odds_pos_col: str,
    odds_neg_col: str,
    oos_seasons: List[int],
    l2_beta: float = 40.0,
    edge_threshold: float = 0.025,
    max_edge: float = 0.12,
    catalyst_filter_col: Optional[str] = None,
) -> Dict[str, Any]:
    """Purged chronological season-by-season walk-forward Benter evaluation."""
    valid = panel[panel["finished"] & panel[target_col].notna() & panel[fair_col].notna()].copy()
    valid = valid[valid["season"] >= 2002]  # allow 3 seasons Kalman warmup (1999-2001)

    preds: List[float] = []
    fairs: List[float] = []
    ys: List[float] = []
    seasons_out: List[int] = []
    bets_rows: List[Dict[str, Any]] = []
    catalyst_bets_rows: List[Dict[str, Any]] = []

    aci = AdaptiveConformalIntervalTracker(target_alpha=0.10, step_gamma=0.02, window_size=120)
    hedge = AdaptiveHedgeEnsemble(
        expert_names=["market_close", "benter_kalman"],
        eta=1.2,
        alpha_share=0.015,
    )

    for val_szn in oos_seasons:
        tr = valid[valid["season"] < val_szn]
        va = valid[valid["season"] == val_szn]
        if len(tr) < 500 or len(va) == 0:
            continue

        model = benter_two_stage_conditional_logit_fit(
            market_probs=tr[fair_col].to_numpy(dtype=np.float64),
            fundamental_features=tr[feature_cols].to_numpy(dtype=np.float64),
            outcomes=tr[target_col].to_numpy(dtype=np.float64),
            l2_beta=l2_beta,
            l2_alpha_prior_one=12.0,
            max_beta_norm=0.90,
        )
        p_benter = benter_combine_market_and_fundamental(
            model=model,
            market_probs=va[fair_col].to_numpy(dtype=np.float64),
            fundamental_features=va[feature_cols].to_numpy(dtype=np.float64),
            max_delta_logit=0.35,
        )

        for i, (_, row) in enumerate(va.iterrows()):
            pf = float(row[fair_col])
            pb = float(p_benter[i])
            p_ens = float(hedge.predict([pf, pb]))
            y = float(row[target_col])

            preds.append(p_ens)
            fairs.append(pf)
            ys.append(y)
            seasons_out.append(val_szn)

            # Evaluate selective bet (both sides) at real closing odds
            p_pos = p_ens
            p_neg = 1.0 - p_ens
            be_pos = _american_to_implied(row.get(odds_pos_col), 0.5238095)
            be_neg = _american_to_implied(row.get(odds_neg_col), 0.5238095)
            e_pos = p_pos - be_pos
            e_neg = p_neg - be_neg

            chosen = None
            if edge_threshold <= e_pos <= max_edge and p_pos >= 0.45:
                pay = _american_win_payout(row.get(odds_pos_col))
                chosen = ("POS", p_pos, be_pos, e_pos, pay if y == 1.0 else -1.0, int(y == 1.0))
            elif edge_threshold <= e_neg <= max_edge and p_neg >= 0.45:
                pay = _american_win_payout(row.get(odds_neg_col))
                chosen = ("NEG", p_neg, be_neg, e_neg, pay if y == 0.0 else -1.0, int(y == 0.0))

            if chosen is not None:
                rec = {
                    "season": val_szn,
                    "week": int(row["week"]),
                    "game_id": row["game_id"],
                    "side": chosen[0],
                    "prob": round(chosen[1], 4),
                    "breakeven": round(chosen[2], 4),
                    "edge": round(chosen[3], 4),
                    "pnl": round(chosen[4], 4),
                    "won": chosen[5],
                }
                bets_rows.append(rec)
                if catalyst_filter_col and float(row.get(catalyst_filter_col, 0.0)) > 0.5:
                    catalyst_bets_rows.append(rec)

            # Online causal updates AFTER observing y
            hedge.update([pf, pb], int(round(y)))
            aci.update(p_ens, y, default_width=0.50)

    p_arr = np.asarray(preds, dtype=np.float64)
    f_arr = np.asarray(fairs, dtype=np.float64)
    y_arr = np.asarray(ys, dtype=np.float64)

    brier_model = float(np.mean((p_arr - y_arr) ** 2))
    brier_market = float(np.mean((f_arr - y_arr) ** 2))
    logloss_model = float(-np.mean(y_arr * np.log(np.clip(p_arr, 1e-9, 1 - 1e-9)) + (1 - y_arr) * np.log(np.clip(1 - p_arr, 1e-9, 1 - 1e-9))))
    logloss_market = float(-np.mean(y_arr * np.log(np.clip(f_arr, 1e-9, 1 - 1e-9)) + (1 - y_arr) * np.log(np.clip(1 - f_arr, 1e-9, 1 - 1e-9))))

    def _summarize_bets(blist: List[Dict[str, Any]]) -> Dict[str, Any]:
        if not blist:
            return {"n": 0, "wins": 0, "losses": 0, "win_pct": 0.0, "net_units": 0.0, "roi_pct": 0.0}
        w = sum(b["won"] for b in blist)
        l = len(blist) - w
        net = sum(b["pnl"] for b in blist)
        return {
            "n": len(blist),
            "wins": w,
            "losses": l,
            "win_pct": round(100.0 * w / len(blist), 2),
            "net_units": round(net, 2),
            "roi_pct": round(100.0 * net / len(blist), 2),
        }

    out: Dict[str, Any] = {
        "oos_seasons": oos_seasons,
        "oos_games": int(len(y_arr)),
        "brier_model": round(brier_model, 5),
        "brier_market_close": round(brier_market, 5),
        "brier_delta_vs_market": round(brier_model - brier_market, 5),
        "logloss_model": round(logloss_model, 5),
        "logloss_market_close": round(logloss_market, 5),
        "logloss_delta_vs_market": round(logloss_model - logloss_market, 5),
        "final_hedge_weights": {n: round(float(w), 4) for n, w in zip(hedge.expert_names, hedge.weights)},
        "selective_bets": _summarize_bets(bets_rows),
    }
    if catalyst_filter_col:
        out[f"catalyst_subset_{catalyst_filter_col}"] = _summarize_bets(catalyst_bets_rows)
    return out


def generate_week12_shadow_diagnostic_card(
    panel: pd.DataFrame,
    ats_features: List[str],
    tot_features: List[str],
    ml_features: List[str],
) -> List[Dict[str, Any]]:
    """
    Fits causal Benter models on all completed games through 2026 Week 11, then scores
    all 16 Week 12 games in shadow mode (fail-closed diagnostic card).
    """
    tr_all = panel[panel["finished"] & (panel["season"] >= 2002)].copy()
    w12 = panel[(panel["season"] == 2026) & (panel["week"] == 12)].copy()
    if len(w12) == 0:
        return []

    tr_ats = tr_all[tr_all["y_ats"].notna() & tr_all["fair_home_ats"].notna()]
    tr_tot = tr_all[tr_all["y_over"].notna() & tr_all["fair_over"].notna()]
    tr_ml = tr_all[tr_all["y_ml"].notna() & tr_all["fair_home_ml"].notna()]

    m_ats = benter_two_stage_conditional_logit_fit(
        tr_ats["fair_home_ats"].to_numpy(), tr_ats[ats_features].to_numpy(), tr_ats["y_ats"].to_numpy(), l2_beta=40.0
    )
    m_tot = benter_two_stage_conditional_logit_fit(
        tr_tot["fair_over"].to_numpy(), tr_tot[tot_features].to_numpy(), tr_tot["y_over"].to_numpy(), l2_beta=40.0
    )
    m_ml = benter_two_stage_conditional_logit_fit(
        tr_ml["fair_home_ml"].to_numpy(), tr_ml[ml_features].to_numpy(), tr_ml["y_ml"].to_numpy(), l2_beta=40.0
    )

    p_ats = benter_combine_market_and_fundamental(m_ats, w12["fair_home_ats"].to_numpy(), w12[ats_features].to_numpy(), 0.35)
    p_tot = benter_combine_market_and_fundamental(m_tot, w12["fair_over"].to_numpy(), w12[tot_features].to_numpy(), 0.35)
    p_ml = benter_combine_market_and_fundamental(m_ml, w12["fair_home_ml"].to_numpy(), w12[ml_features].to_numpy(), 0.35)

    cards: List[Dict[str, Any]] = []
    for i, (_, r) in enumerate(w12.iterrows()):
        pa = float(p_ats[i])
        pt = float(p_tot[i])
        pm = float(p_ml[i])
        ats_side = f"{r['home_team']} {-float(r['spread_line']):+.1f}" if pa >= 0.5 else f"{r['away_team']} {+float(r['spread_line']):+.1f}"
        ats_p = max(pa, 1.0 - pa)
        ats_edge = ats_p - 0.5238
        tot_side = f"OVER {r['total_line']}" if pt >= 0.5 else f"UNDER {r['total_line']}"
        tot_p = max(pt, 1.0 - pt)
        tot_edge = tot_p - 0.5238
        cards.append({
            "game_id": r["game_id"],
            "matchup": f"{r['away_team']} @ {r['home_team']}",
            "spread_line_home_fav": float(r["spread_line"]) if pd.notna(r["spread_line"]) else None,
            "total_line": float(r["total_line"]) if pd.notna(r["total_line"]) else None,
            "kalman_pred_margin": round(float(r["kalman_pred_margin"]), 2),
            "kalman_pred_total": round(float(r["kalman_pred_total"]), 2),
            "ats_lean": ats_side,
            "ats_prob": round(ats_p, 4),
            "ats_edge_vs_110": round(ats_edge, 4),
            "total_lean": tot_side,
            "total_prob": round(tot_p, 4),
            "total_edge_vs_110": round(tot_edge, 4),
            "home_ml_prob": round(pm, 4),
            "status": "SHADOW_CANDIDATE" if (ats_edge >= 0.025 or tot_edge >= 0.025) else "PASS_MARKET_EFFICIENT",
        })
    return cards


def run_kalman_benter_28season_evaluation() -> Dict[str, Any]:
    df = load_28season_schedule_with_w11_actuals()
    panel = build_causal_kalman_feature_panel(df)

    ats_features = [
        "kalman_spread_diff",
        "p_home_kn",
        "qb_change_net",
        "rest_diff",
        "home_short_wk",
        "away_short_wk",
        "div_game",
        "is_home_dog",
        "is_dome",
    ]
    tot_features = [
        "kalman_total_diff",
        "wind_excess",
        "cold_excess",
        "high_wind_15",
        "freezing_35",
        "is_dome",
        "ref_eb_delta",
        "div_game",
        "abs_spread",
    ]
    ml_features = [
        "kalman_pred_margin",
        "kalman_spread_diff",
        "qb_change_net",
        "rest_diff",
        "div_game",
    ]

    # 6-season OOS evaluation (2020-2025, ~1,650 games)
    ats_6szn = _eval_binary_market_walkforward(
        panel, "y_ats", "fair_home_ats", ats_features, "home_spread_odds", "away_spread_odds",
        oos_seasons=[2020, 2021, 2022, 2023, 2024, 2025], l2_beta=55.0, edge_threshold=0.020,
    )
    tot_6szn = _eval_binary_market_walkforward(
        panel, "y_over", "fair_over", tot_features, "over_odds", "under_odds",
        oos_seasons=[2020, 2021, 2022, 2023, 2024, 2025], l2_beta=45.0, edge_threshold=0.020,
        catalyst_filter_col="high_wind_15",
    )
    ml_6szn = _eval_binary_market_walkforward(
        panel, "y_ml", "fair_home_ml", ml_features, "home_moneyline", "away_moneyline",
        oos_seasons=[2020, 2021, 2022, 2023, 2024, 2025], l2_beta=55.0, edge_threshold=0.025,
    )

    # 2026 W1-W11 strictly OOS (trained on 2002-2025 only)
    ats_2026 = _eval_binary_market_walkforward(
        panel, "y_ats", "fair_home_ats", ats_features, "home_spread_odds", "away_spread_odds",
        oos_seasons=[2026], l2_beta=55.0, edge_threshold=0.020,
    )
    tot_2026 = _eval_binary_market_walkforward(
        panel, "y_over", "fair_over", tot_features, "over_odds", "under_odds",
        oos_seasons=[2026], l2_beta=45.0, edge_threshold=0.020,
        catalyst_filter_col="high_wind_15",
    )
    ml_2026 = _eval_binary_market_walkforward(
        panel, "y_ml", "fair_home_ml", ml_features, "home_moneyline", "away_moneyline",
        oos_seasons=[2026], l2_beta=55.0, edge_threshold=0.025,
    )

    # Direct empirical check on 2002-2025 high-wind >= 15mph games vs closing Total
    hw_hist = panel[panel["finished"] & panel["y_over"].notna() & (panel["season"].between(2002, 2025)) & (panel["high_wind_15"] > 0.5)]
    hw_under_rate = float(1.0 - hw_hist["y_over"].mean()) if len(hw_hist) else 0.5

    w12_card = generate_week12_shadow_diagnostic_card(panel, ats_features, tot_features, ml_features)

    return {
        "schema": "gse.kalman_benter_28season_engine.v2",
        "total_finished_games_ingested": int(panel["finished"].sum()),
        "oos_2020_2025_ats": ats_6szn,
        "oos_2020_2025_totals_weather": tot_6szn,
        "oos_2020_2025_moneyline": ml_6szn,
        "oos_2026_w1_w11_ats": ats_2026,
        "oos_2026_w1_w11_totals": tot_2026,
        "oos_2026_w1_w11_moneyline": ml_2026,
        "empirical_high_wind_15mph_2002_2025": {
            "n_games": int(len(hw_hist)),
            "under_hit_rate": round(hw_under_rate, 4),
        },
        "week12_shadow_diagnostic_card": w12_card,
    }


if __name__ == "__main__":
    res = run_kalman_benter_28season_evaluation()
    print(json.dumps({k: v for k, v in res.items() if k != "week12_shadow_diagnostic_card"}, indent=2))
    print("\n--- WEEK 12 SHADOW DIAGNOSTIC CARD (16 GAMES) ---")
    for g in res["week12_shadow_diagnostic_card"]:
        print(f"{g['matchup']:10s} | Spread:{str(g['spread_line_home_fav']):>5s} K:{g['kalman_pred_margin']:+5.1f} | ATS:{g['ats_lean']:10s} p={g['ats_prob']:.3f} | Tot:{g['total_lean']:10s} p={g['total_prob']:.3f} | {g['status']}")
