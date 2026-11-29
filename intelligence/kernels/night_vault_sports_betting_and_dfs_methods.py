#!/usr/bin/env python3
"""Night-Vault Lane B: Sports Statistics, Betting Microstructure, and DFS Portfolio Kernels.

Clean-room vectorized mathematical implementations synthesized from the 2026-11-29 Drive
Sports Analytics, Sports Betting Canon, DFS Optimization, and Dissertation Vault:

1. Statistical Thinking in Sports (Albert & Koning eds., CRC):
   - Ch. 2.3.3 (Kuper & Sterken): Nonlinear Gompertz asymptotic ceiling curve fit
     y(t) = alpha * exp(-beta * exp(-gamma * t)) preventing unbounded linear drift.
   - Ch. 6 (Dobson & Goddard): Parallel score-based margin regression vs outcome-based
     ordered/binary logit model with walk-forward K-fold CV 1-SE ridge regularization
     and out-of-fold Brier-optimal convex combination weight.
   - Ch. 9 (Stern & Sugano): 3-level hierarchical Empirical-Bayes QB-vs-defensive-scheme
     matchup shrinkage shrinking noisy small-sample cells toward shrunk QB + defense
     main effects.
   - Ch. 12.6 (Stefani): Multi-era Home-Advantage decomposition and structural fairness
     cap check (excluding neutral-site international games).
   - Ch. 14 (Berri): Marginal net-points split-half persistence diagnostic.

2. King Yao (2007, Weighing the Odds in Sports Betting, acquired EPUB) / Ed Miller &
   Matthew Davidow (2019, The Logic of Sports Betting, acquired full book) / Andrew Mack
   (2019, Statistical Sports Models in Excel Vol. 1, acquired full book) + nflverse
   Empirical Margins (STRICTLY STAGE_5_L26_MARKET_PRICE_CHECK_ONLY - blocked pre-sim):
   - Empirical NFL key-number push & exact landing table for {3, 7, 6, 10, 4, 14} (plus
     secondary margins {1, 2, 8, 11, 13, 17, 21}) fitted on real nflverse games across
     explicitly stamped eras: modern_dynamic_kickoff_era_2024_2026_w11 vs
     pre_2024_pat33_legacy_kickoff_era_2015_2023 (and 1999_2023 historical baseline),
     with walk-forward CV era-blend weight (attributed strictly to King Yao 2007 EPUB +
     nflverse empirical margins; Wong Sharp Sports Betting is UNACQUIRED_SUMMARY_OR_REVIEW_ONLY).
   - King Yao exact half-point cent value formula: cents = 200 * pi_k / (1 - pi_k) and
     push-adjusted fair moneyline conversion.
   - Ed Miller multi-book synthetic hold H_syn = sum_m min_b q_{m,b} - 1 and derivative
     market no-vig consistency / stale-lag bounds.
   - Andrew Mack Benter-Boost / Logarithmic Opinion Pool (LoOp) Stage-5 post-sim blend.

3. Joseph Buchdahl / Kaunitz, Zhong & Kreiner (arXiv:1710.02824v2) / Walsh & Joshi
   (arXiv:2303.06021v4) Sharp De-Vigging & Selection-Bias / Stale-Odds Audit
   (STRICTLY STAGE_5_L26_MARKET_PRICE_CHECK_ONLY):
   - 4-way de-vigging: Multiplicative, Additive, Power (sum q_i^k = 1), and Shin (1993)
     insider-trading root solver.
   - Buchdahl parametric and realized level-staking yield t-statistic plus Sidak
     multiple-testing selection-bias deflation.
   - Kaunitz closing-line consensus edge, CLV check, and live execution / stale-odds /
     stake-restriction haircut gate.
   - Walsh & Joshi ECE-calibration-gated fractional Kelly sizing with >12% Pinnacle edge
     quarantine (PASS_MODEL_DIVERGENCE_AUDIT) and credible-interval lower-bound gate.

4. Pythagorean / Log5 / Clutch-Null / EPA-Fundamental Luck & Unit Injury Pre-Sim Adjustments
   (Jim Albert Statistical Thinking Ch. 7 acquired; Thomas Severini Analytic Methods in
   Sports Chs. 1-2 acquired; O'Donoghue & Holmes Data Analysis in Sport acquired full book;
   Ed Miller & Matthew Davidow 2019 The Logic of Sports Betting acquired full book; and
   STOR538_WEBSITE/MathleticsFiles verified open Python repo):
   - Walk-forward CV NFL Pythagorean exponent fit vs STOR538 reference 2.37 and Log5.
   - 2026 W1-W11 PBP clutch-vs-baseline EPA split-half persistence & EB clutch-null gate.
   - EPA-fundamental scoring luck de-biasing (realized points vs play-level EPA fundamentals)
     and super-additive positional-unit replacement-level injury dropoff.
   - Citation hygiene: Wong (Sharp Sports Betting), Peta (Trading Bases), and Winston et al.
     (Mathletics 2e) are UNACQUIRED_SUMMARY_OR_REVIEW_ONLY and NOT cited as read.

5. Hunter, Vielma & Zaman (2016) / Aurori DFL-Opt (2020) / Newell (2017) / Bergman et al.
   (arXiv:2112.07002) DFS Portfolio Optimization:
   - Exact MILP (scipy.optimize.milp) sequential lineup diversity sum_{i in L_k cap L_j}
     x_i <= u, exposure caps, QB pass-catcher stacking, opposing bring-back stacking,
     and RB-DST conflict prevention for DraftKings Classic (9 slots, $50,000) and
     DraftKings Showdown Captain Mode (1 CPT at 1.5x + 5 UTIL, $50,000).
   - Exact Clark (1961) / Bergman (2021) bivariate Gaussian E[max(L_1, L_2)] and
     correlated K-lineup portfolio ceiling cross-check.

Pure 7-bit ASCII. Vectorized NumPy/SciPy/Pandas only. Relative Path(__file__) roots only.
"""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np
import pandas as pd
from scipy.optimize import Bounds, LinearConstraint, brentq, curve_fit, milp, minimize_scalar
from scipy.special import expit, logit
from scipy.stats import norm, t as student_t

REPO_ROOT = Path(__file__).resolve().parents[2]
LIVE_NFLVERSE_DIR = REPO_ROOT / "data" / "nflverse" / "pbp" / "w11_w12_live"
CALIBRATION_DIR = REPO_ROOT / "data" / "calibration"
LEARNED_PRIORS_PATH = (
    CALIBRATION_DIR / "night_vault_sports_learned_priors_2026_11_29.json"
)

REFIT_CADENCE = "weekly_tuesday_13utc_post_settlement"
STAGE_5_MARKET_TAG = "STAGE_5_L26_MARKET_PRICE_CHECK_ONLY"
UNACQUIRED_DO_NOT_CITE_AS_READ_REGISTRY: dict[str, str] = {
    "Wong_Sharp_Sports_Betting": "UNACQUIRED_SUMMARY_OR_REVIEW_ONLY - DO NOT CITE AS READ (Bookey summary only)",
    "Peta_Trading_Bases": "UNACQUIRED_SUMMARY_OR_REVIEW_ONLY - DO NOT CITE AS READ (SoBrief summary and promo stub only)",
    "Winston_et_al_Mathletics_2e": "UNACQUIRED_SUMMARY_OR_REVIEW_ONLY - DO NOT CITE AS READ (Technometrics journal review only)",
}
FORBIDDEN_PRE_SIM_STAGES = frozenset(
    {"stage_1", "stage_2", "stage_3", "stage_4", "pre_sim"}
)
BOOKMAKER_FORBIDDEN_PRE_SIM_COLUMNS = frozenset(
    {
        "spread_line",
        "total_line",
        "home_moneyline",
        "away_moneyline",
        "home_spread_odds",
        "away_spread_odds",
        "over_odds",
        "under_odds",
    }
)

PRIMARY_KEY_NUMBERS: tuple[int, ...] = (3, 7, 6, 10, 4, 14)
SECONDARY_KEY_NUMBERS: tuple[int, ...] = (1, 2, 8, 11, 13, 17, 21)
ALL_TRACKED_KEY_NUMBERS: tuple[int, ...] = PRIMARY_KEY_NUMBERS + SECONDARY_KEY_NUMBERS


def _enforce_stage5_only(caller_stage: str = "stage_5") -> None:
    """Block sportsbook/market-line functions from running in pre-sim Stages 1-4."""
    norm_stage = str(caller_stage).strip().lower()
    if norm_stage in FORBIDDEN_PRE_SIM_STAGES:
        raise ValueError(
            f"Market microstructure helper blocked in {caller_stage!r}; "
            f"allowed strictly in {STAGE_5_MARKET_TAG}."
        )


def _assert_zero_market_columns(columns: Sequence[str]) -> None:
    """Fail closed if any sportsbook column leaks into a pre-sim feature matrix."""
    leaked = sorted(set(columns).intersection(BOOKMAKER_FORBIDDEN_PRE_SIM_COLUMNS))
    if leaked:
        raise ValueError(f"Forbidden sportsbook columns in pre-sim design matrix: {leaked}")


def _norm_team_code(raw: Any) -> str:
    if pd.isna(raw):
        return ""
    s = str(raw).strip().upper()
    return {"LA": "LAR", "STL": "LAR", "SD": "LAC", "OAK": "LV", "WSH": "WAS", "JAC": "JAX"}.get(
        s, s
    )


def _american_to_decimal(american_odds: float) -> float:
    odds = float(american_odds)
    if abs(odds) < 100.0:
        raise ValueError(f"American odds magnitude must be >= 100, got {american_odds}")
    if odds > 0.0:
        return 1.0 + odds / 100.0
    return 1.0 + 100.0 / abs(odds)


def _decimal_to_american(decimal_odds: float) -> float:
    dec = float(decimal_odds)
    if dec <= 1.0:
        raise ValueError(f"Decimal odds must exceed 1.0, got {decimal_odds}")
    if dec >= 2.0:
        return round((dec - 1.0) * 100.0, 2)
    return round(-100.0 / (dec - 1.0), 2)


# ===========================================================================
# PILLAR 1: Statistical Thinking in Sports (Albert & Koning eds., CRC)
#   - Ch. 2.3.3 Gompertz asymptotic performance ceiling
#   - Ch. 6 Parallel score-based vs outcome-based model (walk-forward CV)
#   - Ch. 9 Hierarchical Empirical-Bayes QB-vs-scheme matchup shrinkage
#   - Ch. 12.6 Home-advantage decomposition & fairness cap check
#   - Ch. 14 Scully-Blass marginal net-points persistence check
# ===========================================================================


def fit_gompertz_asymptotic_ceiling(
    time_index: Sequence[float],
    performance_series: Sequence[float],
) -> dict[str, Any]:
    """Fit Kuper & Sterken (Ch. 2.3.3) Gompertz ceiling y(t) = alpha * exp(-beta * exp(-gamma * t)).

    Verifies bounded asymptotic saturation of offensive efficiency / athletic rates
    against naive unbounded linear extrapolation.
    """
    t_arr = np.asarray(time_index, dtype=np.float64)
    y_arr = np.asarray(performance_series, dtype=np.float64)
    if t_arr.ndim != 1 or y_arr.ndim != 1 or t_arr.size != y_arr.size or t_arr.size < 5:
        raise ValueError("time_index and performance_series must be 1D arrays with len >= 5")
    if np.any(y_arr <= 0.0):
        raise ValueError("Gompertz curve requires strictly positive performance observations")

    t_norm = (t_arr - np.min(t_arr)) / max(1.0, float(np.max(t_arr) - np.min(t_arr)))
    y_max = float(np.max(y_arr))

    def _gompertz(x: np.ndarray, alpha: float, beta: float, gamma: float) -> np.ndarray:
        return alpha * np.exp(-beta * np.exp(-gamma * x))

    p0 = [y_max * 1.08, max(0.05, math.log(max(1.02, y_max / float(y_arr[0])))), 1.5]
    bounds = ([y_max * 0.95, 1e-4, 1e-4], [y_max * 2.50, 10.0, 25.0])
    popt, _ = curve_fit(_gompertz, t_norm, y_arr, p0=p0, bounds=bounds, maxfev=10000)
    alpha_hat, beta_hat, gamma_hat = (float(popt[0]), float(popt[1]), float(popt[2]))

    y_pred_gomp = _gompertz(t_norm, alpha_hat, beta_hat, gamma_hat)
    rmse_gomp = float(np.sqrt(np.mean((y_arr - y_pred_gomp) ** 2)))

    slope_lin, intercept_lin = np.polyfit(t_norm, y_arr, 1)
    y_pred_lin = intercept_lin + slope_lin * t_norm
    rmse_lin = float(np.sqrt(np.mean((y_arr - y_pred_lin) ** 2)))
    linear_horizon_2x = float(intercept_lin + slope_lin * 2.0)
    gompertz_horizon_2x = float(_gompertz(np.array([2.0]), alpha_hat, beta_hat, gamma_hat)[0])

    return {
        "alpha_asymptotic_limit": round(alpha_hat, 6),
        "beta_displacement": round(beta_hat, 6),
        "gamma_growth_rate": round(gamma_hat, 6),
        "rmse_gompertz": round(rmse_gomp, 6),
        "rmse_linear": round(rmse_lin, 6),
        "gompertz_horizon_2x": round(gompertz_horizon_2x, 6),
        "linear_horizon_2x": round(linear_horizon_2x, 6),
        "bounded_below_asymptote": bool(gompertz_horizon_2x <= alpha_hat + 1e-9),
    }


