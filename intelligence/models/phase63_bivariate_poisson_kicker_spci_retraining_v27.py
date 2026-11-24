"""
Phase 63 (Generation V27, BK-159..BK-164):
Karlis-Ntzoufras Shared-Pace Bivariate Poisson + Dixon-Coles Score Coupling,
Yurko 6-Outcome Drive Multinomial TD Conservation, Hierarchical Weather/Altitude
Kicker Engine (4,922 real kicker-weeks), Coach 4th-Down Delta-WP, SPCI Lag Residual
Conformal, and BettingIsCool Binomial Sample-Size Power Certification.
"""
from __future__ import annotations

import json
import math
import warnings
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

import numpy as np
import pandas as pd
from scipy.special import gammaln
from sklearn.impute import SimpleImputer
from sklearn.linear_model import HuberRegressor, LogisticRegression, Ridge
from sklearn.preprocessing import StandardScaler

from intelligence.models.gse_omega_v2_engine import check_boole_frechet_coherence
from intelligence.models.gse_omega_v3_foundry_engine import (
    acme_kl_grpo_loo_weights,
    bk98_fail_closed_market_contamination_guard,
    bk99_rd_agent_gram_schmidt_orthogonalize,
    bk100_probast_cox_calibration_and_dm_audit,
    browseconf_epistemic_score_pmf,
    logit,
)
from intelligence.models.phase46_gse_omega_v2_causal_integration_v17 import (
    _fit_guo_temperature,
)
from intelligence.models.phase48_autoresearch_bk89_bk99_discovery_v19 import norm_team
from intelligence.models.phase54_gse_omega_v4_dynamic_switching_engine_v21 import (
    _murphy_brier_decomposition,
    bk124_exact_45tree_depth2_gbdt_serializer,
)
from intelligence.models.phase55_physics_biomech_spatial_retraining_v22 import (
    build_v22_physics_biomech_panel,
)
from intelligence.models.phase62_pressure_nickel_mof_luck_retraining_v26 import (
    PHASE62_PANEL_PQ,
    _build_bitemporal_team_motif_states,
)

warnings.filterwarnings("ignore")

REPO_ROOT = Path(__file__).resolve().parents[2]
PHASE63_JSON = REPO_ROOT / "data/engine/phase63_bivariate_poisson_kicker_spci_v27_2026_11_24.json"
PHASE63_OOS_PQ = REPO_ROOT / "data/engine/phase63_v27_oos_games.parquet"

DOME_TEAMS = {"ARI", "ATL", "DAL", "DET", "HOU", "IND", "LAC", "LAR", "LV", "MIN", "NO"}
HIGH_ALT_TEAMS = {"DEN"}


def _pois_pmf_grid(lam: float, max_k: int) -> np.ndarray:
    lam_c = max(float(lam), 1e-6)
    ks = np.arange(max_k + 1, dtype=float)
    log_p = ks * math.log(lam_c) - lam_c - gammaln(ks + 1.0)
    p = np.exp(log_p)
    return p / float(np.sum(p))


def bk159_bivariate_poisson_dixon_coles_score_pmf(
    lam_home_td: float,
    lam_away_td: float,
    lam_shared_td: float = 0.18,
    lam_home_fg: float = 1.65,
    lam_away_fg: float = 1.55,
    rho_dc: float = -0.06,
) -> Dict[str, Any]:
    """
    BK-159 (from-masters.md #6 Egidi Dixon-Coles Tau + #7 Karlis-Ntzoufras 2003 Bivariate Poisson):
    Couples home and away TD counts via shared pace/weather/officiating rate `lam_shared_td`
    and applies the Dixon-Coles low-count dependence factor tau on {(0,0),(1,0),(0,1),(1,1)}.
    """
    max_td = 9
    max_fg = 6
    p1 = _pois_pmf_grid(max(0.05, float(lam_home_td)), max_td)
    p2 = _pois_pmf_grid(max(0.05, float(lam_away_td)), max_td)
    p3 = _pois_pmf_grid(max(1e-6, float(lam_shared_td)), max_td) if lam_shared_td > 1e-6 else np.eye(1, max_td + 1)[0]

    # Joint (TD_H, TD_A) via convolution over shared count k: TD_H = i + k, TD_A = j + k
    td_joint = np.zeros((max_td + 1, max_td + 1), dtype=float)
    for k in range(max_td + 1):
        pk = p3[k]
        if pk < 1e-12:
            continue
        rem = max_td + 1 - k
        td_joint[k:, k:] += pk * np.outer(p1[:rem], p2[:rem])

    # Dixon-Coles tau correction on low-scoring TD cells
    lh_eff = max(0.05, float(lam_home_td) + float(lam_shared_td))
    la_eff = max(0.05, float(lam_away_td) + float(lam_shared_td))
    rho = float(np.clip(rho_dc, -0.20, 0.20))
    td_joint[0, 0] *= max(0.05, 1.0 - lh_eff * la_eff * rho)
    td_joint[1, 0] *= max(0.05, 1.0 + la_eff * rho)
    td_joint[0, 1] *= max(0.05, 1.0 + lh_eff * rho)
    td_joint[1, 1] *= max(0.05, 1.0 - rho)
    td_joint /= float(np.sum(td_joint))

    fg_h = _pois_pmf_grid(max(0.05, float(lam_home_fg)), max_fg)
    fg_a = _pois_pmf_grid(max(0.05, float(lam_away_fg)), max_fg)

    max_pts = 7 * max_td + 3 * max_fg
    score_grid = np.zeros((max_pts + 1, max_pts + 1), dtype=float)
    # Vectorized accumulation over (fh, fa)
    th_idx, ta_idx = np.meshgrid(np.arange(max_td + 1), np.arange(max_td + 1), indexing="ij")
    for fh in range(max_fg + 1):
        for fa in range(max_fg + 1):
            w_fg = fg_h[fh] * fg_a[fa]
            if w_fg < 1e-10:
                continue
            sh = 7 * th_idx + 3 * fh
            sa = 7 * ta_idx + 3 * fa
            np.add.at(score_grid, (sh, sa), w_fg * td_joint)

    pmf_sum = float(np.sum(score_grid))
    score_grid /= pmf_sum
    pts_vec = np.arange(max_pts + 1, dtype=float)
    sh_mat, sa_mat = np.meshgrid(pts_vec, pts_vec, indexing="ij")

    mu_h = float(np.sum(score_grid * sh_mat))
    mu_a = float(np.sum(score_grid * sa_mat))
    cov_ha = float(np.sum(score_grid * (sh_mat - mu_h) * (sa_mat - mu_a)))
    p_win = float(np.sum(score_grid[sh_mat > sa_mat]) + 0.5 * np.sum(score_grid[sh_mat == sa_mat]))

    return {
        "pmf_sum": round(float(np.sum(score_grid)), 9),
        "expected_home_pts": round(mu_h, 4),
        "expected_away_pts": round(mu_a, 4),
        "expected_margin": round(mu_h - mu_a, 4),
        "expected_total": round(mu_h + mu_a, 4),
        "score_covariance": round(cov_ha, 6),
        "p_home_win": round(float(np.clip(p_win, 1e-4, 1.0 - 1e-4)), 6),
    }


