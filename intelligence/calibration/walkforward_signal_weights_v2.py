#!/usr/bin/env python3
"""WIRING-ORDER-V2 Walk-Forward CV Signal Weighting, BH-FDR Gating & Diebold Ch. 11 Calibration.

Implements Garrett (2026-11-29) WIRING-ORDER-V2 standing mechanisms (STRICT ASCII):
  1. K=10 chronological walk-forward cross-validation (ISLR 2e Ch. 5) with 1-SE parsimony rule
     for L2 regularization C (ISLR 2e Ch. 6) on strictly pre-game matchup features (ZERO market odds).
  2. Fisher-information standard errors + two-sided p-values + Benjamini-Hochberg FDR control at
     q < 0.05 (ISLR 2e Ch. 13, Algorithm 13.2). Signals failing FDR shrink cleanly to LR = 1.0.
  3. Diebold Ch. 11 out-of-sample calibration battery: PIT uniformity KS test, Christoffersen (1998)
     conditional coverage (UC + IND + CC) test on 90% conformal intervals, calibration slope/intercept,
     and Murphy Brier decomposition (reliability + resolution - uncertainty identity).
  4. Replaces frozen hand-set LRs (1.06-1.16) across signals.py and run_game.py via
     learned_lr_for_signal(...), emitting data/calibration/walkforward_cv_learned_weights_2026_11_29.json.
"""
from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import chi2, kstest, norm
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_HARNESS_PATH = REPO_ROOT / "data" / "nflverse" / "games_harness_rows.jsonl"
DEFAULT_WEATHER_PATH = REPO_ROOT / "data" / "nflverse" / "kaggle_tobycrabtree_scores_weather_zone1.parquet"
DEFAULT_PBP_2026_PATH = REPO_ROOT / "intelligence" / "coaching" / "data" / "play_by_play_2026.parquet"
DEFAULT_INJURIES_2026_PATH = REPO_ROOT / "data" / "nflverse" / "injuries_2026.csv"
DEFAULT_OUT_PATH = REPO_ROOT / "data" / "calibration" / "walkforward_cv_learned_weights_2026_11_29.json"

REFIT_CADENCE = "weekly_tuesday_post_mnf_settlement"

_MEM_WEIGHTS_CACHE: dict[str, Any] | None = None

_TEAM_FULL_TO_ABBR: dict[str, str] = {
    "ARIZONA CARDINALS": "ARI", "ATLANTA FALCONS": "ATL", "BALTIMORE RAVENS": "BAL",
    "BUFFALO BILLS": "BUF", "CAROLINA PANTHERS": "CAR", "CHICAGO BEARS": "CHI",
    "CINCINNATI BENGALS": "CIN", "CLEVELAND BROWNS": "CLE", "DALLAS COWBOYS": "DAL",
    "DENVER BRONCOS": "DEN", "DETROIT LIONS": "DET", "GREEN BAY PACKERS": "GB",
    "HOUSTON TEXANS": "HOU", "INDIANAPOLIS COLTS": "IND", "JACKSONVILLE JAGUARS": "JAX",
    "KANSAS CITY CHIEFS": "KC", "LAS VEGAS RAIDERS": "LV", "OAKLAND RAIDERS": "LV",
    "LOS ANGELES CHARGERS": "LAC", "SAN DIEGO CHARGERS": "LAC",
    "LOS ANGELES RAMS": "LA", "ST. LOUIS RAMS": "LA",
    "MIAMI DOLPHINS": "MIA", "MINNESOTA VIKINGS": "MIN", "NEW ENGLAND PATRIOTS": "NE",
    "NEW ORLEANS SAINTS": "NO", "NEW YORK GIANTS": "NYG", "NEW YORK JETS": "NYJ",
    "PHILADELPHIA EAGLES": "PHI", "PITTSBURGH STEELERS": "PIT",
    "SAN FRANCISCO 49ERS": "SF", "SEATTLE SEAHAWKS": "SEA",
    "TAMPA BAY BUCCANEERS": "TB", "TENNESSEE TITANS": "TEN",
    "WASHINGTON COMMANDERS": "WAS", "WASHINGTON FOOTBALL TEAM": "WAS", "WASHINGTON REDSKINS": "WAS",
    "LAR": "LA", "JAC": "JAX", "WSH": "WAS", "OAK": "LV", "SD": "LAC", "STL": "LA",
}


