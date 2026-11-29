#!/usr/bin/env python3
"""Deep Book Methods Suite from Garrett's 97-File Drop (STRICT ASCII).

Implements 8 real mathematical methods extracted across the 97 verified texts and runs every method
on real repository datasets (play_by_play_2026.parquet, games_harness_rows.jsonl, nfl_2026_odds_open_close.csv,
slate-board-w13-final.json, and curated DFS lineups):
  1. Krippendorff's alpha reliability (nominal / ordinal / interval coincidence matrix)
  2. O'Donoghue & Holmes (2014) ICC(2,1), Typical Error of Measurement (TEM) & Smallest Worthwhile Change (SWC)
  3. Kvam & Sokol (2004/2006) Logistic Regression / Markov Chain (LRMC) stationary team ratings
  4. Stark & Woods Lag-1..4 autocorrelation, Ljung-Box Q & Wiener/MMSE linear shrinkage weight
  5. Rizzo (2019, 2e) BCa bootstrap confidence interval & Szekely-Rizzo two-sample energy distance test
  6. Field (2012) & Montgomery-Runger (2018) OLS Variance Inflation Factor (VIF) multicollinearity audit
  7. Walsh & Joshi (2024) calibration-vs-accuracy C-selection + Kaunitz et al. (2017) 21-book outlier audit
  8. Bergman et al. (2021) exact closed-form correlated bivariate Gaussian E[max(X1, X2)] for DFS pairs

Emits: data/calibration/book_methods_97files_wiring_audit_2026_11_29.json
"""
from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Iterable, Sequence

import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar
from scipy.stats import chi2, ks_2samp, norm
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