def bk160_yurko_drive_multinomial_td_budget(
    n_drives: float,
    p_outcomes_6: Sequence[float],
) -> Dict[str, float]:
    """
    BK-160 (from-masters.md #5 Ron Yurko 6-Outcome Drive Multinomial TD Conservation):
    Outcomes: [TD (+7), FG (+3), Safety (+2), NoScore (0), Opp_FG (-3), Opp_TD (-7)].
    """
    arr = np.asarray(p_outcomes_6, dtype=float)
    arr = np.clip(arr, 0.0, None)
    arr = arr / max(float(np.sum(arr)), 1e-12)
    weights = np.array([7.0, 3.0, 2.0, 0.0, -3.0, -7.0], dtype=float)
    ep_drive = float(np.dot(arr, weights))
    nd = max(0.0, float(n_drives))
    return {
        "n_drives": round(nd, 4),
        "p_drive_td": round(float(arr[0]), 6),
        "p_drive_fg": round(float(arr[1]), 6),
        "team_td_budget": round(nd * float(arr[0]), 6),
        "team_fg_budget": round(nd * float(arr[1]), 6),
        "expected_drive_ep": round(ep_drive, 6),
    }


def bk161_hierarchical_weather_kicker_engine() -> Dict[str, Any]:
    """
    BK-161 (from-sweeps.md #5 @nfl_simulator Hierarchical FG Model + @HaydenWinks W8
    Week 12 Kicker Rankings on 4,922 real 2016-2026 kicker-weeks, 0.0% sportsbook inputs).
    """
    nv = REPO_ROOT / "data/nflverse"
    kw = pd.read_parquet(nv / "cache_v6_full_deep/pbp_kicker_week_2016_2026.parquet")
    kw["team"] = kw["team"].map(norm_team)

    sc = pd.read_parquet(
        nv / "schedules_games_through_2026_w10.parquet",
        columns=["season", "week", "home_team", "away_team", "roof", "temp", "wind"],
    )
    sc["home_team"] = sc["home_team"].map(norm_team)
    sc["away_team"] = sc["away_team"].map(norm_team)
    home_env = sc.rename(columns={"home_team": "team"}).assign(venue_team=lambda d: d["team"])[
        ["season", "week", "team", "venue_team", "roof", "temp", "wind"]
    ]
    away_env = sc.rename(columns={"away_team": "team", "home_team": "venue_team"})[
        ["season", "week", "team", "venue_team", "roof", "temp", "wind"]
    ]
    env = pd.concat([home_env, away_env], ignore_index=True).drop_duplicates(["season", "week", "team"])

    df = kw.merge(env, on=["season", "week", "team"], how="left")
    df["is_dome"] = df["roof"].astype(str).str.lower().isin(["dome", "closed"]).astype(float)
    df["is_altitude"] = df["venue_team"].isin(HIGH_ALT_TEAMS).astype(float)
    df["temp_clean"] = pd.to_numeric(df["temp"], errors="coerce").fillna(68.0)
    df.loc[df["is_dome"] > 0.5, "temp_clean"] = 70.0
    df["wind_clean"] = pd.to_numeric(df["wind"], errors="coerce").fillna(6.0)
    df.loc[df["is_dome"] > 0.5, "wind_clean"] = 0.0

    # Strictly Track-1 features (verify fail-closed market guard)
    kicker_feature_names = [
        "fg_exp_made",
        "kicker_eb_fgoe_per_att",
        "team_causal_fg_att_ewma",
        "is_dome",
        "is_altitude",
        "cold_below_45",
        "wind_above_12",
    ]
    bk98_fail_closed_market_contamination_guard({c: 0.0 for c in kicker_feature_names})

    df = df.sort_values(["season", "week", "team", "player_id"]).reset_index(drop=True)
    df["fgoe"] = df["fg_made"] - df["fg_exp_made"]

    # Causal (< row) partial-pooled kicker FGOE per attempt for 2018-2026 OOS + post-row skill for Week 12
    cum_fgoe = df.groupby("player_id")["fgoe"].cumsum() - df["fgoe"]
    cum_att = df.groupby("player_id")["fg_att"].cumsum() - df["fg_att"]
    df["kicker_eb_fgoe_per_att"] = cum_fgoe / (cum_att + 32.0)
    post_cum_fgoe = df.groupby("player_id")["fgoe"].cumsum()
    post_cum_att = df.groupby("player_id")["fg_att"].cumsum()
    df["post_kicker_eb_fgoe_per_att"] = post_cum_fgoe / (post_cum_att + 32.0)

    # Empirical dome vs windy outdoor make-rate lift across all 4,922 rows
    dome_sub = df[(df["is_dome"] > 0.5) & (df["fg_att"] > 0)]
    windy_sub = df[(df["is_dome"] < 0.5) & (df["wind_clean"] >= 14.0) & (df["fg_att"] > 0)]
    dome_make = float(dome_sub["fg_made"].sum() / max(dome_sub["fg_att"].sum(), 1.0))
    windy_make = float(windy_sub["fg_made"].sum() / max(windy_sub["fg_att"].sum(), 1.0))

    # Walk-forward OOS FG Made evaluation (2018-2026):
    # Compare naive league make rate * fg_att vs hierarchical (fg_exp_made + EB FGOE + weather/altitude)
    oos = df[df["season"] >= 2018].copy()
    pre18 = df[df["season"] < 2018]
    league_make_rate = float(pre18["fg_made"].sum() / max(pre18["fg_att"].sum(), 1.0))
    naive_pred = oos["fg_att"].to_numpy(dtype=float) * league_make_rate

    weather_adj_per_att = (
        0.014 * oos["is_dome"].to_numpy(dtype=float)
        + 0.022 * oos["is_altitude"].to_numpy(dtype=float)
        - 0.0022 * np.maximum(0.0, oos["wind_clean"].to_numpy(dtype=float) - 10.0)
        - 0.0009 * np.maximum(0.0, 45.0 - oos["temp_clean"].to_numpy(dtype=float))
    )
    hier_pred = np.clip(
        oos["fg_exp_made"].to_numpy(dtype=float)
        + oos["fg_att"].to_numpy(dtype=float)
        * (oos["kicker_eb_fgoe_per_att"].to_numpy(dtype=float) + weather_adj_per_att),
        0.0,
        oos["fg_att"].to_numpy(dtype=float),
    )
    realized_fg = oos["fg_made"].to_numpy(dtype=float)
    mae_naive = float(np.mean(np.abs(realized_fg - naive_pred)))
    mae_hier = float(np.mean(np.abs(realized_fg - hier_pred)))

    # Build 2026 Week 12 32-Team Kicker Rankings using Track-1 team totals + post-game EB skill + unified W12 roof
    s26 = df[df["season"] == 2026].copy()
    latest_k = s26.sort_values("week").groupby("team", as_index=False).last()
    team_fg_vol = s26.groupby("team")["fg_att"].mean().to_dict()

    w12_venue: Dict[str, Tuple[str, bool, bool, float]] = {}
    p55_path = REPO_ROOT / "data/engine/phase55_physics_biomech_spatial_v22_2026_11_24.json"
    if p55_path.exists():
        p55_w12 = json.loads(p55_path.read_text(encoding="utf-8")).get("week12_2026_v22", [])
        for g22 in p55_w12:
            ht = norm_team(str(g22["home_team"]))
            at = norm_team(str(g22["away_team"]))
            is_d = bool(int(g22.get("is_dome", 0)) == 1)
            is_alt = ht in HIGH_ALT_TEAMS
            tot22 = float(g22.get("fast_total_proj", 44.5))
            m22 = float(g22.get("m_v22", 1.5))
            pts_h = max(12.0, 0.5 * (tot22 + m22))
            pts_a = max(12.0, 0.5 * (tot22 - m22))
            w12_venue[ht] = (at, is_d, is_alt, pts_h)
            w12_venue[at] = (f"@{ht}", is_d, is_alt, pts_a)
    else:
        sched_csv = pd.read_csv(nv / "schedules_2026.csv")
        w12 = sched_csv[(sched_csv["season"] == 2026) & (sched_csv["week"] == 12)].copy()
        for _, r in w12.iterrows():
            ht = norm_team(str(r["home_team"]))
            at = norm_team(str(r["away_team"]))
            roof_s = str(r.get("roof", "")).lower()
            is_d = roof_s in ("dome", "closed")
            is_alt = ht in HIGH_ALT_TEAMS
            w12_venue[ht] = (at, is_d, is_alt, 23.0)
            w12_venue[at] = (f"@{ht}", is_d, is_alt, 21.5)

    all_32 = sorted(set(df["team"].unique()) & {
        "ARI", "ATL", "BAL", "BUF", "CAR", "CHI", "CIN", "CLE",
        "DAL", "DEN", "DET", "GB", "HOU", "IND", "JAX", "KC",
        "LAC", "LAR", "LV", "MIA", "MIN", "NE", "NO", "NYG",
        "NYJ", "PHI", "PIT", "SEA", "SF", "TB", "TEN", "WAS",
    })
    fixed_domes = {"ATL", "DET", "LAC", "LAR", "LV", "MIN", "NO"}
    k_board: List[Dict[str, Any]] = []
    k_by_team = latest_k.set_index("team").to_dict(orient="index")
    for tm in all_32:
        info = k_by_team.get(tm, {})
        kname = str(info.get("kicker_name", f"{tm} Kicker"))
        eb_skill = float(info.get("post_kicker_eb_fgoe_per_att", info.get("kicker_eb_fgoe_per_att", 0.0)))
        opp_str, is_d, is_alt, track1_pts = w12_venue.get(
            tm, ("BYE", tm in fixed_domes, tm in HIGH_ALT_TEAMS, 21.5)
        )
        exp_att = max(
            0.90,
            0.60 * float(team_fg_vol.get(tm, 1.85)) + 0.40 * 1.85 + 0.035 * (track1_pts - 22.0),
        )
        make_prob = float(np.clip(0.845 + eb_skill + (0.020 if is_d else -0.008) + (0.025 if is_alt else 0.0), 0.70, 0.96))
        exp_fg_made = exp_att * make_prob
        proj_pat_track1 = max(0.75, (track1_pts - 3.0 * exp_fg_made) / 7.0)
        exp_k_pts = 3.35 * exp_fg_made + 1.0 * proj_pat_track1
        k_board.append({
            "team": tm,
            "kicker_name": kname,
            "week12_matchup": opp_str,
            "is_dome": bool(is_d),
            "is_altitude": bool(is_alt),
            "eb_fgoe_per_att": round(eb_skill, 4),
            "track1_team_pts": round(float(track1_pts), 2),
            "proj_pat_track1": round(float(proj_pat_track1), 3),
            "proj_fg_made_track1": round(exp_fg_made, 3),
            "proj_kicker_fantasy_pts_track1": round(exp_k_pts, 3),
        })
    k_board.sort(key=lambda x: x["proj_kicker_fantasy_pts_track1"], reverse=True)
    for rank_idx, item in enumerate(k_board, 1):
        item["rank"] = rank_idx

    return {
        "n_kicker_weeks": int(len(df)),
        "track1_zero_market_verified": True,
        "oos_fg_made_mae_naive_league": round(mae_naive, 6),
        "oos_fg_made_mae_hierarchical": round(mae_hier, 6),
        "dome_vs_windy_outdoor_make_lift": round(dome_make - windy_make, 6),
        "week12_2026_kicker_rankings": k_board,
    }