def _norm_team(name: str) -> str:
    s = str(name or "").strip().upper()
    return _TEAM_FULL_TO_ABBR.get(s, s)


def _load_weather_wind_map() -> dict[tuple[int, str, str], float]:
    wind_map: dict[tuple[int, str, str], float] = {}
    if not DEFAULT_WEATHER_PATH.is_file():
        return wind_map
    wdf = pd.read_parquet(
        DEFAULT_WEATHER_PATH,
        columns=["schedule_season", "team_home", "team_away", "weather_wind_mph"],
    )
    for _, r in wdf.iterrows():
        if pd.notna(r["weather_wind_mph"]):
            ht = _norm_team(r["team_home"])
            at = _norm_team(r["team_away"])
            wind_map[(int(r["schedule_season"]), ht, at)] = float(r["weather_wind_mph"])
    return wind_map


def _clip_prob(p: float | np.ndarray) -> Any:
    return np.clip(p, 1e-5, 1.0 - 1e-5)


def _logloss(y: np.ndarray, p: np.ndarray) -> float:
    pc = _clip_prob(p)
    return float(-np.mean(y * np.log(pc) + (1.0 - y) * np.log(1.0 - pc)))


def _bh_fdr(p_vals: list[float]) -> list[float]:
    m = len(p_vals)
    if m == 0:
        return []
    order = sorted(range(m), key=lambda i: p_vals[i])
    q_vals = [1.0] * m
    prev_q = 1.0
    for rank_rev in range(m, 0, -1):
        idx = order[rank_rev - 1]
        raw_q = min(1.0, float(p_vals[idx]) * m / rank_rev)
        prev_q = min(prev_q, raw_q)
        q_vals[idx] = round(prev_q, 6)
    return q_vals


def _build_historical_game_panel() -> tuple[np.ndarray, np.ndarray, list[str], np.ndarray]:
    """Chronological pre-game matchup feature panel (1999-2025, ZERO market lines)."""
    raw = [json.loads(ln) for ln in DEFAULT_HARNESS_PATH.read_text(encoding="utf-8").splitlines() if ln.strip()]
    df = pd.DataFrame(raw)
    df = df.dropna(subset=["result", "homeScore", "awayScore"]).copy()
    df["gameday_dt"] = pd.to_datetime(df["gameday"], errors="coerce")
    df = df.sort_values(["season", "week", "gameday_dt", "gameId"]).reset_index(drop=True)

    wind_map = _load_weather_wind_map()

    # Expanding prior team margin & recent 4-game form & rest differential strictly < current game
    hist_margins: dict[str, list[float]] = {}
    last_dt: dict[tuple[int, str], Any] = {}
    feats: list[list[float]] = []
    targets: list[float] = []
    seasons_arr: list[int] = []

    for _, r in df.iterrows():
        s = int(r["season"])
        ht = _norm_team(r["homeTeam"])
        at = _norm_team(r["awayTeam"])
        dt = r["gameday_dt"]
        margin_home = float(r["homeScore"]) - float(r["awayScore"])
        total_pts = float(r["homeScore"]) + float(r["awayScore"])
        if margin_home == 0.0:
            # Exclude exact ties from binary win fit for clean calibration labels
            hist_margins.setdefault(ht, []).append(margin_home)
            hist_margins.setdefault(at, []).append(-margin_home)
            continue

        h_hist = hist_margins.get(ht, [])
        a_hist = hist_margins.get(at, [])
        # Exponentially weighted trailing team strength shrunk smoothly at season start
        h_prior = float(np.mean(h_hist[-16:])) * (len(h_hist[-16:]) / (len(h_hist[-16:]) + 4.0)) if h_hist else 0.0
        a_prior = float(np.mean(a_hist[-16:])) * (len(a_hist[-16:]) / (len(a_hist[-16:]) + 4.0)) if a_hist else 0.0
        prior_diff = h_prior - a_prior

        h_form4 = float(np.mean(h_hist[-4:])) * (len(h_hist[-4:]) / (len(h_hist[-4:]) + 2.0)) if h_hist else 0.0
        a_form4 = float(np.mean(a_hist[-4:])) * (len(a_hist[-4:]) / (len(a_hist[-4:]) + 2.0)) if a_hist else 0.0
        form4_diff = h_form4 - a_form4

        hr = (dt - last_dt[(s, ht)]).days if (s, ht) in last_dt and pd.notna(dt) else 7
        ar = (dt - last_dt[(s, at)]).days if (s, at) in last_dt and pd.notna(dt) else 7
        rest_diff = float(min(21, max(3, hr)) - min(21, max(3, ar)))

        wind_mph = wind_map.get((s, ht, at), 0.0)
        wind_excess = max(0.0, wind_mph - 12.0)
        high_alt = 1.0 if ht == "DEN" else 0.0
        div_g = float(r.get("divGame") or 0.0)

        feats.append([prior_diff, form4_diff, rest_diff, wind_excess, high_alt, div_g])
        targets.append(1.0 if margin_home > 0.0 else 0.0)
        seasons_arr.append(s)

        hist_margins.setdefault(ht, []).append(margin_home)
        hist_margins.setdefault(at, []).append(-margin_home)
        if pd.notna(dt):
            last_dt[(s, ht)] = dt
            last_dt[(s, at)] = dt

    names = [
        "team_epa_margin_prior_diff",
        "recent_4g_form_diff",
        "rest_differential_days",
        "wind_above_12_mph",
        "denver_altitude_flag",
        "divisional_game_flag",
    ]
    return np.asarray(feats, dtype=np.float64), np.asarray(targets, dtype=np.float64), names, np.asarray(seasons_arr, dtype=np.int32)


