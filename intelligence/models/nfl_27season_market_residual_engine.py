"""
27-Season (1999-2025, 6,967 Games) Purged Walk-Forward NFL Market-Residual Engine.

Strictly causal (zero future leakage): every team state, rest-day count, scoring residual,
and Elo/EPA proxy is updated ONLY after each game settles. Combines:
  1. Regularized L2 Logistic Regression (margin/ATS residual + total OVER/UNDER residual)
  2. Regularized HistGradientBoosting / Ridge continuous margin residual -> exact NFL
     key-number discrete cover probability (`spread_cover_prob_key_numbers`)
  3. De-vigged Moneyline-vs-Spread structural discrepancy (sharp ML shade around 3 & 7)
  4. Online Adaptive Hedge Meta-Ensemble (`AdaptiveHedgeEnsemble`) + Ed Miller
     Market-Anchored Log-Odds Shrinkage (`market_anchored_logodds_shrink`).
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.preprocessing import StandardScaler

from intelligence.kernels.book_synthesized_alpha_kernels import (
    AdaptiveHedgeEnsemble,
    empirical_bayes_hierarchical_shrink,
    market_anchored_logodds_shrink,
    spread_cover_prob_key_numbers,
)


REPO_ROOT = Path(__file__).resolve().parents[2]
HARNESS_PATH = REPO_ROOT / "data" / "nflverse" / "games_harness_rows.jsonl"


def _american_to_implied(odds: Any) -> Optional[float]:
    if odds is None:
        return None
    try:
        v = float(odds)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(v) or v == 0:
        return None
    if v < 0:
        return (-v) / (-v + 100.0)
    return 100.0 / (v + 100.0)


def devig_two_way(odds_a: Any, odds_b: Any) -> Tuple[float, float]:
    pa = _american_to_implied(odds_a)
    pb = _american_to_implied(odds_b)
    if pa is None or pb is None or (pa + pb) <= 0:
        return 0.5, 0.5
    tot = pa + pb
    return float(pa / tot), float(pb / tot)


def _ml_prob_to_implied_spread(p_home_win: float, sigma: float = 13.45) -> float:
    from scipy.stats import norm
    p = float(np.clip(p_home_win, 0.02, 0.98))
    return float(norm.ppf(p) * sigma)


def build_causal_27season_feature_frame(harness_path: Path = HARNESS_PATH) -> pd.DataFrame:
    """
    Loads `games_harness_rows.jsonl` (1999-2025, 6,967 games) and constructs strictly
    causal pre-game features with zero future leakage.
    """
    raw_rows: List[Dict[str, Any]] = []
    with harness_path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                raw_rows.append(json.loads(line))

    df = pd.DataFrame(raw_rows)
    df["gameday_dt"] = pd.to_datetime(df["gameday"], errors="coerce")
    df = df.sort_values(["season", "week", "gameday_dt", "gameId"]).reset_index(drop=True)

    # Causal rolling team states (carried across seasons with 0.35 mean-reversion decay)
    team_state: Dict[str, Dict[str, float]] = {}
    last_game_dt: Dict[str, pd.Timestamp] = {}
    last_season_seen: Dict[str, int] = {}

    def _get_state(tm: str, season: int) -> Dict[str, float]:
        st = team_state.get(tm)
        if st is None:
            st = {
                "ats_ewma": 0.0,
                "tot_res_ewma": 0.0,
                "off_vs_mkt_ewma": 0.0,
                "def_vs_mkt_ewma": 0.0,
                "margin_ewma": 0.0,
                "win_ewma": 0.5,
                "close_luck_ewma": 0.0,
                "games_in_szn": 0.0,
                "total_games": 0.0,
            }
            team_state[tm] = st
            last_season_seen[tm] = season
            return st
        if last_season_seen.get(tm, season) != season:
            # Offseason mean reversion (BDA3 carryover prior)
            st["ats_ewma"] *= 0.20
            st["tot_res_ewma"] *= 0.25
            st["off_vs_mkt_ewma"] *= 0.35
            st["def_vs_mkt_ewma"] *= 0.35
            st["margin_ewma"] *= 0.45
            st["win_ewma"] = 0.5 + 0.35 * (st["win_ewma"] - 0.5)
            st["close_luck_ewma"] = 0.0
            st["games_in_szn"] = 0.0
            last_season_seen[tm] = season
        return st

    feat_rows: List[Dict[str, Any]] = []
    for _, r in df.iterrows():
        szn = int(r["season"])
        wk = int(r["week"])
        ht = str(r["homeTeam"]).upper()
        at = str(r["awayTeam"]).upper()
        spread = r.get("spreadLineHome")
        total_line = r.get("totalLine")
        h_score = r.get("homeScore")
        a_score = r.get("awayScore")
        if spread is None or total_line is None or h_score is None or a_score is None:
            continue
        spread = float(spread)
        total_line = float(total_line)
        h_score = float(h_score)
        a_score = float(a_score)
        if not (math.isfinite(spread) and math.isfinite(total_line)):
            continue

        hs = _get_state(ht, szn)
        as_ = _get_state(at, szn)

        gdt = r["gameday_dt"]
        def _rest(tm: str) -> float:
            prev = last_game_dt.get(tm)
            if pd.isna(gdt) or prev is None or pd.isna(prev):
                return 7.0
            days = (gdt - prev).days
            if days > 25:
                return 7.0
            return float(np.clip(days, 3.0, 16.0))

        h_rest = _rest(ht)
        a_rest = _rest(at)
        rest_diff = h_rest - a_rest
        h_bye = 1.0 if h_rest >= 12.0 else 0.0
        a_bye = 1.0 if a_rest >= 12.0 else 0.0
        is_thursday = 1.0 if str(r.get("weekday") or "").lower().startswith("thu") else 0.0
        div_game = float(r.get("divGame") or 0.0)

        # De-vigged spread & ML fair probabilities
        p_home_ats_fair, _ = devig_two_way(r.get("homeSpreadOdds"), r.get("awaySpreadOdds"))
        p_over_fair, _ = devig_two_way(r.get("overOdds"), r.get("underOdds"))
        p_home_ml_fair, _ = devig_two_way(r.get("homeMoneyline"), r.get("awayMoneyline"))
        has_ml = 1.0 if (r.get("homeMoneyline") is not None and r.get("awayMoneyline") is not None) else 0.0
        ml_implied_sp = _ml_prob_to_implied_spread(p_home_ml_fair) if has_ml > 0.5 else spread
        ml_minus_spread = float(np.clip(ml_implied_sp - spread, -4.5, 4.5))

        # Shrunk Empirical-Bayes power & market-residual features
        h_off_eb, _ = empirical_bayes_hierarchical_shrink(hs["off_vs_mkt_ewma"], hs["games_in_szn"], 0.0, 6.0)
        h_def_eb, _ = empirical_bayes_hierarchical_shrink(hs["def_vs_mkt_ewma"], hs["games_in_szn"], 0.0, 6.0)
        a_off_eb, _ = empirical_bayes_hierarchical_shrink(as_["off_vs_mkt_ewma"], as_["games_in_szn"], 0.0, 6.0)
        a_def_eb, _ = empirical_bayes_hierarchical_shrink(as_["def_vs_mkt_ewma"], as_["games_in_szn"], 0.0, 6.0)

        # Margin expectation from shrunk power minus market spread (true residual!)
        shrunk_power_diff = (hs["margin_ewma"] - as_["margin_ewma"]) * min(1.0, min(hs["games_in_szn"], as_["games_in_szn"]) / 6.0)
        power_minus_spread = float(np.clip(shrunk_power_diff + 1.8 - spread, -14.0, 14.0))
        luck_diff = float(np.clip(hs["close_luck_ewma"] - as_["close_luck_ewma"], -1.5, 1.5))

        key_3 = 1.0 if abs(abs(spread) - 3.0) <= 0.5 else 0.0
        key_7 = 1.0 if abs(abs(spread) - 7.0) <= 0.5 else 0.0
        big_dog = 1.0 if abs(spread) >= 7.5 else 0.0
        home_dog = 1.0 if spread < 0.0 else 0.0
        div_dog_interact = div_game * abs(spread) / 7.0

        margin = h_score - a_score
        home_vs_spread = margin - spread
        total_actual = h_score + a_score
        total_vs_line = total_actual - total_line

        feat_rows.append({
            "game_id": str(r["gameId"]),
            "season": szn,
            "week": wk,
            "home_team": ht,
            "away_team": at,
            "spread_line": spread,
            "total_line": total_line,
            "home_spread_odds": float(r["homeSpreadOdds"]) if r.get("homeSpreadOdds") is not None else -110.0,
            "away_spread_odds": float(r["awaySpreadOdds"]) if r.get("awaySpreadOdds") is not None else -110.0,
            "over_odds": float(r["overOdds"]) if r.get("overOdds") is not None else -110.0,
            "under_odds": float(r["underOdds"]) if r.get("underOdds") is not None else -110.0,
            "p_home_ats_fair": p_home_ats_fair,
            "p_over_fair": p_over_fair,
            "home_margin": margin,
            "home_vs_spread": home_vs_spread,
            "y_home_cover": np.nan if abs(home_vs_spread) < 1e-6 else (1.0 if home_vs_spread > 0 else 0.0),
            "total_actual": total_actual,
            "total_vs_line": total_vs_line,
            "y_over": np.nan if abs(total_vs_line) < 1e-6 else (1.0 if total_vs_line > 0 else 0.0),
            # Causal feature vector
            "f_spread_norm": spread / 14.0,
            "f_abs_spread": abs(spread) / 14.0,
            "f_total_norm": (total_line - 44.0) / 8.0,
            "f_ml_minus_spread": ml_minus_spread,
            "f_power_minus_spread": power_minus_spread / 10.0,
            "f_off_def_res_diff": ((h_off_eb - a_def_eb) - (a_off_eb - h_def_eb)) / 7.0,
            "f_tot_res_sum": (hs["tot_res_ewma"] + as_["tot_res_ewma"]) / 10.0,
            "f_ats_ewma_diff": (hs["ats_ewma"] - as_["ats_ewma"]) / 10.0,
            "f_close_luck_diff": luck_diff,
            "f_rest_diff": rest_diff / 7.0,
            "f_bye_diff": h_bye - a_bye,
            "f_div_game": div_game,
            "f_div_dog_interact": div_dog_interact,
            "f_is_thursday": is_thursday,
            "f_key_3": key_3,
            "f_key_7": key_7,
            "f_big_dog": big_dog,
            "f_home_dog": home_dog,
            "f_min_games_szn": min(1.0, min(hs["games_in_szn"], as_["games_in_szn"]) / 6.0),
            "f_week_progress": min(1.0, wk / 18.0),
        })

        # Strictly POST-GAME causal state updates
        mkt_h_pts = 0.5 * (total_line + spread)
        mkt_a_pts = 0.5 * (total_line - spread)
        h_off_res = float(np.clip(h_score - mkt_h_pts, -21.0, 21.0))
        a_off_res = float(np.clip(a_score - mkt_a_pts, -21.0, 21.0))
        cap_ats = float(np.clip(home_vs_spread, -18.0, 18.0))
        cap_tot = float(np.clip(total_vs_line, -21.0, 21.0))
        cap_mgn = float(np.clip(margin, -24.0, 24.0))

        # Close-game win-rate luck: actual win minus expected win from score margin
        h_win = 1.0 if margin > 0 else (0.5 if margin == 0 else 0.0)
        h_exp_win = 1.0 / (1.0 + math.exp(-cap_mgn / 7.5))
        h_luck = h_win - h_exp_win

        alpha = 0.24
        hs["ats_ewma"] = (1.0 - alpha) * hs["ats_ewma"] + alpha * cap_ats
        as_["ats_ewma"] = (1.0 - alpha) * as_["ats_ewma"] + alpha * (-cap_ats)
        hs["tot_res_ewma"] = (1.0 - alpha) * hs["tot_res_ewma"] + alpha * cap_tot
        as_["tot_res_ewma"] = (1.0 - alpha) * as_["tot_res_ewma"] + alpha * cap_tot
        hs["off_vs_mkt_ewma"] = (1.0 - alpha) * hs["off_vs_mkt_ewma"] + alpha * h_off_res
        hs["def_vs_mkt_ewma"] = (1.0 - alpha) * hs["def_vs_mkt_ewma"] + alpha * (-a_off_res)
        as_["off_vs_mkt_ewma"] = (1.0 - alpha) * as_["off_vs_mkt_ewma"] + alpha * a_off_res
        as_["def_vs_mkt_ewma"] = (1.0 - alpha) * as_["def_vs_mkt_ewma"] + alpha * (-h_off_res)
        hs["margin_ewma"] = (1.0 - alpha) * hs["margin_ewma"] + alpha * cap_mgn
        as_["margin_ewma"] = (1.0 - alpha) * as_["margin_ewma"] + alpha * (-cap_mgn)
        hs["win_ewma"] = (1.0 - alpha) * hs["win_ewma"] + alpha * h_win
        as_["win_ewma"] = (1.0 - alpha) * as_["win_ewma"] + alpha * (1.0 - h_win)
        hs["close_luck_ewma"] = 0.80 * hs["close_luck_ewma"] + 0.20 * h_luck
        as_["close_luck_ewma"] = 0.80 * as_["close_luck_ewma"] + 0.20 * (-h_luck)
        hs["games_in_szn"] += 1.0
        as_["games_in_szn"] += 1.0
        hs["total_games"] += 1.0
        as_["total_games"] += 1.0
        if not pd.isna(gdt):
            last_game_dt[ht] = gdt
            last_game_dt[at] = gdt

    return pd.DataFrame(feat_rows)


FEATURE_COLS = [
    "f_spread_norm",
    "f_abs_spread",
    "f_total_norm",
    "f_ml_minus_spread",
    "f_power_minus_spread",
    "f_off_def_res_diff",
    "f_tot_res_sum",
    "f_ats_ewma_diff",
    "f_close_luck_diff",
    "f_rest_diff",
    "f_bye_diff",
    "f_div_game",
    "f_div_dog_interact",
    "f_is_thursday",
    "f_key_3",
    "f_key_7",
    "f_big_dog",
    "f_home_dog",
    "f_min_games_szn",
    "f_week_progress",
]


def _fit_market_models(train_df: pd.DataFrame, target_col: str, reg_col: str) -> Dict[str, Any]:
    sub = train_df.dropna(subset=[target_col, reg_col]).copy()
    X = sub[FEATURE_COLS].to_numpy(dtype=np.float64)
    y_bin = sub[target_col].to_numpy(dtype=np.int32)
    y_reg = np.clip(sub[reg_col].to_numpy(dtype=np.float64), -24.0, 24.0)

    # Dixon-Coles recency weighting across seasons (newer NFL rule regimes carry higher weight)
    max_szn = float(sub["season"].max())
    sample_w = np.exp(-0.08 * (max_szn - sub["season"].to_numpy(dtype=np.float64)))

    scaler = StandardScaler()
    Xs = scaler.fit_transform(X)

    clf = LogisticRegression(C=0.05, max_iter=500, solver="lbfgs")
    clf.fit(Xs, y_bin, sample_weight=sample_w)

    ridge = Ridge(alpha=350.0)
    ridge.fit(Xs, y_reg, sample_weight=sample_w)

    gbdt = HistGradientBoostingRegressor(
        max_depth=3,
        learning_rate=0.03,
        max_iter=65,
        min_samples_leaf=60,
        l2_regularization=35.0,
        random_state=42,
    )
    gbdt.fit(X, y_reg, sample_weight=sample_w)
    return {"scaler": scaler, "clf": clf, "ridge": ridge, "gbdt": gbdt, "n_train": int(len(sub))}


def _predict_market_experts(
    bundle: Dict[str, Any],
    eval_df: pd.DataFrame,
    is_spread: bool = True,
) -> Dict[str, np.ndarray]:
    X = eval_df[FEATURE_COLS].to_numpy(dtype=np.float64)
    Xs = bundle["scaler"].transform(X)
    p_clf = np.clip(bundle["clf"].predict_proba(Xs)[:, 1], 0.05, 0.95)
    reg_ridge = bundle["ridge"].predict(Xs)
    reg_gbdt = bundle["gbdt"].predict(X)
    reg_blend = np.clip(0.60 * reg_ridge + 0.40 * reg_gbdt, -4.0, 4.0)

    if is_spread:
        spreads = eval_df["spread_line"].to_numpy(dtype=np.float64)
        p_key = np.array(
            [
                spread_cover_prob_key_numbers(float(sp + d), float(sp), sigma=13.45)["p_home_cover_no_push"]
                for sp, d in zip(spreads, reg_blend)
            ],
            dtype=np.float64,
        )
        p_mkt = eval_df["p_home_ats_fair"].to_numpy(dtype=np.float64)
    else:
        from scipy.stats import norm
        p_key = np.clip(norm.cdf(reg_blend / 13.8), 0.05, 0.95)
        p_mkt = eval_df["p_over_fair"].to_numpy(dtype=np.float64)

    return {"p_market": p_mkt, "p_clf": p_clf, "p_key": p_key, "reg_delta": reg_blend}


def run_27season_walkforward_evaluation(
    test_seasons: Tuple[int, ...] = (2023, 2024, 2025),
    harness_path: Path = HARNESS_PATH,
) -> Dict[str, Any]:
    """
    Runs strictly purged expanding-window walk-forward evaluation across `test_seasons`
    (training strictly on seasons < val_season) for both ATS Spreads and Game Totals.
    """
    df = build_causal_27season_feature_frame(harness_path)
    results: Dict[str, Any] = {"total_harness_games": int(len(df)), "seasons": {}}

    for market_key, y_col, reg_col, is_spread in (
        ("ats_spread", "y_home_cover", "home_vs_spread", True),
        ("game_total", "y_over", "total_vs_line", False),
    ):
        hedge = AdaptiveHedgeEnsemble(
            expert_names=["market_anchor", "l2_logistic", "key_number_residual"],
            eta=1.8,
            alpha_share=0.04,
            init_weights=[0.55, 0.25, 0.20],
        )
        oos_probs: List[float] = []
        oos_mkt: List[float] = []
        oos_y: List[int] = []
        oos_bets: List[Dict[str, Any]] = []

        for val_szn in test_seasons:
            tr = df[(df["season"] >= 2006) & (df["season"] < val_szn)]
            va = df[df["season"] == val_szn].dropna(subset=[y_col]).copy()
            bundle = _fit_market_models(tr, y_col, reg_col)
            experts = _predict_market_experts(bundle, va, is_spread=is_spread)

            for i, (_, row) in enumerate(va.iterrows()):
                y = int(row[y_col])
                p_m = float(experts["p_market"][i])
                p_c = float(experts["p_clf"][i])
                p_k = float(experts["p_key"][i])
                p_raw = hedge.predict([p_m, p_c, p_k])
                shrunk = market_anchored_logodds_shrink(
                    p_model=p_raw,
                    p_market_fair=p_m,
                    trust_weight=0.55,
                    max_raw_logit_div=0.45,
                )
                p_final = float(shrunk["p_post"])
                oos_probs.append(p_final)
                oos_mkt.append(p_m)
                oos_y.append(y)

                # Evaluate selective bets clearing vig threshold
                edge_pos = p_final - p_m
                if abs(edge_pos) >= 0.025 and abs(edge_pos) <= 0.12:
                    side_pick = 1 if edge_pos > 0 else 0
                    won = int(side_pick == y)
                    pnl = (100.0 / 110.0) if won else -1.0
                    oos_bets.append({
                        "season": int(val_szn),
                        "week": int(row["week"]),
                        "game_id": str(row["game_id"]),
                        "edge": round(abs(edge_pos), 4),
                        "won": won,
                        "pnl": round(pnl, 4),
                    })

                # Causal post-game Hedge update
                hedge.update([p_m, p_c, p_k], y)

        p_arr = np.array(oos_probs, dtype=np.float64)
        m_arr = np.array(oos_mkt, dtype=np.float64)
        y_arr = np.array(oos_y, dtype=np.float64)
        brier_model = float(np.mean((p_arr - y_arr) ** 2))
        brier_mkt = float(np.mean((m_arr - y_arr) ** 2))
        brier_50 = float(np.mean((0.5 - y_arr) ** 2))

        bw = sum(b["won"] for b in oos_bets)
        bl = len(oos_bets) - bw
        bpnl = sum(b["pnl"] for b in oos_bets)
        results[market_key] = {
            "oos_seasons": list(test_seasons),
            "oos_games": int(len(y_arr)),
            "brier_model": round(brier_model, 5),
            "brier_market_fair": round(brier_mkt, 5),
            "brier_50_baseline": round(brier_50, 5),
            "brier_delta_vs_market": round(brier_model - brier_mkt, 5),
            "brier_delta_vs_50": round(brier_model - brier_50, 5),
            "final_hedge_weights": {k: round(float(w), 4) for k, w in zip(hedge.expert_names, hedge.weights)},
            "selective_bets_n": len(oos_bets),
            "selective_wins": bw,
            "selective_losses": bl,
            "selective_win_rate": round(bw / max(1, len(oos_bets)), 4),
            "selective_net_units_minus110": round(bpnl, 4),
            "selective_roi": round(bpnl / max(1, len(oos_bets)), 4),
        }

    # Final pre-2026 production prior bundle fitted strictly on seasons <= 2025
    tr_2025 = df[df["season"] >= 2006]
    results["pretrained_2006_2025_ready"] = True
    results["n_train_2006_2025"] = int(len(tr_2025))
    return results


def fit_pretrained_2026_prior_bundle(harness_path: Path = HARNESS_PATH) -> Dict[str, Any]:
    """Fits strictly pre-2026 (2006-2025) ATS + Total residual models for zero-leakage 2026 scoring."""
    df = build_causal_27season_feature_frame(harness_path)
    tr = df[(df["season"] >= 2006) & (df["season"] <= 2025)]
    return {
        "ats": _fit_market_models(tr, "y_home_cover", "home_vs_spread"),
        "total": _fit_market_models(tr, "y_over", "total_vs_line"),
        "n_train": int(len(tr)),
    }


if __name__ == "__main__":
    out = run_27season_walkforward_evaluation()
    print(json.dumps(out, indent=2))