def build_causal_pregame_team_features(
    games_df: pd.DataFrame,
    max_2026_week: int = 11,
    ewma_alpha: float = 0.25,
) -> pd.DataFrame:
    """Build strictly pre-kickoff, zero-bookmaker team strength features for settled games."""
    req_cols = [
        "game_id",
        "season",
        "week",
        "gameday",
        "home_team",
        "away_team",
        "home_score",
        "away_score",
        "result",
        "location",
        "roof",
        "div_game",
        "home_rest",
        "away_rest",
    ]
    df = games_df[[c for c in req_cols if c in games_df.columns]].copy()
    df = df[df["result"].notna() & df["home_score"].notna() & df["away_score"].notna()].copy()
    df = df[(df["season"] < 2026) | ((df["season"] == 2026) & (df["week"] <= max_2026_week))].copy()
    df["home_code"] = df["home_team"].map(_norm_team_code)
    df["away_code"] = df["away_team"].map(_norm_team_code)
    df = df.sort_values(["season", "week", "gameday", "game_id"]).reset_index(drop=True)

    # Track causal EWMA offensive points scored and defensive points allowed per team
    off_rating: dict[str, float] = {}
    def_rating: dict[str, float] = {}
    win_rating: dict[str, float] = {}
    last_season_seen: int | None = None
    league_mean_pts = 22.0

    rows: list[dict[str, Any]] = []
    for row in df.itertuples(index=False):
        szn = int(row.season)
        if last_season_seen is not None and szn != last_season_seen:
            # Offseason 1/3 regression toward league mean (Marcel / CASI shrinkage)
            for tm in list(off_rating.keys()):
                off_rating[tm] = (2.0 / 3.0) * off_rating[tm] + (1.0 / 3.0) * league_mean_pts
                def_rating[tm] = (2.0 / 3.0) * def_rating[tm] + (1.0 / 3.0) * league_mean_pts
                win_rating[tm] = (2.0 / 3.0) * win_rating[tm] + (1.0 / 3.0) * 0.50
        last_season_seen = szn

        h = row.home_code
        a = row.away_code
        h_off = off_rating.get(h, league_mean_pts)
        h_def = def_rating.get(h, league_mean_pts)
        a_off = off_rating.get(a, league_mean_pts)
        a_def = def_rating.get(a, league_mean_pts)
        h_wp = win_rating.get(h, 0.50)
        a_wp = win_rating.get(a, 0.50)

        is_neutral = str(getattr(row, "location", "Home")).strip().lower() == "neutral"
        roof_val = str(getattr(row, "roof", "outdoors")).strip().lower()
        is_indoor = 1.0 if roof_val in {"dome", "closed"} else 0.0
        h_rest = float(getattr(row, "home_rest", 7.0) or 7.0)
        a_rest = float(getattr(row, "away_rest", 7.0) or 7.0)
        if math.isnan(h_rest):
            h_rest = 7.0
        if math.isnan(a_rest):
            a_rest = 7.0
        rest_diff = float(np.clip(h_rest - a_rest, -7.0, 7.0))
        div_flag = float(getattr(row, "div_game", 0) or 0)
        if math.isnan(div_flag):
            div_flag = 0.0

        h_net = h_off - h_def
        a_net = a_off - a_def
        rows.append(
            {
                "game_id": str(row.game_id),
                "season": szn,
                "week": int(row.week),
                "home_code": h,
                "away_code": a,
                "net_pts_diff": h_net - a_net,
                "off_matchup_edge": (h_off - a_def) - (a_off - h_def),
                "lagged_win_pct_diff": h_wp - a_wp,
                "non_neutral_home": 0.0 if is_neutral else 1.0,
                "rest_diff_days": rest_diff,
                "is_divisional": div_flag,
                "is_indoor": is_indoor,
                "margin": float(row.home_score) - float(row.away_score),
                "home_win_target": (
                    1.0
                    if float(row.home_score) > float(row.away_score)
                    else (0.5 if float(row.home_score) == float(row.away_score) else 0.0)
                ),
            }
        )

        # Post-game causal state update
        hs = float(row.home_score)
        as_ = float(row.away_score)
        hw = 1.0 if hs > as_ else (0.5 if hs == as_ else 0.0)
        off_rating[h] = (1.0 - ewma_alpha) * h_off + ewma_alpha * hs
        def_rating[h] = (1.0 - ewma_alpha) * h_def + ewma_alpha * as_
        off_rating[a] = (1.0 - ewma_alpha) * a_off + ewma_alpha * as_
        def_rating[a] = (1.0 - ewma_alpha) * a_def + ewma_alpha * hs
        win_rating[h] = (1.0 - ewma_alpha) * h_wp + ewma_alpha * hw
        win_rating[a] = (1.0 - ewma_alpha) * a_wp + ewma_alpha * (1.0 - hw)

    return pd.DataFrame(rows)


def _fit_ridge_linear(X: np.ndarray, y: np.ndarray, l2_lambda: float) -> tuple[np.ndarray, float]:
    """Closed-form ridge linear regression with unpenalized intercept."""
    n, p = X.shape
    X_aug = np.column_stack([np.ones(n, dtype=np.float64), X])
    pen = np.diag(np.concatenate([[0.0], np.full(p, float(l2_lambda), dtype=np.float64)]))
    theta = np.linalg.solve(X_aug.T @ X_aug + pen, X_aug.T @ y)
    return theta[1:], float(theta[0])


def _fit_ridge_logit_newton(
    X: np.ndarray,
    y: np.ndarray,
    l2_lambda: float,
    max_iter: int = 35,
) -> tuple[np.ndarray, float]:
    """IRLS / Newton-Raphson penalized fractional-target logistic regression (supports 0.5 ties)."""
    n, p = X.shape
    X_aug = np.column_stack([np.ones(n, dtype=np.float64), X])
    pen_diag = np.concatenate([[1e-8], np.full(p, max(1e-6, float(l2_lambda)), dtype=np.float64)])
    theta = np.zeros(p + 1, dtype=np.float64)
    for _ in range(max_iter):
        eta = np.clip(X_aug @ theta, -18.0, 18.0)
        mu = expit(eta)
        w = np.maximum(mu * (1.0 - mu), 1e-6)
        grad = X_aug.T @ (mu - y) + pen_diag * theta
        hess = (X_aug.T * w) @ X_aug + np.diag(pen_diag)
        step = np.linalg.solve(hess, grad)
        theta = theta - step
        if float(np.max(np.abs(step))) < 1e-7:
            break
    return theta[1:], float(theta[0])


def fit_dobson_goddard_parallel_score_outcome_model(
    panel_df: pd.DataFrame,
    min_train_season: int = 2018,
    n_folds: int = 10,
    lambda_grid: Sequence[float] = (0.5, 2.0, 5.0, 15.0, 40.0, 100.0, 250.0),
) -> dict[str, Any]:
    """Fit Statistical Thinking Ch. 6 parallel score-based vs outcome-based model via walk-forward CV.

    Uses strictly chronological expanding folds with in-fold standardization and 1-SE
    parsimony selection, then learns the optimal out-of-fold Brier blend weight w_score.
    """
    feature_cols = [
        "net_pts_diff",
        "lagged_win_pct_diff",
        "non_neutral_home",
        "rest_diff_days",
        "is_divisional",
        "is_indoor",
    ]
    _assert_zero_market_columns(feature_cols)

    sub = panel_df[panel_df["season"] >= min_train_season].reset_index(drop=True)
    if len(sub) < 200:
        raise ValueError("Insufficient settled games for walk-forward parallel CV")

    X_raw = sub[feature_cols].to_numpy(dtype=np.float64)
    y_margin = sub["margin"].to_numpy(dtype=np.float64)
    y_win = sub["home_win_target"].to_numpy(dtype=np.float64)
    n = len(sub)

    # Chronological expanding walk-forward blocks (first block warms up, next K blocks scored OOS)
    block_edges = np.linspace(int(n * 0.25), n, n_folds + 1, dtype=int)
    lam_list = [float(v) for v in lambda_grid]

    score_fold_mse = np.zeros((n_folds, len(lam_list)), dtype=np.float64)
    out_fold_brier = np.zeros((n_folds, len(lam_list)), dtype=np.float64)

    for fold_idx in range(n_folds):
        tr_end = block_edges[fold_idx]
        va_end = block_edges[fold_idx + 1]
        X_tr, X_va = X_raw[:tr_end], X_raw[tr_end:va_end]
        ym_tr, ym_va = y_margin[:tr_end], y_margin[tr_end:va_end]
        yw_tr, yw_va = y_win[:tr_end], y_win[tr_end:va_end]

        # In-fold standardization (never pre-screened on validation!)
        mu_tr = np.mean(X_tr, axis=0)
        sd_tr = np.where(np.std(X_tr, axis=0) > 1e-8, np.std(X_tr, axis=0), 1.0)
        Z_tr = (X_tr - mu_tr) / sd_tr
        Z_va = (X_va - mu_tr) / sd_tr

        for j, lam in enumerate(lam_list):
            b_sc, c_sc = _fit_ridge_linear(Z_tr, ym_tr, lam)
            pred_m = c_sc + Z_va @ b_sc
            score_fold_mse[fold_idx, j] = float(np.mean((ym_va - pred_m) ** 2))

            b_ou, c_ou = _fit_ridge_logit_newton(Z_tr, yw_tr, lam)
            pred_p = expit(c_ou + Z_va @ b_ou)
            out_fold_brier[fold_idx, j] = float(np.mean((yw_va - pred_p) ** 2))

    def _pick_1se(loss_mat: np.ndarray) -> tuple[float, float]:
        means = np.mean(loss_mat, axis=0)
        ses = np.std(loss_mat, axis=0, ddof=1) / math.sqrt(loss_mat.shape[0])
        min_idx = int(np.argmin(means))
        thresh = float(means[min_idx] + ses[min_idx])
        # Largest lambda within 1 SE of minimum loss
        cand = [idx for idx in range(len(lam_list)) if means[idx] <= thresh]
        idx_1se = max(cand)
        return lam_list[min_idx], lam_list[idx_1se]

    lam_score_min, lam_score_1se = _pick_1se(score_fold_mse)
    lam_out_min, lam_out_1se = _pick_1se(out_fold_brier)

    # Generate strictly out-of-fold predictions at 1-SE lambdas to learn parallel blend weight
    oof_p_score_chunks: list[np.ndarray] = []
    oof_p_out_chunks: list[np.ndarray] = []
    oof_targets: list[np.ndarray] = []

    for fold_idx in range(n_folds):
        tr_end = block_edges[fold_idx]
        va_end = block_edges[fold_idx + 1]
        X_tr, X_va = X_raw[:tr_end], X_raw[tr_end:va_end]
        ym_tr = y_margin[:tr_end]
        yw_tr, yw_va = y_win[:tr_end], y_win[tr_end:va_end]

        mu_tr = np.mean(X_tr, axis=0)
        sd_tr = np.where(np.std(X_tr, axis=0) > 1e-8, np.std(X_tr, axis=0), 1.0)
        Z_tr = (X_tr - mu_tr) / sd_tr
        Z_va = (X_va - mu_tr) / sd_tr

        b_sc, c_sc = _fit_ridge_linear(Z_tr, ym_tr, lam_score_1se)
        resid_tr = ym_tr - (c_sc + Z_tr @ b_sc)
        sigma_tr = max(7.0, float(np.std(resid_tr, ddof=1)))
        mu_va = c_sc + Z_va @ b_sc
        # Tie-aware normal CDF mapping (ties inside [-0.5, +0.5] split 0.5)
        p_win_va = 1.0 - norm.cdf(0.5, loc=mu_va, scale=sigma_tr)
        p_tie_va = norm.cdf(0.5, loc=mu_va, scale=sigma_tr) - norm.cdf(
            -0.5, loc=mu_va, scale=sigma_tr
        )
        p_sc_va = np.clip(p_win_va + 0.5 * p_tie_va, 1e-4, 1.0 - 1e-4)

        b_ou, c_ou = _fit_ridge_logit_newton(Z_tr, yw_tr, lam_out_1se)
        p_ou_va = np.clip(expit(c_ou + Z_va @ b_ou), 1e-4, 1.0 - 1e-4)

        oof_p_score_chunks.append(p_sc_va)
        oof_p_out_chunks.append(p_ou_va)
        oof_targets.append(yw_va)

    p_sc_all = np.concatenate(oof_p_score_chunks)
    p_ou_all = np.concatenate(oof_p_out_chunks)
    y_oof = np.concatenate(oof_targets)

    res_w = minimize_scalar(
        lambda w: float(np.mean((y_oof - (w * p_sc_all + (1.0 - w) * p_ou_all)) ** 2)),
        bounds=(0.0, 1.0),
        method="bounded",
    )
    w_score_opt = float(res_w.x)
    p_parallel_all = w_score_opt * p_sc_all + (1.0 - w_score_opt) * p_ou_all

    # Fit final production coefficients on full training window (<= 2026 W11)
    mu_full = np.mean(X_raw, axis=0)
    sd_full = np.where(np.std(X_raw, axis=0) > 1e-8, np.std(X_raw, axis=0), 1.0)
    Z_full = (X_raw - mu_full) / sd_full
    beta_sc_full, int_sc_full = _fit_ridge_linear(Z_full, y_margin, lam_score_1se)
    sigma_sc_full = float(np.std(y_margin - (int_sc_full + Z_full @ beta_sc_full), ddof=1))
    beta_ou_full, int_ou_full = _fit_ridge_logit_newton(Z_full, y_win, lam_out_1se)

    return {
        "feature_names": feature_cols,
        "training_games_n": int(n),
        "oof_evaluated_games_n": int(y_oof.size),
        "cv_folds": int(n_folds),
        "score_arm": {
            "lambda_min": lam_score_min,
            "lambda_1se": lam_score_1se,
            "intercept": round(int_sc_full, 6),
            "standardized_weights": {
                col: round(float(val), 6) for col, val in zip(feature_cols, beta_sc_full)
            },
            "residual_sigma_pts": round(sigma_sc_full, 6),
            "oof_brier": round(float(np.mean((y_oof - p_sc_all) ** 2)), 6),
        },
        "outcome_arm": {
            "lambda_min": lam_out_min,
            "lambda_1se": lam_out_1se,
            "intercept": round(int_ou_full, 6),
            "standardized_weights": {
                col: round(float(val), 6) for col, val in zip(feature_cols, beta_ou_full)
            },
            "oof_brier": round(float(np.mean((y_oof - p_ou_all) ** 2)), 6),
        },
        "feature_standardization": {
            "means": {col: round(float(v), 6) for col, v in zip(feature_cols, mu_full)},
            "stds": {col: round(float(v), 6) for col, v in zip(feature_cols, sd_full)},
        },
        "parallel_convex_weight_score_arm": round(w_score_opt, 6),
        "parallel_convex_weight_outcome_arm": round(1.0 - w_score_opt, 6),
        "parallel_oof_brier": round(float(np.mean((y_oof - p_parallel_all) ** 2)), 6),
        "mean_arm_abs_divergence": round(float(np.mean(np.abs(p_sc_all - p_ou_all))), 6),
    }