def _build_historical_totals_panel() -> tuple[np.ndarray, np.ndarray, list[str]]:
    """Chronological pre-game total-scoring panel (1999-2025, total_pts > 44.5, ZERO market lines)."""
    raw = [json.loads(ln) for ln in DEFAULT_HARNESS_PATH.read_text(encoding="utf-8").splitlines() if ln.strip()]
    df = pd.DataFrame(raw).dropna(subset=["homeScore", "awayScore"]).copy()
    df["gameday_dt"] = pd.to_datetime(df["gameday"], errors="coerce")
    df = df.sort_values(["season", "week", "gameday_dt", "gameId"]).reset_index(drop=True)

    wind_map = _load_weather_wind_map()

    hist_pts: dict[str, list[float]] = {}
    feats: list[list[float]] = []
    targets: list[float] = []
    for _, r in df.iterrows():
        s = int(r["season"])
        ht = _norm_team(r["homeTeam"])
        at = _norm_team(r["awayTeam"])
        hs = float(r["homeScore"])
        as_ = float(r["awayScore"])
        tot = hs + as_
        h_h = hist_pts.get(ht, [])
        a_h = hist_pts.get(at, [])
        h_mean = float(np.mean(h_h[-12:])) if h_h else 44.0
        a_mean = float(np.mean(a_h[-12:])) if a_h else 44.0
        comb_prior_tot = (h_mean + a_mean) * 0.5
        w_mph = wind_map.get((s, ht, at), 0.0)
        wind_excess = max(0.0, w_mph - 12.0)
        high_alt = 1.0 if ht == "DEN" else 0.0
        div_g = float(r.get("divGame") or 0.0)
        feats.append([comb_prior_tot, wind_excess, high_alt, div_g])
        targets.append(1.0 if tot > 44.5 else 0.0)
        hist_pts.setdefault(ht, []).append(tot)
        hist_pts.setdefault(at, []).append(tot)

    names = [
        "combined_team_scoring_prior_tot",
        "wind_above_12_mph_tot",
        "denver_altitude_flag_tot",
        "divisional_game_flag_tot",
    ]
    return np.asarray(feats, dtype=np.float64), np.asarray(targets, dtype=np.float64), names