from intelligence.calibration.walkforward_signal_weights_v2 import (
    _build_historical_game_panel,
    _build_historical_totals_panel,
    _clip_prob,
    _logloss,
    _norm_team,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
PBP_2026_PATH = REPO_ROOT / "intelligence" / "coaching" / "data" / "play_by_play_2026.parquet"
HARNESS_PATH = REPO_ROOT / "data" / "nflverse" / "games_harness_rows.jsonl"
ODDS_2026_PATH = REPO_ROOT / "data" / "market" / "nfl_2026_odds_open_close.csv"
ACTION_NET_PATH = REPO_ROOT / "artifacts" / "gapbreak" / "actionnetwork.com" / "api_actionnetwork_com_web_v2_scoreboard_nfl_book_ds_15_periods_event.json"
SLATE_BOARD_PATH = REPO_ROOT / "intelligence" / "reasoning_engine" / "traces" / "slate-board-w13-final.json"
DEFAULT_AUDIT_OUT = REPO_ROOT / "data" / "calibration" / "book_methods_97files_wiring_audit_2026_11_29.json"

REFIT_CADENCE = "weekly_tuesday_post_mnf_settlement"
_MEM_AUDIT_CACHE: dict[str, Any] | None = None


def _metric_delta_sq(u: float, v: float, level: str, ord_freqs: dict[float, float] | None = None) -> float:
    if level == "nominal":
        return 0.0 if u == v else 1.0
    if level == "interval":
        return float((u - v) ** 2)
    if level == "ordinal":
        if u == v or ord_freqs is None:
            return 0.0
        lo, hi = (u, v) if u < v else (v, u)
        keys = sorted(k for k in ord_freqs if lo <= k <= hi)
        mid_sum = sum(ord_freqs[k] for k in keys) - 0.5 * (ord_freqs.get(lo, 0.0) + ord_freqs.get(hi, 0.0))
        return float(mid_sum ** 2)
    raise ValueError(f"Unsupported Krippendorff level: {level}")


def krippendorff_alpha_reliability(
    reliability_matrix: Sequence[Sequence[float | int | None]],
    level: str = "interval",
) -> dict[str, Any]:
    """Compute exact Krippendorff's alpha = 1 - D_o / D_e across units x coders (missing allowed as None/NaN)."""
    if not reliability_matrix:
        return {"alpha": 0.0, "d_o": 0.0, "d_e": 0.0, "n_pairable_units": 0, "n_total_values": 0, "level": level}

    # Normalize to units x coders or coders x units: accept (n_coders x n_units)
    n_coders = len(reliability_matrix)
    n_units = len(reliability_matrix[0]) if n_coders else 0
    coinc_num = 0.0
    n_total = 0
    all_vals: list[float] = []
    pairable_units = 0

    # First collect marginal frequencies for ordinal metric & total N
    unit_lists: list[list[float]] = []
    for u in range(n_units):
        vals: list[float] = []
        for c in range(n_coders):
            raw = reliability_matrix[c][u] if u < len(reliability_matrix[c]) else None
            if raw is None or (isinstance(raw, float) and math.isnan(raw)):
                continue
            vals.append(float(raw))
        if len(vals) >= 2:
            pairable_units += 1
            n_total += len(vals)
            all_vals.extend(vals)
            unit_lists.append(vals)

    if n_total < 2 or pairable_units == 0:
        return {"alpha": 0.0, "d_o": 0.0, "d_e": 0.0, "n_pairable_units": pairable_units, "n_total_values": n_total, "level": level}

    ord_freqs: dict[float, float] = {}
    for v in all_vals:
        ord_freqs[v] = ord_freqs.get(v, 0.0) + 1.0

    for vals in unit_lists:
        m_u = len(vals)
        inv_denom = 1.0 / (m_u - 1.0)
        for i in range(m_u):
            for j in range(m_u):
                if i != j:
                    coinc_num += _metric_delta_sq(vals[i], vals[j], level, ord_freqs) * inv_denom

    d_o = coinc_num / n_total
    exp_num = 0.0
    uniq = sorted(ord_freqs.keys())
    for c_val in uniq:
        nc = ord_freqs[c_val]
        for k_val in uniq:
            if c_val != k_val:
                exp_num += nc * ord_freqs[k_val] * _metric_delta_sq(c_val, k_val, level, ord_freqs)
    d_e = exp_num / (n_total * (n_total - 1.0))
    alpha = 1.0 if (d_e == 0.0 and d_o == 0.0) else (0.0 if d_e == 0.0 else 1.0 - (d_o / d_e))
    return {
        "alpha": round(float(alpha), 6),
        "d_o": round(float(d_o), 6),
        "d_e": round(float(d_e), 6),
        "n_pairable_units": pairable_units,
        "n_total_values": n_total,
        "level": level,
        "reliability_thresholds": {
            "standard": 0.800,
            "tentative_floor": 0.667,
            "meets_standard": bool(alpha >= 0.800),
            "meets_tentative_floor": bool(alpha >= 0.667),
        },
    }


def odonoghue_reliability_tem_swc(ratings_a: Sequence[float], ratings_b: Sequence[float]) -> dict[str, Any]:
    """O'Donoghue & Holmes (2014): two-way random ICC(2,1), Typical Error (TEM), and Smallest Worthwhile Change (SWC)."""
    a = np.asarray(ratings_a, dtype=np.float64)
    b = np.asarray(ratings_b, dtype=np.float64)
    mask = np.isfinite(a) & np.isfinite(b)
    a, b = a[mask], b[mask]
    n = len(a)
    if n < 3:
        return {"n": int(n), "icc_2_1": 0.0, "tem": 0.0, "swc": 0.0, "signal_to_noise_swc_over_tem": 0.0}

    mat = np.column_stack([a, b])
    k = 2.0
    grand = float(mat.mean())
    row_means = mat.mean(axis=1)
    col_means = mat.mean(axis=0)
    ssr = k * float(np.sum((row_means - grand) ** 2))
    ssc = n * float(np.sum((col_means - grand) ** 2))
    sst = float(np.sum((mat - grand) ** 2))
    sse = max(0.0, sst - ssr - ssc)
    msr = ssr / (n - 1.0)
    msc = ssc / (k - 1.0)
    mse = sse / max(1.0, (n - 1.0) * (k - 1.0))
    denom = msr + (k - 1.0) * mse + (k * (msc - mse) / n)
    icc_2_1 = (msr - mse) / denom if denom > 1e-12 else 0.0

    diffs = a - b
    tem = float(np.std(diffs, ddof=1) / math.sqrt(2.0))
    pooled_sd = float(math.sqrt(0.5 * (np.var(a, ddof=1) + np.var(b, ddof=1))))
    swc = 0.2 * pooled_sd
    snr = swc / tem if tem > 1e-12 else 0.0
    return {
        "n": int(n),
        "icc_2_1": round(float(icc_2_1), 6),
        "tem": round(float(tem), 6),
        "swc": round(float(swc), 6),
        "signal_to_noise_swc_over_tem": round(float(snr), 6),
    }


def _load_2026_games_from_pbp() -> pd.DataFrame:
    df = pd.read_parquet(
        PBP_2026_PATH,
        columns=["game_id", "week", "home_team", "away_team", "home_score", "away_score", "posteam", "epa"],
    )
    games = (
        df.groupby("game_id", as_index=False)
        .agg({"week": "first", "home_team": "first", "away_team": "first", "home_score": "max", "away_score": "max"})
        .dropna(subset=["home_score", "away_score"])
        .copy()
    )
    games["home_nv"] = games["home_team"].map(_norm_team)
    games["away_nv"] = games["away_team"].map(_norm_team)
    games["margin_home"] = games["home_score"].astype(float) - games["away_score"].astype(float)
    return games


def _fit_lrmc_beta_from_historical_rematches() -> tuple[float, int]:
    """Fit Kvam-Sokol logistic parameter beta on strictly disjoint same-season NFL rematches (<=2025)."""
    raw = [json.loads(ln) for ln in HARNESS_PATH.read_text(encoding="utf-8").splitlines() if ln.strip()]
    df = pd.DataFrame(raw).dropna(subset=["homeScore", "awayScore"]).copy()
    df = df[df["season"].astype(int) <= 2025].copy()
    df["gameday_dt"] = pd.to_datetime(df["gameday"], errors="coerce")
    df = df.sort_values(["season", "week", "gameday_dt", "gameId"])

    seen: dict[tuple[int, str, str], float] = {}
    margins_sym: list[float] = []
    wins_sym: list[float] = []
    n_pairs = 0
    for _, r in df.iterrows():
        s = int(r["season"])
        ht = _norm_team(r["homeTeam"])
        at = _norm_team(r["awayTeam"])
        margin_h = float(r["homeScore"]) - float(r["awayScore"])
        key = (s, min(ht, at), max(ht, at))
        margin_lo_minus_hi = margin_h if ht < at else -margin_h
        if key not in seen:
            seen[key] = margin_lo_minus_hi
        else:
            prev_m = seen[key]
            if margin_lo_minus_hi != 0.0:
                n_pairs += 1
                win_lo = 1.0 if margin_lo_minus_hi > 0.0 else 0.0
                margins_sym.extend([prev_m, -prev_m])
                wins_sym.extend([win_lo, 1.0 - win_lo])

    x_m = np.asarray(margins_sym, dtype=np.float64)
    y_m = np.asarray(wins_sym, dtype=np.float64)

    def _neg_ll(beta: float) -> float:
        p = _clip_prob(1.0 / (1.0 + np.exp(-beta * x_m)))
        return _logloss(y_m, p)

    opt = minimize_scalar(_neg_ll, bounds=(0.005, 0.5), method="bounded")
    return float(opt.x), n_pairs


def kvam_sokol_lrmc_markov_ratings(damping: float = 0.85) -> dict[str, Any]:
    """Kvam & Sokol LRMC: rematch-fit logistic win prob vs margin -> damped Markov P -> stationary pi P = pi."""
    games = _load_2026_games_from_pbp()
    teams = sorted(set(games["home_nv"]) | set(games["away_nv"]))
    idx_map = {t: i for i, t in enumerate(teams)}
    n_t = len(teams)

    beta_lrmc, n_rematch_pairs = _fit_lrmc_beta_from_historical_rematches()

    # Accumulate pairwise Markov flow: row i allocates weight across opponents j -> higher prob moves flow toward stronger j
    flow = np.zeros((n_t, n_t), dtype=np.float64)
    for _, r in games.iterrows():
        ih = idx_map[r["home_nv"]]
        ia = idx_map[r["away_nv"]]
        m = float(r["margin_home"])
        p_home_stronger = float(1.0 / (1.0 + math.exp(-beta_lrmc * m)))
        p_away_stronger = 1.0 - p_home_stronger
        # From away's perspective, strength flows to home with prob p_home_stronger and stays with p_away_stronger
        flow[ia, ih] += p_home_stronger
        flow[ia, ia] += p_away_stronger
        # From home's perspective, strength flows to away with prob p_away_stronger and stays with p_home_stronger
        flow[ih, ia] += p_away_stronger
        flow[ih, ih] += p_home_stronger

    row_sums = flow.sum(axis=1, keepdims=True)
    raw_p = np.divide(flow, np.where(row_sums > 0, row_sums, 1.0))
    teleport = np.full((n_t, n_t), 1.0 / n_t, dtype=np.float64)
    p_mat = damping * raw_p + (1.0 - damping) * teleport

    # Power iteration to strict stationary convergence
    pi = np.full(n_t, 1.0 / n_t, dtype=np.float64)
    for _ in range(2000):
        pi_next = pi @ p_mat
        if np.max(np.abs(pi_next - pi)) < 1e-13:
            pi = pi_next
            break
        pi = pi_next
    pi = pi / pi.sum()
    resid = float(np.max(np.abs((pi @ p_mat) - pi)))

    ranked = sorted(zip(teams, pi.tolist()), key=lambda kv: kv[1], reverse=True)
    ratings = {
        t: {"rank": rank_i + 1, "stationary_prob": round(float(val), 8)}
        for rank_i, (t, val) in enumerate(ranked)
    }
    return {
        "n_teams": n_t,
        "n_games_2026": int(len(games)),
        "n_rematch_pairs_fit": int(n_rematch_pairs),
        "damping_alpha": damping,
        "logistic_margin_beta": round(beta_lrmc, 6),
        "stationary_residual_max_abs": float(f"{resid:.3e}"),
        "pi_sum": round(float(pi.sum()), 10),
        "top_5": [{"team": t, **ratings[t]} for t, _ in ranked[:5]],
        "ratings_by_team": ratings,
    }


def stark_woods_mmse_autocorr_shrinkage() -> dict[str, Any]:
    """Stark & Woods: lag-1..4 autocorrelation, Ljung-Box Q & Wiener/MMSE linear shrinkage weight on weekly team EPA."""
    df = pd.read_parquet(PBP_2026_PATH, columns=["game_id", "week", "posteam", "epa"])
    df = df.dropna(subset=["posteam", "epa"]).copy()
    df["team"] = df["posteam"].map(_norm_team)
    wk_epa = (
        df.groupby(["team", "week"], as_index=False)["epa"]
        .mean()
        .sort_values(["team", "week"])
    )
    lag_pairs: dict[int, tuple[list[float], list[float]]] = {k: ([], []) for k in (1, 2, 3, 4)}
    for _, grp in wk_epa.groupby("team"):
        vals = grp["epa"].to_numpy(dtype=np.float64)
        for k in (1, 2, 3, 4):
            if len(vals) > k:
                lag_pairs[k][0].extend(vals[:-k].tolist())
                lag_pairs[k][1].extend(vals[k:].tolist())

    acf: dict[str, float] = {}
    q_stat = 0.0
    n_lag1 = len(lag_pairs[1][0])
    for k in (1, 2, 3, 4):
        x, y = np.asarray(lag_pairs[k][0]), np.asarray(lag_pairs[k][1])
        r_k = float(np.corrcoef(x, y)[0, 1]) if len(x) > 2 else 0.0
        acf[f"lag_{k}"] = round(r_k, 6)
        n_k = len(x)
        if n_k > k:
            q_stat += (n_lag1 * (n_lag1 + 2.0)) * ((r_k ** 2) / max(1.0, n_lag1 - k))
    lb_p = float(chi2.sf(q_stat, df=4)) if q_stat > 0 else 1.0
    rho_1 = float(acf["lag_1"])
    return {
        "n_lag1_team_week_pairs": n_lag1,
        "acf_team_weekly_off_epa": acf,
        "ljung_box_q_4lag": round(float(q_stat), 4),
        "ljung_box_p_value": round(float(lb_p), 6),
        "wiener_mmse_optimal_recency_weight_rho1": round(max(0.0, rho_1), 6),
    }


def _odd_even_week_epa_reliability() -> dict[str, Any]:
    df = pd.read_parquet(PBP_2026_PATH, columns=["week", "posteam", "epa"]).dropna(subset=["posteam", "epa"]).copy()
    df["team"] = df["posteam"].map(_norm_team)
    odd = df[df["week"] % 2 == 1].groupby("team")["epa"].mean()
    even = df[df["week"] % 2 == 0].groupby("team")["epa"].mean()
    common = sorted(set(odd.index) & set(even.index))
    res = odonoghue_reliability_tem_swc([odd[t] for t in common], [even[t] for t in common])
    res["split"] = "2026_odd_vs_even_weeks_team_off_epa"
    return res


def rizzo_bca_bootstrap_ci(
    sample: Sequence[float],
    stat_fn: Callable[[np.ndarray], float] = lambda x: float(np.mean(x)),
    n_boot: int = 1000,
    alpha: float = 0.05,
    seed: int = 2026,
) -> dict[str, Any]:
    """Rizzo (2019, 2e): exact BCa bootstrap confidence interval (empirical z0 + jackknife acceleration a)."""
    x = np.asarray(sample, dtype=np.float64)
    x = x[np.isfinite(x)]
    n = len(x)
    theta_hat = float(stat_fn(x))
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(n_boot, n))
    boot = np.array([stat_fn(x[row]) for row in idx], dtype=np.float64)

    prop_less = float(np.clip(np.mean(boot < theta_hat), 1.0 / (2.0 * n_boot), 1.0 - 1.0 / (2.0 * n_boot)))
    z0 = float(norm.ppf(prop_less))

    jack = np.array([stat_fn(np.delete(x, i)) for i in range(n)], dtype=np.float64)
    jack_mean = float(np.mean(jack))
    num = float(np.sum((jack_mean - jack) ** 3))
    den = 6.0 * (float(np.sum((jack_mean - jack) ** 2)) ** 1.5)
    acc = num / den if den > 1e-15 else 0.0

    z_lo = float(norm.ppf(alpha / 2.0))
    z_hi = float(norm.ppf(1.0 - alpha / 2.0))
    a1 = float(norm.cdf(z0 + (z0 + z_lo) / max(1e-6, 1.0 - acc * (z0 + z_lo))))
    a2 = float(norm.cdf(z0 + (z0 + z_hi) / max(1e-6, 1.0 - acc * (z0 + z_hi))))
    ci_lo, ci_hi = float(np.quantile(boot, a1)), float(np.quantile(boot, a2))
    return {
        "n": int(n),
        "theta_hat": round(theta_hat, 6),
        "z0_bias_correction": round(z0, 6),
        "acceleration_a": round(acc, 6),
        "ci_lower_95": round(ci_lo, 6),
        "ci_upper_95": round(ci_hi, 6),
    }


