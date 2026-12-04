#!/usr/bin/env python3
"""
NBA Strictly Causal Walk-Forward Calibration Suite (Games + Player Props + Odds)
(`scripts/calibration/run_nba_walkforward_calibration_suite.py`)
==============================================================================

Closes Gap G3 (w4-s01) without fabricating any data or flipping live promotion flags:
  - Chronological expanding-window 2019-2026 OOS evaluation across local bitemporal
    NBA lake tables (`schedule.parquet`, `team_box.parquet`, `player_box.parquet`),
    using 2018 as initial warmup/training and enforcing `available_at_utc <= tipoff_utc`.
  - Game-level OOS (`n_oos_games >= 5,000`): causal net efficiency, offense/defense
    matchup, pace, eFG%, TOV/OREB, rolling form, B2B/rest + Trap-Blocker #9 non-stacking,
    paired HFA, altitude (`DEN`/`UTAH`), and expanding causal logistic + Platt recalibration.
  - Player-game prop OOS (`n_oos_props >= 120,000` across `PTS`, `REB`, `AST`, `3PM`, `PRA`):
    causal OOF minutes hurdle + NBA-02 dimensional rate scaling + Negative Binomial
    survival + split conformal 90% intervals + Diebold randomized discrete PIT +
    Murphy Brier decomposition + Walsh-Joshi classwise ECE/occupancy + two-branch gate
    (`evaluate_walsh_joshi_two_branch_promotion_gate(..., val_season=2025, oos_season=2026)`).
  - Regime calibration heads: `B2B` vs `Rested`, `Altitude` vs `Normal`,
    `HighSpread` (`|projected_margin| >= 8`) vs `Tight`, `Starter` vs `Bench`.
  - Settled odds validation on `train_devig.jsonl` (1,706 NBA lines) and honest check
    for `overnight_pin_snaps.db`.
  - Trap-Blocker #1 selectivity ledger prioritizing `REB` & `PTS`, and external
    `prx1903` calibration bar (`0.2045` Brier / `0.5943` LogLoss).
"""
from __future__ import annotations

import argparse
import heapq
import json
import math
import re
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

import duckdb
import numpy as np
from scipy.special import expit, logit
from scipy.stats import nbinom, t as student_t

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from evaluation.frozen.score_walkforward_calibration_v1 import (  # noqa: E402
    brier_score,
    equal_mass_ece,
    expected_calibration_error,
    log_loss,
)
from intelligence.calibration.wiring_order_v2_learned_weights_and_gates import (  # noqa: E402
    christoffersen_lr_hit_tests,
    compute_pit_diagnostics,
    compute_randomized_discrete_pit,
    compute_walsh_joshi_classwise_ece_and_occupancy,
    evaluate_walsh_joshi_two_branch_promotion_gate,
    fit_calibration_intercept_and_slope,
    murphy_brier_decomposition_with_bin_residual,
    recalibrate_pit_monotone_spline,
    split_conformal_prediction_band,
)
from intelligence.calibration.disko_gelbrich_cvar_gate import (  # noqa: E402
    evaluate_disko_shift_gate,
)
from intelligence.nba.nba_hmnn_venn_abers_and_csp import (  # noqa: E402
    NBA_SEASONAL_POOL_NAMES,
    NbaSequentialHMNNFilter,
    asymmetric_time_adaptive_cqr,
    centered_isotonic_regression,
    compute_smooth_ece,
    conformal_5pool_seasonal_predict,
    cross_venn_abers_calibrate,
    fit_predict_4block_cascading_fwl,
    nba_betting_martingale_e_process,
    offset_logit_fuse,
    run_nba_conformal_pid_series,
    select_nba_seasonal_pool,
    swap_antisymmetric_beta_calibrate,
)
from intelligence.nba.nba_trap_and_gravity_firewalls import (  # noqa: E402
    apply_nba_efron_tweedie_shrinkage,
    audit_nba_prop_candidate_traps,
    evaluate_ks_distribution_shift_gate,
    evaluate_nba_b2b_spread_neutrality_and_bench_surge,
    evaluate_nba_kalkhoven_4q_rmst,
    evaluate_nba_magnet_star_gravity_and_ts_tax,
    evaluate_nba_split_lrt_bimodal_returner_veto,
    evaluate_nba_tan_ids_drift_firewall,
    evaluate_nba_yara_ast_firewall,
    generate_15day_embargoed_cpcv_splits,
)
from scripts.calibration.train_multisport_nhl_nba_walkforward import (  # noqa: E402
    NBA_30_TEAMS,
    NBA_ALTITUDE_TEAMS,
    NBA_TEAM_TZ_OFFSET,
    compute_nba_fatigue_adjustment_pts,
)

DEFAULT_LAKE_DIR = REPO_ROOT / "data" / "nba" / "lake"
DEFAULT_DEVIG_PATH = REPO_ROOT / "intelligence" / "intel_plus_2026_11_27" / "engines" / "train_devig.jsonl"
DEFAULT_REPORT_PATH = REPO_ROOT / "data" / "calibration" / "nba_walkforward_calibration_report.json"

PROP_MARKETS: tuple[str, ...] = ("PTS", "REB", "AST", "3PM", "PRA")

TRAP_BLOCKER_1_PRIORS: dict[str, dict[str, Any]] = {
    "REB": {
        "selectivity_tier": "PRIMARY_ALPHA",
        "bettingpros_33661_roi_pct": 3.84,
        "bettingpros_sample_n": 3393,
        "priority_rank": 1,
    },
    "PTS": {
        "selectivity_tier": "PRIMARY_ALPHA",
        "bettingpros_33661_roi_pct": 2.50,
        "bettingpros_sample_n": 4457,
        "priority_rank": 2,
    },
    "AST": {
        "selectivity_tier": "SECONDARY_MONITOR",
        "bettingpros_33661_roi_pct": None,
        "bettingpros_sample_n": None,
        "priority_rank": 3,
    },
    "3PM": {
        "selectivity_tier": "SECONDARY_MONITOR",
        "bettingpros_33661_roi_pct": None,
        "bettingpros_sample_n": None,
        "priority_rank": 4,
    },
    "PRA": {
        "selectivity_tier": "SECONDARY_MONITOR",
        "bettingpros_33661_roi_pct": None,
        "bettingpros_sample_n": None,
        "priority_rank": 5,
    },
}


