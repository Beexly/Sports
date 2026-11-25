"""
Phase 22: Prop Alpha Engine v5 — 11-Season DuckDB Lakehouse v2
(Snap Counts + `ff_opportunity` Expected-vs-Actual Regression + UnravelSports Spatial Control)
+ Splink 5.0 + Heteroscedastic Quantile LightGBM (`BK-22`) + Walsh-Joshi OOF Stack (`BK-19`).

Directly ablates against Prop Alpha v4 (`137` features) by adding 29 strictly causal
snap-share, expected-opportunity regression-to-mean (`BK-26`), and UnravelSports spatial
separation/box-adjusted field-control (`BK-25`) features across ALL 11 seasons (`2016-2026 W1-10`).
"""

from __future__ import annotations

import json
import warnings
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
import pandas as pd

from intelligence.kernels.book_synthesized_alpha_kernels import (
    llp_conserved_bag_allocation,
    market_anchored_logodds_shrink,
)
from intelligence.kernels.corpus_deep_alpha_kernels_v3 import (
    choe_ramdas_anytime_valid_brier_cs,
    walsh_joshi_calibration_optimal_blend,
)
from intelligence.kernels.corpus_deep_alpha_kernels_v4 import (
    bk21_power_devig_favorite_longshot,
)
from intelligence.models.prop_alpha_v4_11season_duckdb_splink import (
    COMMON_CONTEXT_COLS,
    MARKET_SPECS,
    W11_BOARD_CSV,
    _build_X,
    _compute_ece,
    _eval_oos_mae_and_brier,
    _filter_market_df,
    _predict_bundle_distributions,
    _prob_over_from_dist,
    _score_kicker_fg_made_w11,
)
from intelligence.warehouse.duckdb_snap_opportunity_lakehouse_v2 import (
    build_target_week_v2_inference_features,
    build_v2_snap_opportunity_lakehouse,
)
from intelligence.warehouse.duckdb_splink_nfl_lakehouse import (
    norm_team,
    splink_resolve_sportsbook_players,
)

warnings.filterwarnings("ignore", category=UserWarning)

REPO_ROOT = Path(__file__).resolve().parents[2]
V4_JSON = REPO_ROOT / "data" / "engine" / "prop_alpha_v4_11season_validation_2026_11_23.json"
OUT_V5_JSON = REPO_ROOT / "data" / "engine" / "prop_alpha_v5_snap_opportunity_validation_2026_11_23.json"

V5_EXTRA_FEATURES = [
    # Snap participation & breakout trend (268k snap_counts rows)
    "off_snaps_l3", "off_snaps_l8", "snap_pct_l3", "snap_pct_l8", "snap_pct_szn", "snap_pct_trend",
    # ff_opportunity expected production & luck residuals (BK-26 regression-to-mean!)
    "rec_yds_exp_l3", "rec_yds_exp_l8", "rec_yds_diff_l6",
    "rec_exp_l3", "rec_exp_l8", "rec_diff_l6",
    "rush_yds_exp_l3", "rush_yds_exp_l8", "rush_yds_diff_l6",
    "pass_yds_exp_l3", "pass_yds_exp_l8", "pass_yds_diff_l6",
    "pass_comp_exp_l8", "pass_td_exp_l8", "pass_int_exp_l8",
    "total_td_exp_l3", "total_td_exp_l8", "total_td_diff_l8",
    "total_fp_exp_l6", "total_fp_diff_l6",
    # UnravelSports spatial field-control physics (BK-25)
    "spatial_rec_control_prob", "spatial_yac_burst_z", "spatial_rb_box_adj_ryoe",
]


def _v5_feature_cols(market: str) -> List[str]:
    spec = MARKET_SPECS[market]
    pfx = spec["prefix"]
    cols = [f"{pfx}_l3", f"{pfx}_l8", f"{pfx}_szn", f"{pfx}_car"]
    if market not in ("pass_tds", "pass_int", "anytime_td"):
        cols.append(f"{pfx}_std")
    cols.append(spec["opp_col"])
    cols.extend(COMMON_CONTEXT_COLS)
    cols.extend(V5_EXTRA_FEATURES)
    return cols