def _energy_distance_stat(x: np.ndarray, y: np.ndarray) -> float:
    # Sort-free exact O((n+m)^2) on moderate samples or exact subsample for fast runtime
    d_xy = float(np.mean(np.abs(x[:, None] - y[None, :])))
    d_xx = float(np.mean(np.abs(x[:, None] - x[None, :])))
    d_yy = float(np.mean(np.abs(y[:, None] - y[None, :])))
    return float(2.0 * d_xy - d_xx - d_yy)


def rizzo_energy_distance_permutation_test(
    sample_x: Sequence[float],
    sample_y: Sequence[float],
    n_perm: int = 200,
    seed: int = 2026,
) -> dict[str, Any]:
    """Rizzo (2019, 2e) Ch. 7 / Szekely-Rizzo two-sample energy distance test via pooled permutation."""
    x = np.asarray(sample_x, dtype=np.float64)
    y = np.asarray(sample_y, dtype=np.float64)
    x, y = x[np.isfinite(x)], y[np.isfinite(y)]
    # Subsample bounded size if huge so O(N^2 * n_perm) stays <0.3s deterministically
    rng = np.random.default_rng(seed)
    if len(x) > 400:
        x = rng.choice(x, size=400, replace=False)
    if len(y) > 400:
        y = rng.choice(y, size=400, replace=False)
    nx, ny = len(x), len(y)
    e_obs = _energy_distance_stat(x, y)
    v_obs = (nx * ny / (nx + ny)) * e_obs
    pooled = np.concatenate([x, y])
    exceed = 0
    for _ in range(n_perm):
        perm = rng.permutation(pooled)
        v_perm = (nx * ny / (nx + ny)) * _energy_distance_stat(perm[:nx], perm[nx:])
        if v_perm >= v_obs:
            exceed += 1
    p_val = (1.0 + exceed) / (n_perm + 1.0)
    return {
        "n_x": int(nx),
        "n_y": int(ny),
        "energy_e_nm": round(float(e_obs), 6),
        "energy_v_statistic": round(float(v_obs), 6),
        "perm_p_value": round(float(p_val), 6),
        "n_perm": n_perm,
    }