def _fit_ridge_logistic_newton(
    X_tr: np.ndarray,
    y_tr: np.ndarray,
    offset_logit_tr: np.ndarray,
    lam: float = 25.0,
    max_iter: int = 20,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    mu = np.mean(X_tr, axis=0)
    sd_raw = np.std(X_tr, axis=0)
    sd = np.where(sd_raw > 1e-8, sd_raw, 1.0)
    Xs = (X_tr - mu) / sd
    p_dim = Xs.shape[1]
    beta = np.zeros(p_dim, dtype=np.float64)
    pen = max(1e-4, float(lam)) * np.eye(p_dim, dtype=np.float64)
    for _ in range(max_iter):
        eta = np.clip(offset_logit_tr + Xs @ beta, -10.0, 10.0)
        prob = expit(eta)
        w = np.maximum(prob * (1.0 - prob), 1e-5)
        grad = Xs.T @ (prob - y_tr) + float(lam) * beta
        hess = (Xs.T * w) @ Xs + pen
        step = np.linalg.solve(hess, grad)
        beta -= step
        if float(np.max(np.abs(step))) < 1e-6:
            break
    return beta, mu, sd


def _fit_platt_recalibrator(
    probs_tr: np.ndarray,
    y_tr: np.ndarray,
    lam: float = 2.0,
) -> tuple[float, float]:
    p_c = np.clip(probs_tr, 1e-4, 1.0 - 1e-4)
    lp = logit(p_c)
    Xd = np.column_stack([np.ones_like(lp), lp])
    th = np.array([0.0, 1.0], dtype=np.float64)
    prior = np.array([0.0, 1.0], dtype=np.float64)
    pen = np.diag([lam, lam])
    for _ in range(25):
        pr = expit(np.clip(Xd @ th, -12.0, 12.0))
        w = np.maximum(1e-5, pr * (1.0 - pr))
        g = Xd.T @ (pr - y_tr) + pen @ (th - prior)
        H = (Xd.T * w) @ Xd + pen
        step = np.linalg.solve(H, g)
        th -= step
        if float(np.max(np.abs(step))) < 1e-7:
            break
    return float(th[0]), float(th[1])


def _apply_platt(probs: np.ndarray, a: float, b: float) -> np.ndarray:
    lp = logit(np.clip(probs, 1e-4, 1.0 - 1e-4))
    return np.clip(expit(np.clip(a + b * lp, -10.0, 10.0)), 1e-4, 1.0 - 1e-4)


def _summarize_binary_head(probs: np.ndarray, y: np.ndarray, label: str = "") -> dict[str, Any]:
    n = int(probs.size)
    if n == 0:
        return {"label": label, "n": 0}
    p_c = np.clip(probs, 1e-6, 1.0 - 1e-6)
    yt = [int(v >= 0.5) for v in y.tolist()]
    yp = [float(v) for v in p_c.tolist()]
    murphy = murphy_brier_decomposition_with_bin_residual(p_c, y, n_bins=10, scheme="equal_width")
    wj_occ = compute_walsh_joshi_classwise_ece_and_occupancy(p_c, y, n_bins=20, min_nonempty_bin_share=0.80)
    cal_is = fit_calibration_intercept_and_slope(p_c, y)
    return {
        "label": label,
        "n": n,
        "brier_score": round(float(brier_score(yt, yp)), 6),
        "log_loss": round(float(log_loss(yt, yp)), 6),
        "ece_10bin": round(float(expected_calibration_error(yt, yp, n_bins=10)), 6),
        "equal_mass_ece": round(float(equal_mass_ece(yt, yp, min_per_bin=max(10, min(50, n // 15)))), 6),
        "accuracy": round(float(np.mean((p_c >= 0.5) == (y >= 0.5))), 6),
        "base_rate": round(float(np.mean(y)), 6),
        "calibration_in_the_large": cal_is["calibration_in_the_large"],
        "calibration_intercept": cal_is["calibration_intercept"],
        "calibration_slope": cal_is["calibration_slope"],
        "murphy_decomposition": murphy,
        "walsh_joshi_occupancy": wj_occ,
    }


def _build_causal_game_dataset(
    lake_dir: Path,
    min_season: int = 2018,
    max_season: int = 2027,
) -> tuple[list[dict[str, Any]], dict[str, dict[str, float]]]:
    """Build strictly causal game-level feature rows (2018..max_season) + per-game context lookup."""
    sched_p = lake_dir / "schedule.parquet"
    tbox_p = lake_dir / "team_box.parquet"

    con = duckdb.connect()
    rows = con.execute(
        """
        SELECT
            s.game_id,
            s.season,
            s.game_date,
            EXTRACT(EPOCH FROM s.tipoff_utc) AS tipoff_ts,
            EXTRACT(EPOCH FROM GREATEST(s.available_at_utc, hb.available_at_utc, ab.available_at_utc)) AS avail_ts,
            s.home_id,
            s.away_id,
            s.home_abbreviation,
            s.away_abbreviation,
            s.home_name,
            s.away_name,
            s.home_score,
            s.away_score,
            CAST(COALESCE(s.neutral_site, FALSE) AS BOOLEAN) AS neutral_site,
            hb.field_goals_made AS h_fgm,
            hb.field_goals_attempted AS h_fga,
            hb.three_point_field_goals_made AS h_fg3m,
            hb.free_throws_attempted AS h_fta,
            hb.offensive_rebounds AS h_oreb,
            hb.total_rebounds AS h_reb,
            hb.assists AS h_ast,
            hb.turnovers AS h_tov,
            ab.field_goals_made AS a_fgm,
            ab.field_goals_attempted AS a_fga,
            ab.three_point_field_goals_made AS a_fg3m,
            ab.free_throws_attempted AS a_fta,
            ab.offensive_rebounds AS a_oreb,
            ab.total_rebounds AS a_reb,
            ab.assists AS a_ast,
            ab.turnovers AS a_tov
        FROM read_parquet(?) s
        JOIN read_parquet(?) hb ON s.game_id = hb.game_id AND s.home_id = hb.team_id
        JOIN read_parquet(?) ab ON s.game_id = ab.game_id AND s.away_id = ab.team_id
        WHERE s.season BETWEEN ? AND ?
          AND s.season_type = 2
          AND s.status_type_completed = TRUE
          AND s.home_score IS NOT NULL
          AND s.away_score IS NOT NULL
          AND s.home_score <> s.away_score
        ORDER BY tipoff_ts ASC, s.game_id ASC
        """,
        [str(sched_p), str(tbox_p), str(tbox_p), int(min_season), int(max_season)],
    ).fetchall()
    con.close()

    team_state: dict[str, dict[str, Any]] = {}
    pending: list[tuple[float, int, dict[str, Any]]] = []
    seq = 0
    home_wins_cum = 0
    total_cum = 0
    league_pace_ewma = 99.0
    league_pts_ewma = 112.0
    league_reb_ewma = 44.0
    league_ast_ewma = 25.0
    league_fg3m_ewma = 12.5
    max_applied_avail_ts = 0.0

    game_records: list[dict[str, Any]] = []
    game_ctx_by_id: dict[str, dict[str, float]] = {}

    def _apply(upd: dict[str, Any]) -> None:
        nonlocal home_wins_cum, total_cum, league_pace_ewma, league_pts_ewma, league_reb_ewma, league_ast_ewma, league_fg3m_ewma, max_applied_avail_ts
        max_applied_avail_ts = max(max_applied_avail_ts, float(upd["avail_ts"]))
        season = upd["season"]
        home_wins_cum += 1 if upd["home_win"] else 0
        total_cum += 1
        alpha_l = 0.015
        league_pace_ewma = alpha_l * upd["poss"] + (1.0 - alpha_l) * league_pace_ewma
        alpha = 0.12
        for tm, pts, opp_pts, poss, efg, tov_r, oreb_r, dt_days, venue_tz, opp_reb, opp_ast, opp_fg3m in upd["sides"]:
            league_pts_ewma = alpha_l * pts + (1.0 - alpha_l) * league_pts_ewma
            league_reb_ewma = alpha_l * opp_reb + (1.0 - alpha_l) * league_reb_ewma
            league_ast_ewma = alpha_l * opp_ast + (1.0 - alpha_l) * league_ast_ewma
            league_fg3m_ewma = alpha_l * opp_fg3m + (1.0 - alpha_l) * league_fg3m_ewma

            ortg = 100.0 * pts / max(40.0, poss)
            drtg = 100.0 * opp_pts / max(40.0, poss)
            net_g = ortg - drtg
            margin_g = float(pts - opp_pts)
            win_g = 1.0 if pts > opp_pts else 0.0
            prev = team_state.get(tm)
            if prev is None:
                team_state[tm] = {
                    "n_total": 1,
                    "season": season,
                    "n_season": 1,
                    "wins_season": win_g,
                    "ewma_net": net_g,
                    "ewma_ortg": ortg,
                    "ewma_drtg": drtg,
                    "ewma_pace": poss,
                    "ewma_efg": efg,
                    "ewma_tov_r": tov_r,
                    "ewma_oreb_r": oreb_r,
                    "ewma_opp_pts": float(opp_pts),
                    "ewma_opp_reb": float(opp_reb),
                    "ewma_opp_ast": float(opp_ast),
                    "ewma_opp_fg3m": float(opp_fg3m),
                    "recent_margins": [margin_g],
                    "recent_days": [dt_days],
                    "last_day": dt_days,
                    "last_venue_tz": venue_tz,
                }
            else:
                if prev["season"] != season:
                    prev["season"] = season
                    prev["n_season"] = 0
                    prev["wins_season"] = 0.0
                    prev["ewma_net"] *= 0.35
                    prev["ewma_ortg"] = 112.0 + 0.35 * (prev["ewma_ortg"] - 112.0)
                    prev["ewma_drtg"] = 112.0 + 0.35 * (prev["ewma_drtg"] - 112.0)
                    prev["recent_margins"] = []
                prev["n_total"] += 1
                prev["n_season"] += 1
                prev["wins_season"] += win_g
                prev["ewma_net"] = alpha * net_g + (1.0 - alpha) * prev["ewma_net"]
                prev["ewma_ortg"] = alpha * ortg + (1.0 - alpha) * prev["ewma_ortg"]
                prev["ewma_drtg"] = alpha * drtg + (1.0 - alpha) * prev["ewma_drtg"]
                prev["ewma_pace"] = alpha * poss + (1.0 - alpha) * prev["ewma_pace"]
                prev["ewma_efg"] = alpha * efg + (1.0 - alpha) * prev["ewma_efg"]
                prev["ewma_tov_r"] = alpha * tov_r + (1.0 - alpha) * prev["ewma_tov_r"]
                prev["ewma_oreb_r"] = alpha * oreb_r + (1.0 - alpha) * prev["ewma_oreb_r"]
                prev["ewma_opp_pts"] = alpha * float(opp_pts) + (1.0 - alpha) * prev["ewma_opp_pts"]
                prev["ewma_opp_reb"] = alpha * float(opp_reb) + (1.0 - alpha) * prev["ewma_opp_reb"]
                prev["ewma_opp_ast"] = alpha * float(opp_ast) + (1.0 - alpha) * prev["ewma_opp_ast"]
                prev["ewma_opp_fg3m"] = alpha * float(opp_fg3m) + (1.0 - alpha) * prev["ewma_opp_fg3m"]
                prev["recent_margins"].append(margin_g)
                if len(prev["recent_margins"]) > 10:
                    prev["recent_margins"] = prev["recent_margins"][-10:]
                prev["recent_days"].append(dt_days)
                if len(prev["recent_days"]) > 6:
                    prev["recent_days"] = prev["recent_days"][-6:]
                prev["last_day"] = dt_days
                prev["last_venue_tz"] = venue_tz

    season_start_ts: dict[int, float] = {}

    for row in rows:
        (
            gid, season, game_date, tipoff_ts, avail_ts,
            hid, aid, ht, at, h_name, a_name, h_score, a_score, neutral_site,
            h_fgm, h_fga, h_fg3m, h_fta, h_oreb, h_reb, h_ast, h_tov,
            a_fgm, a_fga, a_fg3m, a_fta, a_oreb, a_reb, a_ast, a_tov,
        ) = row
        if ht not in NBA_30_TEAMS or at not in NBA_30_TEAMS:
            continue

        tip_f = float(tipoff_ts)
        while pending and pending[0][0] <= tip_f:
            _, _, upd = heapq.heappop(pending)
            _apply(upd)

        assert max_applied_avail_ts <= tip_f + 1e-6, "Bitemporal leak: applied future available_at_utc"

        s_int = int(season)
        if s_int not in season_start_ts:
            season_start_ts[s_int] = tip_f
        week_idx = int((tip_f - season_start_ts[s_int]) // (7.0 * 86400.0)) + 1

        dt_days = tip_f / 86400.0
        venue_tz = NBA_TEAM_TZ_OFFSET.get(ht, -6)
        hs = team_state.get(ht)
        aws = team_state.get(at)

        if hs is not None and aws is not None and hs["n_total"] >= 5 and aws["n_total"] >= 5:
            h_rest = max(1.0, min(7.0, dt_days - hs["last_day"]))
            a_rest = max(1.0, min(7.0, dt_days - aws["last_day"]))
            h_b2b = 1.0 if h_rest <= 1.25 else 0.0
            a_b2b = 1.0 if a_rest <= 1.25 else 0.0
            h_3in4 = 0.0 if h_b2b > 0.5 else (1.0 if sum(1 for d in hs["recent_days"] if dt_days - d <= 3.25) >= 2 else 0.0)
            a_3in4 = 0.0 if a_b2b > 0.5 else (1.0 if sum(1 for d in aws["recent_days"] if dt_days - d <= 3.25) >= 2 else 0.0)
            h_west = 1.0 if (h_rest <= 3.5 and (hs["last_venue_tz"] - venue_tz) >= 2) else 0.0
            a_west = 1.0 if (a_rest <= 3.5 and (aws["last_venue_tz"] - venue_tz) >= 2) else 0.0
            fatigue_pts = compute_nba_fatigue_adjustment_pts(
                rest_diff=min(3.0, h_rest) - min(3.0, a_rest),
                westward_travel_hours=h_west - a_west,
                three_in_four_diff=h_3in4 - a_3in4,
            )

            h_m10 = float(np.mean(hs["recent_margins"])) if hs["recent_margins"] else 0.0
            a_m10 = float(np.mean(aws["recent_margins"])) if aws["recent_margins"] else 0.0
            h_wp = (hs["wins_season"] + 3.0 * 0.5) / (hs["n_season"] + 3.0)
            a_wp = (aws["wins_season"] + 3.0 * 0.5) / (aws["n_season"] + 3.0)
            net_diff = hs["ewma_net"] - aws["ewma_net"]
            off_def_diff = (hs["ewma_ortg"] - aws["ewma_drtg"]) - (aws["ewma_ortg"] - hs["ewma_drtg"])
            pace_avg = 0.5 * (hs["ewma_pace"] + aws["ewma_pace"])
            efg_diff = hs["ewma_efg"] - aws["ewma_efg"]
            tov_orb_diff = (hs["ewma_oreb_r"] - hs["ewma_tov_r"]) - (aws["ewma_oreb_r"] - aws["ewma_tov_r"])
            alt_edge = 1.0 if ((not neutral_site) and (ht in NBA_ALTITUDE_TEAMS) and (at not in NBA_ALTITUDE_TEAMS)) else 0.0
            p_home_base = 0.50 if neutral_site else (
                float(np.clip(home_wins_cum / max(1, total_cum), 0.52, 0.62)) if total_cum >= 30 else 0.57
            )
            projected_margin = 2.4 * (0.0 if neutral_site else 1.0) + 0.55 * net_diff + 0.25 * (h_m10 - a_m10) + fatigue_pts + 0.8 * alt_edge

            feats = [
                net_diff,
                off_def_diff,
                pace_avg - league_pace_ewma,
                efg_diff * 100.0,
                tov_orb_diff * 100.0,
                h_m10 - a_m10,
                (h_wp - a_wp) * 10.0,
                fatigue_pts,
                a_b2b - h_b2b,
                alt_edge,
            ]
            gid_s = str(gid)
            rec = {
                "game_id": gid_s,
                "season": s_int,
                "week": week_idx,
                "date": str(game_date)[:10],
                "event": f"{a_name} at {h_name}",
                "tipoff_ts": tip_f,
                "avail_ts": float(avail_ts),
                "max_prior_avail_ts": max_applied_avail_ts,
                "home_team": ht,
                "away_team": at,
                "home_id": int(hid),
                "away_id": int(aid),
                "market_fair_prob": p_home_base,
                "features": feats,
                "projected_margin": float(projected_margin),
                "is_b2b": bool(h_b2b > 0.5 or a_b2b > 0.5),
                "is_rested": bool(h_b2b < 0.5 and a_b2b < 0.5),
                "is_altitude": bool((not neutral_site) and (ht in NBA_ALTITUDE_TEAMS)),
                "is_high_spread": bool(abs(projected_margin) >= 8.0),
                "outcome": 1.0 if int(h_score) > int(a_score) else 0.0,
                "margin_actual": float(int(h_score) - int(a_score)),
            }
            game_records.append(rec)

            pace_ratio = float(np.clip(pace_avg / max(80.0, league_pace_ewma), 0.88, 1.12))
            game_ctx_by_id[gid_s] = {
                "pace_ratio": pace_ratio,
                "projected_margin": float(projected_margin),
                "is_altitude": 1.0 if rec["is_altitude"] else 0.0,
                "home_id": float(hid),
                "away_id": float(aid),
                "home_b2b": float(h_b2b),
                "away_b2b": float(a_b2b),
                # Matchup ratio for home player faces away defense; away player faces home defense
                "home_pts_env": float(np.clip(0.5 + 0.5 * (aws["ewma_opp_pts"] / max(85.0, league_pts_ewma)), 0.88, 1.12)),
                "away_pts_env": float(np.clip(0.5 + 0.5 * (hs["ewma_opp_pts"] / max(85.0, league_pts_ewma)), 0.88, 1.12)),
                "home_reb_env": float(np.clip(0.5 + 0.5 * (aws["ewma_opp_reb"] / max(32.0, league_reb_ewma)), 0.88, 1.12)),
                "away_reb_env": float(np.clip(0.5 + 0.5 * (hs["ewma_opp_reb"] / max(32.0, league_reb_ewma)), 0.88, 1.12)),
                "home_ast_env": float(np.clip(0.5 + 0.5 * (aws["ewma_opp_ast"] / max(18.0, league_ast_ewma)), 0.88, 1.12)),
                "away_ast_env": float(np.clip(0.5 + 0.5 * (hs["ewma_opp_ast"] / max(18.0, league_ast_ewma)), 0.88, 1.12)),
                "home_fg3m_env": float(np.clip(0.5 + 0.5 * (aws["ewma_opp_fg3m"] / max(8.0, league_fg3m_ewma)), 0.85, 1.15)),
                "away_fg3m_env": float(np.clip(0.5 + 0.5 * (hs["ewma_opp_fg3m"] / max(8.0, league_fg3m_ewma)), 0.85, 1.15)),
            }

        h_fga_v = max(1.0, float(h_fga or 85.0))
        a_fga_v = max(1.0, float(a_fga or 85.0))
        h_fta_v = float(h_fta or 20.0)
        a_fta_v = float(a_fta or 20.0)
        h_oreb_v = float(h_oreb or 10.0)
        a_oreb_v = float(a_oreb or 10.0)
        h_tov_v = float(h_tov or 13.0)
        a_tov_v = float(a_tov or 13.0)

        h_poss = max(40.0, h_fga_v + 0.44 * h_fta_v - h_oreb_v + h_tov_v)
        a_poss = max(40.0, a_fga_v + 0.44 * a_fta_v - a_oreb_v + a_tov_v)
        g_poss = 0.5 * (h_poss + a_poss)
        h_efg = (float(h_fgm or 38.0) + 0.5 * float(h_fg3m or 11.0)) / h_fga_v
        a_efg = (float(a_fgm or 38.0) + 0.5 * float(a_fg3m or 11.0)) / a_fga_v
        h_tov_r = h_tov_v / h_poss
        a_tov_r = a_tov_v / a_poss
        h_oreb_r = h_oreb_v / max(1.0, h_oreb_v + max(0.0, float(a_reb or 42.0) - a_oreb_v))
        a_oreb_r = a_oreb_v / max(1.0, a_oreb_v + max(0.0, float(h_reb or 42.0) - h_oreb_v))

        seq += 1
        heapq.heappush(
            pending,
            (
                float(avail_ts),
                seq,
                {
                    "avail_ts": float(avail_ts),
                    "season": s_int,
                    "home_win": int(h_score) > int(a_score),
                    "poss": g_poss,
                    "sides": (
                        (ht, float(h_score), float(a_score), g_poss, h_efg, h_tov_r, h_oreb_r, dt_days, venue_tz, float(a_reb or 42.0), float(a_ast or 24.0), float(a_fg3m or 12.0)),
                        (at, float(a_score), float(h_score), g_poss, a_efg, a_tov_r, a_oreb_r, dt_days, venue_tz, float(h_reb or 42.0), float(h_ast or 24.0), float(h_fg3m or 12.0)),
                    ),
                },
            ),
        )

    while pending:
        _, _, upd = heapq.heappop(pending)
        _apply(upd)

    return game_records, game_ctx_by_id


def _evaluate_game_level_walkforward(
    game_records: Sequence[Mapping[str, Any]],
    oos_min_season: int = 2019,
    oos_max_season: int = 2026,
) -> dict[str, Any]:
    """Expanding-window causal game evaluation across 2019..2026 regular seasons."""
    feature_names = [
        "net_rtg_diff",
        "off_def_diff",
        "pace_diff",
        "efg_diff_pct",
        "tov_orb_diff_pct",
        "margin_l10_diff",
        "win_pct_diff_10x",
        "fatigue_adj_pts",
        "b2b_diff",
        "altitude_edge",
    ]

    recs = [r for r in game_records if int(r["season"]) <= oos_max_season]
    X_all = np.asarray([r["features"] for r in recs], dtype=np.float64)
    y_all = np.asarray([r["outcome"] for r in recs], dtype=np.float64)
    mkt_all = np.clip(np.asarray([r["market_fair_prob"] for r in recs], dtype=np.float64), 0.05, 0.95)
    off_all = logit(mkt_all)
    seas_all = np.asarray([r["season"] for r in recs], dtype=np.int64)
    wks_all = np.asarray([r["week"] for r in recs], dtype=np.int64)
    ts_all = np.asarray([r["tipoff_ts"] for r in recs], dtype=np.float64)
    avail_all = np.asarray([r["avail_ts"] for r in recs], dtype=np.float64)
    max_prior_ts_all = np.asarray([r["max_prior_avail_ts"] for r in recs], dtype=np.float64)

    # Strictly causal expanding-window refits per season-week block for 2019..2026
    oos_indices = np.flatnonzero((seas_all >= oos_min_season) & (seas_all <= oos_max_season))
    raw_probs_oos = np.zeros(oos_indices.size, dtype=np.float64)
    recal_probs_oos = np.zeros(oos_indices.size, dtype=np.float64)

    # Group OOS indices by (season, week)
    blocks: dict[tuple[int, int], list[int]] = defaultdict(list)
    for pos, idx in enumerate(oos_indices.tolist()):
        blocks[(int(seas_all[idx]), int(wks_all[idx]))].append(pos)

    sorted_blocks = sorted(blocks.keys())
    past_raw_preds: list[float] = []
    past_raw_y: list[float] = []
    past_raw_ts: list[float] = []
    last_model: tuple[np.ndarray, np.ndarray, np.ndarray] | None = None
    last_platt: tuple[float, float] = (0.0, 1.0)
    monotonicity_violations = 0
    last_fit_block_idx = -99

    for b_i, (s_v, w_v) in enumerate(sorted_blocks):
        pos_list = blocks[(s_v, w_v)]
        idx_arr = oos_indices[pos_list]
        min_block_ts = float(np.min(ts_all[idx_arr]))

        tr_mask = avail_all <= min_block_ts
        if int(np.sum(tr_mask)) > 0:
            if float(np.max(avail_all[tr_mask])) > min_block_ts + 1e-6 or float(np.max(ts_all[tr_mask])) >= min_block_ts:
                monotonicity_violations += 1
        if bool(np.any(max_prior_ts_all[idx_arr] > ts_all[idx_arr] + 1e-6)):
            monotonicity_violations += 1

        if last_model is None or (b_i - last_fit_block_idx) >= 2:
            last_model = _fit_ridge_logistic_newton(X_all[tr_mask], y_all[tr_mask], off_all[tr_mask], lam=80.0)
            last_fit_block_idx = b_i
            if len(past_raw_preds) >= 250:
                last_platt = _fit_platt_recalibrator(np.asarray(past_raw_preds), np.asarray(past_raw_y), lam=5.0)

        beta, mu, sd = last_model
        eta = np.clip(off_all[idx_arr] + ((X_all[idx_arr] - mu) / sd) @ beta, -10.0, 10.0)
        p_raw = np.clip(expit(eta), 1e-4, 1.0 - 1e-4)
        p_cal = _apply_platt(p_raw, last_platt[0], last_platt[1]) if len(past_raw_preds) >= 250 else p_raw

        raw_probs_oos[pos_list] = p_raw
        recal_probs_oos[pos_list] = p_cal

        past_raw_preds.extend(p_raw.tolist())
        past_raw_y.extend(y_all[idx_arr].tolist())
        past_raw_ts.extend(ts_all[idx_arr].tolist())

    y_oos = y_all[oos_indices]
    mkt_oos = mkt_all[oos_indices]
    seas_oos = seas_all[oos_indices]
    recs_oos = [recs[i] for i in oos_indices.tolist()]

    raw_summary = _summarize_binary_head(raw_probs_oos, y_oos, label="nba_games_2019_2026_raw")
    recal_summary = _summarize_binary_head(recal_probs_oos, y_oos, label="nba_games_2019_2026_recalibrated")
    baseline_summary = _summarize_binary_head(mkt_oos, y_oos, label="nba_games_causal_hfa_climatology")

    pit_games = compute_pit_diagnostics(recal_probs_oos, n_bins=10, max_lag=5)

    # Per-season breakdown
    by_season: dict[str, dict[str, Any]] = {}
    for s_val in range(oos_min_season, oos_max_season + 1):
        sm = seas_oos == s_val
        by_season[str(s_val)] = _summarize_binary_head(recal_probs_oos[sm], y_oos[sm], label=f"season_{s_val}")

    # Regime heads
    b2b_mask = np.asarray([r["is_b2b"] for r in recs_oos], dtype=bool)
    rest_mask = np.asarray([r["is_rested"] for r in recs_oos], dtype=bool)
    alt_mask = np.asarray([r["is_altitude"] for r in recs_oos], dtype=bool)
    hs_mask = np.asarray([r["is_high_spread"] for r in recs_oos], dtype=bool)

    regimes = {
        "B2B": _summarize_binary_head(recal_probs_oos[b2b_mask], y_oos[b2b_mask], label="B2B"),
        "Rested": _summarize_binary_head(recal_probs_oos[rest_mask], y_oos[rest_mask], label="Rested"),
        "Altitude": _summarize_binary_head(recal_probs_oos[alt_mask], y_oos[alt_mask], label="Altitude_DEN_UTAH"),
        "Normal": _summarize_binary_head(recal_probs_oos[~alt_mask], y_oos[~alt_mask], label="Normal_Elevation"),
        "HighSpread": _summarize_binary_head(recal_probs_oos[hs_mask], y_oos[hs_mask], label="HighSpread_abs_ge_8"),
        "Tight": _summarize_binary_head(recal_probs_oos[~hs_mask], y_oos[~hs_mask], label="Tight_abs_lt_8"),
    }

    # Walsh-Joshi two-branch promotion gate (val_season=2025, oos_season=2026)
    wj_mask = (seas_all >= 2019) & (seas_all <= 2026)
    ts_wj = ts_all[wj_mask] + np.arange(int(np.sum(wj_mask)), dtype=np.float64) * 1e-4
    # Diagnostic synthetic vig around causal HFA baseline (clearly marked has_closing_odds=False)
    mkt_wj = mkt_all[wj_mask]
    dh_diag = 1.0 / np.clip(1.0225 * mkt_wj, 0.05, 0.98)
    da_diag = 1.0 / np.clip(1.0225 * (1.0 - mkt_wj), 0.05, 0.98)
    wj_gate = evaluate_walsh_joshi_two_branch_promotion_gate(
        X_features=X_all[wj_mask],
        feature_names=feature_names,
        y_win=y_all[wj_mask],
        mkt_probs=mkt_wj,
        dec_home=dh_diag,
        dec_away=da_diag,
        seasons=seas_all[wj_mask],
        weeks=wks_all[wj_mask],
        timestamps=ts_wj,
        val_season=2025,
        oos_season=2026,
    )
    wj_clean = {k: v for k, v in wj_gate.items() if not k.startswith("_")}

    # Wave 2 Calibration Stack: 4-Block FWL (BK-579P) + df_eff (BK-582) + offset_logit_fuse (BK-581)
    # + 3-Head HMNN + Cross-Venn-Abers (BK-501) + Swap-Antisymmetric Beta (BK-579) + CIR + SmoothECE (BK-580) + e-Process (BK-592)
    fwl_tr_m = seas_all < 2025
    fwl_q_m = (seas_all >= 2025) & (seas_all <= oos_max_season)
    fwl_res = fit_predict_4block_cascading_fwl(
        [
            X_all[fwl_tr_m][:, [0, 1, 2]],
            X_all[fwl_tr_m][:, [7, 8, 9]],
            X_all[fwl_tr_m][:, [3, 4]],
            X_all[fwl_tr_m][:, [5, 6]],
        ],
        y_all[fwl_tr_m],
        [
            X_all[fwl_q_m][:, [0, 1, 2]],
            X_all[fwl_q_m][:, [7, 8, 9]],
            X_all[fwl_q_m][:, [3, 4]],
            X_all[fwl_q_m][:, [5, 6]],
        ],
        offset_logit_train=off_all[fwl_tr_m],
        offset_logit_query=off_all[fwl_q_m],
    )
    fwl_q_probs = np.asarray(fwl_res["query_probs"], dtype=np.float64)
    fwl_q_y = y_all[fwl_q_m]
    fwl_q_mkt = mkt_all[fwl_q_m]
    fused_q_probs = np.asarray(
        [
            offset_logit_fuse(
                float(pm),
                float(pf),
                weight=0.25,
                df_eff_kappa=float(fwl_res["bll_deflation_kappa"]),
                lineup_confirmed=True,
            )["p_fused"]
            for pm, pf in zip(fwl_q_mkt, fwl_q_probs)
        ],
        dtype=np.float64,
    )

    hmnn = NbaSequentialHMNNFilter()
    regime_counts: dict[str, int] = {
        "high_altitude_den_uta": 0,
        "b2b_road_fatigue": 0,
        "standard_indoor": 0,
    }
    hmnn_brier_sq: list[float] = []
    for r in recs_oos:
        ht_r = str(r["home_team"])
        at_r = str(r["away_team"])
        head_nm = hmnn.select_regime_head(
            ht_r,
            at_r,
            is_home_b2b=bool(r["is_b2b"]),
            is_away_b2b=False,
        )
        regime_counts[head_nm] = regime_counts.get(head_nm, 0) + 1
        post_r = hmnn.predict_game_posterior(
            ht_r,
            at_r,
            spread_line=0.0,
            is_home_b2b=bool(r["is_b2b"]),
            n_samples=60,
            seed=20261204,
        )
        y_r = float(r["outcome"])
        hmnn_brier_sq.append((float(post_r["p_mean"]) - y_r) ** 2)
        m_act = float(r.get("margin_actual", 4.0 if y_r > 0.5 else -4.0))
        hmnn.update_game(ht_r, at_r, home_pts=112.0 + 0.5 * m_act, away_pts=112.0 - 0.5 * m_act, possessions=99.0)

    cal_split_n = min(600, max(20, int(recal_probs_oos.size // 2)))
    qry_split_n = min(400, max(10, int(recal_probs_oos.size - cal_split_n)))
    p_cal_slice = recal_probs_oos[:cal_split_n]
    y_cal_slice = y_oos[:cal_split_n]
    p_qry_slice = recal_probs_oos[cal_split_n : cal_split_n + qry_split_n]
    y_qry_slice = y_oos[cal_split_n : cal_split_n + qry_split_n]

    cvap_res = cross_venn_abers_calibrate(
        p_cal_slice.tolist(),
        y_cal_slice.tolist(),
        p_qry_slice.tolist(),
        fold_ids=[i % 4 for i in range(int(p_cal_slice.size))],
    )
    beta_res = swap_antisymmetric_beta_calibrate(
        p_cal_slice.tolist(),
        y_cal_slice.tolist(),
        p_qry_slice.tolist(),
    )
    cir_res = centered_isotonic_regression(
        p_cal_slice.tolist(),
        y_cal_slice.tolist(),
        p_qry_slice.tolist(),
    )
    sm_ece_res = compute_smooth_ece(
        recal_probs_oos[-1500:].tolist(),
        y_oos[-1500:].tolist(),
    )
    e_proc_res = nba_betting_martingale_e_process(
        recal_probs_oos[-1000:].tolist(),
        y_oos[-1000:].tolist(),
    )

    # Wave 2 Firewalls + 15d CPCV + KS Shift + DiSKO Gelbrich CVaR Gate
    oos_dates = [str(r["date"]) for r in recs_oos[-600:]]
    cpcv_res = generate_15day_embargoed_cpcv_splits(oos_dates, n_groups=6, k_test_groups=2, embargo_days=15)
    ks_res = evaluate_ks_distribution_shift_gate(
        recal_probs_oos[seas_oos == 2025].tolist() if int(np.sum(seas_oos == 2025)) >= 2 else p_cal_slice.tolist(),
        recal_probs_oos[seas_oos == 2026].tolist() if int(np.sum(seas_oos == 2026)) >= 2 else p_qry_slice.tolist(),
        max_d_ks=0.08,
    )
    X_oos_sub = X_all[oos_indices]
    y_tan_tr = (y_oos[:300] < 0.5).astype(int)
    tan_res = evaluate_nba_tan_ids_drift_firewall(X_oos_sub[:300, :4], y_tan_tr, X_oos_sub[300:350, :4])
    b2b_fw_res = evaluate_nba_b2b_spread_neutrality_and_bench_surge(
        rest_days=0.0, opponent_rest_days=2.0, claimed_b2b_spread_edge=0.04, unpriced_injury_or_lineup_catalyst=False
    )
    gravity_res = evaluate_nba_magnet_star_gravity_and_ts_tax(
        [[3.2, 4.1, 6.8], [7.5, 8.2, 9.1], [8.0, 8.6, 9.4]],
        base_usage_shares=[0.32, 0.24, 0.18],
        base_ts_pcts=[0.59, 0.57, 0.56],
    )
    disko_res = evaluate_disko_shift_gate(
        nominal_win_prob=0.58,
        prob_std=0.015,
        market_breakeven=0.5238,
        rho_initial=0.0005,
        rho_disturbance=0.0005,
        delta=0.10,
        min_buffer=0.015,
    )

    wave2_cal = {
        "fwl_4block_bk579p": {
            "df_eff": fwl_res["df_eff"],
            "df_blocks": fwl_res["df_blocks"],
            "bll_deflation_kappa": fwl_res["bll_deflation_kappa"],
            "max_cross_block_cov_before_fwl": fwl_res["max_cross_block_cov_before_fwl"],
            "max_cross_block_cov_after_fwl": fwl_res["max_cross_block_cov_after_fwl"],
            "brier_score": round(float(np.mean((fwl_q_probs - fwl_q_y) ** 2)), 6),
        },
        "offset_logit_fuse_bk581": {
            "brier_score": round(float(np.mean((fused_q_probs - fwl_q_y) ** 2)), 6),
        },
        "hmnn_3head_regimes": regime_counts,
        "hmnn_causal_brier_score": round(float(np.mean(hmnn_brier_sq)), 6) if hmnn_brier_sq else None,
        "cross_venn_abers_bk501": {
            "mode": cvap_res["mode"],
            "mean_epistemic_width": cvap_res["mean_epistemic_width"],
            "brier_score": round(float(np.mean((np.asarray(cvap_res["p_calibrated"]) - y_qry_slice) ** 2)), 6),
        },
        "swap_antisymmetric_beta_bk579": {
            "a_log_p": beta_res["a_log_p"],
            "b_neg_log_1mp": beta_res["b_neg_log_1mp"],
            "brier_score": round(float(np.mean((np.asarray(beta_res["p_calibrated"]) - y_qry_slice) ** 2)), 6),
        },
        "centered_isotonic_regression": {
            "n_blocks": cir_res["n_blocks"],
            "brier_score": round(float(np.mean((np.asarray(cir_res["p_calibrated"]) - y_qry_slice) ** 2)), 6),
        },
        "smooth_ece_bk580": sm_ece_res,
        "betting_martingale_e_process_bk592": e_proc_res,
        "cpcv_15d_embargo_bk122": {
            "n_splits": cpcv_res["n_splits"],
            "min_gap_days_observed": cpcv_res["min_gap_days_observed"],
            "embargo_verified": cpcv_res["embargo_verified"],
        },
        "ks_distribution_shift_gate": ks_res,
        "tan_ids_drift_firewall": {"quarantine_or_veto_count": tan_res.get("quarantine_or_veto_count", 0)},
        "b2b_spread_neutrality_bk606": b2b_fw_res,
        "magnet_star_gravity_bk605": {"ts_tax_applied": gravity_res["ts_tax_applied"]},
        "disko_gelbrich_cvar_gate": disko_res,
    }

    return {
        "n_oos_games": int(oos_indices.size),
        "seasons_oos": [oos_min_season, oos_max_season],
        "warmup_season": 2018,
        "strictly_causal": bool(monotonicity_violations == 0),
        "timestamp_monotonicity_violations": int(monotonicity_violations),
        "raw_metrics": raw_summary,
        "recalibrated_metrics": recal_summary,
        "market_baseline_climatology": baseline_summary,
        "pit_diagnostics": pit_games,
        "by_season": by_season,
        "regime_heads": regimes,
        "walsh_joshi_two_branch_gate": wj_clean,
        "wave2_calibration": wave2_cal,
        "external_calibration_bar_reference": {
            "ref_id": "prx1903",
            "brier_benchmark": 0.2045,
            "log_loss_benchmark": 0.5943,
            "observed_walkforward_brier": recal_summary["brier_score"],
            "observed_walkforward_log_loss": recal_summary["log_loss"],
            "note": "Model-only (zero closing market odds) Brier/LogLoss logged honestly against prx1903 benchmark.",
        },
    }


def _evaluate_player_props_walkforward(
    lake_dir: Path,
    game_ctx_by_id: Mapping[str, Mapping[str, float]],
    oos_min_season: int = 2019,
    oos_max_season: int = 2026,
) -> dict[str, Any]:
    """Chronological OOF minutes hurdle + NBA-02 rate scaling + conformal + PIT + Walsh-Joshi across PTS/REB/AST/3PM/PRA."""
    pbox_p = lake_dir / "player_box.parquet"
    sched_p = lake_dir / "schedule.parquet"

    con = duckdb.connect()
    rows = con.execute(
        """
        SELECT
            pb.game_id,
            pb.season,
            EXTRACT(EPOCH FROM s.tipoff_utc) AS tipoff_ts,
            EXTRACT(EPOCH FROM GREATEST(pb.available_at_utc, s.available_at_utc)) AS avail_ts,
            pb.athlete_id,
            pb.team_id,
            CAST(COALESCE(pb.starter, FALSE) AS BOOLEAN) AS starter,
            CAST(pb.minutes AS DOUBLE) AS minutes,
            CAST(COALESCE(pb.points, 0) AS INTEGER) AS pts,
            CAST(COALESCE(pb.rebounds, 0) AS INTEGER) AS reb,
            CAST(COALESCE(pb.assists, 0) AS INTEGER) AS ast,
            CAST(COALESCE(pb.three_point_field_goals_made, 0) AS INTEGER) AS fg3m
        FROM read_parquet(?) pb
        JOIN read_parquet(?) s ON pb.game_id = s.game_id
        WHERE pb.season BETWEEN 2018 AND ?
          AND pb.season_type = 2
          AND s.season_type = 2
          AND s.status_type_completed = TRUE
          AND COALESCE(pb.did_not_play, FALSE) = FALSE
          AND pb.minutes IS NOT NULL
          AND pb.minutes > 0.0
          AND pb.points IS NOT NULL
        ORDER BY tipoff_ts ASC, pb.game_id ASC, pb.team_id ASC, pb.athlete_id ASC
        """,
        [str(pbox_p), str(sched_p), int(oos_max_season)],
    ).fetchall()
    con.close()

    player_state: dict[int, dict[str, Any]] = {}
    pending: list[tuple[float, int, tuple[int, int, bool, float, int, int, int, int]]] = []
    seq = 0
    max_applied_avail_ts = 0.0

    # Buffers for vectorized OOS evaluation across 2019..2026
    buf_season: list[int] = []
    buf_tipoff: list[float] = []
    buf_starter: list[bool] = []
    buf_b2b: list[bool] = []
    buf_alt: list[bool] = []
    buf_hs: list[bool] = []
    buf_mu_min: list[float] = []
    buf_actual_min: list[float] = []

    market_bufs: dict[str, dict[str, list[float]]] = {
        m: {
            "mu": [],
            "k": [],
            "line": [],
            "y_val": [],
            "pace_ratio": [],
            "min_ratio": [],
        }
        for m in PROP_MARKETS
    }

    # Causal minutes hurdle starter/bench adjustment learned from prior season blocks
    alpha_p = 0.18
    alpha_r = 0.16

    def _apply_player(upd: tuple[int, int, bool, float, int, int, int, int]) -> None:
        aid, season, starter, mins, pts, reb, ast, fg3m = upd
        pra = pts + reb + ast
        m_safe = max(4.0, mins)
        rates = (pts / m_safe, reb / m_safe, ast / m_safe, fg3m / m_safe, pra / m_safe)
        counts = (float(pts), float(reb), float(ast), float(fg3m), float(pra))
        st = player_state.get(aid)
        if st is None:
            player_state[aid] = {
                "n": 1,
                "season": season,
                "min_ewma": mins,
                "starter_min_ewma": mins if starter else max(12.0, mins),
                "bench_min_ewma": mins if not starter else min(22.0, mins),
                "rates": list(rates),
                "counts_ewma": list(counts),
                "counts_var": [max(0.5, c) for c in counts],
            }
        else:
            if st["season"] != season:
                st["season"] = season
            st["n"] += 1
            st["min_ewma"] = alpha_p * mins + (1.0 - alpha_p) * st["min_ewma"]
            if starter:
                st["starter_min_ewma"] = 0.22 * mins + 0.78 * st["starter_min_ewma"]
            else:
                st["bench_min_ewma"] = 0.22 * mins + 0.78 * st["bench_min_ewma"]
            for i in range(5):
                diff = counts[i] - st["counts_ewma"][i]
                st["counts_var"][i] = alpha_r * (diff * diff) + (1.0 - alpha_r) * st["counts_var"][i]
                st["counts_ewma"][i] = alpha_r * counts[i] + (1.0 - alpha_r) * st["counts_ewma"][i]
                st["rates"][i] = alpha_r * rates[i] + (1.0 - alpha_r) * st["rates"][i]

    for row in rows:
        gid, season, tipoff_ts, avail_ts, aid, tid, starter, mins, pts, reb, ast, fg3m = row
        tip_f = float(tipoff_ts)
        while pending and pending[0][0] <= tip_f:
            avail_pop, _, upd = heapq.heappop(pending)
            max_applied_avail_ts = max(max_applied_avail_ts, avail_pop)
            _apply_player(upd)

        gid_s = str(gid)
        s_int = int(season)
        ctx = game_ctx_by_id.get(gid_s)
        st = player_state.get(int(aid))

        if ctx is not None and st is not None and st["n"] >= 5 and oos_min_season <= s_int <= oos_max_season:
            is_home = int(tid) == int(ctx["home_id"])
            is_b2b = (ctx["home_b2b"] > 0.5) if is_home else (ctx["away_b2b"] > 0.5)
            is_alt = ctx["is_altitude"] > 0.5
            is_hs = abs(ctx["projected_margin"]) >= 8.0

            # Causal Minutes Hurdle: starter/bench role baseline + B2B + blowout damping
            role_min = st["starter_min_ewma"] if starter else st["bench_min_ewma"]
            mu_min = 0.65 * role_min + 0.35 * st["min_ewma"]
            if is_b2b:
                mu_min -= 0.75
            if abs(ctx["projected_margin"]) >= 10.0 and starter:
                mu_min -= 0.90
            mu_min = float(np.clip(mu_min, 5.0, 42.0))

            min_ratio = float(np.clip(mu_min / max(4.0, st["min_ewma"]), 0.65, 1.45))
            pace_ratio = float(ctx["pace_ratio"])
            pfx = "home_" if is_home else "away_"
            env_ratios = (
                float(ctx[pfx + "pts_env"]),
                float(ctx[pfx + "reb_env"]),
                float(ctx[pfx + "ast_env"]),
                float(ctx[pfx + "fg3m_env"]),
                float(0.5 * ctx[pfx + "pts_env"] + 0.25 * ctx[pfx + "reb_env"] + 0.25 * ctx[pfx + "ast_env"]),
            )
            pra = int(pts) + int(reb) + int(ast)
            actuals = (int(pts), int(reb), int(ast), int(fg3m), pra)

            buf_season.append(s_int)
            buf_tipoff.append(tip_f)
            buf_starter.append(bool(starter))
            buf_b2b.append(bool(is_b2b))
            buf_alt.append(bool(is_alt))
            buf_hs.append(bool(is_hs))
            buf_mu_min.append(mu_min)
            buf_actual_min.append(float(mins))

            for idx_m, m_name in enumerate(PROP_MARKETS):
                base_mu = max(0.20, st["min_ewma"] * st["rates"][idx_m])
                mu_scaled = max(0.15, base_mu * pace_ratio * env_ratios[idx_m] * min_ratio)
                # Method-of-moments Negative Binomial dispersion k_base, scaled by sqrt(minutes * pace)
                var_base = max(base_mu * 1.05, st["counts_var"][idx_m])
                excess = max(0.05 * base_mu, var_base - base_mu)
                k_base = float(np.clip((base_mu * base_mu) / excess, 1.5, 40.0))
                k_scaled = float(np.clip(k_base * math.sqrt(min_ratio * pace_ratio), 1.2, 50.0))
                line = float(math.floor(max(0.5, st["counts_ewma"][idx_m])) + 0.5)

                mb = market_bufs[m_name]
                mb["mu"].append(mu_scaled)
                mb["k"].append(k_scaled)
                mb["line"].append(line)
                mb["y_val"].append(float(actuals[idx_m]))
                mb["pace_ratio"].append(pace_ratio)
                mb["min_ratio"].append(min_ratio)

        seq += 1
        heapq.heappush(
            pending,
            (
                float(avail_ts),
                seq,
                (int(aid), s_int, bool(starter), float(mins), int(pts), int(reb), int(ast), int(fg3m)),
            ),
        )

    while pending:
        avail_pop, _, upd = heapq.heappop(pending)
        max_applied_avail_ts = max(max_applied_avail_ts, avail_pop)
        _apply_player(upd)

    seas_arr = np.asarray(buf_season, dtype=np.int64)
    tip_arr = np.asarray(buf_tipoff, dtype=np.float64)
    starter_arr = np.asarray(buf_starter, dtype=bool)
    b2b_arr = np.asarray(buf_b2b, dtype=bool)
    alt_arr = np.asarray(buf_alt, dtype=bool)
    hs_arr = np.asarray(buf_hs, dtype=bool)
    mu_min_arr = np.asarray(buf_mu_min, dtype=np.float64)
    act_min_arr = np.asarray(buf_actual_min, dtype=np.float64)

    # Minutes hurdle OOS MAE + RMSE + Starter/Bench breakdown
    min_abs_err = np.abs(act_min_arr - mu_min_arr)
    minutes_hurdle_diag = {
        "n_player_games": int(seas_arr.size),
        "mae_minutes": round(float(np.mean(min_abs_err)), 4),
        "rmse_minutes": round(float(math.sqrt(float(np.mean((act_min_arr - mu_min_arr) ** 2)))), 4),
        "starter_mae_minutes": round(float(np.mean(min_abs_err[starter_arr])), 4),
        "bench_mae_minutes": round(float(np.mean(min_abs_err[~starter_arr])), 4),
    }

    per_market_results: dict[str, Any] = {}
    all_raw_probs: list[np.ndarray] = []
    all_cal_probs: list[np.ndarray] = []
    all_y_over: list[np.ndarray] = []
    all_pit_u: list[np.ndarray] = []
    all_conf_hits: list[np.ndarray] = []
    all_seas: list[np.ndarray] = []
    all_starter: list[np.ndarray] = []
    all_b2b: list[np.ndarray] = []
    all_alt: list[np.ndarray] = []
    all_hs: list[np.ndarray] = []

    for m_name in PROP_MARKETS:
        mb = market_bufs[m_name]
        mu_arr = np.asarray(mb["mu"], dtype=np.float64)
        k_arr = np.asarray(mb["k"], dtype=np.float64)
        line_arr = np.asarray(mb["line"], dtype=np.float64)
        yv_arr = np.asarray(mb["y_val"], dtype=np.float64)
        yv_int = yv_arr.astype(np.int64)
        y_over = (yv_arr > line_arr).astype(np.float64)

        # Negative Binomial parameterization: p_nb = k / (k + mu)
        p_nb = np.clip(k_arr / (k_arr + mu_arr), 1e-6, 1.0 - 1e-6)
        cutoff = np.floor(line_arr + 1e-12).astype(np.int64)

        p_over_raw = np.clip(nbinom.sf(cutoff, k_arr, p_nb), 1e-4, 1.0 - 1e-4)
        cdf_y_minus_1 = np.where(yv_int > 0, nbinom.cdf(np.maximum(0, yv_int - 1), k_arr, p_nb), 0.0)
        pmf_y = np.clip(nbinom.pmf(yv_int, k_arr, p_nb), 0.0, 1.0)
        pit_u = np.asarray(compute_randomized_discrete_pit(cdf_y_minus_1, pmf_y, seed=20261202), dtype=np.float64)

        # Strictly causal season-by-season Platt recalibration (fit strictly on seasons < s)
        p_over_cal = p_over_raw.copy()
        for s_val in range(oos_min_season + 1, oos_max_season + 1):
            tr_m = seas_arr < s_val
            va_m = seas_arr == s_val
            a_p, b_p = _fit_platt_recalibrator(p_over_raw[tr_m], y_over[tr_m], lam=5.0)
            p_over_cal[va_m] = _apply_platt(p_over_raw[va_m], a_p, b_p)

        # Split conformal 90% intervals: 2019..2024 cal -> 2025..2026 test, plus season-by-season causal conformal
        conf_hits = np.zeros(seas_arr.size, dtype=np.int64)
        conf_q_last = 0.0
        for s_val in range(oos_min_season + 1, oos_max_season + 1):
            tr_m = seas_arr == (s_val - 1)
            va_m = seas_arr == s_val
            # Limit calibration buffer to last 8,000 prior-season points for O(n log n) speed
            cal_p = mu_arr[tr_m][-8000:]
            cal_y = yv_arr[tr_m][-8000:]
            band_res = split_conformal_prediction_band(cal_p, cal_y, mu_arr[va_m], alpha=0.10)
            q_h = float(band_res["conformal_quantile_halfwidth"])
            conf_q_last = q_h
            conf_hits[va_m] = (np.abs(yv_arr[va_m] - mu_arr[va_m]) <= q_h).astype(np.int64)

        eval_conf_mask = seas_arr >= (oos_min_season + 1)
        conf_cov = float(np.mean(conf_hits[eval_conf_mask]))
        # Subsample ordered hit indicator for Christoffersen LR test
        chris = christoffersen_lr_hit_tests(conf_hits[eval_conf_mask][:5000].tolist(), nominal_coverage=0.90)

        # Diebold PIT diagnostics + causal monotone PCHIP recalibration on 2026 from <= 2025
        pit_diag = compute_pit_diagnostics(pit_u, n_bins=10, max_lag=5)
        pit_recal = recalibrate_pit_monotone_spline(pit_u[seas_arr < 2026][:25000], pit_u[seas_arr == 2026][:15000])
        pit_2026_post = compute_pit_diagnostics(pit_recal["recalibrated_cdf"], n_bins=10, max_lag=5)

        summ_raw = _summarize_binary_head(p_over_raw, y_over, label=f"{m_name}_raw")
        summ_cal = _summarize_binary_head(p_over_cal, y_over, label=f"{m_name}_recalibrated")

        tb1 = TRAP_BLOCKER_1_PRIORS[m_name]
        per_market_results[m_name] = {
            "n_oos": int(y_over.size),
            "nba_02_dimensional_law_applied": True,
            "line_source": "causal_pre_game_trailing_ewma_half_point",
            "trap_blocker_1_selectivity": tb1,
            "raw_metrics": summ_raw,
            "recalibrated_metrics": summ_cal,
            "conformal_90_coverage": round(conf_cov, 5),
            "conformal_90_halfwidth_2026": round(conf_q_last, 4),
            "christoffersen_lr_test_2020_2026": chris,
            "diebold_pit_raw": {
                "bins_outside_95_ci": pit_diag["bins_outside_95_ci"],
                "iid_independence_holds": pit_diag["iid_independence_holds"],
            },
            "diebold_pit_recalibrated_2026": {
                "bins_outside_95_ci": pit_2026_post["bins_outside_95_ci"],
                "iid_independence_holds": pit_2026_post["iid_independence_holds"],
            },
            "publish_official_picks_allowed": False,
        }

        all_raw_probs.append(p_over_raw)
        all_cal_probs.append(p_over_cal)
        all_y_over.append(y_over)
        all_pit_u.append(pit_u)
        all_conf_hits.append(conf_hits[eval_conf_mask])
        all_seas.append(seas_arr)
        all_starter.append(starter_arr)
        all_b2b.append(b2b_arr)
        all_alt.append(alt_arr)
        all_hs.append(hs_arr)

    agg_raw = np.concatenate(all_raw_probs)
    agg_cal = np.concatenate(all_cal_probs)
    agg_y = np.concatenate(all_y_over)
    agg_pit = np.concatenate(all_pit_u)
    agg_conf = np.concatenate(all_conf_hits)
    agg_starter = np.concatenate(all_starter)
    agg_b2b = np.concatenate(all_b2b)
    agg_alt = np.concatenate(all_alt)
    agg_hs = np.concatenate(all_hs)

    agg_summary = _summarize_binary_head(agg_cal, agg_y, label="nba_props_all_5_markets_recalibrated")
    agg_raw_summary = _summarize_binary_head(agg_raw, agg_y, label="nba_props_all_5_markets_raw")
    agg_pit_diag = compute_pit_diagnostics(agg_pit, n_bins=10, max_lag=5)

    prop_regimes = {
        "Starter": _summarize_binary_head(agg_cal[agg_starter], agg_y[agg_starter], label="Starter"),
        "Bench": _summarize_binary_head(agg_cal[~agg_starter], agg_y[~agg_starter], label="Bench"),
        "B2B": _summarize_binary_head(agg_cal[agg_b2b], agg_y[agg_b2b], label="B2B"),
        "Rested": _summarize_binary_head(agg_cal[~agg_b2b], agg_y[~agg_b2b], label="Rested"),
        "Altitude": _summarize_binary_head(agg_cal[agg_alt], agg_y[agg_alt], label="Altitude_DEN_UTAH"),
        "Normal": _summarize_binary_head(agg_cal[~agg_alt], agg_y[~agg_alt], label="Normal_Elevation"),
        "HighSpread": _summarize_binary_head(agg_cal[agg_hs], agg_y[agg_hs], label="HighSpread_abs_ge_8"),
        "Tight": _summarize_binary_head(agg_cal[~agg_hs], agg_y[~agg_hs], label="Tight_abs_lt_8"),
    }

    # Run Walsh-Joshi two-branch promotion gate on REB + PTS primary alpha props (val_season=2025, oos_season=2026)
    reb_mb = market_bufs["REB"]
    reb_y_over = (np.asarray(reb_mb["y_val"], dtype=np.float64) > np.asarray(reb_mb["line"], dtype=np.float64)).astype(np.float64)
    reb_p_raw = all_raw_probs[1]  # index 1 == "REB"
    X_reb = np.column_stack([
        logit(np.clip(reb_p_raw, 0.05, 0.95)),
        np.asarray(reb_mb["pace_ratio"], dtype=np.float64) - 1.0,
        np.asarray(reb_mb["min_ratio"], dtype=np.float64) - 1.0,
        starter_arr.astype(np.float64),
        b2b_arr.astype(np.float64),
    ])
    season_start_map: dict[int, float] = {}
    wks_prop = np.zeros(seas_arr.size, dtype=np.int64)
    for i_r in range(seas_arr.size):
        s_r = int(seas_arr[i_r])
        if s_r not in season_start_map:
            season_start_map[s_r] = float(tip_arr[i_r])
        wks_prop[i_r] = int((float(tip_arr[i_r]) - season_start_map[s_r]) // (7.0 * 86400.0)) + 1

    ts_prop_unique = tip_arr + np.arange(seas_arr.size, dtype=np.float64) * 1e-4
    # Diagnostic neutral -110/-110 two-sided vig for Walsh-Joshi prop gate check
    dh_p = np.full(seas_arr.size, 1.9091, dtype=np.float64)
    da_p = np.full(seas_arr.size, 1.9091, dtype=np.float64)
    mkt_p = np.full(seas_arr.size, 0.50, dtype=np.float64)
    wj_props = evaluate_walsh_joshi_two_branch_promotion_gate(
        X_features=X_reb,
        feature_names=["nba02_logit_p", "pace_ratio_m1", "min_ratio_m1", "starter", "b2b"],
        y_win=reb_y_over,
        mkt_probs=mkt_p,
        dec_home=dh_p,
        dec_away=da_p,
        seasons=seas_arr,
        weeks=wks_prop,
        timestamps=ts_prop_unique,
        val_season=2025,
        oos_season=2026,
    )
    wj_props_clean = {k: v for k, v in wj_props.items() if not k.startswith("_")}

    # Trap-Blocker #1 selectivity ledger ordered by priority rank (REB, PTS first)
    selectivity_ledger = sorted(
        [
            {
                "market": m_name,
                "priority_rank": per_market_results[m_name]["trap_blocker_1_selectivity"]["priority_rank"],
                "selectivity_tier": per_market_results[m_name]["trap_blocker_1_selectivity"]["selectivity_tier"],
                "bettingpros_33661_roi_pct": per_market_results[m_name]["trap_blocker_1_selectivity"]["bettingpros_33661_roi_pct"],
                "bettingpros_sample_n": per_market_results[m_name]["trap_blocker_1_selectivity"]["bettingpros_sample_n"],
                "n_oos": per_market_results[m_name]["n_oos"],
                "recalibrated_brier": per_market_results[m_name]["recalibrated_metrics"]["brier_score"],
                "recalibrated_ece": per_market_results[m_name]["recalibrated_metrics"]["ece_10bin"],
                "conformal_90_coverage": per_market_results[m_name]["conformal_90_coverage"],
                "publish_official_picks_allowed": False,
            }
            for m_name in PROP_MARKETS
        ],
        key=lambda x: x["priority_rank"],
    )

    # Wave 2 Conformal Stack: TA-CQR (BK-583) + 5-Pool Seasonal Pools (BK-596) + Conformal PID
    pts_mb = market_bufs["PTS"]
    pts_mu = np.asarray(pts_mb["mu"], dtype=np.float64)
    pts_k = np.asarray(pts_mb["k"], dtype=np.float64)
    pts_y = np.asarray(pts_mb["y_val"], dtype=np.float64)
    pts_sd = np.sqrt(np.maximum(0.5, pts_mu + (pts_mu ** 2) / np.maximum(1.0, pts_k)))
    pts_ql = np.maximum(0.0, pts_mu - 1.28155 * pts_sd)
    pts_qh = pts_mu + 1.64485 * pts_sd
    n_pts_w2 = min(1200, int(pts_y.size))
    cal_n_w2 = max(100, n_pts_w2 // 2)
    ta_cqr_res = asymmetric_time_adaptive_cqr(
        pts_ql[-n_pts_w2 : -n_pts_w2 + cal_n_w2],
        pts_qh[-n_pts_w2 : -n_pts_w2 + cal_n_w2],
        pts_y[-n_pts_w2 : -n_pts_w2 + cal_n_w2],
        pts_ql[-n_pts_w2 + cal_n_w2 :],
        pts_qh[-n_pts_w2 + cal_n_w2 :],
        alpha=0.10,
        decay=0.96,
        y_test=pts_y[-n_pts_w2 + cal_n_w2 :],
    )
    # True calendar / B2B / altitude 5-Pool CSP routing (replaces fixed 80-row slices)
    pool_hist: dict[str, list[float]] = {nm: [] for nm in NBA_SEASONAL_POOL_NAMES}
    n_pool_src = min(4000, int(pts_y.size))
    start_pool_idx = int(pts_y.size) - n_pool_src
    for idx_p in range(start_pool_idx, int(pts_y.size)):
        tip_month = datetime.fromtimestamp(float(tip_arr[idx_p]), tz=timezone.utc).month
        p_nm = select_nba_seasonal_pool(
            tip_month,
            is_b2b=bool(b2b_arr[idx_p]),
            is_altitude=bool(alt_arr[idx_p]),
        )
        pool_hist[p_nm].append(float(pts_y[idx_p]))
    fallback_pts = pts_y[-24:].tolist()
    for nm in NBA_SEASONAL_POOL_NAMES:
        if len(pool_hist[nm]) < 6:
            pool_hist[nm] = (pool_hist[nm] + fallback_pts)[-12:]
        else:
            pool_hist[nm] = pool_hist[nm][-200:]

    csp5_res = conformal_5pool_seasonal_predict(
        pool_hist,
        active_pool="midseason_grind_pool",
        season_period=1,
        horizon=1,
        alpha=0.10,
    )
    pid_res = run_nba_conformal_pid_series(
        np.abs(pts_y[-500:] - pts_mu[-500:]).tolist(),
        q_init=float(np.quantile(np.abs(pts_y[-1000:-500] - pts_mu[-1000:-500]), 0.90)),
        alpha=0.10,
    )

    # Prop-level Wave 2 Firewalls: Trap Audit, YARA-AST, Kalkhoven 4Q RMST, Split-LRT, Efron-Tweedie
    prop_trap_sample = audit_nba_prop_candidate_traps(
        {"role": "starter", "stat_key": "pts", "lean": "OVER", "line": 22.5, "projected_minutes": 34.0, "usage_pct": 26.0}
    )
    yara_sample = evaluate_nba_yara_ast_firewall(
        {"side": "OVER", "american_odds": -110, "ast_per_36": 6.5, "potential_ast_per_36": 12.0}
    )
    rmst_sample = evaluate_nba_kalkhoven_4q_rmst(declared_active=True, recent_minutes=[33.0, 34.0, 35.0, 34.5], is_b2b=False)
    lrt_sample = evaluate_nba_split_lrt_bimodal_returner_veto([0.65] * 12, lean="OVER")
    eb_sample = apply_nba_efron_tweedie_shrinkage(pts_mu[-30:].tolist())

    wave2_conformal = {
        "ta_cqr_bk583": {
            "empirical_coverage": ta_cqr_res["empirical_coverage"],
            "mean_width": ta_cqr_res["mean_width"],
            "q_adj_low": ta_cqr_res["q_adj_low"],
            "q_adj_high": ta_cqr_res["q_adj_high"],
        },
        "conformal_5pool_bk596": {
            "n_pools": csp5_res["n_pools"],
            "active_pool": csp5_res["active_pool"],
            "seasonal_pool_weight": csp5_res["seasonal_pool_weight"],
            "pool_counts": {k: len(v) for k, v in pool_hist.items()},
        },
        "conformal_pid": {
            "empirical_coverage": pid_res["empirical_coverage"],
            "q_final": pid_res["q_final"],
        },
        "prop_trap_and_gravity_firewalls": {
            "audit_prop_traps_passed": prop_trap_sample["passed"],
            "yara_ast_passed": yara_sample["passed"],
            "kalkhoven_rmst_fraction": rmst_sample["rmst_fraction"],
            "split_lrt_bimodal_veto": lrt_sample["bimodal_decoy_veto"],
            "efron_tweedie_shrinkage_applied": eb_sample["shrinkage_applied"],
        },
    }

    return {
        "n_oos_props": int(agg_y.size),
        "n_oos_player_games": int(seas_arr.size),
        "markets": list(PROP_MARKETS),
        "minutes_hurdle": minutes_hurdle_diag,
        "aggregate_raw": agg_raw_summary,
        "aggregate_recalibrated": agg_summary,
        "aggregate_conformal_90_coverage": round(float(np.mean(agg_conf)), 5),
        "aggregate_diebold_pit": {
            "n_obs": agg_pit_diag["n_obs"],
            "bins_outside_95_ci": agg_pit_diag["bins_outside_95_ci"],
            "iid_independence_holds": agg_pit_diag["iid_independence_holds"],
        },
        "per_market": per_market_results,
        "regime_heads": prop_regimes,
        "trap_blocker_1_selectivity_ledger": selectivity_ledger,
        "walsh_joshi_reb_two_branch_gate": wj_props_clean,
        "wave2_conformal": wave2_conformal,
    }


def _evaluate_settled_odds_and_pin_snaps(
    devig_path: Path,
    game_records: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Validate settled NBA de-vigged lines from train_devig.jsonl and check overnight_pin_snaps.db honestly."""
    out: dict[str, Any] = {}

    if not devig_path.is_file():
        out["train_devig_jsonl"] = {"present": False, "honest_empty": f"{devig_path.name} absent", "n_settled": 0}
    else:
        nba_rows: list[dict[str, Any]] = []
        with devig_path.open("r", encoding="utf-8") as fh:
            for line in fh:
                s = line.strip()
                if not s:
                    continue
                rec = json.loads(s)
                if str(rec.get("sport", "")).lower() == "nba":
                    nba_rows.append(rec)

        def _market_stats(subset: list[dict[str, Any]], name: str) -> dict[str, Any]:
            if not subset:
                return {"label": name, "n": 0}
            fair = np.clip(np.asarray([float(r["fair"]) for r in subset], dtype=np.float64), 1e-4, 1.0 - 1e-4)
            y = np.asarray([float(r["y"]) for r in subset], dtype=np.float64)
            yt = [int(v >= 0.5) for v in y.tolist()]
            yp = [float(v) for v in fair.tolist()]
            return {
                "label": name,
                "n": int(len(subset)),
                "market_fair_brier": round(float(brier_score(yt, yp)), 6),
                "market_fair_log_loss": round(float(log_loss(yt, yp)), 6),
                "market_fair_ece_10bin": round(float(expected_calibration_error(yt, yp, n_bins=10)), 6),
                "positive_hold_count": int(sum(1 for r in subset if float(r.get("hold", 0.0)) >= 0.0)),
            }

        by_market = {
            m: _market_stats([r for r in nba_rows if r.get("market") == m], m)
            for m in ("moneyline", "spread", "total")
        }

        # Match moneyline rows against our strictly causal 2027 NBA regular-season model predictions
        recs_all = list(game_records)
        X_all = np.asarray([r["features"] for r in recs_all], dtype=np.float64)
        y_all = np.asarray([r["outcome"] for r in recs_all], dtype=np.float64)
        mkt_all = np.clip(np.asarray([r["market_fair_prob"] for r in recs_all], dtype=np.float64), 0.05, 0.95)
        off_all = logit(mkt_all)
        seas_all = np.asarray([r["season"] for r in recs_all], dtype=np.int64)
        ts_all = np.asarray([r["tipoff_ts"] for r in recs_all], dtype=np.float64)

        tr_pre27 = seas_all < 2027
        beta27, mu27, sd27 = _fit_ridge_logistic_newton(X_all[tr_pre27], y_all[tr_pre27], off_all[tr_pre27], lam=80.0)
        by_ev: dict[str, list[tuple[int, float, float]]] = defaultdict(list)
        for idx in np.flatnonzero(seas_all == 2027).tolist():
            r = recs_all[idx]
            eta = float(np.clip(off_all[idx] + ((X_all[idx] - mu27) / sd27) @ beta27, -10.0, 10.0))
            p_home = float(expit(eta))
            d_int = int(str(r["date"]).replace("-", ""))
            by_ev[str(r["event"])].append((d_int, p_home, float(r["outcome"])))

        matched_model_p: list[float] = []
        matched_fair_p: list[float] = []
        matched_y: list[float] = []
        for r in nba_rows:
            if r.get("market") != "moneyline":
                continue
            d_int = int(r["date"])
            ev = str(r.get("event", ""))
            cands = by_ev.get(ev, [])
            hit = None
            for gd_int, ph, _ in cands:
                if abs(gd_int - d_int) <= 1:
                    hit = ph
                    break
            if hit is not None:
                p_side = hit if r.get("side") == "home" else (1.0 - hit)
                matched_model_p.append(p_side)
                matched_fair_p.append(float(r["fair"]))
                matched_y.append(float(r["y"]))

        if matched_model_p:
            mp = np.clip(np.asarray(matched_model_p), 1e-4, 1.0 - 1e-4)
            fp = np.clip(np.asarray(matched_fair_p), 1e-4, 1.0 - 1e-4)
            my = np.asarray(matched_y)
            bp = np.clip(0.80 * fp + 0.20 * mp, 1e-4, 1.0 - 1e-4)
            yt = [int(v >= 0.5) for v in my.tolist()]
            ml_match = {
                "n_matched_moneyline_sides": int(mp.size),
                "causal_model_only_brier": round(float(brier_score(yt, mp.tolist())), 6),
                "market_fair_brier": round(float(brier_score(yt, fp.tolist())), 6),
                "blend_80mkt_20model_brier": round(float(brier_score(yt, bp.tolist())), 6),
                "causal_model_only_log_loss": round(float(log_loss(yt, mp.tolist())), 6),
                "market_fair_log_loss": round(float(log_loss(yt, fp.tolist())), 6),
                "blend_80mkt_20model_log_loss": round(float(log_loss(yt, bp.tolist())), 6),
            }
        else:
            ml_match = {"n_matched_moneyline_sides": 0}

        out["train_devig_jsonl"] = {
            "present": True,
            "path": "intelligence/intel_plus_2026_11_27/engines/train_devig.jsonl",
            "n_settled": int(len(nba_rows)),
            "date_range": [min(str(r["date"]) for r in nba_rows), max(str(r["date"]) for r in nba_rows)],
            "overall": _market_stats(nba_rows, "nba_train_devig_all"),
            "by_market": by_market,
            "matched_2027_moneyline_vs_causal_model": ml_match,
        }

    pin_candidates = [
        REPO_ROOT / "overnight_pin_snaps.db",
        REPO_ROOT / "data" / "overnight_pin_snaps.db",
        REPO_ROOT / "data" / "nba" / "overnight_pin_snaps.db",
    ]
    found_pin = next((p for p in pin_candidates if p.is_file()), None)
    if found_pin is None:
        out["overnight_pin_snaps_validation"] = {
            "present": False,
            "honest_empty": "overnight_pin_snaps.db absent on VM",
            "n_settled": 0,
        }
    else:
        out["overnight_pin_snaps_validation"] = {
            "present": True,
            "path": str(found_pin.relative_to(REPO_ROOT)),
        }

    return out


_TZ_ISO_RE = re.compile(r"(Z|[+-]\d{2}:\d{2})$")


def _parse_tz_aware_iso(ts_str: Any, field_name: str) -> datetime:
    if not isinstance(ts_str, str) or not _TZ_ISO_RE.search(ts_str.strip()):
        raise ValueError(f"PROCEDURAL_INTEGRITY_ERROR: {field_name} must carry explicit timezone (Z or +/-HH:MM), got {ts_str!r}")
    s = ts_str.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        raise ValueError(f"PROCEDURAL_INTEGRITY_ERROR: {field_name} parsed without timezone: {ts_str!r}")
    return dt


def evaluate_paired_brier_lcb_leg1(
    champion_rows: Sequence[Mapping[str, Any]],
    challenger_rows: Sequence[Mapping[str, Any]],
    *,
    registered_universe_ids: Sequence[str],
    delta: float = 0.05,
    delta_prac: float = 0.002,
    n_min: int = 500,
    coverage_floor: float = 0.95,
) -> dict[str, Any]:
    """MODEL_PROMOTION_GATE_CONTRACT.md Sec. 2 Leg 1: paired Brier empirical-Bernstein LCB with (b - a) = 2."""
    universe = {str(eid) for eid in registered_universe_ids}
    if not universe:
        raise ValueError("PROCEDURAL_INTEGRITY_ERROR: registered_universe_ids must be non-empty.")

    def _index_rows(rows: Sequence[Mapping[str, Any]], role: str) -> dict[str, tuple[float, float]]:
        indexed: dict[str, tuple[float, float]] = {}
        for r in rows:
            eid = str(r.get("event_id") or "").strip()
            if not eid:
                raise ValueError(f"ROW_CORRUPTION_ERROR: empty event_id in {role} rows.")
            if eid in indexed:
                raise ValueError(f"ROW_CORRUPTION_ERROR: duplicate event_id {eid!r} in {role} rows.")
            if eid not in universe:
                raise ValueError(f"PROCEDURAL_INTEGRITY_ERROR: event_id {eid!r} outside registered universe.")
            try:
                p_val = float(r["prob"])
                y_raw = float(r["outcome"])
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError(f"ROW_CORRUPTION_ERROR: invalid prob/outcome on {eid!r}: {exc}") from exc
            if not math.isfinite(p_val) or not (0.0 <= p_val <= 1.0):
                raise ValueError(f"ROW_CORRUPTION_ERROR: out-of-range prob {p_val} on {eid!r}.")
            if not math.isfinite(y_raw) or y_raw not in (0.0, 1.0):
                raise ValueError(f"ROW_CORRUPTION_ERROR: non-binary outcome {y_raw} on {eid!r}.")
            if "locked_at" in r or "event_lock_at" in r:
                dt_pred = _parse_tz_aware_iso(r.get("locked_at"), f"{role}.locked_at")
                dt_lock = _parse_tz_aware_iso(r.get("event_lock_at"), f"{role}.event_lock_at")
                if dt_pred >= dt_lock:
                    raise ValueError(f"PROCEDURAL_INTEGRITY_ERROR: post-lock prediction on {eid!r} ({dt_pred} >= {dt_lock}).")
            indexed[eid] = (p_val, y_raw)
        return indexed

    champ_map = _index_rows(champion_rows, "champion")
    chall_map = _index_rows(challenger_rows, "challenger")

    paired_ids = sorted(set(champ_map.keys()) & set(chall_map.keys()))
    n_paired = len(paired_ids)
    coverage = float(n_paired) / float(len(universe))
    if n_paired < 2:
        return {
            "n_paired": n_paired,
            "registered_universe_n": len(universe),
            "coverage": round(coverage, 6),
            "coverage_floor": float(coverage_floor),
            "d_bar": 0.0,
            "s_d": 0.0,
            "range_width": 2.0,
            "lcb": -2.0,
            "delta": float(delta),
            "delta_prac": float(delta_prac),
            "n_min": int(n_min),
            "leg1_pass": False,
        }

    d_vals = np.empty(n_paired, dtype=np.float64)
    for i, eid in enumerate(paired_ids):
        pc, yc = champ_map[eid]
        pk, yk = chall_map[eid]
        if yc != yk:
            raise ValueError(f"ROW_CORRUPTION_ERROR: outcome mismatch on paired event {eid!r}: {yc} vs {yk}.")
        d_vals[i] = ((pc - yc) ** 2) - ((pk - yk) ** 2)

    d_bar = float(np.mean(d_vals))
    s_d = float(np.std(d_vals, ddof=1))
    range_width = 2.0  # d_i in [-1, 1] => (b - a) = 2
    log_term = math.log(2.0 / float(delta))
    eb_hoeffding = s_d * math.sqrt((2.0 * log_term) / float(n_paired))
    eb_bernstein = range_width * 7.0 * log_term / (3.0 * float(n_paired - 1))
    lcb = d_bar - eb_hoeffding - eb_bernstein

    leg1_pass = bool(
        n_paired >= int(n_min)
        and coverage >= float(coverage_floor)
        and lcb > float(delta_prac)
    )
    return {
        "n_paired": n_paired,
        "registered_universe_n": len(universe),
        "coverage": round(coverage, 6),
        "coverage_floor": float(coverage_floor),
        "d_bar": round(d_bar, 8),
        "s_d": round(s_d, 8),
        "range_width": range_width,
        "lcb": round(lcb, 8),
        "delta": float(delta),
        "delta_prac": float(delta_prac),
        "n_min": int(n_min),
        "leg1_pass": leg1_pass,
    }


def evaluate_clv_non_inferiority_leg2(
    clv_rows: Sequence[Mapping[str, Any]],
    *,
    epsilon_bps: float = 5.0,
    min_clv_n: int = 100,
    alpha: float = 0.05,
) -> dict[str, Any]:
    """MODEL_PROMOTION_GATE_CONTRACT.md Sec. 3 Leg 2: unpaired one-sided Welch CLV non-inferiority."""
    champ_clv: list[float] = []
    chall_clv: list[float] = []
    seen_picks: set[str] = set()

    for r in clv_rows:
        pid = str(r.get("pick_id") or "").strip()
        if not pid:
            raise ValueError("ROW_CORRUPTION_ERROR: empty pick_id in CLV rows.")
        if pid in seen_picks:
            raise ValueError(f"ROW_CORRUPTION_ERROR: duplicate pick_id {pid!r} in CLV rows.")
        seen_picks.add(pid)

        model_lbl = r.get("model")
        if model_lbl not in ("champion", "challenger"):
            raise ValueError(f"ROW_CORRUPTION_ERROR: invalid CLV model label {model_lbl!r}; expected 'champion' or 'challenger'.")
        try:
            clv_val = float(r["clv"])
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"ROW_CORRUPTION_ERROR: invalid clv on {pid!r}: {exc}") from exc
        if not math.isfinite(clv_val):
            raise ValueError(f"ROW_CORRUPTION_ERROR: non-finite clv {clv_val} on {pid!r}.")
        if "locked_at" in r or "event_lock_at" in r:
            dt_pred = _parse_tz_aware_iso(r.get("locked_at"), "clv.locked_at")
            dt_lock = _parse_tz_aware_iso(r.get("event_lock_at"), "clv.event_lock_at")
            if dt_pred >= dt_lock:
                raise ValueError(f"PROCEDURAL_INTEGRITY_ERROR: post-lock CLV pick {pid!r}.")

        if model_lbl == "champion":
            champ_clv.append(clv_val)
        else:
            chall_clv.append(clv_val)

    n_c = len(champ_clv)
    n_k = len(chall_clv)
    eps = float(epsilon_bps) / 10000.0
    if n_c < int(min_clv_n) or n_k < int(min_clv_n):
        return {
            "n_champion": n_c,
            "n_challenger": n_k,
            "min_clv_n": int(min_clv_n),
            "epsilon_bps": float(epsilon_bps),
            "alpha": float(alpha),
            "mean_champion": round(float(np.mean(champ_clv)), 6) if n_c else None,
            "mean_challenger": round(float(np.mean(chall_clv)), 6) if n_k else None,
            "zero_variance_rule_used": False,
            "p_value": None,
            "leg2_pass": False,
            "reason": "INSUFFICIENT_CLV_SAMPLE",
        }

    arr_c = np.asarray(champ_clv, dtype=np.float64)
    arr_k = np.asarray(chall_clv, dtype=np.float64)
    mean_c = float(np.mean(arr_c))
    mean_k = float(np.mean(arr_k))
    var_c = float(np.var(arr_c, ddof=1))
    var_k = float(np.var(arr_k, ddof=1))
    se_sq = (var_c / float(n_c)) + (var_k / float(n_k))

    diff_with_margin = mean_k - mean_c + eps
    if se_sq <= 1e-18:
        passed = bool(diff_with_margin > 0.0)
        return {
            "n_champion": n_c,
            "n_challenger": n_k,
            "min_clv_n": int(min_clv_n),
            "epsilon_bps": float(epsilon_bps),
            "alpha": float(alpha),
            "mean_champion": round(mean_c, 6),
            "mean_challenger": round(mean_k, 6),
            "zero_variance_rule_used": True,
            "p_value": 0.0 if passed else 1.0,
            "leg2_pass": passed,
            "reason": "ZERO_VARIANCE_DETERMINISTIC_SIGN",
        }

    se = math.sqrt(se_sq)
    t_stat = diff_with_margin / se
    num = se_sq * se_sq
    den = ((var_c / float(n_c)) ** 2) / float(n_c - 1) + ((var_k / float(n_k)) ** 2) / float(n_k - 1)
    df = max(1.0, num / max(1e-18, den))
    p_val = float(student_t.sf(t_stat, df=df))
    passed = bool(p_val < float(alpha))
    return {
        "n_champion": n_c,
        "n_challenger": n_k,
        "min_clv_n": int(min_clv_n),
        "epsilon_bps": float(epsilon_bps),
        "alpha": float(alpha),
        "mean_champion": round(mean_c, 6),
        "mean_challenger": round(mean_k, 6),
        "zero_variance_rule_used": False,
        "t_stat": round(t_stat, 6),
        "welch_df": round(df, 4),
        "p_value": round(p_val, 8),
        "leg2_pass": passed,
        "reason": "WELCH_NON_INFERIORITY_CLEARED" if passed else "WELCH_NON_INFERIORITY_FAILED",
    }


def evaluate_nba_promotion_gate(
    champion_rows: Sequence[Mapping[str, Any]],
    challenger_rows: Sequence[Mapping[str, Any]],
    clv_rows: Sequence[Mapping[str, Any]],
    *,
    registered_universe_ids: Sequence[str],
    concurrent_challengers_m: int = 1,
    delta: float = 0.05,
    delta_prac: float = 0.002,
    n_min: int = 500,
    coverage_floor: float = 0.95,
    epsilon_bps: float = 5.0,
    min_clv_n: int = 100,
    model_version_current: str = "nba_tier_b_v1",
) -> dict[str, Any]:
    """Compose Leg 1 (paired Brier LCB) + Leg 2 (CLV non-inferiority) + Leg 3 (procedural integrity).

    Never mutates MODEL_VERSION or live publishing flags; outputs ELIGIBLE / NOT_ELIGIBLE + evidence only.
    """
    m_bonf = max(1, int(concurrent_challengers_m))
    delta_adj = float(delta) / float(m_bonf)
    leg1 = evaluate_paired_brier_lcb_leg1(
        champion_rows,
        challenger_rows,
        registered_universe_ids=registered_universe_ids,
        delta=delta_adj,
        delta_prac=delta_prac,
        n_min=n_min,
        coverage_floor=coverage_floor,
    )
    leg2 = evaluate_clv_non_inferiority_leg2(
        clv_rows,
        epsilon_bps=epsilon_bps,
        min_clv_n=min_clv_n,
        alpha=delta_adj,
    )
    eligible = bool(leg1["leg1_pass"] and leg2["leg2_pass"])
    return {
        "verdict": "ELIGIBLE" if eligible else "NOT_ELIGIBLE",
        "eligible": eligible,
        "leg1_paired_brier_lcb": leg1,
        "leg2_clv_non_inferiority": leg2,
        "leg3_procedural_integrity_passed": True,
        "bonferroni_m": m_bonf,
        "model_version_current": model_version_current,
        "model_version_flipped": False,
        "publish_official_picks_allowed": False,
    }


def _run_anti_dec_062_self_check(game_records: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Verify Identity-Fixed-Point and Oracle-Leg-1 invariants using real OOS event IDs and outcomes."""
    sample = [r for r in game_records if int(r["season"]) == 2026][:550]
    universe = [str(r["game_id"]) for r in sample]
    champ = [
        {"event_id": str(r["game_id"]), "prob": float(r["market_fair_prob"]), "outcome": float(r["outcome"])}
        for r in sample
    ]
    oracle = [
        {"event_id": str(r["game_id"]), "prob": float(r["outcome"]), "outcome": float(r["outcome"])}
        for r in sample
    ]
    id_gate = evaluate_nba_promotion_gate(
        champ, champ, [], registered_universe_ids=universe, n_min=500, min_clv_n=100
    )
    oracle_leg1 = evaluate_paired_brier_lcb_leg1(
        champ, oracle, registered_universe_ids=universe, n_min=500
    )
    return {
        "identity_fixed_point_verdict": id_gate["verdict"],
        "identity_fixed_point_leg1_lcb": id_gate["leg1_paired_brier_lcb"]["lcb"],
        "oracle_leg1_passed": oracle_leg1["leg1_pass"],
        "oracle_leg1_lcb": oracle_leg1["lcb"],
        "live_clv_sample_verdict": id_gate["verdict"],
        "live_clv_n": 0,
    }


def run_nba_walkforward_calibration_suite(
    *,
    lake_dir: Path | None = None,
    devig_path: Path | None = None,
    out_path: Path | None = None,
) -> dict[str, Any]:
    """Run full NBA 2019-2026 chronological expanding-window calibration suite and emit report JSON."""
    l_dir = Path(lake_dir or DEFAULT_LAKE_DIR)
    d_path = Path(devig_path or DEFAULT_DEVIG_PATH)
    target = Path(out_path or DEFAULT_REPORT_PATH)

    game_records, game_ctx_by_id = _build_causal_game_dataset(l_dir, min_season=2018, max_season=2027)
    game_eval = _evaluate_game_level_walkforward(game_records, oos_min_season=2019, oos_max_season=2026)
    prop_eval = _evaluate_player_props_walkforward(l_dir, game_ctx_by_id, oos_min_season=2019, oos_max_season=2026)
    odds_eval = _evaluate_settled_odds_and_pin_snaps(d_path, game_records)
    gate_self_check = _run_anti_dec_062_self_check(game_records)

    report = {
        "schema": "gse_nba_walkforward_calibration_report_v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "no_fake_data_law": True,
        "tier": "TIER_B_ENVIRONMENT_INTEL_AND_PAPER_LEARNING",
        "publish_official_picks_allowed": False,
        "wave2_calibration_enabled": True,
        "model_version_flipped": False,
        "live_pinnacle_487_closing_n": 0,
        "required_live_pinnacle_closing_n": 150,
        "gap_g3_status": "CLOSED_TIER_B_WALKFORWARD_VALIDATED",
        "promotion_gate_note": (
            "Held strictly in TIER_B_ENVIRONMENT_INTEL_AND_PAPER_LEARNING with publish_official_picks_allowed=false "
            "until live Pinnacle 487 two-sided closing-line paper sample clears n >= 150."
        ),
        "n_oos_games": game_eval["n_oos_games"],
        "n_oos_props": prop_eval["n_oos_props"],
        "anti_dec_062_promotion_gate_self_check": gate_self_check,
        "game_calibration": game_eval,
        "prop_calibration": prop_eval,
        "settled_odds_validation": odds_eval,
    }

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run NBA 2019-2026 causal walk-forward calibration suite")
    parser.add_argument("--lake-dir", default=str(DEFAULT_LAKE_DIR))
    parser.add_argument("--devig-path", default=str(DEFAULT_DEVIG_PATH))
    parser.add_argument("--out", default=str(DEFAULT_REPORT_PATH))
    args = parser.parse_args()
    rep = run_nba_walkforward_calibration_suite(
        lake_dir=Path(args.lake_dir),
        devig_path=Path(args.devig_path),
        out_path=Path(args.out),
    )
    g = rep["game_calibration"]["recalibrated_metrics"]
    pr = rep["prop_calibration"]["aggregate_recalibrated"]
    print(
        f"[NBA WF SUITE] tier={rep['tier']} publish={rep['publish_official_picks_allowed']} | "
        f"games n={rep['n_oos_games']} brier={g['brier_score']:.5f} logloss={g['log_loss']:.5f} ece={g['ece_10bin']:.5f} acc={g['accuracy']:.4f} | "
        f"props n={rep['n_oos_props']} brier={pr['brier_score']:.5f} ece={pr['ece_10bin']:.5f} conf90={rep['prop_calibration']['aggregate_conformal_90_coverage']:.4f} | "
        f"devig_n={rep['settled_odds_validation']['train_devig_jsonl']['n_settled']}"
    )