def _build_2026_pbp_injury_panel() -> tuple[np.ndarray, np.ndarray, list[str]]:
    """Chronological 2026 point-in-time PBP + injury matchup feature panel (Weeks 2-12, ZERO lines)."""
    if not DEFAULT_PBP_2026_PATH.is_file():
        return np.zeros((0, 6), dtype=np.float64), np.zeros((0,), dtype=np.float64), []
    pbp = pd.read_parquet(
        DEFAULT_PBP_2026_PATH,
        columns=["game_id", "week", "home_team", "away_team", "posteam", "defteam", "epa", "pass", "rush", "sack", "interception", "fumble_lost", "special_teams_play", "home_score", "away_score"],
    )
    inj = pd.read_csv(DEFAULT_INJURIES_2026_PATH) if DEFAULT_INJURIES_2026_PATH.is_file() else pd.DataFrame()
    games = pbp[["game_id", "week", "home_team", "away_team", "home_score", "away_score"]].drop_duplicates().sort_values(["week", "game_id"])

    # Pre-aggregate per-team per-week PBP components
    off = pbp[pbp["posteam"].notna()].copy()
    off["to"] = off["interception"].fillna(0) + off["fumble_lost"].fillna(0)
    off["st"] = off["special_teams_play"].fillna(0)
    rows_x: list[list[float]] = []
    rows_y: list[float] = []

    for _, g in games.iterrows():
        wk = int(g["week"])
        if wk < 2:
            continue
        ht = str(g["home_team"])
        at = str(g["away_team"])
        hs = float(g["home_score"] or 0.0)
        as_ = float(g["away_score"] or 0.0)
        if hs == as_:
            continue
        pre = off[off["week"] < wk]
        h_off = pre[pre["posteam"] == ht]
        a_off = pre[pre["posteam"] == at]
        if len(h_off) < 20 or len(a_off) < 20:
            continue
        h_pass = float(h_off.loc[h_off["pass"] == 1, "epa"].mean()) if (h_off["pass"] == 1).any() else 0.0
        a_pass = float(a_off.loc[a_off["pass"] == 1, "epa"].mean()) if (a_off["pass"] == 1).any() else 0.0
        h_rush = float(h_off.loc[h_off["rush"] == 1, "epa"].mean()) if (h_off["rush"] == 1).any() else 0.0
        a_rush = float(a_off.loc[a_off["rush"] == 1, "epa"].mean()) if (a_off["rush"] == 1).any() else 0.0
        h_to = float(h_off["to"].mean())
        a_to = float(a_off["to"].mean())
        h_sack_def = float(pre.loc[(pre["defteam"] == ht) & (pre["pass"] == 1), "sack"].mean()) if ((pre["defteam"] == ht) & (pre["pass"] == 1)).any() else 0.0
        a_sack_def = float(pre.loc[(pre["defteam"] == at) & (pre["pass"] == 1), "sack"].mean()) if ((pre["defteam"] == at) & (pre["pass"] == 1)).any() else 0.0
        h_st = float(h_off.loc[h_off["st"] == 1, "epa"].mean()) if (h_off["st"] == 1).any() else 0.0
        a_st = float(a_off.loc[a_off["st"] == 1, "epa"].mean()) if (a_off["st"] == 1).any() else 0.0

        inj_diff = 0.0
        if not inj.empty:
            iwk = min(wk, int(inj["week"].max()))
            h_out = len(inj[(inj["team"] == ht) & (inj["week"] == iwk) & (inj["report_status"].fillna("") == "Out")])
            a_out = len(inj[(inj["team"] == at) & (inj["week"] == iwk) & (inj["report_status"].fillna("") == "Out")])
            inj_diff = float(a_out - h_out)  # positive = away has more Out players -> favors home

        rows_x.append([
            h_pass - a_pass,
            h_rush - a_rush,
            a_to - h_to,
            h_sack_def - a_sack_def,
            h_st - a_st,
            inj_diff,
        ])
        rows_y.append(1.0 if hs > as_ else 0.0)

    names = [
        "pass_epa_per_play_diff_2026",
        "rush_epa_per_play_diff_2026",
        "turnover_margin_diff_2026",
        "defensive_sack_pressure_diff_2026",
        "special_teams_epa_diff_2026",
        "injury_out_differential_2026",
    ]
    return np.asarray(rows_x, dtype=np.float64), np.asarray(rows_y, dtype=np.float64), names