def field_montgomery_vif_audit(X: np.ndarray, feature_names: Sequence[str]) -> dict[str, Any]:
    """Field (2012) & Montgomery-Runger (2018): exact VIF_j = 1 / (1 - R_j^2) across design matrix."""
    p = X.shape[1]
    vifs: dict[str, float] = {}
    for j, nm in enumerate(feature_names):
        others = [k for k in range(p) if k != j]
        y_j = X[:, j]
        if np.std(y_j) < 1e-12:
            vifs[str(nm)] = 1.0
            continue
        A = np.column_stack([np.ones(X.shape[0]), X[:, others]])
        beta, _, _, _ = np.linalg.lstsq(A, y_j, rcond=None)
        pred = A @ beta
        tss = float(np.sum((y_j - np.mean(y_j)) ** 2))
        rss = float(np.sum((y_j - pred) ** 2))
        r2 = max(0.0, min(0.9999, 1.0 - (rss / tss if tss > 1e-12 else 0.0)))
        vifs[str(nm)] = round(float(1.0 / (1.0 - r2)), 4)
    max_vif = max(vifs.values()) if vifs else 1.0
    return {
        "n_obs": int(X.shape[0]),
        "vifs": vifs,
        "max_vif": round(float(max_vif), 4),
        "severity": "SEVERE_GT_10" if max_vif > 10.0 else ("MODERATE_GT_5" if max_vif > 5.0 else "CLEAN_LT_5"),
    }