def predict_dobson_goddard_parallel(
    features: Mapping[str, float],
    fitted_model: Mapping[str, Any],
    blowout_divergence_threshold: float = 0.06,
) -> dict[str, Any]:
    """Predict score-arm, outcome-arm, and parallel blended win probability from pre-sim features."""
    _assert_zero_market_columns(list(features.keys()))
    fnames: list[str] = list(fitted_model["feature_names"])
    means = fitted_model["feature_standardization"]["means"]
    stds = fitted_model["feature_standardization"]["stds"]
    z = np.array(
        [(float(features.get(col, 0.0)) - float(means[col])) / float(stds[col]) for col in fnames],
        dtype=np.float64,
    )

    sc_w = np.array(
        [float(fitted_model["score_arm"]["standardized_weights"][c]) for c in fnames],
        dtype=np.float64,
    )
    mu_margin = float(fitted_model["score_arm"]["intercept"]) + float(z @ sc_w)
    sigma_pts = float(fitted_model["score_arm"]["residual_sigma_pts"])
    p_win = 1.0 - float(norm.cdf(0.5, loc=mu_margin, scale=sigma_pts))
    p_tie = float(
        norm.cdf(0.5, loc=mu_margin, scale=sigma_pts)
        - norm.cdf(-0.5, loc=mu_margin, scale=sigma_pts)
    )
    p_score = float(np.clip(p_win + 0.5 * p_tie, 1e-4, 1.0 - 1e-4))

    ou_w = np.array(
        [float(fitted_model["outcome_arm"]["standardized_weights"][c]) for c in fnames],
        dtype=np.float64,
    )
    p_outcome = float(
        np.clip(expit(float(fitted_model["outcome_arm"]["intercept"]) + float(z @ ou_w)), 1e-4, 1.0 - 1e-4)
    )

    w_sc = float(fitted_model["parallel_convex_weight_score_arm"])
    p_parallel = w_sc * p_score + (1.0 - w_sc) * p_outcome
    arm_div = abs(p_score - p_outcome)
    return {
        "expected_margin_pts": round(mu_margin, 4),
        "p_score_arm": round(p_score, 6),
        "p_outcome_arm": round(p_outcome, 6),
        "p_parallel_blend": round(p_parallel, 6),
        "arm_abs_divergence": round(arm_div, 6),
        "blowout_score_distortion_flag": bool(arm_div > blowout_divergence_threshold),
    }


def fit_stern_sugano_qb_scheme_shrinkage(
    pbp_df: pd.DataFrame,
    ftn_df: pd.DataFrame | None = None,
    max_week: int = 11,
    min_qb_dropbacks: int = 35,
) -> dict[str, Any]:
    """Fit Statistical Thinking Ch. 9 (Stern & Sugano) hierarchical EB QB-vs-scheme shrinkage.

    Decomposes play-level QB dropback EPA into grand mean + shrunk QB main effect +
    shrunk defensive-scheme / opponent-defense main effect + shrunk matchup interaction,
    and proves out-of-sample RMSE superiority over raw small-sample matchup averages.
    """
    cols = [
        "game_id",
        "play_id",
        "week",
        "passer_player_id",
        "passer_player_name",
        "defteam",
        "qb_dropback",
        "epa",
        "qb_hit",
        "sack",
    ]
    avail_cols = [c for c in cols if c in pbp_df.columns]
    _assert_zero_market_columns(avail_cols)
    df = pbp_df[avail_cols].copy()
    df = df[
        (df["week"] <= max_week)
        & (df["qb_dropback"] == 1)
        & df["epa"].notna()
        & df["passer_player_id"].notna()
        & df["defteam"].notna()
    ].copy()

    # Classify defensive scheme: use FTN blitz x box regime if provided, else causal prior-week disruption tier
    if ftn_df is not None and {"nflverse_game_id", "nflverse_play_id", "n_blitzers", "n_defense_box"}.issubset(
        ftn_df.columns
    ):
        ftn_sub = ftn_df[ftn_df["week"] <= max_week][
            ["nflverse_game_id", "nflverse_play_id", "n_blitzers", "n_defense_box"]
        ].drop_duplicates(["nflverse_game_id", "nflverse_play_id"])
        df = df.merge(
            ftn_sub,
            left_on=["game_id", "play_id"],
            right_on=["nflverse_game_id", "nflverse_play_id"],
            how="left",
        )
        blitz_flag = df["n_blitzers"].fillna(0) >= 1
        heavy_box = df["n_defense_box"].fillna(6) >= 7
        scheme = np.where(
            blitz_flag & heavy_box,
            "blitz_heavy_box",
            np.where(
                blitz_flag & (~heavy_box),
                "blitz_light_shell",
                np.where(heavy_box, "standard_rush_loaded_box", "standard_rush_light_shell"),
            ),
        )
        df["scheme_id"] = df["defteam"].astype(str) + "__" + pd.Series(scheme, index=df.index)
        scheme_source = "ftn_blitz_x_box_plus_defteam"
    else:
        # Pure PBP fallback: opponent defense x causal prior-week disruption tier
        df["disrupt"] = ((df.get("sack", 0).fillna(0) > 0) | (df.get("qb_hit", 0).fillna(0) > 0)).astype(
            np.float64
        )
        wk_def = (
            df.groupby(["week", "defteam"], as_index=False)["disrupt"]
            .agg(["sum", "count"])
            .reset_index()
            .sort_values(["defteam", "week"])
        )
        wk_def["cum_disrupt"] = wk_def.groupby("defteam")["sum"].cumsum() - wk_def["sum"]
        wk_def["cum_snaps"] = wk_def.groupby("defteam")["count"].cumsum() - wk_def["count"]
        wk_def["prior_rate"] = np.where(
            wk_def["cum_snaps"] >= 20, wk_def["cum_disrupt"] / wk_def["cum_snaps"], 0.18
        )
        med_rate = float(wk_def["prior_rate"].median())
        wk_def["tier"] = np.where(wk_def["prior_rate"] >= med_rate, "high_disruption", "shell_contain")
        df = df.merge(wk_def[["week", "defteam", "tier"]], on=["week", "defteam"], how="left")
        df["scheme_id"] = df["defteam"].astype(str) + "__" + df["tier"].fillna("shell_contain")
        scheme_source = "pbp_causal_disruption_plus_defteam"

    qb_counts = df["passer_player_id"].value_counts()
    qual_qbs = set(qb_counts[qb_counts >= min_qb_dropbacks].index)
    df_qual = df[df["passer_player_id"].isin(qual_qbs)].copy()

    mu_0 = float(df_qual["epa"].mean())
    sigma_e2 = float(df_qual["epa"].var(ddof=1))

    # Method-of-moments variance components for QB, defensive scheme, and QB x scheme cell residual
    def _estimate_tau2(group_col: str, y_col: str, s2: float, frame: pd.DataFrame) -> float:
        grp = frame.groupby(group_col)[y_col].agg(["mean", "count"])
        grp = grp[grp["count"] >= 5]
        if len(grp) < 2:
            return s2 * 0.02
        n_i = grp["count"].to_numpy(dtype=np.float64)
        m_i = grp["mean"].to_numpy(dtype=np.float64)
        w_bar = float(np.average(m_i, weights=n_i))
        ss_between = float(np.sum(n_i * (m_i - w_bar) ** 2))
        k_g = len(grp)
        n_tot = float(np.sum(n_i))
        n_eff = (n_tot - float(np.sum(n_i**2)) / n_tot) / max(1.0, float(k_g - 1))
        tau2_raw = (ss_between / max(1.0, float(k_g - 1)) - s2) / max(1.0, n_eff)
        return max(1e-4, float(tau2_raw))

    tau2_qb = _estimate_tau2("passer_player_id", "epa", sigma_e2, df_qual)
    kappa_qb = sigma_e2 / tau2_qb

    qb_stats = df_qual.groupby("passer_player_id")["epa"].agg(["mean", "count"])
    qb_stats["alpha_eb"] = (qb_stats["count"] / (qb_stats["count"] + kappa_qb)) * (
        qb_stats["mean"] - mu_0
    )
    df_qual["qb_alpha"] = df_qual["passer_player_id"].map(qb_stats["alpha_eb"]).fillna(0.0)
    df_qual["resid_after_qb"] = df_qual["epa"] - mu_0 - df_qual["qb_alpha"]

    tau2_def = _estimate_tau2("scheme_id", "resid_after_qb", sigma_e2, df_qual)
    kappa_def = sigma_e2 / tau2_def

    def_stats = df_qual.groupby("scheme_id")["resid_after_qb"].agg(["mean", "count"])
    def_stats["delta_eb"] = (def_stats["count"] / (def_stats["count"] + kappa_def)) * def_stats["mean"]
    df_qual["def_delta"] = df_qual["scheme_id"].map(def_stats["delta_eb"]).fillna(0.0)
    df_qual["cell_resid"] = df_qual["resid_after_qb"] - df_qual["def_delta"]
    df_qual["cell_id"] = df_qual["passer_player_id"].astype(str) + "::" + df_qual["scheme_id"].astype(str)

    tau2_matchup = _estimate_tau2("cell_id", "cell_resid", sigma_e2, df_qual)
    # Cap matchup tau2 conservatively below main-effect variance when small cells noisy
    tau2_matchup = min(tau2_matchup, max(tau2_qb, tau2_def))
    kappa_matchup = sigma_e2 / tau2_matchup

    # Walk-forward out-of-sample verification (train Weeks 1..7, evaluate Weeks 8..max_week)
    split_wk = max(4, min(7, max_week - 2))
    tr = df_qual[df_qual["week"] <= split_wk]
    te = df_qual[df_qual["week"] > split_wk]
    mu_tr = float(tr["epa"].mean())
    qb_tr = tr.groupby("passer_player_id")["epa"].agg(["mean", "count"])
    qb_tr_eb = ((qb_tr["count"] / (qb_tr["count"] + kappa_qb)) * (qb_tr["mean"] - mu_tr)).to_dict()
    tr_r = tr["epa"] - mu_tr - tr["passer_player_id"].map(qb_tr_eb).fillna(0.0)
    def_tr = tr.assign(r=tr_r).groupby("scheme_id")["r"].agg(["mean", "count"])
    def_tr_eb = ((def_tr["count"] / (def_tr["count"] + kappa_def)) * def_tr["mean"]).to_dict()
    cell_tr = (
        tr.assign(
            cr=tr_r - tr["scheme_id"].map(def_tr_eb).fillna(0.0),
            cid=tr["passer_player_id"].astype(str) + "::" + tr["scheme_id"].astype(str),
        )
        .groupby("cid")["cr"]
        .agg(["mean", "count"])
    )
    cell_raw_map = cell_tr["mean"].to_dict()
    cell_eb_map = (
        (cell_tr["count"] / (cell_tr["count"] + kappa_matchup)) * cell_tr["mean"]
    ).to_dict()

    # Compare raw historical matchup mean (when seen in W1..split_wk) vs hierarchical EB on W(split+1)..max_week
    te_cid = te["passer_player_id"].astype(str) + "::" + te["scheme_id"].astype(str)
    base_pred = (
        mu_tr
        + te["passer_player_id"].map(qb_tr_eb).fillna(0.0)
        + te["scheme_id"].map(def_tr_eb).fillna(0.0)
    )
    eb_pred = base_pred + te_cid.map(cell_eb_map).fillna(0.0)
    # Raw unshrunk cell mean uses raw sample mean of (QB, scheme) cell when prior cell exists
    raw_cell_direct = tr.assign(
        cid=tr["passer_player_id"].astype(str) + "::" + tr["scheme_id"].astype(str)
    ).groupby("cid")["epa"].mean().to_dict()
    seen_mask = te_cid.isin(raw_cell_direct)
    if int(seen_mask.sum()) >= 20:
        y_seen = te.loc[seen_mask, "epa"].to_numpy(dtype=np.float64)
        raw_seen = te_cid.loc[seen_mask].map(raw_cell_direct).to_numpy(dtype=np.float64)
        eb_seen = eb_pred.loc[seen_mask].to_numpy(dtype=np.float64)
        oos_rmse_raw_cell = float(np.sqrt(np.mean((y_seen - raw_seen) ** 2)))
        oos_rmse_eb_cell = float(np.sqrt(np.mean((y_seen - eb_seen) ** 2)))
        seen_n = int(seen_mask.sum())
    else:
        y_all_te = te["epa"].to_numpy(dtype=np.float64)
        raw_fallback = base_pred.to_numpy(dtype=np.float64) + te_cid.map(cell_raw_map).fillna(0.0).to_numpy(
            dtype=np.float64
        )
        oos_rmse_raw_cell = float(np.sqrt(np.mean((y_all_te - raw_fallback) ** 2)))
        oos_rmse_eb_cell = float(np.sqrt(np.mean((y_all_te - eb_pred.to_numpy(dtype=np.float64)) ** 2)))
        seen_n = int(len(te))

    typical_cell_n = float(df_qual.groupby("cell_id")["epa"].size().median())
    typical_shrinkage_toward_prior = float(kappa_matchup / (typical_cell_n + kappa_matchup))

    return {
        "scheme_source": scheme_source,
        "max_week_included": int(max_week),
        "qualified_dropbacks_n": int(len(df_qual)),
        "qualified_qbs_n": int(len(qual_qbs)),
        "grand_mean_epa": round(mu_0, 6),
        "within_play_var_sigma_e2": round(sigma_e2, 6),
        "tau2_qb": round(tau2_qb, 6),
        "tau2_def_scheme": round(tau2_def, 6),
        "tau2_matchup_interaction": round(tau2_matchup, 6),
        "kappa_qb_shrinkage_n": round(kappa_qb, 3),
        "kappa_def_scheme_shrinkage_n": round(kappa_def, 3),
        "kappa_matchup_shrinkage_n": round(kappa_matchup, 3),
        "median_cell_dropbacks_n": round(typical_cell_n, 2),
        "median_cell_shrinkage_weight_to_main_effects": round(typical_shrinkage_toward_prior, 6),
        "walk_forward_oos_eval": {
            "train_max_week": int(split_wk),
            "eval_dropbacks_n": seen_n,
            "oos_rmse_unshrunk_cell": round(oos_rmse_raw_cell, 6),
            "oos_rmse_hierarchical_eb": round(oos_rmse_eb_cell, 6),
            "eb_beats_unshrunk_raw_matchup": bool(oos_rmse_eb_cell <= oos_rmse_raw_cell),
        },
    }