def _fit_v5_bundle(train_df: pd.DataFrame, market: str) -> Dict[str, Any]:
    import lightgbm as lgb

    spec = MARKET_SPECS[market]
    feat_cols = _v5_feature_cols(market)
    X_tr = _build_X(train_df, feat_cols)
    y_tr = pd.to_numeric(train_df[spec["target"]], errors="coerce").fillna(0.0).to_numpy(dtype=np.float64)
    min_child = max(25, min(120, len(train_df) // 60))

    common_kw = dict(
        n_estimators=220,
        learning_rate=0.04,
        num_leaves=31,
        min_child_samples=min_child,
        subsample=0.8,
        colsample_bytree=0.75,
        reg_alpha=1.2,
        reg_lambda=6.0,
        random_state=42,
        verbose=-1,
        n_jobs=4,
    )

    if spec.get("is_binary", False):
        clf = lgb.LGBMClassifier(**common_kw)
        clf.fit(X_tr, (y_tr >= 0.5).astype(int))
        return {"market": market, "feat_cols": feat_cols, "is_binary": True, "clf": clf}

    m_mu = lgb.LGBMRegressor(objective="regression", **common_kw)
    m_mu.fit(X_tr, y_tr)

    if spec["discrete"] and market in ("pass_tds", "pass_int"):
        m_pois = lgb.LGBMRegressor(objective="poisson", **common_kw)
        m_pois.fit(X_tr, np.maximum(0.0, y_tr))
        return {
            "market": market,
            "feat_cols": feat_cols,
            "is_binary": False,
            "sparse_count": True,
            "m_mu": m_mu,
            "m_pois": m_pois,
        }

    q_models = {}
    for alpha in (0.20, 0.50, 0.80):
        qm = lgb.LGBMRegressor(objective="quantile", alpha=alpha, **common_kw)
        qm.fit(X_tr, y_tr)
        q_models[alpha] = qm

    return {
        "market": market,
        "feat_cols": feat_cols,
        "is_binary": False,
        "sparse_count": False,
        "m_mu": m_mu,
        "q_models": q_models,
    }


def run_prop_alpha_v5_pipeline(save_json: bool = True) -> Dict[str, Any]:
    con, panel, canon_dim = build_v2_snap_opportunity_lakehouse(
        min_season=2016, max_season=2026, max_week_2026=10
    )

    oos_2025: Dict[str, Any] = {}
    oos_2026: Dict[str, Any] = {}
    stack_w: Dict[str, Dict[str, float]] = {}
    final_bundles: Dict[str, Dict[str, Any]] = {}
    top_feature_importances: Dict[str, List[Dict[str, Any]]] = {}

    for mkt in MARKET_SPECS:
        sub = _filter_market_df(panel, mkt)
        tr_24 = sub[sub["season"] <= 2024]
        te_25 = sub[sub["season"] == 2025]
        tr_25 = sub[sub["season"] <= 2025]
        te_26 = sub[(sub["season"] == 2026) & (sub["week"] <= 10)]

        # Stage A: 2016-2024 -> 2025 Full-Season OOS
        b_24 = _fit_v5_bundle(tr_24, mkt)
        p_25 = _predict_bundle_distributions(b_24, te_25)
        e_25 = _eval_oos_mae_and_brier(te_25, p_25, mkt)

        wj = walsh_joshi_calibration_optimal_blend(
            oof_model_probs=[e_25["p_q_arr"], e_25["p_p_arr"]],
            oof_outcomes=e_25["y_over"],
            l2_uniform=0.05,
        )
        stack_w[mkt] = {"w_quant_bk22": round(float(wj["weights"][0]), 4), "w_phys_bk10": round(float(wj["weights"][1]), 4)}
        oos_2025[mkt] = {k: v for k, v in e_25.items() if not isinstance(v, np.ndarray)}
        oos_2025[mkt]["walsh_joshi_weights"] = stack_w[mkt]

        # Stage B: 2016-2025 -> 2026 W1-10 OOS
        b_25 = _fit_v5_bundle(tr_25, mkt)
        p_26 = _predict_bundle_distributions(b_25, te_26)
        e_26 = _eval_oos_mae_and_brier(te_26, p_26, mkt)
        oos_2026[mkt] = {k: v for k, v in e_26.items() if not isinstance(v, np.ndarray)}

        # Stage C: Final Causal Model (2016..2026 W1-10)
        fbnd = _fit_v5_bundle(sub, mkt)
        final_bundles[mkt] = fbnd

        # Record top-5 LightGBM feature importances (verify snap_pct & ff_opportunity lift!)
        est = fbnd["clf"] if fbnd.get("is_binary") else fbnd["m_mu"]
        names = fbnd["feat_cols"] + ["pos_QB", "pos_RB", "pos_WR", "pos_TE"]
        imps = est.feature_importances_
        top_idx = np.argsort(imps)[::-1][:8]
        top_feature_importances[mkt] = [
            {"feature": names[int(i)], "splits": int(imps[int(i)])} for i in top_idx
        ]

    # Stage C: Score ALL 2026 Week 11 Pinnacle Sportsbook Props (Splink 100%!)
    w11_snap = build_target_week_v2_inference_features(con, target_season=2026, target_week=11)
    sched_w11_df = con.execute("SELECT * FROM sched_tm WHERE season = 2026 AND week = 11").df()
    sched_w11 = {norm_team(r["team"]): r.to_dict() for _, r in sched_w11_df.iterrows()}

    fb = pd.read_csv(W11_BOARD_CSV)
    c17 = fb[fb["source_board"] == "CYCLE17_1_PROPS"].copy()
    c17 = c17[c17["would_have_outcome"].isin(["WON", "LOST"])].copy()

    q_players = c17[["entity_or_player", "team"]].dropna().drop_duplicates().rename(columns={"entity_or_player": "player"})
    splink_map = splink_resolve_sportsbook_players(q_players, canon_dim)

    snap_preds = {mkt: _predict_bundle_distributions(bnd, w11_snap) for mkt, bnd in final_bundles.items()}
    pid_to_idx = {str(pid): i for i, pid in enumerate(w11_snap["player_id"].astype(str))}

    # BK-06 LLP Team Conservation on receiving props
    conserved_rec_yds: Dict[str, float] = {}
    conserved_rec: Dict[str, float] = {}
    for tm, grp in w11_snap[w11_snap["pos_grp"].isin(["WR", "TE", "RB"])].groupby("team"):
        t_ctx = sched_w11.get(norm_team(tm), {"team_implied_pts": 22.0})
        idxs = [pid_to_idx[str(pid)] for pid in grp["player_id"].astype(str) if str(pid) in pid_to_idx]
        if not idxs:
            continue
        raw_ry = [float(snap_preds["rec_yds"]["mu"][i]) for i in idxs]
        raw_rc = [float(snap_preds["receptions"]["mu"][i]) for i in idxs]
        if sum(raw_ry) > 30.0:
            bag = 0.65 * sum(raw_ry) + 0.35 * float(np.clip(t_ctx["team_implied_pts"] * 10.6, 165.0, 295.0))
            for pid, val in zip(grp["player_id"].astype(str), llp_conserved_bag_allocation(raw_ry, bag)):
                conserved_rec_yds[pid] = float(val)
        if sum(raw_rc) > 3.0:
            bag = 0.65 * sum(raw_rc) + 0.35 * float(np.clip(t_ctx["team_implied_pts"] * 0.96, 15.0, 27.0))
            for pid, val in zip(grp["player_id"].astype(str), llp_conserved_bag_allocation(raw_rc, bag)):
                conserved_rec[pid] = float(val)

    MARKET_TRUST = {
        "rec_yds": 0.25, "receptions": 0.23, "rush_yds": 0.28, "carries": 0.26,
        "pass_yds": 0.23, "pass_att": 0.23, "pass_comp": 0.23, "pass_tds": 0.26,
        "pass_int": 0.24, "anytime_td": 0.28, "fg_made": 0.24,
    }
    BOARD_MKT_ALIAS = {"rush_att": "carries", "ints": "pass_int"}

    eval_rows = []
    for _, r in c17.iterrows():
        raw_mkt = str(r["market"]).strip().lower()
        mkt = BOARD_MKT_ALIAS.get(raw_mkt, raw_mkt)
        player = str(r["entity_or_player"]).strip()
        tm = norm_team(r["team"])
        line = float(r["line"])
        sel_tok = str(r["lean_or_selection"]).strip().split()[0].upper()
        c17_is_over = (sel_tok == "OVER")
        outcome_win = (str(r["would_have_outcome"]).strip().upper() == "WON")
        actual_over = 1.0 if (outcome_win if c17_is_over else (not outcome_win)) else 0.0

        fair_sel = float(r["fair_prob"]) if pd.notna(r.get("fair_prob")) else 0.50
        p_mkt_over_raw = fair_sel if c17_is_over else (1.0 - fair_sel)
        devig = bk21_power_devig_favorite_longshot(p_mkt_over_raw * 1.0225, (1.0 - p_mkt_over_raw) * 1.0225)
        p_mkt_over = float(devig["p_over_fair_power"])

        c17_p_sel = float(r["model_prob"]) if pd.notna(r.get("model_prob")) else 0.50
        c17_p_over = c17_p_sel if c17_is_over else (1.0 - c17_p_sel)

        if mkt == "fg_made":
            mu_val, p_raw_over = _score_kicker_fg_made_w11(r, sched_w11)
        elif mkt in MARKET_SPECS:
            pid = splink_map.get((player, tm))
            if pid is None or pid not in pid_to_idx:
                continue
            idx = pid_to_idx[pid]
            sp = snap_preds[mkt]
            mu_val = float(sp["mu"][idx])
            q20, q50, q80 = float(sp["q20"][idx]), float(sp["q50"][idx]), float(sp["q80"][idx])

            if mkt == "rec_yds" and pid in conserved_rec_yds and mu_val > 1.0:
                sh = conserved_rec_yds[pid] - mu_val
                mu_val = conserved_rec_yds[pid]
                q20, q50, q80 = max(0.0, q20 + 0.65 * sh), max(0.0, q50 + 0.65 * sh), max(0.0, q80 + 0.65 * sh)
            elif mkt == "receptions" and pid in conserved_rec and mu_val > 0.2:
                sh = conserved_rec[pid] - mu_val
                mu_val = conserved_rec[pid]
                q20, q50, q80 = max(0.0, q20 + 0.65 * sh), max(0.0, q50 + 0.65 * sh), max(0.0, q80 + 0.65 * sh)

            pfx = MARKET_SPECS[mkt]["prefix"]
            std_col = f"{pfx}_std"
            emp_std = float(w11_snap.iloc[idx][std_col]) if std_col in w11_snap.columns and pd.notna(w11_snap.iloc[idx][std_col]) else float(MARKET_SPECS[mkt]["min_sigma"])
            pr = _prob_over_from_dist(mkt, line, mu_val, q20, q50, q80, emp_std)
            sw = stack_w[mkt]
            p_raw_over = float(np.clip(sw["w_quant_bk22"] * pr["p_quant"] + sw["w_phys_bk10"] * pr["p_phys"], 0.03, 0.97))
        else:
            continue

        shrunk = market_anchored_logodds_shrink(p_raw_over, p_mkt_over, float(MARKET_TRUST.get(mkt, 0.24)))
        p_post_over = float(shrunk["p_post"])

        v5_pick_over = (p_post_over >= 0.50)
        v5_conf = p_post_over if v5_pick_over else (1.0 - p_post_over)
        v5_edge = (p_post_over - p_mkt_over) if v5_pick_over else ((1.0 - p_post_over) - (1.0 - p_mkt_over))
        v5_hit = 1 if (actual_over == (1.0 if v5_pick_over else 0.0)) else 0
        p_book = float(np.clip((p_mkt_over if v5_pick_over else (1.0 - p_mkt_over)) * 1.0225, 0.08, 0.92))
        pnl_u = (1.0 / p_book - 1.0) if v5_hit == 1 else -1.0

        eval_rows.append({
            "market": mkt, "player": player, "team": tm, "line": line, "v5_mu": round(mu_val, 2),
            "p_post_over": round(p_post_over, 4), "p_mkt_over_bk21": round(p_mkt_over, 4),
            "c17_p_over": round(c17_p_over, 4), "actual_over": actual_over,
            "v5_conf": round(v5_conf, 4), "v5_edge": round(v5_edge, 4),
            "v5_hit": v5_hit, "pnl_u": round(pnl_u, 4),
        })

    edf = pd.DataFrame(eval_rows)
    p_v5 = edf["p_post_over"].to_numpy(dtype=np.float64)
    p_c17 = edf["c17_p_over"].to_numpy(dtype=np.float64)
    y_act = edf["actual_over"].to_numpy(dtype=np.float64)

    brier_v5 = float(np.mean((p_v5 - y_act) ** 2))
    brier_c17 = float(np.mean((p_c17 - y_act) ** 2))
    ece_v5 = _compute_ece(p_v5, y_act)
    cr_vs_c17 = choe_ramdas_anytime_valid_brier_cs(p_model=p_v5, p_market=p_c17, outcomes=y_act, alpha=0.05)

    tiers = {}
    for tname, mask in (
        ("full_board", np.ones(len(edf), dtype=bool)),
        ("conf_52plus", edf["v5_conf"] >= 0.52),
        ("conf_55plus", edf["v5_conf"] >= 0.55),
        ("conf_58plus", edf["v5_conf"] >= 0.58),
    ):
        tdf = edf[mask]
        wins = int(tdf["v5_hit"].sum())
        n_t = int(len(tdf))
        pnl = float(tdf["pnl_u"].sum()) if n_t > 0 else 0.0
        tiers[tname] = {
            "n": n_t, "wins": wins, "losses": n_t - wins,
            "win_rate_pct": round(100.0 * wins / max(1, n_t), 2),
            "pnl_units_after_vig": round(pnl, 2),
            "roi_pct": round(100.0 * pnl / max(1, n_t), 2),
        }

    by_market = {}
    for mkt, g in edf.groupby("market"):
        gm = g["p_post_over"].to_numpy(dtype=np.float64)
        gy = g["actual_over"].to_numpy(dtype=np.float64)
        n_g = int(len(g))
        w_g = int(g["v5_hit"].sum())
        by_market[str(mkt)] = {
            "n": n_g, "wins": w_g, "losses": n_g - w_g,
            "win_rate_pct": round(100.0 * w_g / max(1, n_g), 2),
            "pnl_units": round(float(g["pnl_u"].sum()), 2),
            "brier_v5": round(float(np.mean((gm - gy) ** 2)), 5),
        }

    # Head-to-head MAE comparison vs Prop Alpha v4!
    v4_ablation = {}
    if V4_JSON.exists():
        v4 = json.loads(V4_JSON.read_text(encoding="utf-8"))
        for st_key, cur_dict in (("stage_a_2025_full_season_oos", oos_2025), ("stage_b_2026_w1_10_oos", oos_2026)):
            v4_m = v4[st_key]["by_market"]
            beats_v4 = 0
            deltas = {}
            for mkt, mv in cur_dict.items():
                if mkt in v4_m:
                    d_mae = round(float(mv["mae_model"] - v4_m[mkt]["mae_model"]), 4)
                    if d_mae < 0:
                        beats_v4 += 1
                    deltas[mkt] = d_mae
            v4_ablation[st_key] = {"markets_beating_v4_mae": f"{beats_v4}/{len(deltas)}", "mae_delta_v5_minus_v4": deltas}
        v4_ablation["w11_brier_delta_v5_minus_v4"] = round(brier_v5 - float(v4["stage_c_2026_w11_pinnacle_real_props"]["brier_v4_11season"]), 5)

    m25_beat = sum(1 for m in oos_2025.values() if m["mae_improvement_pct"] > 0)
    m26_beat = sum(1 for m in oos_2026.values() if m["mae_improvement_pct"] > 0)

    report = {
        "lakehouse_v2_stats": {
            "total_rows": int(len(panel)),
            "total_cols": int(len(panel.columns)),
            "v5_added_features": len(V5_EXTRA_FEATURES),
            "splink_match_rate_pct": round(100.0 * len(splink_map) / max(1, len(q_players)), 2),
        },
        "stage_a_2025_full_season_oos": {"markets_beating_naive_mae": f"{m25_beat}/{len(oos_2025)}", "by_market": oos_2025},
        "stage_b_2026_w1_10_oos": {"markets_beating_naive_mae": f"{m26_beat}/{len(oos_2026)}", "by_market": oos_2026},
        "stage_c_2026_w11_pinnacle_real_props": {
            "n_scored_props": int(len(edf)),
            "brier_v5": round(brier_v5, 5),
            "brier_c17": round(brier_c17, 5),
            "brier_delta_vs_c17": round(brier_v5 - brier_c17, 5),
            "ece_v5": round(ece_v5, 5),
            "choe_ramdas_vs_c17": cr_vs_c17,
            "tiers": tiers,
            "by_market": by_market,
        },
        "ablation_v5_vs_v4": v4_ablation,
        "top_feature_importances": top_feature_importances,
    }

    if save_json:
        OUT_V5_JSON.parent.mkdir(parents=True, exist_ok=True)
        OUT_V5_JSON.write_text(json.dumps(report, indent=2), encoding="utf-8")

    return report


if __name__ == "__main__":
    rep = run_prop_alpha_v5_pipeline(save_json=True)
    lk = rep["lakehouse_v2_stats"]
    w11 = rep["stage_c_2026_w11_pinnacle_real_props"]
    ab = rep["ablation_v5_vs_v4"]
    print(
        f"PROP_ALPHA_V5_OK | cols={lk['total_cols']} | 2025_OOS={rep['stage_a_2025_full_season_oos']['markets_beating_naive_mae']} "
        f"| 2026_OOS={rep['stage_b_2026_w1_10_oos']['markets_beating_naive_mae']} "
        f"| beats_v4_2025={ab.get('stage_a_2025_full_season_oos', {}).get('markets_beating_v4_mae')} "
        f"| beats_v4_2026={ab.get('stage_b_2026_w1_10_oos', {}).get('markets_beating_v4_mae')}"
    )
    print(
        f"W11_PINNACLE_V5 | n={w11['n_scored_props']} | Brier_v5={w11['brier_v5']} vs C17={w11['brier_c17']} "
        f"(v5-v4={ab.get('w11_brier_delta_v5_minus_v4', 0.0):+.5f}) | ECE={w11['ece_v5']} | z={w11['choe_ramdas_vs_c17']['z_stat']:.2f}"
    )
    for tn, tv in w11["tiers"].items():
        print(f"  TIER {tn:12s} | {tv['wins']:3d}-{tv['losses']:3d} ({tv['win_rate_pct']:5.2f}%) | PnL={tv['pnl_units_after_vig']:+6.2f}u | ROI={tv['roi_pct']:+6.2f}%")
    for mk, mv in w11["by_market"].items():
        print(f"  MKT  {mk:12s} | {mv['wins']:3d}-{mv['losses']:3d} ({mv['win_rate_pct']:5.2f}%) | PnL={mv['pnl_units']:+6.2f}u | Brier={mv['brier_v5']:.5f}")