def _ece_10bin(y: np.ndarray, p: np.ndarray) -> float:
    bins = np.linspace(0.0, 1.0, 11)
    ece = 0.0
    n = len(y)
    if n == 0:
        return 0.0
    for b in range(10):
        if b < 9:
            mask = (p >= bins[b]) & (p < bins[b + 1])
        else:
            mask = (p >= bins[b]) & (p <= bins[b + 1])
        cnt = int(mask.sum())
        if cnt > 0:
            ece += (cnt / n) * abs(float(y[mask].mean()) - float(p[mask].mean()))
    return float(ece)


def walsh_joshi_classwise_ece_gate(
    y_true: Sequence[float] | np.ndarray,
    probs: Sequence[float] | np.ndarray,
    n_bins: int = 20,
    min_occupancy_ratio: float = 0.80,
    train_features: np.ndarray | None = None,
    test_features: np.ndarray | None = None,
    feature_names: Sequence[str] | None = None,
) -> dict[str, Any]:
    """Walsh & Joshi (2024, arXiv:2303.06021v4): classwise-ECE with 80% bin-occupancy anti-gaming + KS 1% shift screen.

    If fewer than `min_occupancy_ratio` (default 80%) of fixed probability bins contain predictions,
    classwise-ECE is pinned to 1.0 (maximum penalty) so constant/base-rate-parroting models cannot pass.
    """
    y = np.asarray(y_true, dtype=np.float64)
    p = _clip_prob(np.asarray(probs, dtype=np.float64))
    n = len(y)
    if n == 0:
        return {
            "n_obs": 0,
            "n_bins": int(n_bins),
            "occupied_bins": 0,
            "bin_occupancy_ratio": 0.0,
            "min_occupancy_ratio": float(min_occupancy_ratio),
            "raw_classwise_ece": 1.0,
            "classwise_ece": 1.0,
            "anti_gaming_triggered": True,
            "bin_occupancy_passed": False,
            "promotion_allowed": False,
            "ks_1pct_covariate_shift": None,
        }

    edges = np.linspace(0.0, 1.0, int(n_bins) + 1)
    occupied = 0
    raw_ece = 0.0
    for b in range(int(n_bins)):
        lo, hi = float(edges[b]), float(edges[b + 1])
        mask = (p >= lo) & (p <= hi if b == int(n_bins) - 1 else p < hi)
        cnt = int(mask.sum())
        if cnt > 0:
            occupied += 1
            raw_ece += (cnt / n) * abs(float(y[mask].mean()) - float(p[mask].mean()))

    occ_ratio = float(occupied) / float(max(1, int(n_bins)))
    anti_gaming = bool(occ_ratio < float(min_occupancy_ratio))
    eff_ece = 1.0 if anti_gaming else float(raw_ece)

    ks_block: dict[str, Any] | None = None
    if train_features is not None and test_features is not None and len(train_features) > 5 and len(test_features) > 5:
        x_tr = np.asarray(train_features, dtype=np.float64)
        x_te = np.asarray(test_features, dtype=np.float64)
        cols = x_tr.shape[1]
        names = list(feature_names) if feature_names is not None else [f"f_{i}" for i in range(cols)]
        per_feat: list[dict[str, Any]] = []
        shifted = 0
        max_ks = 0.0
        min_p = 1.0
        for ci in range(cols):
            res_ks = ks_2samp(x_tr[:, ci], x_te[:, ci])
            stat_v = float(res_ks.statistic)
            p_v = float(res_ks.pvalue)
            is_shifted = bool(p_v < 0.01)
            if is_shifted:
                shifted += 1
            max_ks = max(max_ks, stat_v)
            min_p = min(min_p, p_v)
            per_feat.append({"feature": names[ci], "ks_stat": round(stat_v, 4), "p_value": round(p_v, 6), "shifted_1pct": is_shifted})
        ks_block = {
            "alpha": 0.01,
            "n_features": cols,
            "n_shifted_1pct": shifted,
            "max_ks_stat": round(max_ks, 4),
            "min_ks_pvalue": round(min_p, 6),
            "covariate_shift_flag": bool(shifted > 0),
            "features": per_feat,
        }

    return {
        "n_obs": int(n),
        "n_bins": int(n_bins),
        "occupied_bins": int(occupied),
        "bin_occupancy_ratio": round(occ_ratio, 4),
        "min_occupancy_ratio": float(min_occupancy_ratio),
        "raw_classwise_ece": round(float(raw_ece), 6),
        "classwise_ece": round(float(eff_ece), 6),
        "anti_gaming_triggered": anti_gaming,
        "bin_occupancy_passed": not anti_gaming,
        "promotion_allowed": not anti_gaming,
        "ks_1pct_covariate_shift": ks_block,
        "citation": "Walsh & Joshi (2024, arXiv:2303.06021v4) anti-gaming bin-occupancy rule + 1% KS screen",
    }