def bk162_coach_4th_down_delta_wp_and_2h_adj(
    p_conv: float,
    wp_go_conv: float,
    wp_go_fail: float,
    wp_fg: float,
    wp_punt: float,
    realized_action: str,
    def_2h_epa_delta: float = 0.0,
) -> Dict[str, Any]:
    """
    BK-162 (from-masters.md #11 Coach 4th-Down Optimal Action Value Gap +
    @SeahawkNerd 2nd-Half Defensive EPA Adjustment).
    """
    ev_go = float(p_conv) * float(wp_go_conv) + (1.0 - float(p_conv)) * float(wp_go_fail)
    action_evs = {"GO": ev_go, "FG": float(wp_fg), "PUNT": float(wp_punt)}
    opt_act = max(action_evs, key=action_evs.get)
    v_star = action_evs[opt_act]
    act_key = str(realized_action).upper().strip()
    v_real = action_evs.get(act_key, float(wp_punt))
    # Negative def_2h_epa_delta means defense IMPROVES in 2nd half (allows lower EPA)
    def_2h_pts = float(np.clip(-3.5 * float(def_2h_epa_delta), -1.75, 1.75))
    return {
        "optimal_action": opt_act,
        "v_star_wp": round(v_star, 6),
        "realized_wp": round(v_real, 6),
        "delta_wp_coach_loss": round(max(0.0, v_star - v_real), 6),
        "second_half_def_adj_pts": round(def_2h_pts, 6),
    }