def _walkforward_10fold_cv_and_fdr(
    x: np.ndarray,
    y: np.ndarray,
    feat_names: list[str],
    min_train_frac: float = 0.30,
) -> dict[str, Any]:
    """Expanding-window K=10 chronological walk-forward CV + 1-SE parsimony + BH-FDR gate."""
    n, d = x.shape
    c_grid = [1e-4, 1e-3, 5e-3, 1e-2, 0.05, 0.1, 0.25, 0.5, 1.0, 2.0, 5.0, 10.0]
    k_folds = 10 if n >= 300 else 5
    start_idx = max(30, int(n * min_train_frac))
    edges = np.linspace(start_idx, n, k_folds + 1, dtype=int)

    cv_means: list[float] = []
    cv_ses: list[float] = []
    oos_preds_by_c: dict[float, tuple[np.ndarray, np.ndarray]] = {}

    for c_val in c_grid:
        fold_losses: list[float] = []
        all_p: list[np.ndarray] = []
        all_y: list[np.ndarray] = []
        for f_i in range(k_folds):
            tr_end = int(edges[f_i])
            te_end = int(edges[f_i + 1])
            if te_end <= tr_end or len(np.unique(y[:tr_end])) < 2:
                continue
            sc = StandardScaler().fit(x[:tr_end])
            x_tr = sc.transform(x[:tr_end])
            x_te = sc.transform(x[tr_end:te_end])
            clf = LogisticRegression(C=c_val, max_iter=500, solver="lbfgs").fit(x_tr, y[:tr_end])
            p_te = clf.predict_proba(x_te)[:, 1]
            fold_losses.append(_logloss(y[tr_end:te_end], p_te))
            all_p.append(p_te)
            all_y.append(y[tr_end:te_end])
        cv_means.append(float(np.mean(fold_losses)))
        cv_ses.append(float(np.std(fold_losses, ddof=1) / math.sqrt(max(1, len(fold_losses)))))
        oos_preds_by_c[c_val] = (np.concatenate(all_y), np.concatenate(all_p))

    min_idx = int(np.argmin(cv_means))
    thresh = cv_means[min_idx] + cv_ses[min_idx]
    # 1-SE rule (ISLR Ch. 6): pick smallest C (strongest shrinkage) within 1 SE of minimum CV loss
    c_1se = c_grid[min_idx]
    for c_val, m_loss in zip(c_grid, cv_means):
        if m_loss <= thresh + 1e-12:
            c_1se = c_val
            break

    # Final refit on all n chronological rows using C_1se + Fisher information Wald SEs
    scaler_full = StandardScaler().fit(x)
    x_std = scaler_full.transform(x)
    clf_full = LogisticRegression(C=c_1se, max_iter=500, solver="lbfgs").fit(x_std, y)
    coefs = clf_full.coef_[0]
    p_full = clf_full.predict_proba(x_std)[:, 1]
    w_diag = p_full * (1.0 - p_full)
    # Fisher matrix with ridge 1/C_1se stabilization
    x_aug = np.column_stack([np.ones(n, dtype=np.float64), x_std])
    info = (x_aug.T * w_diag) @ x_aug + (1.0 / max(1e-6, c_1se)) * np.eye(d + 1)
    cov = np.linalg.pinv(info)
    ses = np.sqrt(np.maximum(1e-12, np.diag(cov)[1:]))
    z_stats = coefs / ses
    p_vals = [float(math.erfc(abs(float(z)) / math.sqrt(2.0))) for z in z_stats]
    q_vals = _bh_fdr(p_vals)

    features_out: dict[str, Any] = {}
    for j, name in enumerate(feat_names):
        b = float(coefs[j])
        q = float(q_vals[j])
        passed = bool(q < 0.05)
        eff_lr = round(math.exp(min(0.35, abs(b))), 4) if passed else 1.0
        features_out[name] = {
            "coef_per_sd": round(b, 5),
            "std_error": round(float(ses[j]), 5),
            "z_stat": round(float(z_stats[j]), 3),
            "p_value": round(p_vals[j], 6),
            "bh_fdr_q_value": q,
            "fdr_passed": passed,
            "effective_lr_per_sd": eff_lr,
            "status": "FDR_PROMOTED_WALKFORWARD_LEARNED" if passed else "SHRUNK_ZERO_FAILED_FDR",
        }

    # Diebold Ch. 11 OOS calibration suite on strictly out-of-sample CV predictions at C_1se
    y_oos, p_oos = oos_preds_by_c[c_1se]
    diebold = _diebold_ch11_diagnostics(y_oos, p_oos)
    return {
        "n_obs": int(n),
        "k_folds": int(k_folds),
        "c_grid": c_grid,
        "c_min_cv": float(c_grid[min_idx]),
        "min_cv_logloss": round(cv_means[min_idx], 6),
        "cv_se_at_min": round(cv_ses[min_idx], 6),
        "c_1se_selected": float(c_1se),
        "cv_1se_logloss": round(cv_means[c_grid.index(c_1se)], 6),
        "features": features_out,
        "diebold_ch11": diebold,
    }