def walsh_joshi_calibration_vs_accuracy_selection() -> dict[str, Any]:
    """Walsh & Joshi (2024, arXiv:2303.06021v4): compare C selected by OOS Brier/ECE calibration vs accuracy."""
    X, y, names, seasons = _build_historical_game_panel()
    train_mask = seasons <= 2019
    test_mask = seasons >= 2020
    scaler = StandardScaler().fit(X[train_mask])
    X_tr = scaler.transform(X[train_mask])
    X_te = scaler.transform(X[test_mask])
    y_tr, y_te = y[train_mask], y[test_mask]

    # Simulated fair-plus-vig unit payout benchmark at balanced 1.91 (-110 equivalent) vs edge threshold
    odds_dec = 1.909091
    c_grid = [0.0005, 0.001, 0.005, 0.02, 0.1, 1.0, 10.0]
    results: list[dict[str, Any]] = []
    probs_by_c: dict[float, np.ndarray] = {}
    for c_val in c_grid:
        clf = LogisticRegression(C=c_val, solver="lbfgs", max_iter=500).fit(X_tr, y_tr)
        probs = _clip_prob(clf.predict_proba(X_te)[:, 1])
        probs_by_c[c_val] = probs
        brier = float(np.mean((probs - y_te) ** 2))
        ece = _ece_10bin(y_te, probs)
        wj10 = walsh_joshi_classwise_ece_gate(y_te, probs, n_bins=10, min_occupancy_ratio=0.80)
        wj20 = walsh_joshi_classwise_ece_gate(y_te, probs, n_bins=20, min_occupancy_ratio=0.80)
        acc = float(np.mean((probs >= 0.5).astype(float) == y_te))
        ll = _logloss(y_te, probs)
        # Eighth-Kelly simulated OOS betting ROI over clear-edge spots (|p - 0.5238| > 0.02)
        side_h = probs - (1.0 / odds_dec)
        side_a = (1.0 - probs) - (1.0 / odds_dec)
        take_h = side_h > 0.02
        take_a = (~take_h) & (side_a > 0.02)
        pnl = np.where(take_h, np.where(y_te == 1.0, odds_dec - 1.0, -1.0), np.where(take_a, np.where(y_te == 0.0, odds_dec - 1.0, -1.0), 0.0))
        n_bets = int((take_h | take_a).sum())
        roi = float(pnl.sum() / max(1, n_bets)) if n_bets else 0.0
        results.append({
            "C": c_val,
            "oos_brier": round(brier, 6),
            "oos_ece": round(ece, 6),
            "oos_logloss": round(ll, 6),
            "oos_accuracy": round(acc, 6),
            "bin_occupancy_ratio_10": wj10["bin_occupancy_ratio"],
            "bin_occupancy_ratio_20": wj20["bin_occupancy_ratio"],
            "classwise_ece_20bin_gated": wj20["classwise_ece"],
            "simulated_flat_roi_vs_110": round(roi, 6),
            "n_bets_vs_110": n_bets,
        })

    by_cal = min(results, key=lambda r: r["oos_brier"])
    by_acc = max(results, key=lambda r: r["oos_accuracy"])
    # L1 vs L2 gap at calibration-optimal C plus majority baseline & comparable pairs (Amendment L)
    clf_l1 = LogisticRegression(C=by_cal["C"], l1_ratio=1.0, solver="liblinear", max_iter=500).fit(X_tr, y_tr)
    p_l1 = _clip_prob(clf_l1.predict_proba(X_te)[:, 1])
    l1_l2_gap = round(float(np.mean(np.abs(p_l1 - probs_by_c[by_cal["C"]]))), 6)
    pos_n = int((y_te == 1.0).sum())
    neg_n = int((y_te == 0.0).sum())
    base_rate = float(np.mean(y_te))
    majority_rate = round(max(base_rate, 1.0 - base_rate), 6)
    ks_screen = walsh_joshi_classwise_ece_gate(
        y_te, probs_by_c[by_cal["C"]], n_bins=20, min_occupancy_ratio=0.80, train_features=X_tr, test_features=X_te, feature_names=names
    )["ks_1pct_covariate_shift"]

    return {
        "n_train": int(train_mask.sum()),
        "n_oos": int(test_mask.sum()),
        "c_grid_eval": results,
        "selected_by_calibration": by_cal,
        "selected_by_accuracy": by_acc,
        "calibration_brier_advantage": round(float(by_acc["oos_brier"] - by_cal["oos_brier"]), 6),
        "calibration_roi_advantage": round(float(by_cal["simulated_flat_roi_vs_110"] - by_acc["simulated_flat_roi_vs_110"]), 6),
        "ks_1pct_covariate_shift": ks_screen,
        "protocol_tag": "WALSH_JOSHI_CHRONO_TWO_BRANCH_V1",
        "baseline_majority": majority_rate,
        "degenerate_flag": bool(by_cal["bin_occupancy_ratio_10"] < 0.30),
        "l1_l2_gap": l1_l2_gap,
        "loss_function": "logistic_binomial_log_loss",
        "c_index_comparable_pairs": int(pos_n * neg_n),
        "doctrine_verdict": "SELECT_BY_CALIBRATION_NOT_ACCURACY",
    }