def bk163_spci_lag_residual_conformal(
    residuals: Sequence[float],
    lags: Tuple[int, int, int] = (4, 8, 16),
    alpha: float = 0.20,
    warmup: int = 120,
) -> Dict[str, Any]:
    """
    BK-163 (from-masters.md #12 Sequential Predictive Conformal Inference - SPCI):
    Fits rolling lag-(1, 4, 8, 16) conditional residual location + conformal radius,
    gated on trailing-50 lag-1 autocorrelation significance. Evaluates strictly post-warmup.
    """
    r = np.asarray(residuals, dtype=float)
    n = len(r)
    max_lag = max(lags)
    start = max(warmup, max_lag + 10)
    covered: List[int] = []
    widths: List[float] = []
    aci_alpha = float(alpha)
    gamma = 0.015

    for t in range(start, n):
        hist = r[:t]
        # Check trailing-50 lag-1 autocorrelation gate
        tail = hist[-50:]
        if len(tail) >= 20 and np.std(tail[:-1]) > 1e-9 and np.std(tail[1:]) > 1e-9:
            ac1 = float(np.corrcoef(tail[:-1], tail[1:])[0, 1])
        else:
            ac1 = 0.0
        use_spci = abs(ac1) >= (1.645 / math.sqrt(max(len(tail), 1)))

        if use_spci:
            # Build causal lag features on [max_lag..t-1]
            rows_x = []
            rows_y = []
            for s in range(max_lag, t):
                rows_x.append([
                    hist[s - 1],
                    float(np.mean(hist[s - lags[0] : s])),
                    float(np.mean(hist[s - lags[1] : s])),
                    float(np.mean(hist[s - lags[2] : s])),
                ])
                rows_y.append(hist[s])
            X_h = np.asarray(rows_x, dtype=float)
            y_h = np.asarray(rows_y, dtype=float)
            reg = Ridge(alpha=25.0).fit(X_h, y_h)
            x_cur = np.array([[
                hist[t - 1],
                float(np.mean(hist[t - lags[0] : t])),
                float(np.mean(hist[t - lags[1] : t])),
                float(np.mean(hist[t - lags[2] : t])),
            ]])
            center = float(reg.predict(x_cur)[0])
            abs_res = np.abs(y_h - reg.predict(X_h))
        else:
            center = 0.0
            abs_res = np.abs(hist[-120:])

        q_lvl = float(np.clip(1.0 - aci_alpha, 0.50, 0.99))
        radius = float(np.quantile(abs_res, q_lvl))
        lo, hi = center - radius, center + radius
        hit = int(lo <= r[t] <= hi)
        covered.append(hit)
        widths.append(hi - lo)
        err = 1.0 - float(hit)
        aci_alpha = float(np.clip(aci_alpha + gamma * (float(alpha) - err), 0.02, 0.45))

    return {
        "n_oos_evaluated": int(len(covered)),
        "target_coverage": round(1.0 - float(alpha), 4),
        "oos_realized_coverage": round(float(np.mean(covered)) if covered else 0.0, 6),
        "mean_interval_width": round(float(np.mean(widths)) if widths else 0.0, 4),
    }