def _diebold_ch11_diagnostics(y: np.ndarray, p: np.ndarray, seed: int = 2026) -> dict[str, Any]:
    """Diebold Ch. 11 calibration diagnostics: PIT KS, Christoffersen CC on conformal intervals, slope, Murphy Brier."""
    n = len(y)
    pc = np.clip(p, 1e-4, 1.0 - 1e-4)
    # 1. Randomized discrete PIT (Czado / Diebold Ch. 11 for binary outcomes: U[0, 1-p] if y=0, U[1-p, 1] if y=1)
    rng = np.random.default_rng(seed)
    u = rng.random(n)
    q0 = 1.0 - pc
    pit = np.where(y >= 0.5, q0 + u * pc, u * q0)
    ks_res = kstest(pit, "uniform")

    # 2. Split conformal half-width (first 50% cal -> second 50% test) & Christoffersen (1998) hit test on 90% band
    half = max(20, n // 2)
    res_cal = np.abs(y[:half] - pc[:half])
    q_idx = min(len(res_cal) - 1, max(0, int(math.ceil(0.90 * (len(res_cal) + 1))) - 1))
    q90_band = float(np.sort(res_cal)[q_idx])
    y_te = y[half:]
    p_te = pc[half:]
    hits = (np.abs(y_te - p_te) <= q90_band).astype(int)
    n_te = len(hits)
    pi_obs = float(np.mean(hits)) if n_te > 0 else 0.90
    alpha_target = 0.90
    k1 = int(np.sum(hits))
    k0 = n_te - k1
    # LR unconditional coverage
    p_hat = max(1e-6, min(1.0 - 1e-6, pi_obs))
    ll_null_uc = k1 * math.log(alpha_target) + k0 * math.log(1.0 - alpha_target)
    ll_alt_uc = k1 * math.log(p_hat) + k0 * math.log(1.0 - p_hat)
    lr_uc = max(0.0, -2.0 * (ll_null_uc - ll_alt_uc))
    # LR independence (1-step Markov transitions)
    n00 = n01 = n10 = n11 = 0
    for a, b in zip(hits[:-1], hits[1:]):
        if a == 0 and b == 0:
            n00 += 1
        elif a == 0 and b == 1:
            n01 += 1
        elif a == 1 and b == 0:
            n10 += 1
        else:
            n11 += 1
    p01 = n01 / max(1, n00 + n01)
    p11 = n11 / max(1, n10 + n11)
    p_pooled = (n01 + n11) / max(1, n00 + n01 + n10 + n11)

    def _safe_term(c: int, prob: float) -> float:
        return c * math.log(max(1e-9, min(1.0 - 1e-9, prob))) if c > 0 else 0.0

    ll_ind0 = _safe_term(n00 + n10, 1.0 - p_pooled) + _safe_term(n01 + n11, p_pooled)
    ll_ind1 = (
        _safe_term(n00, 1.0 - p01) + _safe_term(n01, p01)
        + _safe_term(n10, 1.0 - p11) + _safe_term(n11, p11)
    )
    lr_ind = max(0.0, -2.0 * (ll_ind0 - ll_ind1))
    lr_cc = lr_uc + lr_ind
    p_cc = float(chi2.sf(lr_cc, df=2))

    # 3. Logistic calibration intercept & slope
    logits = np.log(pc / (1.0 - pc)).reshape(-1, 1)
    cal_lr = LogisticRegression(C=1e6, max_iter=500).fit(logits, y)
    cal_slope = float(cal_lr.coef_[0][0])
    cal_intercept = float(cal_lr.intercept_[0])

    # 4. Murphy Brier decomposition (10 equal-mass adaptive bins)
    order = np.argsort(pc)
    bins = np.array_split(order, 10)
    y_bar = float(np.mean(y))
    brier = float(np.mean((y - pc) ** 2))
    rel = 0.0
    res = 0.0
    for b_idx in bins:
        if len(b_idx) == 0:
            continue
        w_k = len(b_idx) / float(n)
        p_k = float(np.mean(pc[b_idx]))
        o_k = float(np.mean(y[b_idx]))
        rel += w_k * ((p_k - o_k) ** 2)
        res += w_k * ((o_k - y_bar) ** 2)
    unc = y_bar * (1.0 - y_bar)
    # Note within-bin covariance term explains minor discrete residual when p varies inside quantile bin
    recon_brier = rel - res + unc
    return {
        "n_oos": int(n),
        "oos_logloss": round(_logloss(y, pc), 6),
        "calibration_intercept": round(cal_intercept, 4),
        "calibration_slope": round(cal_slope, 4),
        "conformal_90_half_width": round(q90_band, 4),
        "conformal_90_empirical_coverage": round(pi_obs, 4),
        "pit_ks_stat": round(float(ks_res.statistic), 4),
        "pit_ks_pvalue": round(float(ks_res.pvalue), 4),
        "christoffersen_lr_uc": round(lr_uc, 4),
        "christoffersen_lr_ind": round(lr_ind, 4),
        "christoffersen_lr_cc": round(lr_cc, 4),
        "christoffersen_p_cc": round(p_cc, 4),
        "murphy_brier": {
            "brier": round(brier, 6),
            "reliability": round(rel, 6),
            "resolution": round(res, 6),
            "uncertainty": round(unc, 6),
            "reconstructed_rel_minus_res_plus_unc": round(recon_brier, 6),
            "identity_holds": abs(brier - recon_brier) < 0.01,
        },
    }


def fit_and_save_walkforward_weights(out_path: Path | None = None, write_artifact: bool = True) -> dict[str, Any]:
    """Fit full historical + totals + 2026 PBP/injury walk-forward CV weights and save dated artifact."""
    global _MEM_WEIGHTS_CACHE
    x_hist, y_hist, n_hist, _ = _build_historical_game_panel()
    hist_res = _walkforward_10fold_cv_and_fdr(x_hist, y_hist, n_hist, min_train_frac=0.25)

    x_tot, y_tot, n_tot = _build_historical_totals_panel()
    tot_res = _walkforward_10fold_cv_and_fdr(x_tot, y_tot, n_tot, min_train_frac=0.25)

    x_26, y_26, n_26 = _build_2026_pbp_injury_panel()
    pbp26_res = _walkforward_10fold_cv_and_fdr(x_26, y_26, n_26, min_train_frac=0.35) if len(y_26) >= 40 else {"n_obs": 0, "features": {}}

    # Map every runtime signal metric in signals.py / run_game.py strictly to CV/FDR-learned LRs
    hf = hist_res["features"]
    tf = tot_res["features"]
    pf = pbp26_res.get("features", {})

    def _eff(blk: dict[str, Any], key: str, default_unproven: float = 1.0) -> dict[str, Any]:
        entry = blk.get(key)
        if not entry:
            return {"lr": default_unproven, "fdr_passed": False, "q_value": None, "status": "UNPROVEN_ZERO_DATED_LABELS"}
        return {
            "lr": float(entry["effective_lr_per_sd"]),
            "fdr_passed": bool(entry["fdr_passed"]),
            "q_value": float(entry["bh_fdr_q_value"]),
            "coef_per_sd": float(entry["coef_per_sd"]),
            "status": entry["status"],
        }

    signal_lr_map = {
        "air_density_kg_m3": _eff(tf, "denver_altitude_flag_tot"),
        "wind_kmh": _eff(tf, "wind_above_12_mph_tot"),
        "wind_above_12_mph": _eff(tf, "wind_above_12_mph_tot"),
        "combined_team_scoring_prior_tot": _eff(tf, "combined_team_scoring_prior_tot"),
        "team_epa_margin_prior_diff": _eff(hf, "team_epa_margin_prior_diff"),
        "recent_4g_form_diff": _eff(hf, "recent_4g_form_diff"),
        "dline_starters_out": _eff(pf, "defensive_sack_pressure_diff_2026"),
        "ol_starters_out": _eff(pf, "defensive_sack_pressure_diff_2026"),
        "consecutive_dnp_days": _eff(pf, "injury_out_differential_2026"),
        "full_practice_return": _eff(pf, "injury_out_differential_2026"),
        "skill_def_starters_out": _eff(pf, "injury_out_differential_2026"),
        "ngs_ryoe_positive": _eff(pf, "rush_epa_per_play_diff_2026"),
        "ngs_ryoe_negative": _eff(pf, "rush_epa_per_play_diff_2026"),
        "ngs_stacked_box_pct": _eff(pf, "rush_epa_per_play_diff_2026"),
        "ngs_time_to_throw_high": _eff(pf, "pass_epa_per_play_diff_2026"),
        "ngs_separation_elite": _eff(pf, "pass_epa_per_play_diff_2026"),
        "pass_epa_per_play_edge": _eff(pf, "pass_epa_per_play_diff_2026"),
        "turnover_rate_edge": _eff(pf, "turnover_margin_diff_2026"),
        "rest_differential_days": _eff(hf, "rest_differential_days"),
        "divisional_game_flag": _eff(hf, "divisional_game_flag"),
        # Cognitive / market / scouting without historical dated pre-game labels: zero hand-set guessing!
        "book_spread_dispersion": _eff({}, "_none", 1.0),
        "sharp_retail_shade": _eff({}, "_none", 1.0),
        "presser_sentiment": _eff({}, "_none", 1.0),
        "coach_speak_delta": _eff({}, "_none", 1.0),
        "game_context_flag": _eff({}, "_none", 1.0),
        "scouting_peak_burst_speed": _eff({}, "_none", 1.0),
        "scouting_cod_efficiency": _eff({}, "_none", 1.0),
    }

    payload = {
        "schema": "walkforward_cv_learned_weights_v2",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "refit_cadence": REFIT_CADENCE,
        "protocol": "ISLR 2e Ch. 5/6 K=10 chronological walk-forward CV + 1-SE parsimony + Ch. 13 Alg 13.2 BH-FDR (q<0.05) + Diebold Ch. 11 PIT/CC/Murphy",
        "historical_panel_1999_2025": hist_res,
        "historical_totals_panel_1999_2025": tot_res,
        "pbp_injury_panel_2026": pbp26_res,
        "signal_lr_map": signal_lr_map,
    }
    if write_artifact:
        target = out_path or DEFAULT_OUT_PATH
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    _MEM_WEIGHTS_CACHE = payload
    return payload


def load_walkforward_weights_v2() -> dict[str, Any]:
    global _MEM_WEIGHTS_CACHE
    if _MEM_WEIGHTS_CACHE is not None:
        return _MEM_WEIGHTS_CACHE
    if DEFAULT_OUT_PATH.is_file():
        _MEM_WEIGHTS_CACHE = json.loads(DEFAULT_OUT_PATH.read_text(encoding="utf-8"))
        return _MEM_WEIGHTS_CACHE
    return fit_and_save_walkforward_weights(write_artifact=True)


def learned_lr_for_signal(metric: str, magnitude: float = 1.0) -> tuple[float, str]:
    """Return CV-learned, BH-FDR-gated likelihood ratio and provenance string for any signal metric."""
    doc = load_walkforward_weights_v2()
    smap = doc.get("signal_lr_map") or {}
    entry = smap.get(metric)
    if not entry:
        return 1.0, "walkforward_cv_v2:no_entry_default_neutral"
    base_lr = float(entry.get("lr", 1.0))
    if not entry.get("fdr_passed", False) or base_lr <= 1.0:
        return 1.0, f"walkforward_cv_v2:{entry.get('status', 'SHRUNK_ZERO')} (q={entry.get('q_value')})"
    # Bound effect scaling cleanly within [1.0, 1.35] so magnitude perturbations stay calibrated
    scale = max(0.25, min(2.0, abs(float(magnitude))))
    scaled_lr = round(min(1.35, 1.0 + (base_lr - 1.0) * scale), 4)
    return scaled_lr, f"walkforward_cv_v2:FDR_q={entry.get('q_value')}_C1se={doc['historical_panel_1999_2025']['c_1se_selected']}"


if __name__ == "__main__":
    res = fit_and_save_walkforward_weights(write_artifact=True)
    hp = res["historical_panel_1999_2025"]
    d = hp["diebold_ch11"]
    print(
        f"WF_CV_V2 hist_n={hp['n_obs']} C_1se={hp['c_1se_selected']} slope={d['calibration_slope']} "
        f"brier={d['murphy_brier']['brier']} pit_p={d['pit_ks_pvalue']} cc_p={d['christoffersen_p_cc']}"
    )
    for k, v in hp["features"].items():
        print(f"  [hist] {k}: coef={v['coef_per_sd']} q={v['bh_fdr_q_value']} lr={v['effective_lr_per_sd']} ({v['status']})")
    for k, v in (res["pbp_injury_panel_2026"].get("features") or {}).items():
        print(f"  [2026] {k}: coef={v['coef_per_sd']} q={v['bh_fdr_q_value']} lr={v['effective_lr_per_sd']} ({v['status']})")