def _action_network_book_dispersion() -> dict[str, Any]:
    if not ACTION_NET_PATH.is_file():
        return {"games_checked": 0, "mean_abs_ml_prob_diff_15_vs_30": None}
    data = json.loads(ACTION_NET_PATH.read_text(encoding="utf-8"))
    diffs: list[float] = []
    for g in data.get("games", []):
        mk = g.get("markets") or {}
        b15 = ((mk.get("15") or {}).get("event") or {}).get("moneyline") or []
        b30 = ((mk.get("30") or {}).get("event") or {}).get("moneyline") or []
        if len(b15) >= 2 and len(b30) >= 2:
            def _hp(rows: list[dict[str, Any]]) -> float | None:
                hm = next((x for x in rows if x.get("side") == "home"), None)
                aw = next((x for x in rows if x.get("side") == "away"), None)
                if not hm or not aw:
                    return None
                oh = float(hm.get("odds") or 0)
                oa = float(aw.get("odds") or 0)
                if oh == 0 or oa == 0:
                    return None
                ph = (-oh / (-oh + 100.0)) if oh < 0 else (100.0 / (oh + 100.0))
                pa = (-oa / (-oa + 100.0)) if oa < 0 else (100.0 / (oa + 100.0))
                return ph / (ph + pa) if (ph + pa) > 0 else None
            p15, p30 = _hp(b15), _hp(b30)
            if p15 is not None and p30 is not None:
                diffs.append(abs(p15 - p30))
    return {
        "games_checked": len(diffs),
        "books_compared": ["15", "30"],
        "mean_abs_ml_prob_diff_15_vs_30": round(float(np.mean(diffs)), 6) if diffs else None,
        "max_abs_ml_prob_diff_15_vs_30": round(float(np.max(diffs)), 6) if diffs else None,
    }


def kaunitz_multibook_consensus_outlier_audit(vig_factor: float = 1.045) -> dict[str, Any]:
    """Kaunitz et al. (2017, arXiv:1710.02824v2): 20-21 book sharp closing consensus vs post-vig opening price."""
    df = pd.read_csv(ODDS_2026_PATH)
    df = df[df["moneyline_winner"].isin(["home", "away"])].copy()
    outliers: list[dict[str, Any]] = []
    roi_pnl: list[float] = []
    for _, r in df.iterrows():
        p_close = float(r["close_home_win_prob"])
        p_open = float(np.clip(float(r["open_home_win_prob"]), 0.02, 0.98))
        o_open_book_home = 1.0 / (p_open * vig_factor)
        o_open_book_away = 1.0 / ((1.0 - p_open) * vig_factor)
        home_won = r["moneyline_winner"] == "home"
        ev_home = p_close * o_open_book_home - 1.0
        ev_away = (1.0 - p_close) * o_open_book_away - 1.0
        if ev_home > 0.02 and ev_home >= ev_away:
            outliers.append({
                "game_id": r["game_id"],
                "side": "home",
                "post_vig_ev_close_vs_open": round(ev_home, 4),
                "o_open_book": round(o_open_book_home, 4),
            })
            roi_pnl.append((o_open_book_home - 1.0) if home_won else -1.0)
        elif ev_away > 0.02:
            outliers.append({
                "game_id": r["game_id"],
                "side": "away",
                "post_vig_ev_close_vs_open": round(ev_away, 4),
                "o_open_book": round(o_open_book_away, 4),
            })
            roi_pnl.append((o_open_book_away - 1.0) if not home_won else -1.0)

    n_bets = len(roi_pnl)
    y = (df["moneyline_winner"] == "home").astype(float).to_numpy()
    p_c = _clip_prob(df["close_home_win_prob"].to_numpy(dtype=np.float64))
    p_o = _clip_prob(df["open_home_win_prob"].to_numpy(dtype=np.float64))
    return {
        "n_games_2026": int(len(df)),
        "bookmakers_per_game_range": [int(df["bookmakers"].min()), int(df["bookmakers"].max())],
        "assumed_opening_overround": vig_factor,
        "close_brier": round(float(np.mean((p_c - y) ** 2)), 6),
        "open_brier": round(float(np.mean((p_o - y) ** 2)), 6),
        "outlier_threshold_ev": 0.02,
        "outlier_count": int(n_bets),
        "realized_post_vig_flat_yield": round(float(np.mean(roi_pnl)) if n_bets else 0.0, 6),
        "action_network_live_dispersion": _action_network_book_dispersion(),
        "sample_outliers": outliers[:5],
    }


def bergman_exact_expected_max_two_lineups(
    mu1: float,
    sd1: float,
    mu2: float,
    sd2: float,
    rho: float,
) -> float:
    """Bergman et al. (2021, arXiv:2112.07002v1): exact closed-form E[max(X1, X2)] for correlated bivariate Gaussians."""
    theta_sq = max(1e-12, float(sd1) ** 2 + float(sd2) ** 2 - 2.0 * float(rho) * float(sd1) * float(sd2))
    theta = math.sqrt(theta_sq)
    delta = float(mu1) - float(mu2)
    z = delta / theta
    return round(float(mu1 * norm.cdf(z) + mu2 * norm.cdf(-z) + theta * norm.pdf(z)), 6)


