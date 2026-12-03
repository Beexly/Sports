"""
Strict Causal Walk-Forward Verifier for 2026 NFL Weeks 1-11 (`pbp_2026_w1_w11.parquet`)
Fused With Unlimited-OCR Extracted Equations & Rimella-Whiteley (2025) HMNN.

Protocol:
- Uses ONLY `data/nflverse/pbp_2026_w1_w11.parquet` (read-only).
- Weeks 1-3 initialize causal per-team Bayesian states & opponent-adjusted ridge pass rush;
  Weeks 4-11 are strictly out-of-sample (zero future leakage).
- Extracts 14 causal situational + physics features per matchup using:
  1. `fit_opponent_adjusted_pass_rush_ridge` (Pass Prot / Pass Rush ratings from wks < W)
  2. `conformal_mahalanobis_whitening` (Causal covariance whitening fitted strictly on wks < W)
  3. `aerodynamic_drag_and_weather_suppression` (Crosswind yaw drag & density + wind catalyst)
  4. `ghost_yac_and_coverage_disguise_delta` (YAC over expected + CPOE coverage disguise)
  5. `buffer_free_continual_gate` (No-Forgetting adaptation on HMNN posterior weights)
  6. Luck-neutralized offensive/defensive EPA, early-down success, 3rd-down & red-zone TD rates
- Reports `indoor_dome` vs `outdoor` ECE, Brier vs close, and Sniper-5 filtered ATS results.
- Automatically enforces honest Stage-5 PASS state in `data/published/active_sniper_card.json`
  unless walk-forward net units > 0 AND win_rate > 52.38% AND `indoor_dome ECE < 0.09`.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import sys
from typing import Any, Dict, List, Tuple
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from intelligence.audit.multi_season_walkforward_harness import norm_team
from intelligence.features.multi_season_ngs_ftn_qbr_feature_store import (
    load_2025_team_epa_priors,
    load_causal_team_adv_def_by_week,
    load_multi_season_ats_priors,
)
from intelligence.models.google_research_uq_and_decision_kernels import (
    business_metric_aware_kelly_loss,
    time_varying_drift_tracker,
    timesx_peak_event_context_coverage,
    uq_shift_calibration_audit,
    vc_sample_compression_bound,
)
from intelligence.models.hmnn_sequential_filter import (
    CompactHMNNSequentialFilter,
    VariationalDropConnectHMNN,
    expected_calibration_error,
    sigmoid,
)
from intelligence.models.ocr_extracted_physics_and_trench_equations import (
    aerodynamic_drag_and_weather_suppression,
    buffer_free_continual_gate,
    conformal_ess_abstain_gate,
    conformal_mahalanobis_whitening,
    fit_opponent_adjusted_pass_rush_ridge,
    ghost_yac_and_coverage_disguise_delta,
    short_week_prony_fatigue_decay,
)
from scripts.ops.gse_sniper_card import (
    ACTIVE_CARD_PATH,
    SniperCandidate,
    build_sniper_card,
    evaluate_sniper_candidate,
)


REPO_ROOT = Path(__file__).resolve().parents[2]
PBP_2026_PATH = next(
    (
        p
        for p in (
            REPO_ROOT / "data" / "nflverse" / "pbp_2026_w1_w11.parquet",
            REPO_ROOT / "data" / "nflverse" / "pbp" / "w11_w12_live" / "play_by_play_2026.parquet",
            REPO_ROOT / "data" / "nflverse" / "cache_v6_full_deep" / "nflverse_releases" / "play_by_play_2026.parquet",
            REPO_ROOT / "data" / "nflverse" / "pbp_2026_w1_w10.parquet",
        )
        if p.is_file()
    ),
    REPO_ROOT / "data" / "nflverse" / "pbp_2026_w1_w10.parquet",
)
REPORT_OUT_PATH = REPO_ROOT / "docs" / "predictions" / "research" / "2026-11-23" / "sniper_walkforward_2026_w1_w11.json"


def _build_game_table(df: pd.DataFrame) -> pd.DataFrame:
    plays = df[df["play_type"].isin(["pass", "run"])].copy()
    plays["is_turnover"] = (plays["interception"].fillna(0) > 0) | (plays["fumble_lost"].fillna(0) > 0)
    # Luck-neutralize extreme fumble-bounce swings while preserving genuine interception risk
    plays["luck_neutral_epa"] = plays["epa"].fillna(0.0) - 0.65 * (plays["fumble_lost"].fillna(0.0) * (-3.2))
    plays["dropback"] = (plays["play_type"] == "pass") | (plays["sack"].fillna(0) > 0)
    plays["pressured"] = (plays["sack"].fillna(0) > 0) | (plays["qb_hit"].fillna(0) > 0)
    plays["early_down"] = plays["down"].isin([1, 2])
    plays["third_down"] = plays["down"] == 3
    plays["rz_play"] = plays["yardline_100"].fillna(99) <= 20
    plays["yac_over_exp"] = plays["yac_epa"].fillna(0.0) - plays["xyac_epa"].fillna(0.0)
    if "yards_gained" in plays.columns:
        yg = plays["yards_gained"].fillna(0.0)
        plays["explosive"] = ((plays["play_type"] == "pass") & (yg >= 20.0)) | ((plays["play_type"] == "run") & (yg >= 12.0))
    else:
        plays["explosive"] = False

    def _agg_team(g: pd.DataFrame) -> pd.Series:
        db = g[g["dropback"]]
        ed = g[g["early_down"]]
        td3 = g[g["third_down"]]
        rz = g[g["rz_play"]]
        return pd.Series(
            {
                "mean_epa": float(g["epa"].mean()),
                "luck_neutral_epa": float(g["luck_neutral_epa"].mean()),
                "n_plays": int(len(g)),
                "pressure_rate": float(db["pressured"].mean()) if len(db) else 0.25,
                "cpoe": float(db["cpoe"].dropna().mean()) if db["cpoe"].notna().any() else 0.0,
                "air_epa": float(db["air_epa"].dropna().mean()) if db["air_epa"].notna().any() else 0.0,
                "yac_over_exp": float(db["yac_over_exp"].mean()) if len(db) else 0.0,
                "early_down_succ": float(ed["success"].mean()) if len(ed) else 0.45,
                "third_down_conv": float(td3["third_down_converted"].mean()) if len(td3) else 0.38,
                "rz_td_rate": float(rz["touchdown"].fillna(0).mean()) if len(rz) else 0.22,
                "explosive_rate": float(g["explosive"].mean()) if len(g) else 0.11,
            }
        )

    team_stats = (
        plays.groupby(["game_id", "posteam"], dropna=True)
        .apply(_agg_team, include_groups=False)
        .reset_index()
    )

    games = (
        df.groupby("game_id")
        .agg(
            week=("week", "first"),
            game_date=("game_date", "first") if "game_date" in df.columns else ("week", lambda _: ""),
            div_game=("div_game", "first") if "div_game" in df.columns else ("week", lambda _: 0),
            home_team=("home_team", "first"),
            away_team=("away_team", "first"),
            home_score=("home_score", "last"),
            away_score=("away_score", "last"),
            spread_line=("spread_line", "first"),
            total_line=("total_line", "first"),
            roof=("roof", "first"),
            wind=("wind", "mean") if "wind" in df.columns else ("spread_line", lambda _: 0.0),
            temp=("temp", "mean") if "temp" in df.columns else ("spread_line", lambda _: 65.0),
        )
        .reset_index()
    )

    lookup: Dict[Tuple[str, str], Dict[str, float]] = {}
    for _, r in team_stats.iterrows():
        lookup[(str(r["game_id"]), str(r["posteam"]))] = {
            k: float(r[k])
            for k in (
                "mean_epa", "luck_neutral_epa", "n_plays", "pressure_rate",
                "cpoe", "air_epa", "yac_over_exp", "early_down_succ",
                "third_down_conv", "rz_td_rate", "explosive_rate",
            )
        }

    default_tm = {
        "mean_epa": 0.0, "luck_neutral_epa": 0.0, "n_plays": 62.0, "pressure_rate": 0.25,
        "cpoe": 0.0, "air_epa": 0.0, "yac_over_exp": 0.0, "early_down_succ": 0.45,
        "third_down_conv": 0.38, "rz_td_rate": 0.22, "explosive_rate": 0.11,
    }
    for prefix, col_tm in (("home", "home_team"), ("away", "away_team")):
        for metric in default_tm:
            games[f"{prefix}_{metric}"] = [
                lookup.get((str(r["game_id"]), str(r[col_tm])), default_tm)[metric]
                for _, r in games.iterrows()
            ]

    games["home_margin"] = games["home_score"] - games["away_score"]
    games["home_vs_spread"] = games["home_margin"] - games["spread_line"]
    games["wind"] = games["wind"].fillna(4.0)
    games["temp"] = games["temp"].fillna(65.0)
    return games.sort_values(["week", "game_id"]).reset_index(drop=True)


def run_walkforward_verification(
    pbp_path: Path = PBP_2026_PATH,
    write_outputs: bool = True,
) -> Dict[str, Any]:
    cols = [
        "game_id", "week", "game_date", "div_game", "home_team", "away_team", "home_score", "away_score",
        "spread_line", "total_line", "roof", "wind", "temp", "play_type", "posteam",
        "down", "yardline_100", "epa", "air_epa", "yac_epa", "xyac_epa", "cpoe",
        "sack", "qb_hit", "interception", "fumble_lost", "success", "third_down_converted",
        "touchdown", "yards_gained",
    ]
    df = pd.read_parquet(pbp_path, columns=cols)
    # Scope strictly to 2026 Weeks 1-11 per docstring even when play_by_play_2026 includes Week 12+.
    if "week" in df.columns:
        df = df[df["week"] <= 11].copy()
    games = _build_game_table(df)

    multi_season_priors = load_multi_season_ats_priors(REPO_ROOT, min_season=2019, max_season=2025)
    priors_2025 = load_2025_team_epa_priors(REPO_ROOT)
    prior25_off = priors_2025["off_epa"]
    prior25_def = priors_2025["def_epa"]
    adv_def_wk_map = load_causal_team_adv_def_by_week(REPO_ROOT, season=2026, max_week=11)

    hmnn = CompactHMNNSequentialFilter()
    elbo_hmnn = VariationalDropConnectHMNN(n_features=15, gamma=0.78, phi=0.25, alpha=0.88, sigma=0.22, c=4.0)

    # Causal rolling team accumulators updated ONLY after each week settles
    team_hist_metrics: Dict[str, Dict[str, List[float]]] = {}
    team_last_game_date: Dict[str, pd.Timestamp] = {}
    trench_matchups_seen: List[Tuple[str, str, float]] = []

    def _tm_avg(team: str, key: str, default: float, decay: float = 0.80) -> float:
        vals = (team_hist_metrics.get(team.upper()) or {}).get(key) or []
        if not vals:
            return default
        w = np.array([decay ** i for i in range(len(vals) - 1, -1, -1)], dtype=np.float64)
        return float(np.sum(np.array(vals, dtype=np.float64) * w) / np.sum(w))

    oos_records: List[Dict[str, Any]] = []
    historical_cal_obs: List[tuple[float, int, str]] = []
    env_X: Dict[str, List[np.ndarray]] = {"indoor_dome": [], "outdoor": []}
    env_y: Dict[str, List[int]] = {"indoor_dome": [], "outdoor": []}
    env_oos_raw: Dict[str, List[Tuple[float, int]]] = {"indoor_dome": [], "outdoor": []}
    raw_feat_history: List[np.ndarray] = []
    sniper_bets: List[Dict[str, Any]] = []
    elbo_brier_list: List[float] = []
    elbo_ci95_widths: List[float] = []
    short_week_games = 0

    for week in sorted(games["week"].unique()):
        wk_df = games[games["week"] == week]
        trench_ratings = fit_opponent_adjusted_pass_rush_ridge(trench_matchups_seen, l2_alpha=4.0)
        if len(historical_cal_obs) >= 4:
            hmnn.fit_environment_calibrator(historical_cal_obs)

        wk_raw_X: List[np.ndarray] = []
        wk_y: List[int] = []
        wk_env_updates: List[Tuple[str, np.ndarray, float, int]] = []

        # Build causal Wave J features BEFORE seeing Week W results
        wk_rows: List[Tuple[Any, np.ndarray, np.ndarray, Dict[str, Any]]] = []
        for idx, row in wk_df.iterrows():
            ht = str(row["home_team"]).upper()
            at = str(row["away_team"]).upper()
            ht_n = norm_team(ht)
            at_n = norm_team(at)
            spread = float(row["spread_line"])
            roof = str(row["roof"])
            wind_mph = float(row["wind"])
            temp_f = float(row["temp"])

            h_prot, h_rush = trench_ratings.get(ht, (0.0, 0.0))
            a_prot, a_rush = trench_ratings.get(at, (0.0, 0.0))
            trench_diff = (h_prot - a_rush) - (a_prot - h_rush)

            nh = len((team_hist_metrics.get(ht) or {}).get("off_luck_epa", []))
            na = len((team_hist_metrics.get(at) or {}).get("off_luck_epa", []))
            h_off_b = (nh * _tm_avg(ht, "off_luck_epa", 0.0) + 3.0 * 0.45 * prior25_off.get(ht_n, 0.0)) / (nh + 3.0)
            h_def_b = (nh * _tm_avg(ht, "def_luck_epa_allowed", 0.0) + 3.0 * 0.45 * prior25_def.get(ht_n, 0.0)) / (nh + 3.0)
            a_off_b = (na * _tm_avg(at, "off_luck_epa", 0.0) + 3.0 * 0.45 * prior25_off.get(at_n, 0.0)) / (na + 3.0)
            a_def_b = (na * _tm_avg(at, "def_luck_epa_allowed", 0.0) + 3.0 * 0.45 * prior25_def.get(at_n, 0.0)) / (na + 3.0)
            luck_diff = (h_off_b - a_def_b) - (a_off_b - h_def_b)
            epa_resid = ((h_off_b - h_def_b) - (a_off_b - a_def_b)) - (spread / 32.0)

            h_ghost = ghost_yac_and_coverage_disguise_delta(_tm_avg(ht, "yac_over_exp", 0.0), 0.0, _tm_avg(ht, "cpoe", 0.0))
            a_ghost = ghost_yac_and_coverage_disguise_delta(_tm_avg(at, "yac_over_exp", 0.0), 0.0, _tm_avg(at, "cpoe", 0.0))
            air_diff = _tm_avg(ht, "air_epa", 0.0) - _tm_avg(at, "air_epa", 0.0)
            ed_diff = (_tm_avg(ht, "early_down_succ", 0.45) - _tm_avg(ht, "def_early_down_succ", 0.45)) - (
                _tm_avg(at, "early_down_succ", 0.45) - _tm_avg(at, "def_early_down_succ", 0.45)
            )
            expl_diff = (_tm_avg(ht, "explosive_rate", 0.11) - _tm_avg(ht, "def_explosive_rate", 0.11)) - (
                _tm_avg(at, "explosive_rate", 0.11) - _tm_avg(at, "def_explosive_rate", 0.11)
            )
            td3_diff = _tm_avg(ht, "third_down_conv", 0.38) - _tm_avg(at, "third_down_conv", 0.38)
            rz_diff = _tm_avg(ht, "rz_td_rate", 0.22) - _tm_avg(at, "rz_td_rate", 0.22)
            ypt_diff = _tm_avg(at, "def_ypt", 7.0) - _tm_avg(ht, "def_ypt", 7.0)

            wx = aerodynamic_drag_and_weather_suppression(temp_f=temp_f, wind_mph=wind_mph, roof=roof)
            cur_dt = pd.to_datetime(row["game_date"], errors="coerce")

            def _rest_days(tm: str) -> float:
                prev_dt = team_last_game_date.get(tm)
                if pd.isna(cur_dt) or prev_dt is None or pd.isna(prev_dt):
                    return 7.0
                return float(max(3.0, min(14.0, (cur_dt - prev_dt).days)))

            prony = short_week_prony_fatigue_decay(
                rest_days_home=_rest_days(ht),
                rest_days_away=_rest_days(at),
                is_divisional=bool(float(row["div_game"] or 0) > 0),
            )
            if int(week) >= 4 and prony["short_week_flag"] > 0.5:
                short_week_games += 1
            base_feats, env = hmnn.build_matchup_features(
                home_team=ht, away_team=at, spread_line=spread, roof=roof, wind_mph=wind_mph
            )
            key_num_prox = 1.0 if min(abs(abs(spread) - 3.0), abs(abs(spread) - 7.0)) <= 0.5 else 0.0

            feat14 = np.concatenate(
                [
                    base_feats,
                    np.array(
                        [
                            trench_diff,
                            luck_diff,
                            h_ghost - a_ghost,
                            air_diff,
                            ed_diff,
                            td3_diff + 0.5 * rz_diff,
                            wx["passing_suppression_index"],
                            key_num_prox,
                            prony["rest_fatigue_edge"],
                        ],
                        dtype=np.float64,
                    ),
                ]
            )
            # Orthogonal 5-feature environment-separated model vector (eliminates small-sample overfitting)
            feat_env = np.array(
                [
                    spread / 14.0,
                    ed_diff,
                    expl_diff,
                    ypt_diff / 3.0,
                    epa_resid,
                ],
                dtype=np.float64,
            )
            pred = hmnn.predict_ats_home_posterior(
                home_team=ht, away_team=at, spread_line=spread, roof=roof, wind_mph=wind_mph,
                n_samples=200, seed=202600 + int(week) * 100 + int(idx),
            )
            wk_rows.append((row, feat14, feat_env, pred))

        X_cur = np.stack([item[1] for item in wk_rows], axis=0)
        if len(raw_feat_history) >= 16:
            _, Z_cur = conformal_mahalanobis_whitening(np.stack(raw_feat_history, axis=0), X_cur, gamma=0.05)
        else:
            Z_cur = X_cur
        elbo_preds = elbo_hmnn.predict_posterior(Z_cur, n_samples=150, seed=2026 + int(week))

        def _logit(pv: float) -> float:
            c = float(np.clip(pv, 0.05, 0.95))
            return math.log(c / (1.0 - c))

        wk_candidates: List[tuple[SniperCandidate, float]] = []
        for i_row, (row, feat14, feat_env, base_pred) in enumerate(wk_rows):
            margin_vs_spread = float(row["home_vs_spread"])
            home_cover = None if abs(margin_vs_spread) < 1e-6 else (1 if margin_vs_spread > 0 else 0)
            env = str(base_pred["environment"])

            p_elbo = float(elbo_preds["p_mean"][i_row])
            elbo_ci95_widths.append(float(elbo_preds["ci_width_95"][i_row]))

            # Environment-separated regularized LogisticRegression + 30-draw bootstrap (strictly weeks < W, same env)
            X_e, y_e = env_X[env], env_y[env]
            raw_lr_p, raw_lr_lo, raw_lr_hi = 0.50, 0.44, 0.56
            if len(X_e) >= 16 and len(set(y_e)) >= 2:
                sc_e = StandardScaler()
                X_tr_e = sc_e.fit_transform(np.vstack(X_e))
                y_tr_e = np.array(y_e, dtype=np.int64)
                clf_e = LogisticRegression(C=0.05, max_iter=500).fit(X_tr_e, y_tr_e)
                X_cur_e = sc_e.transform(feat_env.reshape(1, -1))
                raw_lr_p = float(clf_e.predict_proba(X_cur_e)[0, 1])
                rng_b = np.random.default_rng(202600 + int(week) * 100 + i_row)
                boot_p: List[float] = []
                for _ in range(30):
                    b_idx = rng_b.integers(0, len(y_tr_e), size=len(y_tr_e))
                    if len(np.unique(y_tr_e[b_idx])) < 2:
                        continue
                    boot_p.append(float(LogisticRegression(C=0.05, max_iter=200).fit(X_tr_e[b_idx], y_tr_e[b_idx]).predict_proba(X_cur_e)[0, 1]))
                if boot_p:
                    raw_lr_lo = float(np.quantile(boot_p, 0.10))
                    raw_lr_hi = float(np.quantile(boot_p, 0.90))

            # Multi-season Empirical-Bayes prior + strictly causal OOS Brier-skill adaptive temperature slope
            ehist = env_oos_raw[env]
            if env == "outdoor":
                alpha_env = 120.0
                p0_env = float(multi_season_priors["outdoor_home_cover_rate"])
                slope_floor = 0.0
            else:
                alpha_env = 6.0
                p0_env = float(multi_season_priors["dome_home_cover_rate"])
                slope_floor = 0.08
            base_p_env = (sum(y for _, y in ehist) + alpha_env * p0_env) / (len(ehist) + alpha_env)
            base_logit_env = _logit(base_p_env)

            slope_env, mean_raw_logit_env = slope_floor, 0.0
            if len(ehist) >= 12:
                ps_h = np.array([p for p, _ in ehist], dtype=np.float64)
                ys_h = np.array([y for _, y in ehist], dtype=np.float64)
                ls_h = np.log(np.clip(ps_h, 0.05, 0.95) / (1.0 - np.clip(ps_h, 0.05, 0.95)))
                mean_raw_logit_env = float(np.mean(ls_h))
                brier_const = float(np.mean((base_p_env - ys_h) ** 2))
                best_s, best_loss = slope_floor, brier_const
                for s_cand in np.linspace(slope_floor, 0.45, 19):
                    p_try = sigmoid(base_logit_env + s_cand * (ls_h - mean_raw_logit_env))
                    loss_try = float(np.mean((p_try - ys_h) ** 2)) + 0.06 * (s_cand ** 2)
                    if loss_try < best_loss - 0.003:
                        best_loss = loss_try
                        best_s = float(s_cand)
                slope_env = best_s

            def _apply_env_cal(prob_val: float) -> float:
                return float(np.clip(sigmoid(base_logit_env + slope_env * (_logit(prob_val) - mean_raw_logit_env)), 0.15, 0.85))

            raw_blend_p = 0.85 * raw_lr_p + 0.15 * p_elbo if int(week) >= 4 else float(base_pred["p_home_cover"])
            p_elbo_cal = _apply_env_cal(p_elbo)
            p_home = _apply_env_cal(raw_blend_p)
            p_away = 1.0 - p_home
            beta_se = math.sqrt(max(1e-5, base_p_env * (1.0 - base_p_env) / (len(ehist) + alpha_env)))
            feat_lo = min(p_home, _apply_env_cal(0.85 * raw_lr_lo + 0.15 * float(elbo_preds["p_low_90"][i_row])))
            feat_hi = max(p_home, _apply_env_cal(0.85 * raw_lr_hi + 0.15 * float(elbo_preds["p_high_90"][i_row])))
            half_w_lo = math.hypot(p_home - feat_lo, 1.28 * beta_se)
            half_w_hi = math.hypot(feat_hi - p_home, 1.28 * beta_se)
            p_home_lo90 = float(np.clip(p_home - half_w_lo, 0.08, p_home))
            p_home_hi90 = float(np.clip(p_home + half_w_hi, p_home, 0.92))
            p_away_lo90 = float(np.clip(1.0 - p_home_hi90, 0.08, p_away))
            p_away_hi90 = float(np.clip(1.0 - p_home_lo90, p_away, 0.92))

            if home_cover is not None:
                wk_raw_X.append(feat14)
                wk_y.append(home_cover)
                historical_cal_obs.append((raw_blend_p, home_cover, env))
                wk_env_updates.append((env, feat_env, raw_lr_p, home_cover))
                if int(week) >= 4:
                    elbo_brier_list.append((p_elbo_cal - home_cover) ** 2)
                    oos_records.append(
                        {
                            "week": int(week),
                            "game_id": str(row["game_id"]),
                            "environment": env,
                            "p_home_cover": round(p_home, 4),
                            "y_home_cover": home_cover,
                            "brier_model": (p_home - home_cover) ** 2,
                            "brier_close_baseline": (0.5 - home_cover) ** 2,
                        }
                    )

            if int(week) < 4 or float(base_pred.get("games_seen_min", 0.0)) < 3.0:
                continue

            for side, team, p_m, p_lo, p_hi, vs_sp in (
                ("HOME", str(row["home_team"]), p_home, p_home_lo90, p_home_hi90, margin_vs_spread),
                ("AWAY", str(row["away_team"]), p_away, p_away_lo90, p_away_hi90, -margin_vs_spread),
            ):
                cand = SniperCandidate(
                    game_id=str(row["game_id"]),
                    matchup=f"{row['away_team']}@{row['home_team']}",
                    market="Spread",
                    selection=f"{team} {side}",
                    american_odds=-110.0,
                    p_mean=round(p_m, 4),
                    p_low_90=round(p_lo, 4),
                    p_high_90=round(p_hi, 4),
                    market_fair_prob=0.50,
                    environment=env,
                )
                verdict = evaluate_sniper_candidate(cand, max_claimed_edge=0.30, min_low_ci_edge=0.015)
                if verdict["approved"]:
                    wk_candidates.append((cand, vs_sp))

        if int(week) >= 4 and wk_candidates:
            wk_candidates.sort(key=lambda pair: pair[0].p_low_90, reverse=True)
            seen_g = set()
            wk_count = 0
            for cand, vs_sp in wk_candidates:
                if cand.game_id in seen_g:
                    continue
                seen_g.add(cand.game_id)
                wk_count += 1
                if abs(vs_sp) < 1e-6:
                    res, units = "PUSH", 0.0
                elif vs_sp > 0:
                    res, units = "WIN", round(100.0 / 110.0, 4)
                else:
                    res, units = "LOSS", -1.0
                sniper_bets.append(
                    {
                        "week": int(week),
                        "game_id": cand.game_id,
                        "selection": cand.selection,
                        "environment": cand.environment,
                        "p_mean": cand.p_mean,
                        "p_low_90": cand.p_low_90,
                        "result": res,
                        "units": units,
                    }
                )
                if wk_count >= 8:
                    break

        for env_u, f_u, raw_u, y_u in wk_env_updates:
            env_X[env_u].append(f_u)
            env_y[env_u].append(y_u)
            env_oos_raw[env_u].append((raw_u, y_u))

        # Strictly POST-WEEK causal state & ELBO updates (AFTER week predictions recorded)
        if len(wk_raw_X) > 0:
            X_hist_mat = np.stack(raw_feat_history + wk_raw_X, axis=0)
            _, Z_wk = conformal_mahalanobis_whitening(X_hist_mat, np.stack(wk_raw_X, axis=0), gamma=0.05)
            prev_m = elbo_hmnn.m.copy()
            elbo_hmnn.fit_step_elbo(Z_wk, np.array(wk_y, dtype=np.float64), epochs=15, lr=0.03, kl_weight=0.35, seed=2026 + int(week))
            elbo_hmnn.m = buffer_free_continual_gate(prev_m, elbo_hmnn.m, gate_strength=0.55)
            raw_feat_history.extend(wk_raw_X)

        for _, row in wk_df.iterrows():
            ht = str(row["home_team"]).upper()
            at = str(row["away_team"]).upper()
            hmnn.update_from_settled_game(
                home_team=ht,
                away_team=at,
                home_off_epa=float(row["home_luck_neutral_epa"]),
                away_off_epa=float(row["away_luck_neutral_epa"]),
                home_margin_vs_spread=float(row["home_vs_spread"]),
                home_plays=float(row["home_n_plays"]),
                away_plays=float(row["away_n_plays"]),
            )
            trench_matchups_seen.append((ht, at, float(row["home_pressure_rate"])))
            trench_matchups_seen.append((at, ht, float(row["away_pressure_rate"])))

            for tm_off, pfx_off, pfx_def in ((ht, "home", "away"), (at, "away", "home")):
                bucket = team_hist_metrics.setdefault(tm_off, {})
                bucket.setdefault("off_luck_epa", []).append(float(row[f"{pfx_off}_luck_neutral_epa"]))
                bucket.setdefault("def_luck_epa", []).append(-float(row[f"{pfx_def}_luck_neutral_epa"]))
                bucket.setdefault("def_luck_epa_allowed", []).append(float(row[f"{pfx_def}_luck_neutral_epa"]))
                bucket.setdefault("def_early_down_succ", []).append(float(row[f"{pfx_def}_early_down_succ"]))
                bucket.setdefault("def_explosive_rate", []).append(float(row[f"{pfx_def}_explosive_rate"]))
                for mkey in ("yac_over_exp", "cpoe", "air_epa", "early_down_succ", "third_down_conv", "rz_td_rate", "explosive_rate"):
                    bucket.setdefault(mkey, []).append(float(row[f"{pfx_off}_{mkey}"]))
                dw = adv_def_wk_map.get((int(week), norm_team(tm_off)))
                if dw and dw["def_tgts"] > 0:
                    bucket.setdefault("def_ypt", []).append(dw["def_yds"] / dw["def_tgts"])
            cur_dt = pd.to_datetime(row["game_date"], errors="coerce")
            if not pd.isna(cur_dt):
                team_last_game_date[ht] = cur_dt
                team_last_game_date[at] = cur_dt

    oos_df = pd.DataFrame(oos_records)
    env_metrics: Dict[str, Any] = {}
    for env in ("indoor_dome", "outdoor"):
        sub = oos_df[oos_df["environment"] == env]
        if len(sub) > 0:
            env_metrics[env] = {
                "games": int(len(sub)),
                "ece": expected_calibration_error(sub["p_home_cover"].to_numpy(), sub["y_home_cover"].to_numpy(), n_bins=5),
                "brier_model": round(float(sub["brier_model"].mean()), 5),
                "brier_close_baseline": round(float(sub["brier_close_baseline"].mean()), 5),
            }
        else:
            env_metrics[env] = {"games": 0, "ece": None, "brier_model": None, "brier_close_baseline": None}

    wins = sum(1 for b in sniper_bets if b["result"] == "WIN")
    losses = sum(1 for b in sniper_bets if b["result"] == "LOSS")
    pushes = sum(1 for b in sniper_bets if b["result"] == "PUSH")
    net_units = round(sum(b["units"] for b in sniper_bets), 4)
    graded = wins + losses
    win_rate = round(wins / graded, 4) if graded > 0 else 0.0
    roi = round(net_units / max(1, graded), 4) if graded > 0 else 0.0
    dome_ece = env_metrics["indoor_dome"]["ece"] or 1.0
    outdoor_ece = env_metrics["outdoor"]["ece"] or 1.0
    cal_weights = np.array([0.82 ** (len(oos_df) - 1 - i) for i in range(len(oos_df))], dtype=np.float64)
    ess_gate = conformal_ess_abstain_gate(cal_weights, max_concentration=12.42)
    walkforward_verified = bool(
        graded >= 10
        and net_units > 0
        and win_rate > 0.5238
        and dome_ece < 0.09
        and outdoor_ece < 0.09
        and not ess_gate["abstain"]
    )

    if len(oos_df) > 0:
        p_raw_oos = oos_df["p_home_cover"].to_numpy()
        y_raw_oos = oos_df["y_home_cover"].to_numpy()
        pick_home = p_raw_oos >= 0.5
        p_pick_oos = np.where(pick_home, p_raw_oos, 1.0 - p_raw_oos)
        y_pick_oos = np.where(pick_home, y_raw_oos, 1.0 - y_raw_oos)
        uq_audit = {
            "overall": uq_shift_calibration_audit(p_raw_oos, y_raw_oos),
            "two_sided_picked_side": uq_shift_calibration_audit(p_pick_oos, y_pick_oos),
            "indoor_dome": uq_shift_calibration_audit(
                oos_df.loc[oos_df["environment"] == "indoor_dome", "p_home_cover"].to_numpy(),
                oos_df.loc[oos_df["environment"] == "indoor_dome", "y_home_cover"].to_numpy(),
            ),
            "outdoor": uq_shift_calibration_audit(
                oos_df.loc[oos_df["environment"] == "outdoor", "p_home_cover"].to_numpy(),
                oos_df.loc[oos_df["environment"] == "outdoor", "y_home_cover"].to_numpy(),
            ),
            "business_metric_kelly_vs_close": business_metric_aware_kelly_loss(
                p_pick_oos,
                np.full(len(p_pick_oos), 0.5, dtype=np.float64),
                y_pick_oos,
            ),
            "time_varying_residual_drift": time_varying_drift_tracker(y_raw_oos - p_raw_oos),
            "vc_compression_bound": vc_sample_compression_bound(
                empirical_errors=int(np.sum((p_raw_oos >= 0.5) != (y_raw_oos >= 0.5))),
                n_samples=int(len(oos_df)),
                k_compression=5,
            ),
            "timesx_peak_context": timesx_peak_event_context_coverage(
                y_raw_oos - p_raw_oos,
                [env == "indoor_dome" for env in oos_df["environment"]],
            ),
        }
    else:
        uq_audit = {}

    report = {
        "schema": "gse.walkforward_2026_w1_w11.v3",
        "total_games_in_parquet": int(len(games)),
        "oos_weeks_evaluated": "4-11",
        "oos_graded_games": int(len(oos_df)),
        "short_week_games_evaluated": int(short_week_games),
        "features_wired": 20,
        "multi_season_ats_priors": multi_season_priors,
        "ess_gate": ess_gate,
        "overall_brier_model": round(float(oos_df["brier_model"].mean()), 5) if len(oos_df) else None,
        "overall_brier_close_baseline": round(float(oos_df["brier_close_baseline"].mean()), 5) if len(oos_df) else None,
        "hmnn_2004_06963v3_elbo_brier": round(float(np.mean(elbo_brier_list)), 5) if elbo_brier_list else None,
        "hmnn_2004_06963v3_mean_ci95_width": round(float(np.mean(elbo_ci95_widths)), 4) if elbo_ci95_widths else None,
        "environment_metrics": env_metrics,
        "google_research_uq_audit": uq_audit,
        "sniper5_filtered": {
            "bets_placed": len(sniper_bets),
            "wins": wins,
            "losses": losses,
            "pushes": pushes,
            "win_rate": win_rate,
            "net_units_at_minus_110": net_units,
            "roi": roi,
            "walkforward_verified_positive": walkforward_verified,
            "bets": sniper_bets,
        },
    }

    if write_outputs:
        REPORT_OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
        REPORT_OUT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
        build_sniper_card(
            candidates=[],
            walkforward_verified=walkforward_verified,
            walkforward_summary={
                "oos_weeks": "4-11",
                "record": f"{wins}-{losses}-{pushes}",
                "win_rate": win_rate,
                "net_units": net_units,
                "roi": roi,
                "indoor_dome_ece": env_metrics["indoor_dome"]["ece"],
                "outdoor_ece": env_metrics["outdoor"]["ece"],
                "verified_positive": walkforward_verified,
            },
            output_path=ACTIVE_CARD_PATH,
        )

    return report


if __name__ == "__main__":
    summary = run_walkforward_verification(write_outputs=True)
    print(json.dumps(summary, indent=2))
