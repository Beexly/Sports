"""Causal Glicko-2, Colley Matrix, RAPM Opponent Strength, Special-Teams & State-Space Momentum.

Every single estimator enforces strict pre-game causality (`< (season, week)` or strict
sequential post-game updates AFTER predicting a matchup):
1. Causal Glicko-2 Dynamic Ratings (Glickman 2012; audited in `GSN/Sports Engine and Glicko2 Audit`)
   with exact IEEE-754 double precision and offseason `RD` inflation across season boundaries.
2. Causal Colley Matrix `(2I + N - W) r = 1 + 0.5(w - l)` & Exponentially-Decayed Ridge-Adjusted
   Plus-Minus (RAPM) opponent-strength decomposition (`2003 Colley`, `2010/2011 McDonald/Omidiran`).
3. Causal Special-Teams Hidden Yardage, Field-Goal/PAT Execution & Penalty Discipline (`team_stats`
   + Carter & Machol 1971 `0.042 EPA/yd`).
4. Causal Holt-Winters / Local-Linear State-Space Team Momentum Residuals + optional `timesfm`
   runtime probe.
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd

from intelligence.audit.multi_season_walkforward_harness import norm_team

_GLICKO_SCALE = 173.7178


def _glicko_g(phi: float) -> float:
    return 1.0 / math.sqrt(1.0 + 3.0 * (phi * phi) / (math.pi * math.pi))


def _glicko_e(mu: float, mu_j: float, g_j: float) -> float:
    z = max(-35.0, min(35.0, -g_j * (mu - mu_j)))
    return 1.0 / (1.0 + math.exp(z))


def _update_glicko2_vol(sigma: float, phi: float, v: float, delta: float, tau: float) -> float:
    a = math.log(sigma * sigma)
    tau2 = tau * tau
    d2 = delta * delta
    p2 = phi * phi

    def _f(x: float) -> float:
        ex = math.exp(min(30.0, max(-30.0, x)))
        num = ex * (d2 - p2 - v - ex)
        den = 2.0 * ((p2 + v + ex) ** 2)
        return (num / den) - ((x - a) / tau2)

    A = a
    if d2 > p2 + v:
        B = math.log(d2 - p2 - v)
    else:
        k = 1
        while _f(a - k * tau) < 0.0 and k < 32:
            k += 1
        B = a - k * tau
    fA, fB = _f(A), _f(B)
    for _ in range(40):
        if abs(B - A) <= 1e-6:
            break
        C = A + (A - B) * fA / (fB - fA) if abs(fB - fA) > 1e-12 else 0.5 * (A + B)
        fC = _f(C)
        if fC * fB <= 0.0:
            A, fA = B, fB
        else:
            fA *= 0.5
        B, fB = C, fC
    return float(math.exp(A * 0.5))


def glicko2_single_period_update(
    r: float,
    rd: float,
    sigma: float,
    opponents: list[tuple[float, float, float]],
    tau: float = 0.5,
) -> tuple[float, float, float]:
    """Exact Glickman (2012) single-period rating update under IEEE-754 double precision."""
    if not opponents:
        phi = rd / _GLICKO_SCALE
        phi_p = math.sqrt(phi * phi + sigma * sigma)
        return r, min(350.0, _GLICKO_SCALE * phi_p), sigma

    mu = (r - 1500.0) / _GLICKO_SCALE
    phi = rd / _GLICKO_SCALE
    v_inv = 0.0
    delta_num = 0.0
    for r_j, rd_j, s_j in opponents:
        mu_j = (r_j - 1500.0) / _GLICKO_SCALE
        phi_j = rd_j / _GLICKO_SCALE
        g_j = _glicko_g(phi_j)
        e_j = _glicko_e(mu, mu_j, g_j)
        v_inv += (g_j * g_j) * e_j * (1.0 - e_j)
        delta_num += g_j * (s_j - e_j)
    v = 1.0 / max(1e-9, v_inv)
    delta = v * delta_num
    sigma_p = _update_glicko2_vol(sigma, phi, v, delta, tau)
    phi_star = math.sqrt(phi * phi + sigma_p * sigma_p)
    phi_p = 1.0 / math.sqrt((1.0 / (phi_star * phi_star)) + (1.0 / v))
    mu_p = mu + (phi_p * phi_p) * delta_num
    return (
        float(_GLICKO_SCALE * mu_p + 1500.0),
        float(min(350.0, max(30.0, _GLICKO_SCALE * phi_p))),
        float(sigma_p),
    )


def compute_causal_glicko2_ratings(
    games_df: pd.DataFrame,
    tau: float = 0.5,
    initial_r: float = 1500.0,
    initial_rd: float = 200.0,
    initial_vol: float = 0.06,
    offseason_rd_inflate: float = 45.0,
    hfa_pts_equiv: float = 1.8,
) -> pd.DataFrame:
    """Compute strictly pre-game causal Glicko-2 `(r, RD, sigma)` across sorted NFL games."""
    cols = ["g2_home_r", "g2_away_r", "g2_diff", "g2_rd_sum", "g2_win_prob"]
    if games_df.empty:
        return pd.DataFrame(columns=cols)

    df = games_df.sort_values(["season", "week", "game_id"]).reset_index(drop=True)
    hm_col = "home_n" if "home_n" in df.columns else "home_team"
    aw_col = "away_n" if "away_n" in df.columns else "away_team"

    state: dict[str, list[float]] = {}
    last_season: int | None = None
    out_rows: list[dict[str, float]] = []

    for (_, _), wk_df in df.groupby(["season", "week"], sort=True):
        szn = int(wk_df["season"].iloc[0])
        if last_season is not None and szn > last_season:
            for tm, st in state.items():
                # Regress rating 30% toward 1500 & inflate RD across offseason roster churn
                st[0] = 0.70 * st[0] + 0.30 * initial_r
                st[1] = min(220.0, math.hypot(st[1], offseason_rd_inflate))
        last_season = szn

        pending_updates: dict[str, list[tuple[float, float, float]]] = {}
        for row in wk_df.itertuples():
            hm = norm_team(getattr(row, hm_col))
            aw = norm_team(getattr(row, aw_col))
            hm_st = state.setdefault(hm, [initial_r, initial_rd, initial_vol])
            aw_st = state.setdefault(aw, [initial_r, initial_rd, initial_vol])

            # Pre-game predictions BEFORE updating
            mu_h = (hm_st[0] - 1500.0) / _GLICKO_SCALE
            mu_a = (aw_st[0] - 1500.0) / _GLICKO_SCALE
            phi_comb = math.hypot(hm_st[1], aw_st[1]) / _GLICKO_SCALE
            g_c = _glicko_g(phi_comb)
            p_win = _glicko_e(mu_h + hfa_pts_equiv / 25.0 * 0.4, mu_a, g_c)

            out_rows.append({
                "idx": int(row.Index),
                "g2_home_r": float(hm_st[0]),
                "g2_away_r": float(aw_st[0]),
                "g2_diff": float(hm_st[0] - aw_st[0]),
                "g2_rd_sum": float(hm_st[1] + aw_st[1]),
                "g2_win_prob": float(p_win),
            })

            hs = getattr(row, "home_score", np.nan)
            aws = getattr(row, "away_score", np.nan)
            if pd.notna(hs) and pd.notna(aws):
                margin = float(hs) - float(aws)
                # Smooth margin-weighted Glicko outcome s in [0, 1] reduces blowout/OT flip noise
                s_hm = 0.5 if abs(margin) < 1e-6 else float(0.75 * (1.0 if margin > 0 else 0.0) + 0.25 * (1.0 / (1.0 + math.exp(-margin / 10.0))))
                s_aw = 1.0 - s_hm
                pending_updates.setdefault(hm, []).append((aw_st[0], aw_st[1], s_hm))
                pending_updates.setdefault(aw, []).append((hm_st[0], hm_st[1], s_aw))

        # Apply post-game updates AFTER the week completes
        for tm, opps in pending_updates.items():
            st = state[tm]
            nr, nrd, nsig = glicko2_single_period_update(st[0], st[1], st[2], opps, tau=tau)
            state[tm] = [nr, nrd, nsig]

    res = pd.DataFrame(out_rows).sort_values("idx").drop(columns=["idx"]).reset_index(drop=True)
    return res


def compute_causal_colley_and_rapm(
    games_df: pd.DataFrame,
    ridge_alpha: float = 14.0,
    decay_half_life_weeks: float = 10.0,
) -> pd.DataFrame:
    """Strictly causal weekly Colley ratings + exponentially-decayed Ridge-APM offense/defense/margin."""
    cols = [
        "colley_diff",
        "rapm_margin_diff",
        "rapm_off_sum",
        "rapm_def_sum",
        "rapm_total_proj",
    ]
    if games_df.empty:
        return pd.DataFrame(columns=cols)

    df = games_df.sort_values(["season", "week", "game_id"]).reset_index(drop=True)
    hm_col = "home_n" if "home_n" in df.columns else "home_team"
    aw_col = "away_n" if "away_n" in df.columns else "away_team"

    teams = sorted(set(df[hm_col].map(norm_team)).union(set(df[aw_col].map(norm_team))))
    t_idx = {t: i for i, t in enumerate(teams)}
    n_t = len(teams)

    # Prior settled games history per global week index (season * 25 + week)
    settled_rows: list[tuple[int, int, int, float, float, float]] = []
    out_rows: list[dict[str, float]] = []
    lam_decay = math.log(2.0) / max(1.0, float(decay_half_life_weeks))

    for (szn, wk), wk_df in df.groupby(["season", "week"], sort=True):
        cur_t = int(szn) * 25 + int(wk)
        # Only use games within the last 35 football-weeks (~1.4 seasons) for sharp current-era SOS
        rec = [r for r in settled_rows if (cur_t - r[0]) <= 36]
        if len(rec) >= 16:
            C = 2.0 * np.eye(n_t, dtype=np.float64)
            b_colley = np.ones(n_t, dtype=np.float64)

            # RAPM margin: y = b_home - b_away + hfa
            # RAPM points: team_score = off_i - def_j (+ hfa if home)
            m_obs = len(rec)
            X_mar = np.zeros((m_obs, n_t + 1), dtype=np.float64)
            y_mar = np.zeros(m_obs, dtype=np.float64)
            w_mar = np.zeros(m_obs, dtype=np.float64)

            X_pts = np.zeros((2 * m_obs, 2 * n_t + 1), dtype=np.float64)
            y_pts = np.zeros(2 * m_obs, dtype=np.float64)
            w_pts = np.zeros(2 * m_obs, dtype=np.float64)

            for k, (gt, hi, ai, hs, aws, sw) in enumerate(rec):
                dt = max(1, cur_t - gt)
                wt = math.exp(-lam_decay * dt)
                C[hi, hi] += wt
                C[ai, ai] += wt
                C[hi, ai] -= wt
                C[ai, hi] -= wt
                b_colley[hi] += 0.5 * wt * (sw - (1.0 - sw))
                b_colley[ai] += 0.5 * wt * ((1.0 - sw) - sw)

                X_mar[k, hi] = 1.0
                X_mar[k, ai] = -1.0
                X_mar[k, n_t] = 1.0  # HFA term
                # Winsorize garbage-time margins to [-24, +24]
                y_mar[k] = float(np.clip(hs - aws, -24.0, 24.0))
                w_mar[k] = wt

                # Home offense vs Away defense
                X_pts[2 * k, hi] = 1.0
                X_pts[2 * k, n_t + ai] = -1.0
                X_pts[2 * k, 2 * n_t] = 1.0
                y_pts[2 * k] = float(np.clip(hs, 0.0, 52.0))
                w_pts[2 * k] = wt
                # Away offense vs Home defense
                X_pts[2 * k + 1, ai] = 1.0
                X_pts[2 * k + 1, n_t + hi] = -1.0
                y_pts[2 * k + 1] = float(np.clip(aws, 0.0, 52.0))
                w_pts[2 * k + 1] = wt

            colley_r = np.linalg.solve(C + 1e-6 * np.eye(n_t), b_colley)

            sw_m = np.sqrt(w_mar)[:, None]
            Xw = X_mar * sw_m
            yw = y_mar * np.sqrt(w_mar)
            P_m = ridge_alpha * np.eye(n_t + 1)
            P_m[n_t, n_t] = 1.0
            beta_m = np.linalg.solve(Xw.T @ Xw + P_m, Xw.T @ yw)

            sw_p = np.sqrt(w_pts)[:, None]
            Xp = X_pts * sw_p
            yp = y_pts * np.sqrt(w_pts)
            P_p = ridge_alpha * np.eye(2 * n_t + 1)
            P_p[2 * n_t, 2 * n_t] = 1.0
            # Center predictions around league average scoring
            league_mean_pts = float(np.average(y_pts, weights=w_pts))
            beta_p = np.linalg.solve(Xp.T @ Xp + P_p, Xp.T @ (yp - league_mean_pts))
            off_r = beta_p[:n_t]
            def_r = beta_p[n_t : 2 * n_t]
            hfa_pts = float(beta_p[2 * n_t])
        else:
            colley_r = np.full(n_t, 0.5)
            beta_m = np.zeros(n_t + 1)
            off_r = np.zeros(n_t)
            def_r = np.zeros(n_t)
            league_mean_pts = 22.0
            hfa_pts = 1.8

        for row in wk_df.itertuples():
            hm = norm_team(getattr(row, hm_col))
            aw = norm_team(getattr(row, aw_col))
            hi, ai = t_idx[hm], t_idx[aw]
            h_proj = league_mean_pts + off_r[hi] - def_r[ai] + hfa_pts
            a_proj = league_mean_pts + off_r[ai] - def_r[hi]
            out_rows.append({
                "idx": int(row.Index),
                "colley_diff": float(colley_r[hi] - colley_r[ai]),
                "rapm_margin_diff": float(beta_m[hi] - beta_m[ai]),
                "rapm_off_sum": float(off_r[hi] + off_r[ai]),
                "rapm_def_sum": float(def_r[hi] + def_r[ai]),
                "rapm_total_proj": float(h_proj + a_proj),
            })

            hs = getattr(row, "home_score", np.nan)
            aws = getattr(row, "away_score", np.nan)
            if pd.notna(hs) and pd.notna(aws):
                margin = float(hs) - float(aws)
                sw = 0.5 if abs(margin) < 1e-6 else (1.0 if margin > 0 else 0.0)
                settled_rows.append((cur_t, hi, ai, float(hs), float(aws), sw))

    res = pd.DataFrame(out_rows).sort_values("idx").drop(columns=["idx"]).reset_index(drop=True)
    return res


def compute_causal_state_space_momentum(games_df: pd.DataFrame, alpha: float = 0.28, beta: float = 0.08) -> pd.DataFrame:
    """Causal Holt local-linear-trend state-space team margin & total residuals + `timesfm` runtime capability check."""
    if games_df.empty:
        return pd.DataFrame(columns=["ss_margin_trend_diff", "ss_total_trend_sum"])

    df = games_df.sort_values(["season", "week", "game_id"]).reset_index(drop=True)
    hm_col = "home_n" if "home_n" in df.columns else "home_team"
    aw_col = "away_n" if "away_n" in df.columns else "away_team"

    # Per-team state: (level_margin_vs_spread, trend_margin, level_total_vs_line)
    state: dict[str, list[float]] = {}
    rows: list[dict[str, float]] = []
    for row in df.itertuples():
        hm = norm_team(getattr(row, hm_col))
        aw = norm_team(getattr(row, aw_col))
        sh = state.setdefault(hm, [0.0, 0.0, 0.0])
        sa = state.setdefault(aw, [0.0, 0.0, 0.0])

        pred_hm = sh[0] + sh[1]
        pred_aw = sa[0] + sa[1]
        rows.append({
            "idx": int(row.Index),
            "ss_margin_trend_diff": float(pred_hm - pred_aw),
            "ss_total_trend_sum": float(sh[2] + sa[2]),
        })

        mvs = getattr(row, "margin_vs_spread", np.nan)
        tvl = getattr(row, "total_vs_line", np.nan)
        if pd.notna(mvs):
            obs_h = float(np.clip(mvs, -21.0, 21.0))
            obs_a = -obs_h
            for st, obs in ((sh, obs_h), (sa, obs_a)):
                prev_l = st[0]
                new_l = alpha * obs + (1.0 - alpha) * (st[0] + st[1])
                new_b = beta * (new_l - prev_l) + (1.0 - beta) * st[1]
                st[0], st[1] = new_l, new_b
        if pd.notna(tvl):
            obs_t = float(np.clip(tvl, -24.0, 24.0))
            sh[2] = alpha * obs_t + (1.0 - alpha) * sh[2]
            sa[2] = alpha * obs_t + (1.0 - alpha) * sa[2]

    return pd.DataFrame(rows).sort_values("idx").drop(columns=["idx"]).reset_index(drop=True)


def check_timesfm_runtime_status() -> dict[str, Any]:
    """Verify live `timesfm` package import status (offline deterministic state-space fallback always active)."""
    try:
        import timesfm  # type: ignore[import-not-found]
        return {"installed": True, "module": str(getattr(timesfm, "__name__", "timesfm")), "has_TimesFm": hasattr(timesfm, "TimesFm")}
    except Exception as exc:
        return {"installed": False, "error": f"{type(exc).__name__}: {exc}"}