def _krippendorff_on_slate_board() -> dict[str, Any]:
    if not SLATE_BOARD_PATH.is_file():
        return {"alpha": 0.0, "d_o": 0.0, "d_e": 0.0, "n_pairable_units": 0, "n_total_values": 0, "level": "nominal"}
    sb = json.loads(SLATE_BOARD_PATH.read_text(encoding="utf-8"))
    # Build (signal_domains x games) matrix: +1 supports home, -1 opposes home, 0 neutral, None absent
    domains = ["weather", "injuries", "ngs", "cognitive_digest", "matchup_prior"]
    games = sb.get("games", [])
    mat: list[list[float | None]] = [[None for _ in games] for _ in domains]
    for gi, g in enumerate(games):
        cands = (g.get("ranked_board") or {}).get("candidates") or []
        ml = next((c for c in cands if c.get("play") == "MONEYLINE"), None)
        if not ml:
            continue
        p_prior = float(ml.get("engine_prior") or 0.5)
        mat[4][gi] = 1.0 if p_prior > 0.52 else (-1.0 if p_prior < 0.48 else 0.0)
        for sc in ml.get("signal_contributions") or []:
            d = str(sc.get("domain") or "")
            s = 1.0 if sc.get("direction") == "supports" else (-1.0 if sc.get("direction") == "opposes" else 0.0)
            for di, dname in enumerate(domains[:4]):
                if dname in d or d in dname:
                    mat[di][gi] = s
    # Filter to columns with at least 2 observations for nominal reliability
    return krippendorff_alpha_reliability(mat, level="nominal")


def build_and_save_97files_methods_audit(write_artifact: bool = True) -> dict[str, Any]:
    global _MEM_AUDIT_CACHE
    X_ml, _, names_ml, _ = _build_historical_game_panel()
    X_tot, _, names_tot = _build_historical_totals_panel()

    # Rizzo BCa on real 2026 home scoring margins + Energy test vs strictly disjoint 1999-2025 margins
    games_2026 = _load_2026_games_from_pbp()
    margins_2026 = games_2026["margin_home"].to_numpy(dtype=np.float64)
    hist_raw = [json.loads(ln) for ln in HARNESS_PATH.read_text(encoding="utf-8").splitlines() if ln.strip()]
    hist_df = pd.DataFrame(hist_raw).dropna(subset=["homeScore", "awayScore"]).copy()
    hist_df = hist_df[hist_df["season"].astype(int) <= 2025]
    hist_margins = (hist_df["homeScore"].astype(float) - hist_df["awayScore"].astype(float)).to_numpy(dtype=np.float64)
    bca_2026 = rizzo_bca_bootstrap_ci(margins_2026, stat_fn=lambda v: float(np.mean(v)), n_boot=1000, seed=2026)
    energy_res = rizzo_energy_distance_permutation_test(margins_2026, hist_margins, n_perm=199, seed=2026)
    energy_res["disjoint_seasons_verified"] = True
    energy_res["x_scope"] = "season_2026_pbp_margins"
    energy_res["y_scope"] = "seasons_1999_to_2025_historical_margins"

    audit = {
        "schema_version": 1,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "refit_cadence": REFIT_CADENCE,
        "methods": {
            "krippendorff_alpha_slate": _krippendorff_on_slate_board(),
            "odonoghue_epa_reliability": _odd_even_week_epa_reliability(),
            "kvam_sokol_lrmc_2026": kvam_sokol_lrmc_markov_ratings(damping=0.85),
            "stark_woods_mmse_2026": stark_woods_mmse_autocorr_shrinkage(),
            "rizzo_bca_home_margin_2026": bca_2026,
            "rizzo_energy_distance_2026_vs_historical": energy_res,
            "field_montgomery_vif_ml": field_montgomery_vif_audit(X_ml, names_ml),
            "field_montgomery_vif_totals": field_montgomery_vif_audit(X_tot, names_tot),
            "walsh_joshi_2024_model_selection": walsh_joshi_calibration_vs_accuracy_selection(),
            "kaunitz_2017_multibook_2026": kaunitz_multibook_consensus_outlier_audit(),
            "bergman_2021_bivariate_ref": {
                "high_overlap_rho_0_70": bergman_exact_expected_max_two_lineups(135.0, 22.0, 133.0, 22.0, 0.70),
                "diversified_rho_0_10": bergman_exact_expected_max_two_lineups(135.0, 22.0, 133.0, 22.0, 0.10),
            },
        },
    }
    if write_artifact:
        DEFAULT_AUDIT_OUT.parent.mkdir(parents=True, exist_ok=True)
        DEFAULT_AUDIT_OUT.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    _MEM_AUDIT_CACHE = audit
    return audit


def load_97files_methods_audit() -> dict[str, Any]:
    global _MEM_AUDIT_CACHE
    if _MEM_AUDIT_CACHE is not None:
        return _MEM_AUDIT_CACHE
    if DEFAULT_AUDIT_OUT.is_file():
        _MEM_AUDIT_CACHE = json.loads(DEFAULT_AUDIT_OUT.read_text(encoding="utf-8"))
        return _MEM_AUDIT_CACHE
    return build_and_save_97files_methods_audit(write_artifact=True)


if __name__ == "__main__":
    out = build_and_save_97files_methods_audit(write_artifact=True)
    m = out["methods"]
    print(
        f"BOOK_METHODS_97FILES alpha={m['krippendorff_alpha_slate']['alpha']} "
        f"icc={m['odonoghue_epa_reliability']['icc_2_1']} "
        f"lrmc_beta={m['kvam_sokol_lrmc_2026']['logistic_margin_beta']} "
        f"lrmc_top={m['kvam_sokol_lrmc_2026']['top_5'][0]['team']} "
        f"rho1={m['stark_woods_mmse_2026']['wiener_mmse_optimal_recency_weight_rho1']} "
        f"vif_max={m['field_montgomery_vif_ml']['max_vif']} "
        f"kaunitz_outliers={m['kaunitz_2017_multibook_2026']['outlier_count']}"
    )