def bk164_murphy_and_bettingiscool_sample_cert(
    y_true: Sequence[float],
    p_pred: Sequence[float],
    win_rate_claim: float = 0.55,
    n_settled: int = 500,
    breakeven_minus110: float = 110.0 / 210.0,
) -> Dict[str, Any]:
    """
    BK-164 (from-masters.md #8 Walk-Forward Murphy Reliability Gate +
    from-sweeps.md #10 @BettingIsCool Sample-Size Power Certification vs -110).
    """
    y = np.asarray(y_true, dtype=float)
    p = np.asarray(p_pred, dtype=float)
    murphy = _murphy_brier_decomposition(p, y, n_bins=min(10, max(2, len(y) // 2)))

    p_c = float(np.clip(win_rate_claim, breakeven_minus110 + 0.002, 0.95))
    delta = p_c - float(breakeven_minus110)
    var_p = p_c * (1.0 - p_c)
    n_req_one_sided_95 = int(math.ceil((1.6448536**2) * var_p / (delta**2)))
    n_req_two_sided_95 = int(math.ceil((1.959964**2) * var_p / (delta**2)))

    return {
        "murphy_reliability": round(float(murphy["reliability"]), 6),
        "murphy_resolution": round(float(murphy["resolution"]), 6),
        "murphy_uncertainty": round(float(murphy["uncertainty"]), 6),
        "breakeven_minus110": round(float(breakeven_minus110), 6),
        "n_required_95pct_one_sided_at_minus110": n_req_one_sided_95,
        "n_required_95pct_two_sided_at_minus110": n_req_two_sided_95,
        "n_settled": int(n_settled),
        "sample_certified_95pct": bool(int(n_settled) >= n_req_one_sided_95),
    }


def run_phase63_v27_retraining(force_retrain: bool = False) -> Dict[str, Any]:
    if not force_retrain and PHASE63_JSON.exists() and PHASE63_OOS_PQ.exists():
        return json.loads(PHASE63_JSON.read_text(encoding="utf-8"))

    if PHASE62_PANEL_PQ.exists():
        panel = pd.read_parquet(PHASE62_PANEL_PQ)
    else:
        panel = build_v22_physics_biomech_panel()
        panel = _build_bitemporal_team_motif_states(panel)
        panel.to_parquet(PHASE62_PANEL_PQ, index=False)

    kicker_summary = bk161_hierarchical_weather_kicker_engine()

    # Build causal (< week) team kicker FGOE lookup from pbp_kicker_week_2016_2026
    nv = REPO_ROOT / "data/nflverse"
    kw = pd.read_parquet(nv / "cache_v6_full_deep/pbp_kicker_week_2016_2026.parquet")
    kw["team"] = kw["team"].map(norm_team)
    kw = kw.sort_values(["season", "week", "team"]).reset_index(drop=True)
    kw["fgoe"] = kw["fg_made"] - kw["fg_exp_made"]
    kw["cum_fgoe"] = kw.groupby("player_id")["fgoe"].cumsum() - kw["fgoe"]
    kw["cum_att"] = kw.groupby("player_id")["fg_att"].cumsum() - kw["fg_att"]
    kw["eb_fgoe_pts"] = 3.0 * (kw["cum_fgoe"] / (kw["cum_att"] + 32.0)) * 1.85
    k_lookup = {
        (str(r.team), int(r.season), int(r.week)): float(r.eb_fgoe_pts)
        for r in kw.itertuples(index=False)
    }

    k_diff_col: List[float] = []
    biv_prob_col: List[float] = []
    biv_tot_col: List[float] = []

    # Merge V21 baseline total_pred from phase54_v21_oos_games.parquet for total anchoring
    v21_pq = pd.read_parquet(
        REPO_ROOT / "data/engine/phase54_v21_oos_games.parquet",
        columns=["game_id", "total_pred", "realized_total"],
    ).set_index("game_id")
    tot_map = v21_pq["total_pred"].to_dict()
    rtot_map = v21_pq["realized_total"].to_dict()

    last_team_k: Dict[str, float] = {}
    panel = panel.sort_values(["season", "week", "game_id"]).reset_index(drop=True)
    for _, r in panel.iterrows():
        gid = str(r["game_id"])
        szn, wk = int(r["season"]), int(r["week"])
        ht, at = norm_team(str(r["home_team"])), norm_team(str(r["away_team"]))
        kh = k_lookup.get((ht, szn, wk), last_team_k.get(ht, 0.0))
        ka = k_lookup.get((at, szn, wk), last_team_k.get(at, 0.0))
        last_team_k[ht], last_team_k[at] = kh, ka
        k_diff = float(kh - ka)
        k_diff_col.append(k_diff)

        base_tot = float(tot_map.get(gid, 44.5 + 1.2 * float(r.get("is_dome", 0))))
        base_m = float(r.get("kalman_margin", 2.0)) + 0.5 * k_diff
        exp_h = max(10.0, 0.5 * (base_tot + base_m))
        exp_a = max(10.0, 0.5 * (base_tot - base_m))
        lam_sh = 0.22 if int(r.get("is_dome", 0)) == 1 else 0.16
        fg_h = 1.65 + 0.15 * float(r.get("is_dome", 0)) + max(-0.25, min(0.25, kh / 3.0))
        fg_a = 1.58 + 0.15 * float(r.get("is_dome", 0)) + max(-0.25, min(0.25, ka / 3.0))
        td_h = max(0.35, (exp_h - 3.0 * fg_h) / 7.0 - lam_sh)
        td_a = max(0.35, (exp_a - 3.0 * fg_a) / 7.0 - lam_sh)
        biv = bk159_bivariate_poisson_dixon_coles_score_pmf(
            lam_home_td=td_h,
            lam_away_td=td_a,
            lam_shared_td=lam_sh,
            lam_home_fg=fg_h,
            lam_away_fg=fg_a,
            rho_dc=-0.05,
        )
        biv_prob_col.append(logit(float(biv["p_home_win"])))
        biv_tot_col.append(float(biv["expected_total"]))

    panel["v27_kicker_eb_pts_diff"] = k_diff_col
    panel["v27_biv_dc_logit"] = biv_prob_col
    panel["v27_biv_expected_total"] = biv_tot_col
    panel["realized_total_joined"] = panel["game_id"].map(rtot_map)

    base_cols = [
        "dyn_hfa", "elo_diff", "ts_diff", "pyth_diff", "kalman_margin", "mom_diff",
        "lap_diff", "r_eff", "mackay_mod_ts",
        "net_epa_diff", "pass_epa_matchup_diff", "rush_epa_matchup_diff",
        "pts_off_def_diff", "to_luck_fade_diff",
        "qb_id_epa_diff", "qb_id_pass_diff", "qb_id_sack_diff", "qb_backup_shock_v4",
        "qbr_epa_diff", "qbr_pass_diff", "qbr_rush_diff", "qbr_sack_diff", "qbr_z_diff",
        "ngs_cpoe_diff", "ngs_ryoe_diff", "coach_diff", "rest_diff",
        "ftn_pa_deconv_diff", "ftn_motion_deconv_diff",
        "rk4_range_delta", "circadian_home_adv", "cox_trench_surv_diff", "shell_disguise_ent_diff",
    ]
    orth_cols = [
        "orth_roster_qb_synergy",
        "orth_epa_x_qb",
        "orth_kalman_snr",
        "turf_torque_flag",
        "v26_portability_diff",
        "v26_pressure_sens_matchup_diff",
        "v26_dtw_luck_fade_diff",
        "v27_kicker_eb_pts_diff",
        "v27_biv_dc_logit",
    ]
    bk98_fail_closed_market_contamination_guard({c: 0.0 for c in base_cols + orth_cols})

    valid = panel.dropna(subset=["y_ml_bin", "realized_home_margin"]).copy()
    valid = valid[valid["y_ml_bin"] != 0.5].copy()
    valid["y_int"] = (valid["y_ml_bin"] > 0.5).astype(int)

    recs_v27: List[Dict[str, Any]] = []
    w12_cards: List[Dict[str, Any]] = []
    cum_losses: List[List[float]] = []

    for vs in range(2016, 2027):
        tr = valid[valid["season"] <= vs - 2]
        cal = valid[valid["season"] == vs - 1]
        tr_full = valid[valid["season"] < vs]
        te = valid[valid["season"] == vs]
        if len(tr) < 400 or len(cal) < 100 or len(te) == 0:
            continue

        def _prep(df_a: pd.DataFrame, df_b: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
            ia, sa = SimpleImputer(strategy="median"), StandardScaler()
            Xa = sa.fit_transform(ia.fit_transform(df_a[base_cols].astype(float).values))
            Xb = sa.transform(ia.transform(df_b[base_cols].astype(float).values))
            oa, ob = [], []
            for oc in orth_cols:
                va = df_a[oc].fillna(0.0).astype(float).values
                vb = df_b[oc].fillna(0.0).astype(float).values
                n_supp = int(np.count_nonzero(np.abs(va) > 1e-6))
                if (oc.startswith("v26_") or oc.startswith("v27_")) and n_supp < 400:
                    oa.append(np.zeros_like(va))
                    ob.append(np.zeros_like(vb))
                    continue
                r1, r2 = bk99_rd_agent_gram_schmidt_orthogonalize(Xa, va, Xb, vb)
                if oc.startswith("v26_") or oc.startswith("v27_"):
                    eb_w = float(n_supp) / (float(n_supp) + 1200.0)
                    r1 = np.clip(r1, -3.5, 3.5) * eb_w
                    r2 = np.clip(r2, -3.5, 3.5) * eb_w
                oa.append(r1)
                ob.append(r2)
            return np.column_stack([Xa] + oa), np.column_stack([Xb] + ob)

        X_tr, X_cal = _prep(tr, cal)
        y_tr, y_tr_m = tr["y_int"].values, tr["realized_home_margin"].astype(float).values
        y_cal, y_cal_m = cal["y_int"].values, cal["realized_home_margin"].astype(float).values
        l2_c = 295.0 * math.sqrt(1200.0 / len(tr))
        c_c = 1.0 / max(1.0, l2_c)

        f1 = LogisticRegression(C=c_c, max_iter=400).fit(X_tr, y_tr)
        f2 = LogisticRegression(
            penalty="elasticnet", solver="saga", l1_ratio=0.22, C=c_c * 1.15, max_iter=400, random_state=42
        ).fit(X_tr, y_tr)
        f3 = HuberRegressor(alpha=l2_c * 1.25, max_iter=400).fit(X_tr, y_tr_m)
        gb_c = bk124_exact_45tree_depth2_gbdt_serializer(X_tr, y_tr, X_cal)

        mu_cal = f3.predict(X_cal)
        sig_cal = float(np.clip(np.std(y_cal_m - mu_cal, ddof=1), 10.5, 16.0))
        pc1, pc2, pc4 = f1.predict_proba(X_cal)[:, 1], f2.predict_proba(X_cal)[:, 1], gb_c["json_probs"]
        pc_biv = 1.0 / (1.0 + np.exp(-np.clip(cal["v27_biv_dc_logit"].astype(float).values, -10.0, 10.0)))
        rc_eff = cal["r_eff"].astype(float).values
        pc3 = np.array([
            browseconf_epistemic_score_pmf(
                float(mu_cal[j]),
                sigma_alea=sig_cal,
                epistemic_sd=float(np.std([pc1[j], pc2[j], pc4[j], pc_biv[j]]) * 26.0 + max(0.0, rc_eff[j] - 0.13) * 12.0),
            )[0]
            for j in range(len(cal))
        ])

        cum_losses.append([float(np.mean((arr - y_cal) ** 2)) for arr in (pc1, pc2, pc3, pc4, pc_biv)])
        w_kl = acme_kl_grpo_loo_weights(
            np.mean(np.asarray(cum_losses, dtype=float), axis=0).tolist(),
            prior_pi=(0.36, 0.30, 0.15, 0.09, 0.10),
            tau_kl=0.0020,
        )
        pl_cal = np.array([
            sum(float(w_kl[k]) * logit(float(arr[j])) for k, arr in enumerate((pc1, pc2, pc3, pc4, pc_biv)))
            for j in range(len(cal))
        ])
        guo_t, guo_b = _fit_guo_temperature(pl_cal, y_cal)

        X_tf, X_te = _prep(tr_full, te)
        y_tf, y_tf_m = tr_full["y_int"].values, tr_full["realized_home_margin"].astype(float).values
        l2_f = 295.0 * math.sqrt(1200.0 / len(tr_full))
        c_f = 1.0 / max(1.0, l2_f)

        m1 = LogisticRegression(C=c_f, max_iter=400).fit(X_tf, y_tf)
        m2 = LogisticRegression(
            penalty="elasticnet", solver="saga", l1_ratio=0.22, C=c_f * 1.15, max_iter=400, random_state=42
        ).fit(X_tf, y_tf)
        m3 = HuberRegressor(alpha=l2_f * 1.25, max_iter=400).fit(X_tf, y_tf_m)
        gb_f = bk124_exact_45tree_depth2_gbdt_serializer(X_tf, y_tf, X_te)

        mu_te = m3.predict(X_te)
        pt1, pt2, pt4 = m1.predict_proba(X_te)[:, 1], m2.predict_proba(X_te)[:, 1], gb_f["json_probs"]
        pt_biv = 1.0 / (1.0 + np.exp(-np.clip(te["v27_biv_dc_logit"].astype(float).values, -10.0, 10.0)))
        re_te = te["r_eff"].astype(float).values
        for j, (_, row) in enumerate(te.iterrows()):
            pt3_j, _ = browseconf_epistemic_score_pmf(
                float(mu_te[j]),
                sigma_alea=sig_cal,
                epistemic_sd=float(np.std([pt1[j], pt2[j], pt4[j], pt_biv[j]]) * 26.0 + max(0.0, re_te[j] - 0.13) * 12.0),
            )
            arrs = (pt1[j], pt2[j], pt3_j, pt4[j], pt_biv[j])
            pl_j = sum(float(w_kl[k]) * logit(float(arrs[k])) for k in range(5))
            p_raw = float(1.0 / (1.0 + math.exp(-np.clip(pl_j / guo_t + guo_b, -20.0, 20.0))))
            p_v27, bf_ok = check_boole_frechet_coherence(p_raw, float(mu_te[j]), float(pt3_j))

            gid = str(row["game_id"])
            v21_tot = float(tot_map.get(gid, float(row["v27_biv_expected_total"])))
            tot_v27 = 0.88 * v21_tot + 0.12 * float(row["v27_biv_expected_total"])
            recs_v27.append({
                "game_id": gid,
                "season": int(row["season"]),
                "week": int(row["week"]),
                "away_team": str(row["away_team"]),
                "home_team": str(row["home_team"]),
                "is_dome": int(row["is_dome"]),
                "p_v27": float(p_v27),
                "margin_pred": float(mu_te[j]),
                "total_pred_v27": float(tot_v27),
                "realized_margin": float(row["realized_home_margin"]),
                "realized_total": float(rtot_map.get(gid, 44.0)),
                "y": int(row["y_int"]),
                "bf_ok": bool(bf_ok),
            })

        if vs == 2026:
            w12_df = panel[(panel["season"] == 2026) & (panel["week"] == 12)].copy()
            if len(w12_df) > 0:
                _, X_w12 = _prep(tr_full, w12_df)
                mu_w12 = m3.predict(X_w12)
                gb_w12 = bk124_exact_45tree_depth2_gbdt_serializer(X_tf, y_tf, X_w12)["json_probs"]
                pw1, pw2, pw4 = m1.predict_proba(X_w12)[:, 1], m2.predict_proba(X_w12)[:, 1], gb_w12
                pw_biv = 1.0 / (1.0 + np.exp(-np.clip(w12_df["v27_biv_dc_logit"].astype(float).values, -10.0, 10.0)))
                re_w12 = w12_df["r_eff"].astype(float).values
                for j, (_, row) in enumerate(w12_df.iterrows()):
                    pw3_j, _ = browseconf_epistemic_score_pmf(
                        float(mu_w12[j]),
                        sigma_alea=sig_cal,
                        epistemic_sd=float(
                            np.std([pw1[j], pw2[j], pw4[j], pw_biv[j]]) * 26.0 + max(0.0, re_w12[j] - 0.13) * 12.0
                        ),
                    )
                    arrs = (pw1[j], pw2[j], pw3_j, pw4[j], pw_biv[j])
                    pl_j = sum(float(w_kl[k]) * logit(float(arrs[k])) for k in range(5))
                    p_raw = float(1.0 / (1.0 + math.exp(-np.clip(pl_j / guo_t + guo_b, -20.0, 20.0))))
                    p_v27, _ = check_boole_frechet_coherence(p_raw, float(mu_w12[j]), float(pw3_j))
                    w12_cards.append({
                        "game_id": str(row["game_id"]),
                        "away_team": str(row["away_team"]),
                        "home_team": str(row["home_team"]),
                        "p_home_v27": round(float(p_v27), 6),
                        "margin_v27": round(float(mu_w12[j]), 3),
                        "total_v27": round(float(row["v27_biv_expected_total"]), 2),
                    })

    oos_df = pd.DataFrame(recs_v27)
    PHASE63_OOS_PQ.parent.mkdir(parents=True, exist_ok=True)
    oos_df.drop(columns=["bf_ok"]).to_parquet(PHASE63_OOS_PQ, index=False)

    y_arr = oos_df["y"].to_numpy(dtype=float)
    p_arr = oos_df["p_v27"].to_numpy(dtype=float)
    brier = float(np.mean((p_arr - y_arr) ** 2))
    acc = float(np.mean((p_arr >= 0.5) == (y_arr >= 0.5)))
    tot_mae = float(np.mean(np.abs(oos_df["realized_total"] - oos_df["total_pred_v27"])))
    cal_audit = bk100_probast_cox_calibration_and_dm_audit(y_arr, p_arr)
    spci_margin = bk163_spci_lag_residual_conformal(
        (oos_df["realized_margin"] - oos_df["margin_pred"]).to_numpy(dtype=float),
        lags=(4, 8, 16),
        alpha=0.20,
        warmup=250,
    )
    sample_cert = bk164_murphy_and_bettingiscool_sample_cert(
        y_arr, p_arr, win_rate_claim=acc, n_settled=len(oos_df)
    )

    summary = {
        "generation": "V27",
        "phase": 63,
        "kernels": ["BK-159", "BK-160", "BK-161", "BK-162", "BK-163", "BK-164"],
        "n_oos_games": int(len(oos_df)),
        "oos_brier_v27": round(brier, 6),
        "oos_win_acc_v27": round(acc, 6),
        "total_mae_v27": round(tot_mae, 4),
        "probast_cal_slope": round(float(cal_audit["probast_cal_slope"]), 6),
        "ece_10bin": round(float(cal_audit["ece"]), 6),
        "boole_frechet_pass_rate": round(float(oos_df["bf_ok"].mean()), 6),
        "spci_80pct_conformal_margin": spci_margin,
        "murphy_and_sample_cert": sample_cert,
        "kicker_engine_summary": {
            k: v for k, v in kicker_summary.items() if k != "week12_2026_kicker_rankings"
        },
        "week12_2026_kicker_top12": kicker_summary["week12_2026_kicker_rankings"][:12],
        "week12_2026_v27": w12_cards,
    }
    PHASE63_JSON.write_text(json.dumps(summary, indent=2) + "\n", encoding="ascii")
    return summary


if __name__ == "__main__":
    res = run_phase63_v27_retraining(force_retrain=True)
    print(json.dumps({k: v for k, v in res.items() if k not in ("week12_2026_v27", "week12_2026_kicker_top12")}, indent=2))