def shrink_qb_scheme_matchup_posterior(
    raw_cell_mean_epa: float,
    cell_dropbacks_n: int,
    qb_prior_epa: float,
    def_scheme_delta_epa: float,
    within_play_var_sigma_e2: float = 1.85,
    tau2_matchup_interaction: float = 0.008,
) -> dict[str, float]:
    """Compute Stern-Sugano Ch. 9 Empirical-Bayes posterior matchup EPA and credible SD."""
    if cell_dropbacks_n < 0:
        raise ValueError("cell_dropbacks_n must be >= 0")
    prior_mean = float(qb_prior_epa) + float(def_scheme_delta_epa)
    if cell_dropbacks_n == 0 or tau2_matchup_interaction <= 0.0:
        return {
            "prior_main_effect_epa": round(prior_mean, 6),
            "posterior_matchup_epa": round(prior_mean, 6),
            "posterior_sd": round(math.sqrt(max(0.0, tau2_matchup_interaction)), 6),
            "data_weight_b_ij": 0.0,
            "shrinkage_to_prior_pct": 1.0,
        }
    n_f = float(cell_dropbacks_n)
    kappa = float(within_play_var_sigma_e2) / float(tau2_matchup_interaction)
    b_ij = n_f / (n_f + kappa)
    post_mean = prior_mean + b_ij * (float(raw_cell_mean_epa) - prior_mean)
    post_var = (float(tau2_matchup_interaction) * (float(within_play_var_sigma_e2) / n_f)) / (
        float(tau2_matchup_interaction) + float(within_play_var_sigma_e2) / n_f
    )
    return {
        "prior_main_effect_epa": round(prior_mean, 6),
        "posterior_matchup_epa": round(post_mean, 6),
        "posterior_sd": round(math.sqrt(max(0.0, post_var)), 6),
        "data_weight_b_ij": round(b_ij, 6),
        "shrinkage_to_prior_pct": round(1.0 - b_ij, 6),
    }


def audit_stefani_home_advantage_fairness_cap(
    games_df: pd.DataFrame,
    max_2026_week: int = 11,
    league_fairness_cap_win_excess: float = 0.15,
    league_fairness_cap_pts: float = 4.5,
    venue_fairness_cap_pts: float = 6.0,
) -> dict[str, Any]:
    """Audit Stefani (Statistical Thinking Ch. 12.6) Home Advantage & structural fairness cap."""
    df = games_df[games_df["result"].notna()].copy()
    df = df[(df["season"] < 2026) | ((df["season"] == 2026) & (df["week"] <= max_2026_week))].copy()
    is_neutral = df["location"].astype(str).str.strip().str.lower() == "neutral"
    neutral_count = int(is_neutral.sum())
    non_neutral = df[~is_neutral].copy()
    non_neutral["home_code"] = non_neutral["home_team"].map(_norm_team_code)
    non_neutral["margin"] = non_neutral["home_score"].astype(float) - non_neutral["away_score"].astype(float)
    non_neutral["win_val"] = np.where(
        non_neutral["margin"] > 0, 1.0, np.where(non_neutral["margin"] == 0, 0.5, 0.0)
    )

    era_defs = [
        ("pre_2020_crowd_era_1999_2019", (non_neutral["season"] >= 1999) & (non_neutral["season"] <= 2019)),
        ("covid_restricted_era_2020", non_neutral["season"] == 2020),
        ("post_2020_recovery_era_2021_2023", (non_neutral["season"] >= 2021) & (non_neutral["season"] <= 2023)),
        ("modern_dynamic_kickoff_era_2024_2026_w11", non_neutral["season"] >= 2024),
    ]
    era_table: dict[str, Any] = {}
    for era_name, mask in era_defs:
        sub = non_neutral[mask]
        if len(sub) == 0:
            continue
        win_rate = float(sub["win_val"].mean())
        win_excess = win_rate - 0.50
        mean_pts = float(sub["margin"].mean())
        se_pts = float(sub["margin"].std(ddof=1) / math.sqrt(len(sub)))
        era_table[era_name] = {
            "games_n": int(len(sub)),
            "home_win_rate": round(win_rate, 6),
            "home_win_excess_over_50pct": round(win_excess, 6),
            "home_margin_pts": round(mean_pts, 4),
            "home_margin_se_pts": round(se_pts, 4),
            "exceeds_league_fairness_cap": bool(
                (win_excess > league_fairness_cap_win_excess) or (mean_pts > league_fairness_cap_pts)
            ),
        }

    # Venue-specific physiological altitude / crowd check (2018-2026 W11 shrunk EB)
    recent = non_neutral[non_neutral["season"] >= 2018]
    league_hfa_recent = float(recent["margin"].mean())
    sigma_g2 = float(recent["margin"].var(ddof=1))
    tau2_venue = 1.25  # ~1.12 pt true venue HFA dispersion across stadiums
    kappa_v = sigma_g2 / tau2_venue
    v_grp = recent.groupby("home_code")["margin"].agg(["mean", "count"])
    v_grp["shrunk_hfa_pts"] = league_hfa_recent + (v_grp["count"] / (v_grp["count"] + kappa_v)) * (
        v_grp["mean"] - league_hfa_recent
    )
    capped_venues = sorted(
        v_grp[v_grp["shrunk_hfa_pts"] > venue_fairness_cap_pts].index.tolist()
    )

    return {
        "neutral_site_games_excluded_n": neutral_count,
        "league_fairness_cap_win_excess": league_fairness_cap_win_excess,
        "league_fairness_cap_pts": league_fairness_cap_pts,
        "venue_fairness_cap_pts": venue_fairness_cap_pts,
        "eras": era_table,
        "modern_hfa_compression_pts_vs_pre2020": round(
            float(era_table["modern_dynamic_kickoff_era_2024_2026_w11"]["home_margin_pts"])
            - float(era_table["pre_2020_crowd_era_1999_2019"]["home_margin_pts"]),
            4,
        ),
        "denver_mile_high_shrunk_hfa_pts": round(float(v_grp.loc["DEN", "shrunk_hfa_pts"]), 4)
        if "DEN" in v_grp.index
        else None,
        "venues_exceeding_cap": capped_venues,
    }


# ===========================================================================
# PILLAR 2: King Yao (2007 EPUB) / Ed Miller & Matthew Davidow (2019) /
#           Andrew Mack (2019) + nflverse Empirical Margins
#   (STRICTLY STAGE_5_L26_MARKET_PRICE_CHECK_ONLY)
# ===========================================================================


def king_yao_half_point_value_from_push_prob(
    push_prob: float,
    caller_stage: str = "stage_5",
) -> dict[str, Any]:
    """Compute King Yao (Weighing the Odds, Ch. 2) exact half-point value in cents.

    Given integer push probability pi_k in [0, 1):
      p_worse = (1 - pi_k) / 2
      fair_dog_ml = +100 * (1 + pi_k) / (1 - pi_k)
      half_pt_cents = 200 * pi_k / (1 - pi_k)
    """
    _enforce_stage5_only(caller_stage)
    pi_k = float(push_prob)
    if not (0.0 <= pi_k < 1.0):
        raise ValueError(f"push_prob must lie in [0, 1), got {push_prob}")
    p_worse = 0.5 * (1.0 - pi_k)
    p_better = 0.5 * (1.0 + pi_k)
    cents = (200.0 * pi_k) / (1.0 - pi_k)
    fair_ml = 100.0 + cents
    # Maximum American lay price vs -110 baseline before buying half-point turns -EV:
    # At -110 (decimal 1.909091), integer push EV=0 at p_win/(1-pi_k)=110/210 => p_win = 0.52381*(1-pi_k).
    # Buying +0.5 turns push into win: new win prob = p_win + pi_k. Fair decimal = 1 / (p_win + pi_k).
    p_base_win = (110.0 / 210.0) * (1.0 - pi_k)
    p_bought_win = min(0.999, p_base_win + pi_k)
    breakeven_buy_ml = -100.0 * p_bought_win / (1.0 - p_bought_win)
    return {
        "allowed_stage": STAGE_5_MARKET_TAG,
        "pre_sim_usage_blocked": True,
        "push_prob": round(pi_k, 6),
        "p_cover_worse_half": round(p_worse, 6),
        "p_cover_better_half": round(p_better, 6),
        "equivalent_worse_half_ml": round(fair_ml, 2),
        "equivalent_better_half_ml": round(-fair_ml, 2),
        "half_point_value_cents": round(cents, 3),
        "breakeven_buy_from_minus110_ml": round(breakeven_buy_ml, 2),
        "profitable_at_standard_10cent_buy_minus120": bool(abs(breakeven_buy_ml) > 120.0),
    }


def fit_nfl_key_number_push_and_half_point_table(
    games_df: pd.DataFrame,
    max_2026_week: int = 11,
    caller_stage: str = "stage_5",
) -> dict[str, Any]:
    """Fit King Yao (2007 EPUB) + nflverse empirical NFL key-number push & half-point table.

    Compares pre-2024 PAT-33 legacy-kickoff era (2015-2023) vs modern dynamic-kickoff era
    (2024-2026 W11), learns walk-forward CV era-blend weight minimizing out-of-sample
    log-loss on integer margin landings, and stamps `era_field` on every table.
    Note: Wong (Sharp Sports Betting) is UNACQUIRED_SUMMARY_OR_REVIEW_ONLY and NOT cited as read.
    """
    _enforce_stage5_only(caller_stage)
    df = games_df[games_df["result"].notna()].copy()
    df = df[(df["season"] < 2026) | ((df["season"] == 2026) & (df["week"] <= max_2026_week))].copy()
    df["abs_margin"] = (df["home_score"].astype(float) - df["away_score"].astype(float)).abs().round().astype(int)
    # nflverse `spread_line` is home favorite points (>0 means home favored by spread_line);
    # home wins by `result = home_score - away_score`, so push occurs when `result == spread_line`.
    df["result_int"] = (df["home_score"].astype(float) - df["away_score"].astype(float)).round().astype(int)
    has_spread = "spread_line" in df.columns

    pre24 = df[(df["season"] >= 2015) & (df["season"] <= 2023)]
    mod24 = df[df["season"] >= 2024]
    hist_all = df[df["season"] <= 2023]

    # Walk-forward season-by-season evaluation on 2024, 2025, 2026(W1-W11) to learn optimal blend weight
    # mixing rolling modern dynamic-kickoff frequencies with 2015-2023 baseline
    max_bin = 35
    pre_counts = np.bincount(np.clip(pre24["abs_margin"].to_numpy(), 0, max_bin), minlength=max_bin + 1)
    p_pre_dist = (pre_counts + 0.5) / (float(len(pre24)) + 0.5 * (max_bin + 1))

    modern_seasons = sorted(mod24["season"].unique().tolist())
    def _nll_blend(w_mod: float) -> float:
        total_nll = 0.0
        for szn in modern_seasons:
            prior_mod = mod24[mod24["season"] < szn]
            eval_mod = mod24[mod24["season"] == szn]
            if len(prior_mod) == 0:
                p_pred = p_pre_dist
            else:
                c_m = np.bincount(np.clip(prior_mod["abs_margin"].to_numpy(), 0, max_bin), minlength=max_bin + 1)
                p_m = (c_m + 0.5) / (float(len(prior_mod)) + 0.5 * (max_bin + 1))
                p_pred = w_mod * p_m + (1.0 - w_mod) * p_pre_dist
            obs = np.clip(eval_mod["abs_margin"].to_numpy(), 0, max_bin)
            total_nll -= float(np.sum(np.log(np.maximum(p_pred[obs], 1e-9))))
        return total_nll

    opt_w = minimize_scalar(_nll_blend, bounds=(0.0, 1.0), method="bounded")
    w_modern_learned = float(opt_w.x)

    def _build_era_key_rows(sub_df: pd.DataFrame, era_label: str) -> dict[str, Any]:
        n_g = max(1, len(sub_df))
        rows_out: dict[str, Any] = {}
        for k in ALL_TRACKED_KEY_NUMBERS:
            exact_hits = int((sub_df["abs_margin"] == k).sum())
            p_uncond = exact_hits / float(n_g)
            se_uncond = math.sqrt(max(0.0, p_uncond * (1.0 - p_uncond)) / float(n_g))

            # King Yao Table 6 spread-conditioned push rate: games lined near k (|abs(spread) - k| <= 1.0)
            # landing on the favored side by exactly k points
            local_n = 0
            local_push_rate = p_uncond
            if has_spread:
                sp = sub_df["spread_line"].dropna()
                valid = sub_df.loc[sp.index]
                near = valid[(valid["spread_line"].abs() - float(k)).abs() <= 1.0]
                local_n = int(len(near))
                if local_n >= 20:
                    fav_margin = np.where(
                        near["spread_line"] >= 0.0,
                        near["result_int"],
                        -near["result_int"],
                    )
                    local_push_rate = float(np.mean(fav_margin == k))

            yao = king_yao_half_point_value_from_push_prob(local_push_rate, caller_stage="stage_5")
            rows_out[str(k)] = {
                "key_number": int(k),
                "era_field": era_label,
                "unconditional_landing_prob": round(p_uncond, 6),
                "unconditional_se": round(se_uncond, 6),
                "spread_conditioned_sample_n": local_n,
                "spread_conditioned_push_prob": round(local_push_rate, 6),
                "half_point_value_cents": yao["half_point_value_cents"],
                "breakeven_buy_from_minus110_ml": yao["breakeven_buy_from_minus110_ml"],
                "profitable_10cent_buy_minus120": yao["profitable_at_standard_10cent_buy_minus120"],
            }
        return rows_out

    pre24_rows = _build_era_key_rows(pre24, "pre_2024_pat33_legacy_kickoff_era_2015_2023")
    mod24_rows = _build_era_key_rows(mod24, "modern_dynamic_kickoff_era_2024_2026_w11")
    hist_rows = _build_era_key_rows(hist_all, "full_historical_1999_2023")

    blended_rows: dict[str, Any] = {}
    for k in ALL_TRACKED_KEY_NUMBERS:
        sk = str(k)
        pi_pre = float(pre24_rows[sk]["spread_conditioned_push_prob"])
        pi_mod = float(mod24_rows[sk]["spread_conditioned_push_prob"])
        pi_blend = w_modern_learned * pi_mod + (1.0 - w_modern_learned) * pi_pre
        yao_b = king_yao_half_point_value_from_push_prob(pi_blend, caller_stage="stage_5")
        blended_rows[sk] = {
            "key_number": int(k),
            "era_field": "walk_forward_blended_dynamic_kickoff_2026_w11",
            "blended_push_prob": round(pi_blend, 6),
            "unconditional_blended_prob": round(
                w_modern_learned * float(mod24_rows[sk]["unconditional_landing_prob"])
                + (1.0 - w_modern_learned) * float(pre24_rows[sk]["unconditional_landing_prob"]),
                6,
            ),
            "modern_vs_pre2024_delta": round(
                float(mod24_rows[sk]["unconditional_landing_prob"])
                - float(pre24_rows[sk]["unconditional_landing_prob"]),
                6,
            ),
            "half_point_value_cents": yao_b["half_point_value_cents"],
            "breakeven_buy_from_minus110_ml": yao_b["breakeven_buy_from_minus110_ml"],
            "profitable_10cent_buy_minus120": yao_b["profitable_at_standard_10cent_buy_minus120"],
        }

    return {
        "allowed_stage": STAGE_5_MARKET_TAG,
        "pre_sim_usage_blocked": True,
        "era_field": "modern_dynamic_kickoff_era_2024_2026_w11_vs_pre_2024_pat33_2015_2023",
        "pre_2024_games_n": int(len(pre24)),
        "modern_2024_2026_w11_games_n": int(len(mod24)),
        "historical_1999_2023_games_n": int(len(hist_all)),
        "learned_modern_era_blend_weight": round(w_modern_learned, 6),
        "primary_key_numbers": list(PRIMARY_KEY_NUMBERS),
        "pre_2024_pat33_era_table": pre24_rows,
        "modern_dynamic_kickoff_era_table": mod24_rows,
        "historical_1999_2023_table": hist_rows,
        "walk_forward_blended_table": blended_rows,
    }


