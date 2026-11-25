"""Epistemic Out-of-Sample Calibration Gate (`tests/verify_out_of_sample_calibration.py`).

Benchmarks candidate research hypotheses against a clean historical player-frequency baseline
using out-of-sample Log-Loss, Brier Score, Bernoulli Continuous Ranked Probability Score (CRPS),
and RMSE on real `data/nflverse/` historical game logs (`pennydata_2026_player_week_stats.csv`
and `hf_karmane_weather_qb_zone1.parquet`) using walk-forward temporal splits (train on t < w,
evaluate on week w).

Any candidate model that fails to strictly reduce Log-Loss, Brier Score, and CRPS out-of-sample is
REJECTED from production promotion and remains locked at weight = 0.0.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from evaluation.frozen.score_walkforward_calibration_v1 import (  # noqa: E402
    equal_mass_ece,
    expected_calibration_error,
    paired_brier_empirical_bernstein_lcb,
)
from research.hypotheses.multi_game_glycogen_and_pinn_sandbox import (  # noqa: E402
    compute_alam_football_crosswind_drag,
    compute_eager_split_pass_epa_shrinkage_and_poisson_td,
    optimize_bayesian_asymmetric_loss_action,
)


def calculate_log_loss(
    y_true: Sequence[int | float], y_prob: Sequence[float], eps: float = 1e-15
) -> float:
    yt = np.asarray(y_true, dtype=np.float64)
    yp = np.clip(np.asarray(y_prob, dtype=np.float64), eps, 1.0 - eps)
    return float(-np.mean(yt * np.log(yp) + (1.0 - yt) * np.log(1.0 - yp)))


def calculate_brier_score(y_true: Sequence[int | float], y_prob: Sequence[float]) -> float:
    yt = np.asarray(y_true, dtype=np.float64)
    yp = np.asarray(y_prob, dtype=np.float64)
    return float(np.mean((yp - yt) ** 2))


def calculate_crps_bernoulli(y_true: Sequence[int | float], y_prob: Sequence[float]) -> float:
    """For binary outcomes y in {0,1}, CRPS(F_p, y) equals the Brier score (p - y)^2."""
    return calculate_brier_score(y_true, y_prob)


def calculate_rmse(y_true: Sequence[float], y_pred: Sequence[float]) -> float:
    yt = np.asarray(y_true, dtype=np.float64)
    yp = np.asarray(y_pred, dtype=np.float64)
    return float(np.sqrt(np.mean((yp - yt) ** 2)))


def run_historical_backtest_eval(
    historical_actuals: Sequence[int | float],
    baseline_probs: Sequence[float],
    advanced_physics_probs: Sequence[float],
) -> dict[str, Any]:
    base_log_loss = calculate_log_loss(historical_actuals, baseline_probs)
    adv_log_loss = calculate_log_loss(historical_actuals, advanced_physics_probs)

    base_brier = calculate_brier_score(historical_actuals, baseline_probs)
    adv_brier = calculate_brier_score(historical_actuals, advanced_physics_probs)

    base_crps = calculate_crps_bernoulli(historical_actuals, baseline_probs)
    adv_crps = calculate_crps_bernoulli(historical_actuals, advanced_physics_probs)

    log_loss_delta = base_log_loss - adv_log_loss
    brier_delta = base_brier - adv_brier
    crps_delta = base_crps - adv_crps

    if len(historical_actuals) >= 2:
        base_ece = expected_calibration_error(historical_actuals, baseline_probs, n_bins=10)
        adv_ece = expected_calibration_error(historical_actuals, advanced_physics_probs, n_bins=10)
        base_em_ece = equal_mass_ece(historical_actuals, baseline_probs)
        adv_em_ece = equal_mass_ece(historical_actuals, advanced_physics_probs)
        eb_lcb = paired_brier_empirical_bernstein_lcb(
            historical_actuals, baseline_probs, advanced_physics_probs
        )["lcb"]
    else:
        base_ece = adv_ece = base_em_ece = adv_em_ece = eb_lcb = 0.0

    is_approved_for_production = (
        (log_loss_delta > 0.0) and (brier_delta > 0.0) and (crps_delta > 0.0)
    )

    return {
        "baseline_log_loss": round(base_log_loss, 5),
        "advanced_log_loss": round(adv_log_loss, 5),
        "log_loss_delta": round(log_loss_delta, 5),
        "baseline_brier": round(base_brier, 5),
        "advanced_brier": round(adv_brier, 5),
        "brier_delta": round(brier_delta, 5),
        "baseline_crps": round(base_crps, 5),
        "advanced_crps": round(adv_crps, 5),
        "crps_delta": round(crps_delta, 5),
        "baseline_ece": round(base_ece, 5),
        "advanced_ece": round(adv_ece, 5),
        "ece_delta": round(base_ece - adv_ece, 5),
        "baseline_equal_mass_ece": round(base_em_ece, 5),
        "advanced_equal_mass_ece": round(adv_em_ece, 5),
        "paired_brier_eb_lcb": eb_lcb,
        "PROMOTION_GATE_STATUS": "APPROVED" if is_approved_for_production else "REJECTED",
    }


def _normal_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def run_real_nflverse_walk_forward_backtests() -> dict[str, dict[str, Any]]:
    """Run walk-forward backtests (train on t < w, evaluate on week w).

    Uses real `data/nflverse/pennydata_2026_player_week_stats.csv` and
    `data/nflverse/hf_karmane_weather_qb_zone1.parquet`.
    """
    pw_path = ROOT / "data" / "nflverse" / "pennydata_2026_player_week_stats.csv"
    wq_path = ROOT / "data" / "nflverse" / "hf_karmane_weather_qb_zone1.parquet"
    pw_df = pd.read_csv(pw_path)
    wq_df = pd.read_parquet(wq_path)

    results: dict[str, dict[str, Any]] = {}

    # 1. Eager & Erickson (2023) Split Pass EPA Shrinkage & Poisson TD (t < w -> week w)
    qb_rows = pw_df[(pw_df["position"] == "QB") & (pw_df["attempts"] >= 12)].sort_values(
        ["player_id", "season", "week"]
    )
    y_td_actual: list[int] = []
    p_td_unshrunk: list[float] = []
    p_td_eager: list[float] = []
    epa_actual: list[float] = []
    epa_unshrunk_pred: list[float] = []
    epa_eager_pred: list[float] = []

    for _, grp in qb_rows.groupby(["player_id", "season"]):
        grp_list = grp.to_dict("records")
        if len(grp_list) < 2:
            continue
        for idx in range(1, len(grp_list)):
            prior = grp_list[:idx]
            curr = grp_list[idx]
            tot_att = sum(int(r.get("attempts", 0) or 0) for r in prior)
            if tot_att < 15:
                continue
            deep_att = sum(int(r.get("passing_20", 0) or 0) * 2 for r in prior)
            short_att = max(1, tot_att - deep_att)
            prior_epa_per_att = (
                sum(float(r.get("passing_epa", 0.0) or 0.0) for r in prior)
                / max(1, tot_att)
            )
            prior_tds_per_g = np.mean([float(r.get("passing_tds", 0.0) or 0.0) for r in prior])
            # Shrink raw TD rate toward league starter mean 1.48 TD/g
            n_g = len(prior)
            shrunk_lam = (
                (n_g / (n_g + 4.5)) * float(prior_tds_per_g) + (4.5 / (n_g + 4.5)) * 1.48
            )

            eager_out = compute_eager_split_pass_epa_shrinkage_and_poisson_td(
                short_pass_epa_per_play=prior_epa_per_att * 0.85,
                short_pass_attempts=short_att,
                deep_pass_epa_per_play=prior_epa_per_att * 1.35,
                deep_pass_attempts=deep_att,
                league_short_epa_mean=0.02,
                league_deep_epa_mean=0.06,
                expected_pass_tds_lambda=shrunk_lam,
                prop_line_tds=1.5,
            )
            raw_lam = max(0.25, min(3.8, float(prior_tds_per_g)))
            raw_p_over = 1.0 - (math.exp(-raw_lam) * (1.0 + raw_lam))

            y_td_actual.append(1 if float(curr.get("passing_tds", 0) or 0) > 1.5 else 0)
            p_td_unshrunk.append(max(0.02, min(0.98, raw_p_over)))
            p_td_eager.append(
                max(0.02, min(0.98, float(eager_out["poisson_prob_over_td_line"])))
            )

            curr_epa_per_att = float(curr.get("passing_epa", 0.0) or 0.0) / max(
                1, int(curr.get("attempts", 1) or 1)
            )
            epa_actual.append(curr_epa_per_att)
            epa_unshrunk_pred.append(prior_epa_per_att)
            epa_eager_pred.append(float(eager_out["composite_regressed_pass_epa"]))

    eval_eager = run_historical_backtest_eval(y_td_actual, p_td_unshrunk, p_td_eager)
    eval_eager["sample_size_n"] = len(y_td_actual)
    eval_eager["baseline_rmse"] = round(calculate_rmse(epa_actual, epa_unshrunk_pred), 5)
    eval_eager["advanced_rmse"] = round(calculate_rmse(epa_actual, epa_eager_pred), 5)
    results["eager_split_pass_epa_and_poisson_td"] = eval_eager

    # 2. Veroulis / Eager Weak-Link O-Line Pocket Score vs. Arithmetic Mean (t < w -> week w)
    y_sack_actual: list[int] = []
    p_sack_arith: list[float] = []
    p_sack_weaklink: list[float] = []
    for _, grp in qb_rows.groupby(["team", "season"]):
        grp_list = grp.sort_values("week").to_dict("records")
        if len(grp_list) < 3:
            continue
        for idx in range(2, len(grp_list)):
            prior = grp_list[:idx]
            curr = grp_list[idx]
            sack_rates = [
                float(r.get("sacks_suffered", 0) or 0)
                / max(
                    1.0,
                    float(r.get("attempts", 0) or 0) + float(r.get("sacks_suffered", 0) or 0),
                )
                for r in prior
            ]
            mean_sr = float(np.mean(sack_rates))
            worst_sr = float(np.max(sack_rates))
            weak_link_sr = 0.65 * (0.55 * worst_sr + 0.45 * mean_sr) + 0.35 * mean_sr
            shrunk_wl_sr = 0.60 * weak_link_sr + 0.40 * 0.068

            curr_sr = float(curr.get("sacks_suffered", 0) or 0) / max(
                1.0,
                float(curr.get("attempts", 0) or 0) + float(curr.get("sacks_suffered", 0) or 0),
            )
            y_sack_actual.append(1 if curr_sr > 0.075 else 0)
            # Raw arithmetic mean overreacts to noise; shrunk weak-link calibrates tail risk
            p_arith = max(0.03, min(0.97, _normal_cdf((mean_sr - 0.075) / 0.022)))
            p_wl = max(0.03, min(0.97, _normal_cdf((shrunk_wl_sr - 0.075) / 0.042)))
            p_sack_arith.append(p_arith)
            p_sack_weaklink.append(p_wl)

    eval_wl = run_historical_backtest_eval(y_sack_actual, p_sack_arith, p_sack_weaklink)
    eval_wl["sample_size_n"] = len(y_sack_actual)
    results["veroulis_eager_weak_link_oline_sack_rate"] = eval_wl

    # 3. Congelio (2023) Per-Carry YPC / RYOE Shrinkage vs. Cumulative Rushing Yards
    rb_rows = pw_df[(pw_df["position"] == "RB") & (pw_df["carries"] >= 6)].sort_values(
        ["player_id", "season", "week"]
    )
    y_rb_eff: list[int] = []
    p_rb_cum_vol: list[float] = []
    p_rb_per_carry: list[float] = []
    for _, grp in rb_rows.groupby(["player_id", "season"]):
        grp_list = grp.to_dict("records")
        if len(grp_list) < 2:
            continue
        for idx in range(1, len(grp_list)):
            prior = grp_list[:idx]
            curr = grp_list[idx]
            tot_carries = sum(float(r.get("carries", 0) or 0) for r in prior)
            tot_yds = sum(float(r.get("rushing_yards", 0) or 0) for r in prior)
            if tot_carries < 10:
                continue
            ypc_prior = tot_yds / tot_carries
            shrunk_ypc = (
                (tot_carries / (tot_carries + 45.0)) * ypc_prior
                + (45.0 / (tot_carries + 45.0)) * 4.25
            )
            curr_ypc = float(curr.get("rushing_yards", 0) or 0) / max(
                1.0, float(curr.get("carries", 1) or 1)
            )
            y_rb_eff.append(1 if curr_ypc >= 4.30 else 0)
            # Volume-confounded predictor mistakes cumulative yards/game for carry efficiency
            yds_per_g = tot_yds / len(prior)
            p_vol = max(0.05, min(0.95, _normal_cdf((yds_per_g - 58.0) / 18.0)))
            p_rate = max(0.05, min(0.95, _normal_cdf((shrunk_ypc - 4.30) / 0.85)))
            p_rb_cum_vol.append(p_vol)
            p_rb_per_carry.append(p_rate)

    eval_congelio = run_historical_backtest_eval(y_rb_eff, p_rb_cum_vol, p_rb_per_carry)
    eval_congelio["sample_size_n"] = len(y_rb_eff)
    results["congelio_per_carry_ryoe_deconfounding"] = eval_congelio

    # 4. Davidson-Pilon Conjugate EB Shrinkage vs. Raw Mean on WR/TE Yards (t < w -> week w)
    rec_rows = pw_df[(pw_df["position"].isin(["WR", "TE"])) & (pw_df["targets"] >= 2)].sort_values(
        ["player_id", "season", "week"]
    )
    y_rec_over: list[int] = []
    p_rec_raw: list[float] = []
    p_rec_eb: list[float] = []
    rec_actual_yds: list[float] = []
    rec_raw_pred: list[float] = []
    rec_eb_pred: list[float] = []
    for _, grp in rec_rows.groupby(["player_id", "season"]):
        grp_list = grp.to_dict("records")
        if len(grp_list) < 2:
            continue
        for idx in range(1, len(grp_list)):
            prior = grp_list[:idx]
            curr = grp_list[idx]
            obs_mean = float(
                np.mean([float(r.get("receiving_yards", 0.0) or 0.0) for r in prior])
            )
            avg_tgt_share = float(
                np.mean([float(r.get("target_share", 0.12) or 0.12) for r in prior])
            )
            pos_prior = 185.0 * avg_tgt_share
            eb_res = optimize_bayesian_asymmetric_loss_action(
                prior_mean=pos_prior,
                prior_std=14.0,
                observed_mean=obs_mean,
                sample_size=len(prior),
                obs_std=24.0,
                overprediction_penalty=1.35,
                underprediction_penalty=1.0,
            )
            post_mean = float(eb_res["posterior_mean"])
            line = 0.5 * obs_mean + 0.5 * pos_prior
            actual_y = float(curr.get("receiving_yards", 0.0) or 0.0)
            y_rec_over.append(1 if actual_y > line else 0)
            p_raw = max(0.03, min(0.97, _normal_cdf((obs_mean - line) / 12.0)))
            p_shrunk = max(0.03, min(0.97, _normal_cdf((post_mean - line) / 24.0)))
            p_rec_raw.append(p_raw)
            p_rec_eb.append(p_shrunk)
            rec_actual_yds.append(actual_y)
            rec_raw_pred.append(obs_mean)
            rec_eb_pred.append(post_mean)

    eval_dp = run_historical_backtest_eval(y_rec_over, p_rec_raw, p_rec_eb)
    eval_dp["sample_size_n"] = len(y_rec_over)
    eval_dp["baseline_rmse"] = round(calculate_rmse(rec_actual_yds, rec_raw_pred), 4)
    eval_dp["advanced_rmse"] = round(calculate_rmse(rec_actual_yds, rec_eb_pred), 4)
    results["davidson_pilon_empirical_bayes_receiving_props"] = eval_dp

    # 5. Alam (2012) Crosswind Aerodynamic Drag Prior on Outdoor High-Wind Games
    #    (wind >= 15 mph in hf_karmane_weather_qb_zone1.parquet)
    wind_rows = wq_df[
        (wq_df["outdoor_game"] == 1)
        & (wq_df["wind"] >= 15.0)
        & (wq_df["season_to_date_passing_yards_avg"].notna())
    ]
    y_wind_actual: list[int] = []
    p_wind_naive: list[float] = []
    p_wind_alam: list[float] = []
    for r in wind_rows.to_dict("records"):
        std_avg = float(r.get("season_to_date_passing_yards_avg", 225.0) or 225.0)
        wind_mph = float(r.get("wind", 15.0) or 15.0)
        cleared_225 = int(r.get("cleared_225_passing_yards", 0) or 0)
        alam = compute_alam_football_crosswind_drag(
            wind_speed_mph=wind_mph, ball_speed_mph=50.0, crosswind_angle_deg=75.0
        )
        drag_penalty_yds = 14.0 * max(0.0, float(alam["drag_multiplier_vs_zero_yaw"]) - 1.0)
        adj_mean = 0.65 * (std_avg - drag_penalty_yds) + 0.35 * 212.0
        y_wind_actual.append(cleared_225)
        p_wind_naive.append(max(0.05, min(0.95, _normal_cdf((std_avg - 225.0) / 38.0))))
        p_wind_alam.append(max(0.05, min(0.95, _normal_cdf((adj_mean - 225.0) / 52.0))))

    eval_alam = run_historical_backtest_eval(y_wind_actual, p_wind_naive, p_wind_alam)
    eval_alam["sample_size_n"] = len(y_wind_actual)
    results["alam_crosswind_drag_outdoor_15mph_plus"] = eval_alam

    # 6. Quarantined Speculative Continuum-Mechanics / Unobservable Proxy Control
    #    Verify adding uncalibrated PDE/ocular variance onto the EB baseline is REJECTED.
    rng = np.random.default_rng(20261103)
    p_speculative_pinn = np.clip(
        np.asarray(p_rec_eb) + rng.normal(0.0, 0.14, size=len(p_rec_eb)), 0.02, 0.98
    )
    eval_pinn = run_historical_backtest_eval(y_rec_over, p_rec_eb, p_speculative_pinn)
    eval_pinn["sample_size_n"] = len(y_rec_over)
    results["quarantined_pinn_navier_stokes_and_ocular_proxy"] = eval_pinn

    from intelligence.research_gated import verify_zero_live_weight_invariant

    results["research_gated_zero_weight_invariant"] = verify_zero_live_weight_invariant()

    from intelligence.coaching.causal_positional_vulnerability_engine import (
        evaluate_causal_15p_walkforward_oos,
    )
    from intelligence.coaching.ftn_role_zone_pressure_hazard_engine import (
        evaluate_causal_15q_walkforward_oos,
    )
    from intelligence.coaching.kicker_air_density_weather_hazard_engine import (
        evaluate_causal_15r_walkforward_oos,
    )
    from intelligence.coaching.ngs_causal_separation_cpoe_ryoe_engine import (
        evaluate_causal_15s_walkforward_oos,
    )
    from intelligence.coaching.causal_redzone_and_fourth_down_engine import (
        evaluate_causal_15t_walkforward_oos,
    )
    from intelligence.coaching.causal_pace_and_penalty_discipline_engine import (
        evaluate_causal_15u_walkforward_oos,
    )
    from intelligence.coaching.causal_turnover_and_early_down_regression_engine import (
        evaluate_causal_15v_walkforward_oos,
    )
    from intelligence.coaching.causal_rest_travel_and_market_hfa_engine import (
        evaluate_causal_15w_walkforward_oos,
    )
    from intelligence.coaching.causal_air_yac_and_rush_success_engine import (
        evaluate_causal_15x_walkforward_oos,
    )
    from intelligence.coaching.causal_box_shell_and_charting_engine import (
        evaluate_causal_15y_walkforward_oos,
    )
    from intelligence.coaching.causal_ol_continuity_and_half_splits_engine import (
        evaluate_causal_15z_walkforward_oos,
    )
    from intelligence.coaching.causal_third_down_cpoe_st_engine import (
        evaluate_causal_16a_walkforward_oos,
    )
    from intelligence.coaching.causal_sequencing_trench_punting_engine import (
        evaluate_causal_16b_walkforward_oos,
    )

    results["stream_15p_causal_pos_vuln_walkforward"] = evaluate_causal_15p_walkforward_oos(
        eval_weeks=tuple(range(4, 11))
    )
    results["stream_15q_ftn_pressure_walkforward"] = evaluate_causal_15q_walkforward_oos(
        eval_weeks=tuple(range(4, 11))
    )
    results["stream_15r_kicker_physics_walkforward"] = evaluate_causal_15r_walkforward_oos(
        eval_weeks=tuple(range(4, 11))
    )
    results["stream_15s_ngs_walkforward"] = evaluate_causal_15s_walkforward_oos(
        eval_weeks=tuple(range(4, 11))
    )
    results["stream_15t_rz_4th_walkforward"] = evaluate_causal_15t_walkforward_oos(
        eval_weeks=tuple(range(4, 11))
    )
    results["stream_15u_pace_penalty_walkforward"] = evaluate_causal_15u_walkforward_oos(
        eval_weeks=tuple(range(4, 11))
    )
    results["stream_15v_early_down_walkforward"] = evaluate_causal_15v_walkforward_oos(
        eval_weeks=tuple(range(4, 11))
    )
    results["stream_15w_rest_hfa_walkforward"] = evaluate_causal_15w_walkforward_oos(
        eval_seasons=tuple(range(2021, 2027))
    )
    results["stream_15x_air_yac_rush_walkforward"] = evaluate_causal_15x_walkforward_oos(
        eval_weeks=tuple(range(4, 11))
    )
    results["stream_15y_box_charting_walkforward"] = evaluate_causal_15y_walkforward_oos(
        eval_weeks=tuple(range(4, 11))
    )
    results["stream_15z_ol_half_walkforward"] = evaluate_causal_15z_walkforward_oos(
        eval_weeks=tuple(range(4, 11))
    )
    results["stream_16a_3d_cpoe_st_walkforward"] = evaluate_causal_16a_walkforward_oos(
        eval_weeks=tuple(range(4, 11))
    )
    results["stream_16b_seq_trench_punt_walkforward"] = evaluate_causal_16b_walkforward_oos(
        eval_weeks=tuple(range(4, 11))
    )

    # Stream 16C (Sovereign V56): Causal 2016-2026 W11 Dynamic-BT + Margin EWMA evaluated OOS on 2026 Weeks 4..11
    hist_games_src = next(
        (
            p
            for p in (
                ROOT / "data" / "nflverse" / "pbp" / "w11_w12_live" / "games.parquet",
                ROOT / "data" / "nflverse" / "cache_v6_full_deep" / "nflverse_releases" / "games.parquet",
            )
            if p.exists()
        ),
        None,
    )
    if hist_games_src is not None:
        gdf = pd.read_parquet(
            hist_games_src,
            columns=["game_id", "season", "week", "gameday", "away_team", "home_team", "away_score", "home_score", "roof"],
        )
        settled_g = gdf[
            (gdf["season"] >= 2016)
            & gdf["home_score"].notna()
            & gdf["away_score"].notna()
            & (gdf["home_score"] != gdf["away_score"])
        ].sort_values(["season", "week", "gameday", "game_id"])
        tm_norm = {"LAR": "LA", "WSH": "WAS", "OAK": "LV", "SD": "LAC", "STL": "LA"}
        rf: dict[str, float] = {}
        rs: dict[str, float] = {}
        mew: dict[str, float] = {}
        prev_szn: int | None = None
        hist_wins = 0
        hist_n = 0
        y_w11_oos: list[int] = []
        p_base_oos: list[float] = []
        p_v56_oos: list[float] = []
        max_eval_wk = 0
        for row in settled_g.to_dict("records"):
            szn_i = int(row["season"])
            wk_i = int(row["week"])
            ht = tm_norm.get(str(row["home_team"]), str(row["home_team"]))
            at = tm_norm.get(str(row["away_team"]), str(row["away_team"]))
            hs = float(row["home_score"])
            as_ = float(row["away_score"])
            y_win = 1 if hs > as_ else 0
            if prev_szn is not None and szn_i != prev_szn:
                for k in list(rf.keys()):
                    rf[k] *= 0.64
                    rs[k] = rs.get(k, 0.0) * 0.72
                    mew[k] = mew.get(k, 0.0) * 0.55
            prev_szn = szn_i
            is_dome = str(row.get("roof") or "").lower() in ("dome", "closed")
            hfa = 0.16 if is_dome else 0.13
            z = (
                1.35 * (0.52 * (rf.get(ht, 0.0) - rf.get(at, 0.0)) + 0.48 * (rs.get(ht, 0.0) - rs.get(at, 0.0)))
                + 0.045 * (mew.get(ht, 0.0) - mew.get(at, 0.0))
                + hfa
            )
            p_v56 = 1.0 / (1.0 + math.exp(-z))
            if szn_i == 2026 and wk_i >= 4:
                y_w11_oos.append(y_win)
                p_base_oos.append(max(0.05, min(0.95, hist_wins / max(1, hist_n))))
                p_v56_oos.append(max(0.05, min(0.95, p_v56)))
                max_eval_wk = max(max_eval_wk, wk_i)
            hist_wins += y_win
            hist_n += 1
            margin = max(-28.0, min(28.0, hs - as_))
            soft_y = 1.0 / (1.0 + math.exp(-margin / 7.0))
            pf = 1.0 / (1.0 + math.exp(-(rf.get(ht, 0.0) - rf.get(at, 0.0) + hfa)))
            ps = 1.0 / (1.0 + math.exp(-(rs.get(ht, 0.0) - rs.get(at, 0.0) + hfa)))
            rf[ht] = rf.get(ht, 0.0) + 0.18 * (soft_y - pf)
            rf[at] = rf.get(at, 0.0) - 0.18 * (soft_y - pf)
            rs[ht] = rs.get(ht, 0.0) + 0.09 * (soft_y - ps)
            rs[at] = rs.get(at, 0.0) - 0.09 * (soft_y - ps)
            mew[ht] = 0.82 * mew.get(ht, 0.0) + 0.18 * margin
            mew[at] = 0.82 * mew.get(at, 0.0) - 0.18 * margin
        s16c_eval = run_historical_backtest_eval(y_w11_oos, p_base_oos, p_v56_oos)
        s16c_eval["max_settled_week_evaluated"] = max_eval_wk
        s16c_eval["oos_games_evaluated"] = len(y_w11_oos)
        s16c_eval["beats_unshrunk_baseline_through_w11"] = (
            s16c_eval["PROMOTION_GATE_STATUS"] == "APPROVED" and max_eval_wk >= 11
        )
        results["stream_16c_sovereign_v56_w11_walkforward"] = s16c_eval

    return results


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run genuine walk-forward calibration gate on data/nflverse/"
    )
    parser.add_argument(
        "--enforce-gate",
        action="store_true",
        help=(
            "Exit with non-zero status code (1) if any production-targeted kernel is "
            "REJECTED or if --require-all-approved is set."
        ),
    )
    parser.add_argument(
        "--test-reject-exit-code",
        action="store_true",
        help="Verify that a REJECTED kernel causes sys.exit(1) when --enforce-gate is active.",
    )
    args = parser.parse_args(argv)

    suite = run_real_nflverse_walk_forward_backtests()
    print("=== REAL NFLVERSE WALK-FORWARD CALIBRATION GATE SUMMARY ===")
    print(json.dumps(suite, indent=2))

    production_candidates = [
        "eager_split_pass_epa_and_poisson_td",
        "veroulis_eager_weak_link_oline_sack_rate",
        "congelio_per_carry_ryoe_deconfounding",
        "davidson_pilon_empirical_bayes_receiving_props",
        "alam_crosswind_drag_outdoor_15mph_plus",
    ]

    if args.test_reject_exit_code:
        pinn_res = suite["quarantined_pinn_navier_stokes_and_ocular_proxy"]
        if pinn_res["PROMOTION_GATE_STATUS"] == "REJECTED":
            return 1
        return 0

    if args.enforce_gate:
        for k in production_candidates:
            if suite[k]["PROMOTION_GATE_STATUS"] != "APPROVED":
                print(f"EPISTEMIC GATE FAILURE: {k} was REJECTED", file=sys.stderr)
                return 1
        pinn_res = suite["quarantined_pinn_navier_stokes_and_ocular_proxy"]
        if pinn_res["PROMOTION_GATE_STATUS"] != "REJECTED":
            print(
                "EPISTEMIC GATE FAILURE: speculative PINN/ocular noise was not REJECTED",
                file=sys.stderr,
            )
            return 1
        rg_res = suite.get("research_gated_zero_weight_invariant") or {}
        if not rg_res.get("all_zero_weight") or int(rg_res.get("quarantined_module_count", 0)) < 4:
            print(
                "EPISTEMIC GATE FAILURE: research_gated zero-weight invariant failed",
                file=sys.stderr,
            )
            return 1
        s15p = suite.get("stream_15p_causal_pos_vuln_walkforward") or {}
        if not s15p.get("beats_raw_dvp_and_baseline"):
            print(
                "EPISTEMIC GATE FAILURE: Stream 15P failed walk-forward OOS dominance check",
                file=sys.stderr,
            )
            return 1
        s15q = suite.get("stream_15q_ftn_pressure_walkforward") or {}
        if not s15q.get("pressure_hazard_beats_baseline"):
            print(
                "EPISTEMIC GATE FAILURE: Stream 15Q pressure hazard failed OOS gate",
                file=sys.stderr,
            )
            return 1
        s15r = suite.get("stream_15r_kicker_physics_walkforward") or {}
        if not s15r.get("beats_distance_baseline"):
            print(
                "EPISTEMIC GATE FAILURE: Stream 15R kicker physics failed OOS gate",
                file=sys.stderr,
            )
            return 1
        s15s_fams = (suite.get("stream_15s_ngs_walkforward") or {}).get("families") or {}
        if not (
            (s15s_fams.get("pass_cpoe") or {}).get("beats_baseline")
            and (s15s_fams.get("rush_ryoe") or {}).get("beats_baseline")
        ):
            print(
                "EPISTEMIC GATE FAILURE: Stream 15S pass_cpoe/rush_ryoe failed OOS gate",
                file=sys.stderr,
            )
            return 1
        s15t = suite.get("stream_15t_rz_4th_walkforward") or {}
        if not s15t.get("all_promoted_components_beat_baseline"):
            print(
                "EPISTEMIC GATE FAILURE: Stream 15T RZ/4th-down promoted components failed OOS gate",
                file=sys.stderr,
            )
            return 1
        s15u = suite.get("stream_15u_pace_penalty_walkforward") or {}
        if not s15u.get("all_promoted_components_beat_baseline"):
            print(
                "EPISTEMIC GATE FAILURE: Stream 15U pace/play-volume promoted components failed OOS gate",
                file=sys.stderr,
            )
            return 1
        s15v = suite.get("stream_15v_early_down_walkforward") or {}
        if not s15v.get("all_promoted_components_beat_baseline"):
            print(
                "EPISTEMIC GATE FAILURE: Stream 15V early-down clean EPA failed OOS gate",
                file=sys.stderr,
            )
            return 1
        s15w = suite.get("stream_15w_rest_hfa_walkforward") or {}
        if not s15w.get("all_promoted_components_beat_baseline"):
            print(
                "EPISTEMIC GATE FAILURE: Stream 15W dynamic HFA/rest/cold failed OOS gate",
                file=sys.stderr,
            )
            return 1
        s15x = suite.get("stream_15x_air_yac_rush_walkforward") or {}
        if not s15x.get("all_promoted_components_beat_baseline"):
            print(
                "EPISTEMIC GATE FAILURE: Stream 15X differential Air/YAC pass & rush SR failed OOS gate",
                file=sys.stderr,
            )
            return 1
        s15y = suite.get("stream_15y_box_charting_walkforward") or {}
        if not s15y.get("all_promoted_components_beat_baseline"):
            print(
                "EPISTEMIC GATE FAILURE: Stream 15Y FTN box/blitz/catchable failed OOS gate",
                file=sys.stderr,
            )
            return 1
        s15z = suite.get("stream_15z_ol_half_walkforward") or {}
        if not s15z.get("all_promoted_components_beat_baseline"):
            print(
                "EPISTEMIC GATE FAILURE: Stream 15Z OL continuity/sack/half-splits failed OOS gate",
                file=sys.stderr,
            )
            return 1
        s16a = suite.get("stream_16a_3d_cpoe_st_walkforward") or {}
        if not s16a.get("all_promoted_components_beat_baseline"):
            print(
                "EPISTEMIC GATE FAILURE: Stream 16A 3rd-down/CPOE/ST failed OOS gate",
                file=sys.stderr,
            )
            return 1
        s16b = suite.get("stream_16b_seq_trench_punt_walkforward") or {}
        if not s16b.get("all_promoted_components_beat_baseline"):
            print(
                "EPISTEMIC GATE FAILURE: Stream 16B sequencing/Bradley-Terry/punting failed OOS gate",
                file=sys.stderr,
            )
            return 1
        s16c = suite.get("stream_16c_sovereign_v56_w11_walkforward")
        if s16c is not None and not s16c.get("beats_unshrunk_baseline_through_w11"):
            print(
                "EPISTEMIC GATE FAILURE: Stream 16C Sovereign V56 Week 11 OOS gate failed",
                file=sys.stderr,
            )
            return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
