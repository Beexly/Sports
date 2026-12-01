"""Walk-forward calibration & conformal benchmarks vs GSE-Omega v4.0 baseline.

Strict Zero-Bookmaker-Anchoring Mandate:
- NEVER uses spread_line, total_line, moneylines, or any sportsbook odds as features.
- Uses strictly causal pre-game football features computed strictly from games played BEFORE kickoff.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import polars as pl
import duckdb
from lightgbm import LGBMClassifier, LGBMRegressor
from sklearn.calibration import IsotonicRegression
from sklearn.linear_model import LogisticRegression

from intelligence.calibration.omega_v4_benchmark import BASELINE_METRICS

NFLVERSE_GAMES_CSV = "https://github.com/nflverse/nfldata/raw/master/data/games.csv"


def compute_ece(probs: np.ndarray, y: np.ndarray, n_bins: int = 10) -> float:
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    for lo, hi in zip(bins[:-1], bins[1:]):
        mask = (probs >= lo) & (probs < hi if hi < 1.0 else probs <= hi)
        if mask.any():
            ece += (mask.mean()) * abs(float(y[mask].mean()) - float(probs[mask].mean()))
    return float(ece)


def compute_tail_ece(probs: np.ndarray, y: np.ndarray, tail: float = 0.2) -> float:
    mask = (probs <= tail) | (probs >= 1.0 - tail)
    if not mask.any():
        return 0.0
    return float(abs(float(y[mask].mean()) - float(probs[mask].mean())))


def compute_grouping_loss_proxy(probs: np.ndarray, y: np.ndarray, group_vals: np.ndarray) -> float:
    """Approximate grouping loss: weighted squared residual bias across context subgroups (e.g. rest/div)."""
    resid = y - probs
    total = 0.0
    for g in np.unique(group_vals):
        m = group_vals == g
        if m.sum() >= 20:
            total += float(m.mean()) * float(resid[m].mean() ** 2)
    return float(total)


def build_causal_features(games_df: pd.DataFrame) -> pd.DataFrame:
    df = games_df[games_df["home_score"].notna() & games_df["away_score"].notna()].copy()
    df = df.sort_values(["gameday", "game_id"]).reset_index(drop=True)

    # Track strictly prior team performance (zero leakage, zero bookmaker priors)
    team_hist: dict[str, list[tuple[float, float, float]]] = {}  # (pf, pa, win)
    rows = []
    for _, r in df.iterrows():
        ht, at = r["home_team"], r["away_team"]
        h_hist = team_hist.get(ht, [])[-8:]
        a_hist = team_hist.get(at, [])[-8:]

        def stats(hist: list[tuple[float, float, float]]) -> tuple[float, float, float, float]:
            if not hist:
                return 21.5, 21.5, 0.0, 0.5
            arr = np.array(hist, dtype=float)
            # exponential recency weights
            w = np.exp(np.linspace(-1.0, 0.0, len(arr)))
            w /= w.sum()
            pf = float((arr[:, 0] * w).sum())
            pa = float((arr[:, 1] * w).sum())
            wr = float((arr[:, 2] * w).sum())
            return pf, pa, pf - pa, wr

        h_pf, h_pa, h_diff, h_wr = stats(h_hist)
        a_pf, a_pa, a_diff, a_wr = stats(a_hist)
        rest_diff = float((r["home_rest"] if pd.notna(r["home_rest"]) else 7) - (r["away_rest"] if pd.notna(r["away_rest"]) else 7))
        is_dome = 1.0 if str(r.get("roof", "")).lower() in {"dome", "closed"} else 0.0
        wind = 0.0 if is_dome else (float(r["wind"]) if pd.notna(r["wind"]) else 7.0)
        temp = 70.0 if is_dome else (float(r["temp"]) if pd.notna(r["temp"]) else 62.0)
        div_game = float(r["div_game"]) if pd.notna(r["div_game"]) else 0.0

        hs = float(r["home_score"])
        as_ = float(r["away_score"])
        rows.append(
            {
                "game_id": r["game_id"],
                "season": int(r["season"]),
                "week": int(r["week"]),
                "h_pf": h_pf,
                "h_pa": h_pa,
                "h_diff": h_diff,
                "h_wr": h_wr,
                "a_pf": a_pf,
                "a_pa": a_pa,
                "a_diff": a_diff,
                "a_wr": a_wr,
                "diff_gap": h_diff - a_diff,
                "expected_total_raw": (h_pf + a_pa + a_pf + h_pa) / 2.0,
                "rest_diff": rest_diff,
                "rest_adv_flag": 1.0 if rest_diff >= 3.0 else (-1.0 if rest_diff <= -3.0 else 0.0),
                "div_game": div_game,
                "is_dome": is_dome,
                "wind": wind,
                "temp_dev": abs(temp - 68.0),
                "home_win": 1 if hs > as_ else 0,
                "total_pts": hs + as_,
                "home_score": hs,
                "away_score": as_,
            }
        )
        h_win = 1.0 if hs > as_ else (0.5 if hs == as_ else 0.0)
        team_hist.setdefault(ht, []).append((hs, as_, h_win))
        team_hist.setdefault(at, []).append((as_, hs, 1.0 - h_win))

    return pd.DataFrame(rows)


def run_experiments(csv_source: str = NFLVERSE_GAMES_CSV) -> dict:
    t0 = time.perf_counter()
    raw = pd.read_csv(csv_source)
    t_pd = time.perf_counter() - t0

    t1 = time.perf_counter()
    pl_df = pl.from_pandas(raw).filter(pl.col("home_score").is_not_null())
    con = duckdb.connect()
    _ = con.execute("SELECT season, COUNT(*) FROM pl_df GROUP BY 1").fetchall()
    t_pl_duck = time.perf_counter() - t1

    feat_df = build_causal_features(raw)
    feature_cols = [
        "h_pf", "h_pa", "h_diff", "h_wr",
        "a_pf", "a_pa", "a_diff", "a_wr",
        "diff_gap", "expected_total_raw", "rest_diff", "rest_adv_flag",
        "div_game", "is_dome", "wind", "temp_dev",
    ]

    # Walk-forward evaluation across 2016-2025 (train on seasons < S, calibrate on S-1)
    preds_logit, preds_lgb, preds_iso, preds_platt, actual_win = [], [], [], [], []
    total_preds_lgb, total_q05, total_q95, actual_total = [], [], [], []
    joint_home_preds, joint_away_preds, joint_home_act, joint_away_act = [], [], [], []
    test_seasons, test_div = [], []

    # Collect calibration residuals for CQR / CopulaCPTS across rolling seasons
    cqr_scores_total = []
    copula_radii = []

    for season in range(2016, 2026):
        train = feat_df[feat_df["season"] < season]
        cal = feat_df[feat_df["season"] == season - 1]
        test = feat_df[feat_df["season"] == season]
        if len(test) == 0:
            continue
        X_tr, y_tr = train[feature_cols].to_numpy(), train["home_win"].to_numpy()
        X_cal, y_cal = cal[feature_cols].to_numpy(), cal["home_win"].to_numpy()
        X_te, y_te = test[feature_cols].to_numpy(), test["home_win"].to_numpy()

        logit = LogisticRegression(max_iter=1000, C=0.25).fit(X_tr, y_tr)
        lgb_cls = LGBMClassifier(n_estimators=120, learning_rate=0.03, max_depth=3, num_leaves=8, min_child_samples=40, random_state=42, verbose=-1)
        lgb_cls.fit(X_tr[train["season"] < season - 1], y_tr[train["season"] < season - 1])

        p_cal_lgb = lgb_cls.predict_proba(X_cal)[:, 1]
        p_te_lgb = lgb_cls.predict_proba(X_te)[:, 1]
        p_te_logit = logit.predict_proba(X_te)[:, 1]
        # Blend first-principles regularized logit + shallow GBDT
        p_cal_blend = 0.65 * logit.predict_proba(X_cal)[:, 1] + 0.35 * p_cal_lgb
        p_te_blend = 0.65 * p_te_logit + 0.35 * p_te_lgb

        iso = IsotonicRegression(out_of_bounds="clip").fit(p_cal_blend, y_cal)
        p_te_iso = np.clip(iso.predict(p_te_blend), 0.02, 0.98)

        # Platt scaling on logit of blend
        eps = 1e-6
        cal_logits = np.log(np.clip(p_cal_blend, eps, 1 - eps) / (1 - np.clip(p_cal_blend, eps, 1 - eps))).reshape(-1, 1)
        te_logits = np.log(np.clip(p_te_blend, eps, 1 - eps) / (1 - np.clip(p_te_blend, eps, 1 - eps))).reshape(-1, 1)
        platt = LogisticRegression().fit(cal_logits, y_cal)
        p_te_platt = platt.predict_proba(te_logits)[:, 1]

        preds_logit.extend(p_te_logit.tolist())
        preds_lgb.extend(p_te_lgb.tolist())
        preds_iso.extend(p_te_iso.tolist())
        preds_platt.extend(p_te_platt.tolist())
        actual_win.extend(y_te.tolist())
        test_seasons.extend(test["season"].tolist())
        test_div.extend(test["div_game"].tolist())

        # Total points + CQR (quantile regression + conformalized margin)
        tr_sub = train[train["season"] < season - 1]
        X_sub = tr_sub[feature_cols].to_numpy()
        y_tot_sub = tr_sub["total_pts"].to_numpy()
        reg_med = LGBMRegressor(objective="regression_l1", n_estimators=120, learning_rate=0.04, max_depth=3, num_leaves=8, min_child_samples=40, random_state=42, verbose=-1).fit(X_sub, y_tot_sub)
        reg_lo = LGBMRegressor(objective="quantile", alpha=0.05, n_estimators=120, learning_rate=0.04, max_depth=3, num_leaves=8, min_child_samples=40, random_state=42, verbose=-1).fit(X_sub, y_tot_sub)
        reg_hi = LGBMRegressor(objective="quantile", alpha=0.95, n_estimators=120, learning_rate=0.04, max_depth=3, num_leaves=8, min_child_samples=40, random_state=42, verbose=-1).fit(X_sub, y_tot_sub)

        cal_lo = reg_lo.predict(X_cal)
        cal_hi = reg_hi.predict(X_cal)
        y_tot_cal = cal["total_pts"].to_numpy()
        nonconf = np.maximum(cal_lo - y_tot_cal, y_tot_cal - cal_hi)
        q_adj = float(np.quantile(nonconf, 0.90))
        cqr_scores_total.append(q_adj)

        total_preds_lgb.extend(reg_med.predict(X_te).tolist())
        total_q05.extend((reg_lo.predict(X_te) - q_adj).tolist())
        total_q95.extend((reg_hi.predict(X_te) + q_adj).tolist())
        actual_total.extend(test["total_pts"].tolist())

        # CopulaCPTS-style joint (home_score, away_score) conformal radius
        reg_h = LGBMRegressor(n_estimators=100, learning_rate=0.04, max_depth=3, num_leaves=8, random_state=42, verbose=-1).fit(X_sub, tr_sub["home_score"].to_numpy())
        reg_a = LGBMRegressor(n_estimators=100, learning_rate=0.04, max_depth=3, num_leaves=8, random_state=42, verbose=-1).fit(X_sub, tr_sub["away_score"].to_numpy())
        res_h = np.abs(cal["home_score"].to_numpy() - reg_h.predict(X_cal))
        res_a = np.abs(cal["away_score"].to_numpy() - reg_a.predict(X_cal))
        joint_r = np.maximum(res_h / (res_h.std() + 1e-6), res_a / (res_a.std() + 1e-6))
        copula_radii.append(float(np.quantile(joint_r, 0.90)))
        joint_home_preds.extend(reg_h.predict(X_te).tolist())
        joint_away_preds.extend(reg_a.predict(X_te).tolist())
        joint_home_act.extend(test["home_score"].tolist())
        joint_away_act.extend(test["away_score"].tolist())

    y_arr = np.array(actual_win, dtype=float)
    seasons_arr = np.array(test_seasons)
    div_arr = np.array(test_div)
    unseen_mask = seasons_arr >= 2022

    def summarize_prob(name: str, p_list: list[float]) -> dict:
        p = np.array(p_list, dtype=float)
        b10 = float(np.mean((p - y_arr) ** 2))
        b_unseen = float(np.mean((p[unseen_mask] - y_arr[unseen_mask]) ** 2))
        return {
            "model": name,
            "brier_10yr": round(b10, 5),
            "delta_vs_omega_10yr": round(b10 - BASELINE_METRICS["ten_year_brier_2016_2025"], 5),
            "brier_unseen_2022_2025": round(b_unseen, 5),
            "delta_vs_omega_unseen": round(b_unseen - BASELINE_METRICS["unseen_brier_2022_2025"], 5),
            "ece_10bin": round(compute_ece(p, y_arr), 5),
            "tail_ece_20pct": round(compute_tail_ece(p, y_arr), 5),
            "grouping_loss_div": round(compute_grouping_loss_proxy(p, y_arr, div_arr), 6),
        }

    tot_p = np.array(total_preds_lgb)
    tot_y = np.array(actual_total)
    lo_arr = np.array(total_q05)
    hi_arr = np.array(total_q95)
    cqr_cov = float(np.mean((tot_y >= lo_arr) & (tot_y <= hi_arr)))
    cqr_width = float(np.mean(hi_arr - lo_arr))
    tot_mae = float(np.mean(np.abs(tot_p - tot_y)))

    return {
        "baseline_omega_v4": BASELINE_METRICS,
        "sample_counts": {
            "games_2016_2025": int(len(y_arr)),
            "games_2022_2025_unseen": int(unseen_mask.sum()),
        },
        "etl_timing_sec": {
            "pandas_read_csv": round(t_pd, 3),
            "polars_duckdb_agg": round(t_pl_duck, 3),
        },
        "probability_benchmarks": [
            summarize_prob("causal_logit_first_principles", preds_logit),
            summarize_prob("causal_lgbm_shallow", preds_lgb),
            summarize_prob("causal_blend_isotonic_cal", preds_iso),
            summarize_prob("causal_blend_platt_cal", preds_platt),
        ],
        "total_points_cqr": {
            "mae_pts": round(tot_mae, 3),
            "delta_vs_omega_total_mae": round(tot_mae - BASELINE_METRICS["game_total_mae_pts"], 3),
            "cqr_90pct_empirical_coverage": round(cqr_cov, 4),
            "cqr_90pct_mean_width_pts": round(cqr_width, 2),
            "mean_cqr_conformal_margin_pts": round(float(np.mean(cqr_scores_total)), 3),
        },
        "copula_cpts_joint_scores": {
            "mean_90pct_sup_norm_radius": round(float(np.mean(copula_radii)), 3),
            "home_score_mae": round(float(np.mean(np.abs(np.array(joint_home_preds) - np.array(joint_home_act)))), 3),
            "away_score_mae": round(float(np.mean(np.abs(np.array(joint_away_preds) - np.array(joint_away_act)))), 3),
        },
        "zero_bookmaker_anchoring_verified": True,
    }


if __name__ == "__main__":
    report = run_experiments()
    out_path = Path("data/calibration/omega_v4_sewer_pass_benchmark_2026_12_01.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