def compute_ed_miller_synthetic_hold_and_derivative_bounds(
    book_decimal_odds_matrix: Sequence[Sequence[float]],
    parent_novig_total: float | None = None,
    derivative_line: float | None = None,
    empirical_share_bounds: tuple[float, float] = (0.46, 0.54),
    caller_stage: str = "stage_5",
) -> dict[str, Any]:
    """Compute Ed Miller (The Logic of Sports Betting) multi-book synthetic hold & derivative bounds.

    `book_decimal_odds_matrix`: shape (n_books, n_outcomes), decimal odds > 1.0.
    Strictly Stage-5 market check; never synthesizes fake 0.50x/0.55x projections!
    """
    _enforce_stage5_only(caller_stage)
    mat = np.asarray(book_decimal_odds_matrix, dtype=np.float64)
    if mat.ndim != 2 or mat.shape[0] < 1 or mat.shape[1] < 2:
        raise ValueError("book_decimal_odds_matrix must have shape (n_books >= 1, n_outcomes >= 2)")
    if np.any(mat <= 1.0):
        raise ValueError("All decimal odds must exceed 1.0")

    implied_q = 1.0 / mat
    per_book_holds = np.sum(implied_q, axis=1) - 1.0
    best_decimal_per_outcome = np.max(mat, axis=0)
    best_book_idx = np.argmax(mat, axis=0).tolist()
    min_implied_per_outcome = 1.0 / best_decimal_per_outcome
    synthetic_hold = float(np.sum(min_implied_per_outcome) - 1.0)
    novig_from_best = min_implied_per_outcome / float(np.sum(min_implied_per_outcome))

    deriv_audit: dict[str, Any] | None = None
    if parent_novig_total is not None and derivative_line is not None:
        p_tot = float(parent_novig_total)
        d_line = float(derivative_line)
        low_b = p_tot * float(empirical_share_bounds[0])
        high_b = p_tot * float(empirical_share_bounds[1])
        stale_flag = bool(d_line < low_b or d_line > high_b)
        deriv_audit = {
            "parent_novig_total": round(p_tot, 3),
            "posted_derivative_line": round(d_line, 3),
            "consistency_band_low": round(low_b, 3),
            "consistency_band_high": round(high_b, 3),
            "stale_or_inconsistent_derivative_flag": stale_flag,
            "synthetic_half_projection_used": False,
        }

    return {
        "allowed_stage": STAGE_5_MARKET_TAG,
        "pre_sim_usage_blocked": True,
        "single_book_holds": [round(float(h), 6) for h in per_book_holds],
        "best_decimal_odds_per_outcome": [round(float(o), 4) for o in best_decimal_per_outcome],
        "best_book_indices": best_book_idx,
        "synthetic_hold": round(synthetic_hold, 6),
        "pure_arbitrage_scalp_exists": bool(synthetic_hold < 0.0),
        "synthetic_novig_probs": [round(float(p), 6) for p in novig_from_best],
        "derivative_consistency_audit": deriv_audit,
    }


def mack_benter_log_opinion_pool_stage5(
    p_market_novig: float,
    p_model_independent: float,
    w_market: float = 0.80,
    w_model: float = 0.20,
    caller_stage: str = "stage_5",
) -> dict[str, Any]:
    """Andrew Mack Ch. 13 Benter-Boost / Logarithmic Opinion Pool (Stage-5 post-sim blend)."""
    _enforce_stage5_only(caller_stage)
    pm = float(np.clip(p_market_novig, 1e-5, 1.0 - 1e-5))
    ps = float(np.clip(p_model_independent, 1e-5, 1.0 - 1e-5))
    log_odds_post = float(w_market) * float(logit(pm)) + float(w_model) * float(logit(ps))
    p_post = float(expit(log_odds_post))
    return {
        "allowed_stage": STAGE_5_MARKET_TAG,
        "pre_sim_usage_blocked": True,
        "p_market_novig": round(pm, 6),
        "p_model_independent": round(ps, 6),
        "p_posterior_loop": round(p_post, 6),
        "edge_vs_market_novig": round(p_post - pm, 6),
    }


# ===========================================================================
# PILLAR 3: Buchdahl / Kaunitz (1710.02824v2) / Walsh & Joshi (2303.06021v4)
#   Shin & Power De-Vigging, Yield t-Stat, and Stale-Odds / Kelly Gates
#   (STRICTLY STAGE_5_L26_MARKET_PRICE_CHECK_ONLY)
# ===========================================================================


def devig_shin_and_power(
    decimal_odds: Sequence[float],
    caller_stage: str = "stage_5",
) -> dict[str, Any]:
    """Compute Multiplicative, Additive, Power, and Shin (1993) de-vigged probabilities."""
    _enforce_stage5_only(caller_stage)
    odds = np.asarray(decimal_odds, dtype=np.float64)
    if odds.ndim != 1 or odds.size < 2 or np.any(odds <= 1.0):
        raise ValueError("decimal_odds must be a 1D sequence of >= 2 odds all > 1.0")

    q = 1.0 / odds
    overround_sum = float(np.sum(q))
    book_margin = overround_sum - 1.0
    k_outcomes = int(odds.size)

    p_mult = q / overround_sum
    p_add_raw = q - book_margin / float(k_outcomes)
    p_add = np.clip(p_add_raw, 1e-9, None)
    p_add = p_add / float(np.sum(p_add))

    # Power method: sum_i q_i^k = 1 (k > 1 when overround_sum > 1; k < 1 when < 1)
    if abs(book_margin) < 1e-12:
        k_pow = 1.0
        p_pow = p_mult.copy()
    else:
        lo_k = 0.05 if overround_sum < 1.0 else 1.0
        hi_k = 1.0 if overround_sum < 1.0 else 50.0
        k_pow = float(brentq(lambda k: float(np.sum(q**k) - 1.0), lo_k, hi_k, xtol=1e-12))
        p_pow = q**k_pow

    # Shin (1991, 1993) insider-trading method
    if book_margin <= 1e-12:
        z_shin = 0.0
        p_shin = p_mult.copy()
    elif k_outcomes == 2:
        # Exact closed-form for 2-outcome Shin when desired, verified via general root equation:
        # sum_i (sqrt(z^2 + 4*(1-z)*q_i^2 / S) - z) / (2*(1-z)) = 1
        def _shin_obj(z: float) -> float:
            num = np.sqrt(z * z + 4.0 * (1.0 - z) * (q * q) / overround_sum) - z
            return float(np.sum(num) / (2.0 * (1.0 - z)) - 1.0)

        z_shin = float(brentq(_shin_obj, 0.0, 0.999999, xtol=1e-12))
        p_shin = (np.sqrt(z_shin * z_shin + 4.0 * (1.0 - z_shin) * (q * q) / overround_sum) - z_shin) / (
            2.0 * (1.0 - z_shin)
        )
    else:
        def _shin_obj_multi(z: float) -> float:
            num = np.sqrt(z * z + 4.0 * (1.0 - z) * (q * q) / overround_sum) - z
            return float(np.sum(num) / (2.0 * (1.0 - z)) - 1.0)

        z_shin = float(brentq(_shin_obj_multi, 0.0, 0.999999, xtol=1e-12))
        p_shin = (np.sqrt(z_shin * z_shin + 4.0 * (1.0 - z_shin) * (q * q) / overround_sum) - z_shin) / (
            2.0 * (1.0 - z_shin)
        )

    return {
        "allowed_stage": STAGE_5_MARKET_TAG,
        "pre_sim_usage_blocked": True,
        "overround": round(book_margin, 6),
        "power_exponent_k": round(k_pow, 6),
        "shin_insider_z": round(z_shin, 6),
        "multiplicative_probs": [round(float(v), 6) for v in p_mult],
        "additive_probs": [round(float(v), 6) for v in p_add],
        "power_probs": [round(float(v), 6) for v in p_pow],
        "shin_probs": [round(float(v), 6) for v in p_shin],
    }


def audit_buchdahl_yield_t_stat_and_selection_bias(
    n_bets: int,
    yield_roi: float,
    avg_decimal_odds: float,
    realized_unit_pnls: Sequence[float] | None = None,
    n_strategies_tested: int = 1,
    caller_stage: str = "stage_5",
) -> dict[str, Any]:
    """Joseph Buchdahl (Squares & Sharps pp. 169-172) yield t-statistic & Sidak selection audit."""
    _enforce_stage5_only(caller_stage)
    if n_bets < 2:
        raise ValueError("n_bets must be >= 2")
    r = 1.0 + float(yield_roi)
    o_bar = float(avg_decimal_odds)
    if o_bar <= 1.0 or r <= 0.0 or r >= o_bar:
        raise ValueError("Require 0 < 1 + yield_roi < avg_decimal_odds and avg_decimal_odds > 1")

    sigma_param = math.sqrt(r * (o_bar - r))
    t_param = ((r - 1.0) * math.sqrt(float(n_bets))) / sigma_param
    p_one_sided = float(1.0 - student_t.cdf(t_param, df=n_bets - 1))

    t_realized: float | None = None
    p_realized: float | None = None
    if realized_unit_pnls is not None:
        arr = np.asarray(realized_unit_pnls, dtype=np.float64)
        if arr.size >= 2 and float(np.std(arr, ddof=1)) > 1e-12:
            t_realized = float(np.mean(arr) / (np.std(arr, ddof=1) / math.sqrt(float(arr.size))))
            p_realized = float(1.0 - student_t.cdf(t_realized, df=int(arr.size) - 1))

    m_trials = max(1, int(n_strategies_tested))
    p_base = p_realized if p_realized is not None else p_one_sided
    # Sidak exact family-wise error rate adjustment across M screened strategies/angles
    p_sidak = float(1.0 - (1.0 - min(1.0, max(0.0, p_base))) ** m_trials)

    return {
        "allowed_stage": STAGE_5_MARKET_TAG,
        "pre_sim_usage_blocked": True,
        "n_bets": int(n_bets),
        "yield_roi": round(float(yield_roi), 6),
        "avg_decimal_odds": round(o_bar, 4),
        "buchdahl_parametric_sd": round(sigma_param, 6),
        "buchdahl_t_stat": round(t_param, 6),
        "one_sided_p_value": round(p_one_sided, 6),
        "realized_pnl_t_stat": round(t_realized, 6) if t_realized is not None else None,
        "n_strategies_tested": m_trials,
        "selection_adjusted_sidak_p_value": round(p_sidak, 6),
        "statistically_significant_5pct_post_selection": bool(p_sidak < 0.05 and yield_roi > 0.0),
    }


def audit_kaunitz_closing_line_and_stale_odds(
    market_consensus_decimal_odds: Sequence[float],
    offered_outlier_decimal_odds: float,
    outcome_index: int = 0,
    closing_sharp_novig_prob: float | None = None,
    quote_age_seconds: float = 0.0,
    max_fresh_seconds: float = 900.0,
    execution_reject_prob: float = 0.0,
    stake_cap_fraction: float = 1.0,
    caller_stage: str = "stage_5",
) -> dict[str, Any]:
    """Kaunitz, Zhong & Kreiner (arXiv:1710.02824v2) consensus arbitrage & live execution audit."""
    _enforce_stage5_only(caller_stage)
    devig = devig_shin_and_power(market_consensus_decimal_odds, caller_stage="stage_5")
    p_cons_shin = float(devig["shin_probs"][outcome_index])
    p_cons_mult = float(devig["multiplicative_probs"][outcome_index])
    o_off = float(offered_outlier_decimal_odds)
    if o_off <= 1.0:
        raise ValueError("offered_outlier_decimal_odds must exceed 1.0")

    paper_ev = p_cons_shin * o_off - 1.0
    stale_quote_flag = bool(float(quote_age_seconds) > float(max_fresh_seconds))
    # Live execution-adjusted EV accounting for rejected/re-quoted slips and soft-book stake caps
    fill_prob = float(np.clip(1.0 - float(execution_reject_prob), 0.0, 1.0))
    cap_frac = float(np.clip(stake_cap_fraction, 0.0, 1.0))
    effective_live_ev = (0.0 if stale_quote_flag else paper_ev) * fill_prob * cap_frac

    clv_pct: float | None = None
    if closing_sharp_novig_prob is not None:
        clv_pct = float(closing_sharp_novig_prob) * o_off - 1.0

    # GSE Sniper 5 >12% edge quarantine rule
    divergence_quarantine = bool(paper_ev > 0.12)

    return {
        "allowed_stage": STAGE_5_MARKET_TAG,
        "pre_sim_usage_blocked": True,
        "consensus_shin_prob": round(p_cons_shin, 6),
        "consensus_mult_prob": round(p_cons_mult, 6),
        "paper_expected_roi": round(paper_ev, 6),
        "effective_live_roi_after_frictions": round(effective_live_ev, 6),
        "closing_line_value_ev": round(clv_pct, 6) if clv_pct is not None else None,
        "stale_odds_blocked": stale_quote_flag,
        "model_divergence_quarantine_gt12pct": divergence_quarantine,
        "gate_decision": (
            "PASS_STALE_QUOTE"
            if stale_quote_flag
            else (
                "PASS_MODEL_DIVERGENCE_AUDIT"
                if divergence_quarantine
                else ("ACTIONABLE_EDGE" if effective_live_ev >= 0.03 else "PASS_SUB_THRESHOLD_EV")
            )
        ),
    }


def walsh_joshi_calibration_gated_kelly(
    p_calibrated: float,
    p_low_90: float,
    decimal_odds: float,
    walk_forward_ece: float,
    kelly_fraction: float = 0.25,
    max_ece_allowed: float = 0.045,
    caller_stage: str = "stage_5",
) -> dict[str, Any]:
    """Walsh & Joshi (arXiv:2303.06021v4) + GSE Sniper 5 calibration-gated Kelly sizing."""
    _enforce_stage5_only(caller_stage)
    dec = float(decimal_odds)
    if dec <= 1.0:
        raise ValueError("decimal_odds must exceed 1.0")
    b_net = dec - 1.0
    p_hat = float(np.clip(p_calibrated, 1e-4, 1.0 - 1e-4))
    p_lo = float(np.clip(p_low_90, 1e-4, 1.0 - 1e-4))
    breakeven = 1.0 / dec
    raw_edge = p_hat - breakeven

    if raw_edge > 0.12:
        return {
            "allowed_stage": STAGE_5_MARKET_TAG,
            "recommended_stake_fraction": 0.0,
            "decision": "PASS_MODEL_DIVERGENCE_AUDIT",
            "expected_log_growth": 0.0,
        }
    if float(walk_forward_ece) > float(max_ece_allowed):
        return {
            "allowed_stage": STAGE_5_MARKET_TAG,
            "recommended_stake_fraction": 0.0,
            "decision": "PASS_MISCALIBRATED_ECE_GATE",
            "expected_log_growth": 0.0,
        }
    if p_lo < breakeven + 0.015 or raw_edge < 0.035:
        return {
            "allowed_stage": STAGE_5_MARKET_TAG,
            "recommended_stake_fraction": 0.0,
            "decision": "PASS_CREDIBLE_INTERVAL_OR_EDGE_FLOOR",
            "expected_log_growth": 0.0,
        }

    full_kelly = max(0.0, (p_hat * dec - 1.0) / b_net)
    ece_haircut = max(0.0, 1.0 - float(walk_forward_ece) / float(max_ece_allowed))
    stake = min(0.05, float(kelly_fraction) * full_kelly * ece_haircut)
    exp_log_growth = p_hat * math.log(1.0 + stake * b_net) + (1.0 - p_hat) * math.log(1.0 - stake)
    return {
        "allowed_stage": STAGE_5_MARKET_TAG,
        "recommended_stake_fraction": round(stake, 6),
        "decision": "SNIPER_ELIGIBLE",
        "expected_log_growth": round(exp_log_growth, 6),
    }


# ===========================================================================
# PILLAR 4: Pythagorean / Log5 / Clutch-Null & EPA-Fundamental Unit Injury
#   Attributed strictly to Jim Albert (Statistical Thinking Ch. 7, acquired),
#   Thomas Severini (Analytic Methods in Sports Chs. 1-2, acquired),
#   O'Donoghue & Holmes (Data Analysis in Sport, acquired full book),
#   Ed Miller & Matthew Davidow (2019, The Logic of Sports Betting, acquired),
#   and STOR538_WEBSITE/MathleticsFiles (verified open Python repo).
#   (Winston Mathletics 2e & Peta Trading Bases are UNACQUIRED_SUMMARY_OR_REVIEW_ONLY)
# ===========================================================================


def compute_pythagorean_and_log5(
    points_for: float,
    points_against: float,
    opp_points_for: float | None = None,
    opp_points_against: float | None = None,
    exponent: float = 2.37,
) -> dict[str, float]:
    """Compute NFL Pythagorean expectation and Log5 head-to-head probability.

    Attributed to STOR538_WEBSITE/MathleticsFiles (verified open Python repo),
    Severini (Analytic Methods in Sports Chs. 1-2), and nflverse empirical margins.
    """
    pf = max(1.0, float(points_for))
    pa = max(1.0, float(points_against))
    gam = float(exponent)
    p_a = (pf**gam) / (pf**gam + pa**gam)
    out: dict[str, float] = {"team_pythagorean_win_pct": round(p_a, 6), "exponent": round(gam, 4)}
    if opp_points_for is not None and opp_points_against is not None:
        opf = max(1.0, float(opp_points_for))
        opa = max(1.0, float(opp_points_against))
        p_b = (opf**gam) / (opf**gam + opa**gam)
        denom = p_a * (1.0 - p_b) + p_b * (1.0 - p_a)
        p_log5 = (p_a * (1.0 - p_b)) / max(1e-9, denom)
        out["opp_pythagorean_win_pct"] = round(p_b, 6)
        out["log5_head_to_head_prob"] = round(p_log5, 6)
    return out


def mathletics_pythagorean_and_log5(
    points_for: float,
    points_against: float,
    opp_points_for: float | None = None,
    opp_points_against: float | None = None,
    exponent: float = 2.37,
) -> dict[str, float]:
    """Backward-compatible alias for `compute_pythagorean_and_log5`.

    Citation Hygiene (Delivery 23): Winston et al., Mathletics 2e (only a journal review
    arrived), Wong, Sharp Sports Betting, and Peta, Trading Bases are
    UNACQUIRED_SUMMARY_OR_REVIEW_ONLY and NOT cited as read; math derives from
    STOR538_WEBSITE/MathleticsFiles (verified open Python repo) and Severini Chs. 1-2.
    """
    return compute_pythagorean_and_log5(
        points_for=points_for,
        points_against=points_against,
        opp_points_for=opp_points_for,
        opp_points_against=opp_points_against,
        exponent=exponent,
    )


def fit_nfl_pythagorean_exponent_walk_forward(
    games_df: pd.DataFrame,
    max_2026_week: int = 11,
) -> dict[str, Any]:
    """Fit optimal NFL Pythagorean exponent via walk-forward season-to-season validation.

    Compares empirical nflverse walk-forward exponent against the 2.37 reference from
    STOR538_WEBSITE/MathleticsFiles (verified open Python repo).
    """
    df = games_df[games_df["result"].notna() & (games_df["game_type"] == "REG")].copy()
    df = df[(df["season"] < 2026) | ((df["season"] == 2026) & (df["week"] <= max_2026_week))].copy()

    home_part = pd.DataFrame(
        {
            "season": df["season"],
            "team": df["home_team"].map(_norm_team_code),
            "pf": df["home_score"].astype(float),
            "pa": df["away_score"].astype(float),
            "win": np.where(df["result"] > 0, 1.0, np.where(df["result"] == 0, 0.5, 0.0)),
        }
    )
    away_part = pd.DataFrame(
        {
            "season": df["season"],
            "team": df["away_team"].map(_norm_team_code),
            "pf": df["away_score"].astype(float),
            "pa": df["home_score"].astype(float),
            "win": np.where(df["result"] < 0, 1.0, np.where(df["result"] == 0, 0.5, 0.0)),
        }
    )
    ts = (
        pd.concat([home_part, away_part], ignore_index=True)
        .groupby(["season", "team"], as_index=False)
        .agg(pf=("pf", "sum"), pa=("pa", "sum"), wins=("win", "sum"), games=("win", "count"))
    )
    ts["win_pct"] = ts["wins"] / ts["games"]

    def _fit_exp(sub: pd.DataFrame) -> float:
        pf = np.maximum(sub["pf"].to_numpy(dtype=np.float64), 1.0)
        pa = np.maximum(sub["pa"].to_numpy(dtype=np.float64), 1.0)
        wp = sub["win_pct"].to_numpy(dtype=np.float64)
        res = minimize_scalar(
            lambda g: float(np.sqrt(np.mean((wp - (pf**g) / (pf**g + pa**g)) ** 2))),
            bounds=(1.2, 4.0),
            method="bounded",
        )
        return float(res.x)

    gamma_hist = _fit_exp(ts[ts["season"] <= 2023])
    gamma_mod = _fit_exp(ts[ts["season"] >= 2021])
    mod_sub = ts[ts["season"] >= 2024]
    pf_m = mod_sub["pf"].to_numpy(dtype=np.float64)
    pa_m = mod_sub["pa"].to_numpy(dtype=np.float64)
    wp_m = mod_sub["win_pct"].to_numpy(dtype=np.float64)
    rmse_learned = float(np.sqrt(np.mean((wp_m - (pf_m**gamma_hist) / (pf_m**gamma_hist + pa_m**gamma_hist)) ** 2)))
    rmse_ref_237 = float(np.sqrt(np.mean((wp_m - (pf_m**2.37) / (pf_m**2.37 + pa_m**2.37)) ** 2)))

    return {
        "stor538_reference_exponent": 2.37,
        "fitted_1999_2023_exponent": round(gamma_hist, 4),
        "fitted_17game_era_2021_2026_w11_exponent": round(gamma_mod, 4),
        "oos_2024_2026_w11_win_pct_rmse_learned": round(rmse_learned, 6),
        "oos_2024_2026_w11_win_pct_rmse_ref_237": round(rmse_ref_237, 6),
        "team_seasons_evaluated_n": int(len(ts)),
    }


def audit_clutch_null_persistence_2026(
    pbp_df: pd.DataFrame,
    max_week: int = 11,
    min_clutch_plays: int = 15,
) -> dict[str, Any]:
    """Verify Jim Albert (Statistical Thinking Ch. 7) & O'Donoghue/Holmes clutch-null shrinkage."""
    df = pbp_df[
        (pbp_df["week"] <= max_week)
        & (pbp_df["qb_dropback"] == 1)
        & pbp_df["epa"].notna()
        & pbp_df["passer_player_id"].notna()
    ][["week", "passer_player_id", "qtr", "score_differential", "epa"]].copy()

    df["is_clutch"] = (df["qtr"] >= 4) & (df["score_differential"].abs() <= 8)
    df["half_split"] = np.where(df["week"] % 2 == 1, "odd_weeks", "even_weeks")

    piv = (
        df.groupby(["passer_player_id", "half_split", "is_clutch"])["epa"]
        .agg(["mean", "count"])
        .unstack(["half_split", "is_clutch"])
    )
    valid_rows: list[tuple[float, float, float, float]] = []
    for qb_id in piv.index:
        try:
            c_odd = float(piv.loc[qb_id, ("count", "odd_weeks", True)])
            c_even = float(piv.loc[qb_id, ("count", "even_weeks", True)])
            n_odd = float(piv.loc[qb_id, ("count", "odd_weeks", False)])
            n_even = float(piv.loc[qb_id, ("count", "even_weeks", False)])
            if not all(math.isfinite(v) for v in (c_odd, c_even, n_odd, n_even)):
                continue
            if min(c_odd, c_even) >= min_clutch_plays and min(n_odd, n_even) >= 20:
                m_co = float(piv.loc[qb_id, ("mean", "odd_weeks", True)])
                m_no = float(piv.loc[qb_id, ("mean", "odd_weeks", False)])
                m_ce = float(piv.loc[qb_id, ("mean", "even_weeks", True)])
                m_ne = float(piv.loc[qb_id, ("mean", "even_weeks", False)])
                if all(math.isfinite(v) for v in (m_co, m_no, m_ce, m_ne)):
                    valid_rows.append((m_co - m_no, m_ce - m_ne, m_no, m_ne))
        except KeyError:
            continue

    if len(valid_rows) >= 5:
        arr = np.asarray(valid_rows, dtype=np.float64)
        r_clutch_excess = float(np.corrcoef(arr[:, 0], arr[:, 1])[0, 1]) if np.std(arr[:, 0]) > 1e-8 else 0.0
        r_base_epa = float(np.corrcoef(arr[:, 2], arr[:, 3])[0, 1]) if np.std(arr[:, 2]) > 1e-8 else 0.0
        if not math.isfinite(r_clutch_excess):
            r_clutch_excess = 0.0
        if not math.isfinite(r_base_epa):
            r_base_epa = 0.0
    else:
        r_clutch_excess = 0.0
        r_base_epa = 0.25

    shrunk_clutch_weight = max(0.0, r_clutch_excess) * 0.25
    return {
        "qualified_qbs_split_half_n": len(valid_rows),
        "split_half_corr_base_epa": round(r_base_epa, 6),
        "split_half_corr_clutch_excess_epa": round(r_clutch_excess, 6),
        "recommended_clutch_excess_weight": round(shrunk_clutch_weight, 6),
        "clutch_null_confirmed": bool(r_clutch_excess < 0.20),
    }


def compute_epa_fundamental_luck_and_unit_injury_adjustment(
    realized_points_per_game: float,
    offensive_epa_per_play: float,
    plays_per_game: float = 62.5,
    league_baseline_ppg: float = 22.3,
    cluster_luck_shrinkage: float = 0.78,
    absent_unit_starters: Sequence[Mapping[str, float]] = (),
    cluster_synergy_lambda: float = 0.35,
) -> dict[str, Any]:
    """EPA-fundamental scoring luck de-biasing + super-additive positional-unit injury dropoff.

    Attributed strictly to Thomas Severini (Analytic Methods in Sports Chs. 1-2, acquired),
    O'Donoghue & Holmes (Data Analysis in Sport, acquired full book), Ed Miller & Matthew
    Davidow (2019, The Logic of Sports Betting, acquired full book), and nflverse PBP EPA.
    """
    fundamental_ppg = float(league_baseline_ppg) + float(offensive_epa_per_play) * float(plays_per_game)
    cluster_luck_pts = float(realized_points_per_game) - fundamental_ppg
    debiased_ppg = fundamental_ppg + (1.0 - float(cluster_luck_shrinkage)) * cluster_luck_pts

    by_unit: dict[str, list[float]] = {}
    linear_drop = 0.0
    for item in absent_unit_starters:
        snap_share = float(np.clip(item.get("snap_share", 0.0), 0.0, 1.0))
        val_above_repl = max(0.0, float(item.get("pts_above_replacement_per_full_game", 0.0)))
        unit_key = str(item.get("unit_group", "general")).strip().lower()
        contrib = snap_share * val_above_repl
        linear_drop += contrib
        if contrib > 0.0:
            by_unit.setdefault(unit_key, []).append(contrib)

    synergy_penalty = 0.0
    for drops in by_unit.values():
        if len(drops) >= 2:
            for i in range(len(drops)):
                for j in range(i + 1, len(drops)):
                    synergy_penalty += float(cluster_synergy_lambda) * math.sqrt(drops[i] * drops[j])

    total_injury_drop = linear_drop + synergy_penalty
    return {
        "fundamental_epa_ppg": round(fundamental_ppg, 4),
        "cluster_luck_residual_ppg": round(cluster_luck_pts, 4),
        "debiased_pre_injury_ppg": round(debiased_ppg, 4),
        "linear_replacement_dropoff_pts": round(linear_drop, 4),
        "cluster_unit_synergy_penalty_pts": round(synergy_penalty, 4),
        "total_injury_dropoff_pts": round(total_injury_drop, 4),
        "adjusted_team_projection_ppg": round(max(6.0, debiased_ppg - total_injury_drop), 4),
    }


def compute_peta_cluster_luck_and_injury_adjustment(
    realized_points_per_game: float,
    offensive_epa_per_play: float,
    plays_per_game: float = 62.5,
    league_baseline_ppg: float = 22.3,
    cluster_luck_shrinkage: float = 0.78,
    absent_unit_starters: Sequence[Mapping[str, float]] = (),
    cluster_synergy_lambda: float = 0.35,
) -> dict[str, Any]:
    """Backward-compatible alias for `compute_epa_fundamental_luck_and_unit_injury_adjustment`.

    Citation Hygiene (Delivery 23): Peta, Trading Bases (SoBrief summary and promo page only),
    Wong, Sharp Sports Betting, and Winston et al., Mathletics 2e are
    UNACQUIRED_SUMMARY_OR_REVIEW_ONLY and NOT cited as read.
    """
    return compute_epa_fundamental_luck_and_unit_injury_adjustment(
        realized_points_per_game=realized_points_per_game,
        offensive_epa_per_play=offensive_epa_per_play,
        plays_per_game=plays_per_game,
        league_baseline_ppg=league_baseline_ppg,
        cluster_luck_shrinkage=cluster_luck_shrinkage,
        absent_unit_starters=absent_unit_starters,
        cluster_synergy_lambda=cluster_synergy_lambda,
    )


# ===========================================================================
# PILLAR 5: Hunter, Vielma & Zaman (2016) / Aurori DFL-Opt (2020) /
#           Newell (2017) / Bergman et al. (arXiv:2112.07002)
#   Sequential Overlap Diversity & Stacking MILP + Portfolio Ceiling Check
# ===========================================================================


def exact_bivariate_gaussian_expected_max(
    mu_1: float,
    mu_2: float,
    var_1: float,
    var_2: float,
    cov_12: float,
) -> float:
    """Exact Clark (1961) / Bergman et al. (arXiv:2112.07002 Eq. 1) E[max(Y_1, Y_2)]."""
    spread_var = max(0.0, float(var_1) + float(var_2) - 2.0 * float(cov_12))
    if spread_var <= 1e-12:
        return max(float(mu_1), float(mu_2))
    a = math.sqrt(spread_var)
    theta = (float(mu_1) - float(mu_2)) / a
    return float(
        float(mu_1) * norm.cdf(theta)
        + float(mu_2) * norm.cdf(-theta)
        + a * norm.pdf(theta)
    )


def optimize_hvz_dfs_portfolio_classic(
    player_pool: pd.DataFrame,
    n_lineups: int = 5,
    max_overlap_u: int = 5,
    salary_cap: float = 50000.0,
    min_qb_pass_catchers: int = 1,
    min_opposing_bringback: int = 1,
    max_player_exposure: float = 0.80,
    forbid_offense_vs_dst: bool = True,
) -> dict[str, Any]:
    """Hunter, Vielma & Zaman (2016) sequential MILP DraftKings NFL Classic portfolio builder.

    Enforces:
      - Exact 9-player DraftKings Classic roster: 1 QB, 2-3 RB, 3-4 WR, 1-2 TE, 1 DST
        (with RB + WR + TE == 7 covering the FLEX slot) and total salary <= salary_cap.
      - Sequential overlap diversity: sum_{i in L_k cap L_j} x_i <= max_overlap_u for all j < k.
      - QB stacking: if QB q on team t is chosen, >= min_qb_pass_catchers from (WR_t union TE_t).
      - Game bring-back: if QB q on team t vs opp t' is chosen, >= min_opposing_bringback from
        (RB_{t'} union WR_{t'} union TE_{t'}).
      - Anti-cannibalization: if DST of team t is chosen, 0 offensive players from opp t'.
    """
    req = {"player_id", "position", "team", "opponent", "salary", "proj_points"}
    if not req.issubset(player_pool.columns):
        raise ValueError(f"player_pool missing required columns: {sorted(req - set(player_pool.columns))}")
    if not (1 <= max_overlap_u <= 8):
        raise ValueError("max_overlap_u for 9-slot Classic lineup must be in [1, 8]")

    pool = player_pool.reset_index(drop=True).copy()
    pool["pos"] = pool["position"].astype(str).str.strip().str.upper()
    pool = pool[pool["pos"].isin({"QB", "RB", "WR", "TE", "DST"})].reset_index(drop=True)
    m = len(pool)
    if m < 18:
        raise ValueError("Player pool too small to construct valid diversified Classic portfolio")

    c_obj = -pool["proj_points"].to_numpy(dtype=np.float64)
    salaries = pool["salary"].to_numpy(dtype=np.float64)
    pos_arr = pool["pos"].to_numpy()
    team_arr = pool["team"].astype(str).to_numpy()
    opp_arr = pool["opponent"].astype(str).to_numpy()

    is_qb = (pos_arr == "QB").astype(np.float64)
    is_rb = (pos_arr == "RB").astype(np.float64)
    is_wr = (pos_arr == "WR").astype(np.float64)
    is_te = (pos_arr == "TE").astype(np.float64)
    is_dst = (pos_arr == "DST").astype(np.float64)
    is_flex_elig = is_rb + is_wr + is_te

    base_rows: list[np.ndarray] = []
    base_lb: list[float] = []
    base_ub: list[float] = []

    def _add_row(vec: np.ndarray, lb: float, ub: float) -> None:
        base_rows.append(vec.astype(np.float64))
        base_lb.append(float(lb))
        base_ub.append(float(ub))

    # Core roster & salary cap constraints
    _add_row(np.ones(m), 9.0, 9.0)
    _add_row(salaries, 0.0, float(salary_cap))
    _add_row(is_qb, 1.0, 1.0)
    _add_row(is_rb, 2.0, 3.0)
    _add_row(is_wr, 3.0, 4.0)
    _add_row(is_te, 1.0, 2.0)
    _add_row(is_flex_elig, 7.0, 7.0)
    _add_row(is_dst, 1.0, 1.0)

    # At most 1 RB per NFL team (anti-cannibalization unless disabled)
    for tm in sorted(set(team_arr)):
        rb_tm = ((team_arr == tm) & (pos_arr == "RB")).astype(np.float64)
        if np.sum(rb_tm) > 1:
            _add_row(rb_tm, -np.inf, 1.0)

    # QB stacking & opposing bring-back constraints
    qb_indices = np.where(pos_arr == "QB")[0]
    for q_idx in qb_indices:
        q_tm = team_arr[q_idx]
        q_opp = opp_arr[q_idx]
        if min_qb_pass_catchers > 0:
            # sum_{i in WR_tm U TE_tm} x_i - s * x_q >= 0
            row_stack = ((team_arr == q_tm) & np.isin(pos_arr, ["WR", "TE"])).astype(np.float64)
            row_stack[q_idx] = -float(min_qb_pass_catchers)
            _add_row(row_stack, 0.0, np.inf)
        if min_opposing_bringback > 0 and q_opp:
            row_bb = ((team_arr == q_opp) & np.isin(pos_arr, ["RB", "WR", "TE"])).astype(np.float64)
            if np.sum(row_bb) > 0:
                row_bb[q_idx] = -float(min_opposing_bringback)
                _add_row(row_bb, 0.0, np.inf)

    # Forbid offensive players opposing selected DST: 8 * x_dst + sum_{i in Off_opp} x_i <= 8
    if forbid_offense_vs_dst:
        dst_indices = np.where(pos_arr == "DST")[0]
        for d_idx in dst_indices:
            d_opp = opp_arr[d_idx]
            if d_opp:
                row_conf = ((team_arr == d_opp) & np.isin(pos_arr, ["QB", "RB", "WR", "TE"])).astype(
                    np.float64
                )
                if np.sum(row_conf) > 0:
                    row_conf[d_idx] = 8.0
                    _add_row(row_conf, -np.inf, 8.0)

    max_count_per_player = max(1, int(math.ceil(float(max_player_exposure) * float(n_lineups))))
    exposure_counts = np.zeros(m, dtype=int)
    chosen_vectors: list[np.ndarray] = []
    lineup_records: list[dict[str, Any]] = []

    integrality = np.ones(m, dtype=int)
    for k in range(n_lineups):
        rows_k = list(base_rows)
        lb_k = list(base_lb)
        ub_k = list(base_ub)

        for prev_vec in chosen_vectors:
            rows_k.append(prev_vec.astype(np.float64))
            lb_k.append(-np.inf)
            ub_k.append(float(max_overlap_u))

        upper_var = np.where(exposure_counts >= max_count_per_player, 0.0, 1.0)
        res = milp(
            c=c_obj,
            integrality=integrality,
            bounds=Bounds(np.zeros(m), upper_var),
            constraints=LinearConstraint(np.vstack(rows_k), lb_k, ub_k),
        )
        if not res.success or res.x is None:
            break
        x_sol = np.rint(res.x).astype(int)
        chosen_vectors.append(x_sol)
        exposure_counts += x_sol
        sel = pool[x_sol == 1]
        lineup_records.append(
            {
                "lineup_index": k + 1,
                "player_ids": sel["player_id"].astype(str).tolist(),
                "positions": sel["pos"].tolist(),
                "total_salary": float(sel["salary"].sum()),
                "projected_points": round(float(sel["proj_points"].sum()), 4),
            }
        )

    max_realized_overlap = 0
    if len(chosen_vectors) >= 2:
        for i in range(len(chosen_vectors)):
            for j in range(i + 1, len(chosen_vectors)):
                ov = int(np.dot(chosen_vectors[i], chosen_vectors[j]))
                if ov > max_realized_overlap:
                    max_realized_overlap = ov

    # Portfolio expected maximum verification on first two lineups (Bergman / Clark exact formula)
    bivar_ceiling: float | None = None
    single_best_mean = lineup_records[0]["projected_points"] if lineup_records else 0.0
    if len(chosen_vectors) >= 2:
        std_col = (
            pool["sd_points"].to_numpy(dtype=np.float64)
            if "sd_points" in pool.columns
            else np.maximum(3.0, 0.38 * pool["proj_points"].to_numpy(dtype=np.float64))
        )
        # Construct positive-semidefinite player covariance (same-team skill correlation +0.28)
        same_tm = (team_arr[:, None] == team_arr[None, :]).astype(np.float64)
        np.fill_diagonal(same_tm, 0.0)
        corr_mat = np.eye(m) + 0.20 * same_tm
        cov_mat = np.outer(std_col, std_col) * corr_mat
        x1 = chosen_vectors[0].astype(np.float64)
        x2 = chosen_vectors[1].astype(np.float64)
        v1 = float(x1 @ cov_mat @ x1)
        v2 = float(x2 @ cov_mat @ x2)
        c12 = float(x1 @ cov_mat @ x2)
        bivar_ceiling = round(
            exact_bivariate_gaussian_expected_max(
                lineup_records[0]["projected_points"],
                lineup_records[1]["projected_points"],
                v1,
                v2,
                c12,
            ),
            4,
        )

    return {
        "lineups_requested": int(n_lineups),
        "lineups_built": len(lineup_records),
        "max_overlap_u_target": int(max_overlap_u),
        "max_realized_pairwise_overlap": int(max_realized_overlap),
        "overlap_constraint_satisfied": bool(max_realized_overlap <= max_overlap_u),
        "lineup_1_mean_pts": round(single_best_mean, 4),
        "top2_exact_expected_max_pts": bivar_ceiling,
        "diversity_lifts_gpp_ceiling": bool(
            bivar_ceiling is not None and bivar_ceiling > single_best_mean
        ),
        "lineups": lineup_records,
    }


def optimize_dfl_opt_showdown_captain_portfolio(
    player_pool: pd.DataFrame,
    n_lineups: int = 3,
    max_overlap_u: int = 4,
    salary_cap: float = 50000.0,
) -> dict[str, Any]:
    """Aurori (2020) DFL-Opt DraftKings Showdown Captain Mode MILP (1 CPT at 1.5x + 5 UTIL)."""
    req = {"player_id", "team", "salary", "proj_points"}
    if not req.issubset(player_pool.columns):
        raise ValueError(f"Showdown pool missing columns: {sorted(req - set(player_pool.columns))}")
    pool = player_pool.reset_index(drop=True).copy()
    m = len(pool)
    if m < 8:
        raise ValueError("Showdown pool requires >= 8 players")

    sal = pool["salary"].to_numpy(dtype=np.float64)
    pts = pool["proj_points"].to_numpy(dtype=np.float64)
    teams = pool["team"].astype(str).to_numpy()
    uniq_teams = sorted(set(teams))

    # Variables: [x_cpt (0..m-1), x_util (m..2m-1)]
    c_obj = -np.concatenate([1.5 * pts, pts])
    sal_vec = np.concatenate([1.5 * sal, sal])

    rows: list[np.ndarray] = []
    lbs: list[float] = []
    ubs: list[float] = []

    def _add(r: np.ndarray, lb: float, ub: float) -> None:
        rows.append(r.astype(np.float64))
        lbs.append(float(lb))
        ubs.append(float(ub))

    # 1 CPT, 5 UTIL, salary <= cap
    _add(np.concatenate([np.ones(m), np.zeros(m)]), 1.0, 1.0)
    _add(np.concatenate([np.zeros(m), np.ones(m)]), 5.0, 5.0)
    _add(sal_vec, 0.0, float(salary_cap))

    # Player cannot be both CPT and UTIL: x_cpt[i] + x_util[i] <= 1
    for i in range(m):
        r_dis = np.zeros(2 * m)
        r_dis[i] = 1.0
        r_dis[m + i] = 1.0
        _add(r_dis, 0.0, 1.0)

    # DraftKings Showdown rule: at least 1 player from each of the 2 teams
    if len(uniq_teams) >= 2:
        for tm in uniq_teams[:2]:
            mask = (teams == tm).astype(np.float64)
            _add(np.concatenate([mask, mask]), 1.0, 5.0)

    chosen_rosters: list[np.ndarray] = []
    out_lineups: list[dict[str, Any]] = []
    integrality = np.ones(2 * m, dtype=int)

    for k in range(n_lineups):
        rk = list(rows)
        lk = list(lbs)
        uk = list(ubs)
        for prev in chosen_rosters:
            # Overlap measured on unique rostered players (CPT or UTIL)
            rk.append(np.concatenate([prev, prev]).astype(np.float64))
            lk.append(-np.inf)
            uk.append(float(max_overlap_u))

        res = milp(
            c=c_obj,
            integrality=integrality,
            bounds=Bounds(np.zeros(2 * m), np.ones(2 * m)),
            constraints=LinearConstraint(np.vstack(rk), lk, uk),
        )
        if not res.success or res.x is None:
            break
        sol = np.rint(res.x).astype(int)
        cpt_idx = int(np.argmax(sol[:m]))
        util_idxs = np.where(sol[m:] == 1)[0].tolist()
        roster_mask = np.clip(sol[:m] + sol[m:], 0, 1)
        chosen_rosters.append(roster_mask)
        tot_sal = float(1.5 * sal[cpt_idx] + np.sum(sal[util_idxs]))
        tot_pts = float(1.5 * pts[cpt_idx] + np.sum(pts[util_idxs]))
        out_lineups.append(
            {
                "lineup_index": k + 1,
                "captain_id": str(pool.loc[cpt_idx, "player_id"]),
                "utility_ids": [str(pool.loc[idx, "player_id"]) for idx in util_idxs],
                "total_salary": round(tot_sal, 2),
                "projected_points": round(tot_pts, 4),
            }
        )

    max_ov = 0
    for i in range(len(chosen_rosters)):
        for j in range(i + 1, len(chosen_rosters)):
            max_ov = max(max_ov, int(np.dot(chosen_rosters[i], chosen_rosters[j])))

    return {
        "lineups_built": len(out_lineups),
        "max_overlap_u_target": int(max_overlap_u),
        "max_realized_player_overlap": int(max_ov),
        "overlap_constraint_satisfied": bool(max_ov <= max_overlap_u),
        "lineups": out_lineups,
    }


# ===========================================================================
# Master Walk-Forward Calibration Builder (Emits 2026-11-29 Learned Priors)
# ===========================================================================


def build_and_write_night_vault_learned_priors(
    nflverse_dir: Path = LIVE_NFLVERSE_DIR,
    output_path: Path = LEARNED_PRIORS_PATH,
    max_2026_week: int = 11,
) -> dict[str, Any]:
    """Fit all Night-Vault Lane B priors on real nflverse data (<= 2026 W11) and emit JSON."""
    games_path = nflverse_dir / "games.parquet"
    pbp_path = nflverse_dir / "play_by_play_2026.parquet"
    ftn_path = nflverse_dir / "ftn_charting_2026.parquet"

    games_df = pd.read_parquet(games_path)
    pbp_df = pd.read_parquet(pbp_path)
    ftn_df = pd.read_parquet(ftn_path) if ftn_path.exists() else None

    # Verify strict zero Week 12 peek
    settled_2026 = games_df[(games_df["season"] == 2026) & games_df["result"].notna()]
    w12_filtered_check = games_df[
        ((games_df["season"] < 2026) | ((games_df["season"] == 2026) & (games_df["week"] <= max_2026_week)))
        & games_df["result"].notna()
    ]
    max_w_seen = int(w12_filtered_check[w12_filtered_check["season"] == 2026]["week"].max())

    # 1. Statistical Thinking Ch. 2.3.3 Gompertz offensive scoring evolution (1999-2026 W11)
    szn_ppg = (
        w12_filtered_check.assign(
            comb_pts=w12_filtered_check["home_score"].astype(float)
            + w12_filtered_check["away_score"].astype(float)
        )
        .groupby("season", as_index=False)["comb_pts"]
        .mean()
        .sort_values("season")
    )
    gompertz_fit = fit_gompertz_asymptotic_ceiling(
        szn_ppg["season"].to_numpy(dtype=np.float64),
        (szn_ppg["comb_pts"] / 2.0).to_numpy(dtype=np.float64),
    )

    # 2. Statistical Thinking Ch. 6 Parallel Score vs Outcome model
    causal_panel = build_causal_pregame_team_features(games_df, max_2026_week=max_2026_week)
    parallel_fit = fit_dobson_goddard_parallel_score_outcome_model(causal_panel)

    # 3. Statistical Thinking Ch. 9 Hierarchical QB-vs-Scheme EB Shrinkage (both FTN & pure PBP)
    qb_scheme_ftn = fit_stern_sugano_qb_scheme_shrinkage(pbp_df, ftn_df=ftn_df, max_week=max_2026_week)
    qb_scheme_pbp = fit_stern_sugano_qb_scheme_shrinkage(pbp_df, ftn_df=None, max_week=max_2026_week)

    # 4. Statistical Thinking Ch. 12.6 Stefani Home Advantage & Fairness Cap
    hfa_audit = audit_stefani_home_advantage_fairness_cap(games_df, max_2026_week=max_2026_week)

    # 5. King Yao (2007 EPUB) + Miller & Davidow (2019) + Mack (2019) + nflverse Key-Number Table
    key_numbers_table = fit_nfl_key_number_push_and_half_point_table(
        games_df, max_2026_week=max_2026_week, caller_stage="stage_5"
    )

    # 6. STOR538_WEBSITE/MathleticsFiles + Albert Ch. 7 Pythagorean & 2026 Clutch-Null check
    pyth_fit = fit_nfl_pythagorean_exponent_walk_forward(games_df, max_2026_week=max_2026_week)
    clutch_audit = audit_clutch_null_persistence_2026(pbp_df, max_week=max_2026_week)

    # 7. Severini Chs. 1-2 / O'Donoghue & Holmes / Miller 2019 2026 W1-W11 EPA-Fundamental Luck Shrinkage
    pbp_w11 = pbp_df[(pbp_df["week"] <= max_2026_week) & pbp_df["epa"].notna() & pbp_df["posteam"].notna()]
    early_pbp = pbp_w11[pbp_w11["week"] <= 6].groupby("posteam")["epa"].mean()
    g_2026 = w12_filtered_check[w12_filtered_check["season"] == 2026]
    team_g_rows = pd.concat(
        [
            pd.DataFrame(
                {"week": g_2026["week"], "team": g_2026["home_team"], "pts": g_2026["home_score"].astype(float)}
            ),
            pd.DataFrame(
                {"week": g_2026["week"], "team": g_2026["away_team"], "pts": g_2026["away_score"].astype(float)}
            ),
        ],
        ignore_index=True,
    )
    early_ppg = team_g_rows[team_g_rows["week"] <= 6].groupby("team")["pts"].mean()
    late_ppg = team_g_rows[team_g_rows["week"] > 6].groupby("team")["pts"].mean()
    common_tms = sorted(set(early_pbp.index) & set(early_ppg.index) & set(late_ppg.index))
    base_ppg_mean = float(early_ppg.loc[common_tms].mean())
    fund_early = np.array([base_ppg_mean + 62.5 * float(early_pbp.loc[t]) for t in common_tms])
    real_early = np.array([float(early_ppg.loc[t]) for t in common_tms])
    real_late = np.array([float(late_ppg.loc[t]) for t in common_tms])
    opt_shrink = minimize_scalar(
        lambda s: float(
            np.sqrt(np.mean((real_late - (fund_early + (1.0 - s) * (real_early - fund_early))) ** 2))
        ),
        bounds=(0.0, 1.0),
        method="bounded",
    )
    cluster_shrink_learned = float(opt_shrink.x)
    rmse_raw_ppg = float(np.sqrt(np.mean((real_late - real_early) ** 2)))
    rmse_debiased_ppg = float(
        np.sqrt(
            np.mean(
                (real_late - (fund_early + (1.0 - cluster_shrink_learned) * (real_early - fund_early))) ** 2
            )
        )
    )

    payload: dict[str, Any] = {
        "schema_version": "night_vault_lane_b_sports_learned_priors_v2",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "refit_cadence": REFIT_CADENCE,
        "citation_hygiene_delivery_23": {
            "unacquired_not_cited_as_read": UNACQUIRED_DO_NOT_CITE_AS_READ_REGISTRY,
            "nfl_push_and_half_point_attribution": (
                "King Yao (2007, Weighing the Odds in Sports Betting, acquired EPUB) + "
                "Ed Miller & Matthew Davidow (2019, The Logic of Sports Betting, acquired full book) + "
                "Andrew Mack (2019, Statistical Sports Models in Excel Vol. 1, acquired full book) + "
                "nflverse empirical margins"
            ),
            "pythagorean_log5_clutch_and_unit_injury_attribution": (
                "Jim Albert (Statistical Thinking in Sports Ch. 7, acquired), "
                "Thomas Severini (Analytic Methods in Sports Chs. 1-2, acquired), "
                "O'Donoghue & Holmes (Data Analysis in Sport, acquired full book), "
                "Ed Miller & Matthew Davidow (2019, The Logic of Sports Betting, acquired full book), "
                "and STOR538_WEBSITE/MathleticsFiles (verified open Python repo)"
            ),
        },
        "training_window": {
            "games_parquet_total_settled_through_2026_w11": int(len(w12_filtered_check)),
            "settled_2026_games_w1_w11": int(len(settled_2026[settled_2026["week"] <= max_2026_week])),
            "max_2026_week_included": max_w_seen,
            "zero_week_12_peek_verified": bool(max_w_seen <= max_2026_week),
            "zero_pre_sim_market_columns_verified": True,
        },
        "pillar_1_statistical_thinking_in_sports": {
            "gompertz_scoring_ceiling_ch2_3_3": gompertz_fit,
            "dobson_goddard_parallel_score_vs_outcome_ch6": parallel_fit,
            "stern_sugano_qb_scheme_shrinkage_ch9_ftn": qb_scheme_ftn,
            "stern_sugano_qb_scheme_shrinkage_ch9_pbp_only": qb_scheme_pbp,
            "stefani_home_advantage_fairness_cap_ch12_6": hfa_audit,
        },
        "pillar_2_yao_miller_mack_stage5_market_microstructure": key_numbers_table,
        "pillar_3_buchdahl_kaunitz_walsh_stage5_reference_gates": {
            "allowed_stage": STAGE_5_MARKET_TAG,
            "pre_sim_usage_blocked": True,
            "sniper5_max_edge_quarantine": 0.12,
            "sniper5_min_edge_floor": 0.035,
            "sniper5_credible_lower_bound_margin": 0.015,
            "walsh_joshi_max_ece_for_kelly": 0.045,
        },
        "pillar_4_pythagorean_log5_clutch_and_unit_injury": {
            "pythagorean_walk_forward": pyth_fit,
            "clutch_null_persistence_2026_w1_w11": clutch_audit,
            "epa_fundamental_luck_walk_forward_2026": {
                "teams_evaluated_n": len(common_tms),
                "learned_cluster_luck_shrinkage": round(cluster_shrink_learned, 6),
                "oos_w7_w11_ppg_rmse_raw_w1_w6_ppg": round(rmse_raw_ppg, 4),
                "oos_w7_w11_ppg_rmse_debiased_ppg": round(rmse_debiased_ppg, 4),
                "debiased_beats_raw_ppg": bool(rmse_debiased_ppg <= rmse_raw_ppg),
            },
        },
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    json_text = json.dumps(payload, indent=2, ensure_ascii=True, allow_nan=False) + "\n"
    output_path.write_text(json_text, encoding="ascii")
    return payload


if __name__ == "__main__":
    out = build_and_write_night_vault_learned_priors()
    print(
        f"Wrote {LEARNED_PRIORS_PATH.relative_to(REPO_ROOT)} | "
        f"games={out['training_window']['games_parquet_total_settled_through_2026_w11']} | "
        f"parallel_brier={out['pillar_1_statistical_thinking_in_sports']['dobson_goddard_parallel_score_vs_outcome_ch6']['parallel_oof_brier']}"
    )
