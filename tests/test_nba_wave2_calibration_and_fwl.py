"""
tests/test_nba_wave2_calibration_and_fwl.py

Verifies NBA Wave 2 FWL, HMNN, Cross-Venn-Abers, Swap-Antisymmetric Beta,
CIR, SmoothECE, TA-CQR, 5-Pool Conformal Seasonal Pools, Conformal PID,
Betting Martingale e-Process, and workflow/calibration-suite wiring.

Pure 7-bit ASCII only.
"""
from __future__ import annotations

import math
from pathlib import Path
import sys

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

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
    step_nba_conformal_pid,
    swap_antisymmetric_beta_calibrate,
)
from scripts.calibration import run_nba_walkforward_calibration_suite as wf_suite  # noqa: E402
from scripts.ops.nba_connected_game_workflow import (  # noqa: E402
    TIER_B_READINESS_LABEL,
    _price_game_stage5_against_pinnacle,
    evaluate_stage5_offer,
    select_slate_paper_plays,
)


def test_4block_cascading_fwl_bk579p_and_df_eff_bk582() -> None:
    rng = np.random.default_rng(20261204)
    n_tr, n_q = 240, 60
    base = rng.normal(size=(n_tr + n_q, 3))
    # Collinear auxiliary blocks before FWL
    b2 = 0.65 * base[:, :2] + 0.35 * rng.normal(size=(n_tr + n_q, 2))
    b3 = 0.50 * base[:, :2] + 0.50 * rng.normal(size=(n_tr + n_q, 2))
    b4 = 0.40 * base[:, :2] + 0.60 * rng.normal(size=(n_tr + n_q, 2))

    logits = 0.9 * base[:, 0] - 0.5 * base[:, 1] + 0.25 * b2[:, 0]
    y = (rng.random(n_tr + n_q) < (1.0 / (1.0 + np.exp(-logits)))).astype(float)

    res = fit_predict_4block_cascading_fwl(
        [base[:n_tr], b2[:n_tr], b3[:n_tr], b4[:n_tr]],
        y[:n_tr],
        [base[n_tr:], b2[n_tr:], b3[n_tr:], b4[n_tr:]],
    )
    assert res["kernel_id"] == "BK-579P"
    assert res["df_eff_kernel_id"] == "BK-582"
    assert len(res["df_blocks"]) == 4
    assert res["df_eff"] > 1.0
    assert 0.5 < res["bll_deflation_kappa"] <= 1.0
    assert res["max_cross_block_cov_before_fwl"] > 0.20
    assert res["max_cross_block_cov_after_fwl"] < 0.05
    assert len(res["query_probs"]) == n_q
    assert all(0.0 < p < 1.0 for p in res["query_probs"])


def test_layer1_offset_logit_fuse_bk581_ends_divergence_blowup() -> None:
    # Unanchored model at 0.78 vs Pinnacle fair 0.52 (+26% divergence -> would trigger >12% quarantine)
    fused = offset_logit_fuse(0.52, 0.78, weight=0.25, lineup_confirmed=True)
    assert fused["kernel_id"] == "BK-581"
    assert 0.52 < fused["p_fused"] < 0.62
    assert (fused["p_fused"] - 0.52) < 0.12
    assert fused["lineup_shock_triggered"] is False

    # Unconfirmed lineup + large logit divergence collapses w_eff -> 0.0
    shock = offset_logit_fuse(0.52, 0.85, weight=0.30, lineup_confirmed=False)
    assert shock["lineup_shock_triggered"] is True
    assert shock["w_eff"] == 0.0
    assert abs(shock["p_fused"] - 0.52) < 1e-6


def test_3head_nba_sequential_hmnn_filter_and_dropconnect_ci() -> None:
    flt = NbaSequentialHMNNFilter()
    assert flt.select_regime_head("DEN", "LAL") == "high_altitude_den_uta"
    assert flt.select_regime_head("UTA", "BOS") == "high_altitude_den_uta"
    assert flt.select_regime_head("BOS", "MIA", is_away_b2b=True) == "b2b_road_fatigue"
    assert flt.select_regime_head("BOS", "MIA") == "standard_indoor"

    early = flt.predict_game_posterior("DEN", "LAL", spread_line=-4.5, seed=11)
    assert early["regime_head"] == "high_altitude_den_uta"
    assert 0.0 < early["p_low_90"] < early["p_mean"] < early["p_high_90"] < 1.0

    for _ in range(12):
        flt.update_game("DEN", "LAL", home_pts=118.0, away_pts=106.0, possessions=99.0)
    assert flt.get_state("DEN").games_seen == 12
    late = flt.predict_game_posterior("DEN", "LAL", spread_line=-4.5, seed=11)
    assert late["credible_width_90"] < early["credible_width_90"]


def test_cross_venn_abers_bk501_and_swap_antisymmetric_beta_bk579() -> None:
    rng = np.random.default_rng(42)
    scores = np.linspace(0.08, 0.92, 120)
    labels = (rng.random(120) < scores).astype(float)
    folds = [i % 4 for i in range(120)]
    queries = [0.15, 0.35, 0.50, 0.65, 0.85]

    cvap = cross_venn_abers_calibrate(scores.tolist(), labels.tolist(), queries, fold_ids=folds)
    assert cvap["kernel_id"] == "BK-501"
    assert cvap["mode"] == "cross_venn_abers_geometric"
    assert cvap["monotone_non_decreasing"] is True
    for p0, pv, p1 in zip(cvap["p0_lower"], cvap["p_calibrated"], cvap["p1_upper"]):
        assert p0 <= pv <= p1
        expected_pv = p1 / (1.0 - p0 + p1)
        assert abs(pv - expected_pv) < 1e-5

    beta = swap_antisymmetric_beta_calibrate(scores.tolist(), labels.tolist(), [0.25, 0.75, 0.35, 0.65])
    assert beta["kernel_id"] == "BK-579"
    assert beta["swap_antisymmetric"] is True
    assert beta["c_intercept"] == 0.0
    assert abs(beta["a_log_p"] - beta["b_neg_log_1mp"]) < 1e-8
    p_25, p_75, p_35, p_65 = beta["p_calibrated"]
    assert abs((p_25 + p_75) - 1.0) < 1e-6
    assert abs((p_35 + p_65) - 1.0) < 1e-6


def test_centered_isotonic_regression_and_smooth_ece_bk580() -> None:
    rng = np.random.default_rng(99)
    x = np.linspace(0.05, 0.95, 160)
    y = (rng.random(160) < x).astype(float)
    q = [0.10, 0.30, 0.50, 0.70, 0.90]

    cir = centered_isotonic_regression(x.tolist(), y.tolist(), q)
    assert cir["method"] == "centered_isotonic_regression"
    assert cir["n_blocks"] >= 2
    assert cir["monotone_non_decreasing"] is True
    assert all(0.0 < v < 1.0 for v in cir["p_calibrated"])

    sm_good = compute_smooth_ece(x.tolist(), y.tolist())
    sm_bad = compute_smooth_ece(np.clip(x * 0.4 + 0.45, 0.01, 0.99).tolist(), y.tolist())
    assert sm_good["kernel_id"] == "BK-580"
    assert sm_good["smooth_ece"] < sm_bad["smooth_ece"]
    assert abs(sm_good["lower_emc_upper_bound_2x"] - 2.0 * sm_good["smooth_ece"]) < 1e-6


def test_asymmetric_ta_cqr_bk583_and_5pool_csp_bk596() -> None:
    rng = np.random.default_rng(77)
    n_cal, n_test = 300, 150
    mu = 22.0 + rng.normal(0.0, 2.0, size=n_cal + n_test)
    # Right-skewed NBA scoring noise
    y = mu + rng.gamma(shape=3.0, scale=2.0, size=n_cal + n_test) - 6.0
    ql = mu - 4.0
    qh = mu + 4.5

    ta = asymmetric_time_adaptive_cqr(
        ql[:n_cal],
        qh[:n_cal],
        y[:n_cal],
        ql[n_cal:],
        qh[n_cal:],
        alpha=0.10,
        decay=0.96,
        y_test=y[n_cal:],
    )
    assert ta["kernel_id"] == "BK-583"
    assert ta["empirical_coverage"] is not None
    assert ta["empirical_coverage"] >= 0.82
    assert all(lo <= hi for lo, hi in zip(ta["interval_lower"], ta["interval_upper"]))

    assert select_nba_seasonal_pool(11) == "opening_month_pool"
    assert select_nba_seasonal_pool(12) == "midseason_grind_pool"
    assert select_nba_seasonal_pool(2) == "trade_deadline_post_asb_pool"
    assert select_nba_seasonal_pool(4) == "playoff_push_seed_pool"
    assert select_nba_seasonal_pool(1, is_b2b=True) == "b2b_altitude_stress_pool"

    pools = {
        nm: (20.0 + idx + rng.normal(0.0, 3.0, size=30)).tolist()
        for idx, nm in enumerate(NBA_SEASONAL_POOL_NAMES)
    }
    csp = conformal_5pool_seasonal_predict(
        pools,
        active_pool="midseason_grind_pool",
        season_period=2,
        horizon=2,
        alpha=0.10,
        actual_future=[21.0, 21.5],
    )
    assert csp["kernel_id"] == "BK-596"
    assert csp["n_pools"] == 5
    assert len(csp["pool_names"]) == 5
    assert csp["forecasts"][0]["interval_lower"] <= csp["forecasts"][0]["interval_upper"]


def test_conformal_pid_and_betting_martingale_e_process_bk592() -> None:
    step0 = step_nba_conformal_pid(5.0, 7.0, alpha=0.10)
    assert step0["covered"] == 0.0
    assert step0["q_next"] > 5.0

    rng = np.random.default_rng(123)
    resids = np.abs(rng.normal(0.0, 4.5, size=250))
    pid = run_nba_conformal_pid_series(resids.tolist(), q_init=4.0, alpha=0.10)
    assert 0.84 <= pid["empirical_coverage"] <= 0.96

    p_cal = np.full(120, 0.55)
    y_cal = (rng.random(120) < 0.55).astype(float)
    e_ok = nba_betting_martingale_e_process(p_cal.tolist(), y_cal.tolist(), alpha=0.05)
    assert e_ok["kernel_id"] == "BK-592"
    assert e_ok["drift_alarm_triggered"] is False

    # Strongly miscalibrated stream (predicting 0.25 when true p=0.80) triggers alarm >= 20
    p_bad = [0.25] * 80
    y_bad = [1.0 if i % 5 != 0 else 0.0 for i in range(80)]
    e_bad = nba_betting_martingale_e_process(p_bad, y_bad, alpha=0.05)
    assert e_bad["drift_alarm_triggered"] is True
    assert e_bad["max_e_value"] >= 20.0


def test_workflow_and_calibration_suite_wave2_wiring() -> None:
    # 1. Stage-5 offer with Layer-1 offset_logit_fuse ends >12% divergence quarantine blowup
    raw_div = evaluate_stage5_offer(
        game_id="g_raw",
        matchup="LAL@DEN",
        kickoff_utc="2026-12-04T02:00:00Z",
        market_group="GAME_LINE",
        market_name="FULL_SPREAD",
        period="FULL",
        line=-4.5,
        side_a_label="DEN -4.5",
        side_b_label="LAL +4.5",
        p_sim_a=0.76,
        p_sim_b=0.24,
        p_analytic_a=0.60,
        p_analytic_b=0.40,
        price_a=-110,
        price_b=-110,
        use_layer1_offset_logit_fuse=False,
    )
    assert raw_div["decision"] == "PASS_MODEL_DIVERGENCE_AUDIT"

    fused_ok = evaluate_stage5_offer(
        game_id="g_fused",
        matchup="LAL@DEN",
        kickoff_utc="2026-12-04T02:00:00Z",
        market_group="GAME_LINE",
        market_name="FULL_SPREAD",
        period="FULL",
        line=-4.5,
        side_a_label="DEN -4.5",
        side_b_label="LAL +4.5",
        p_sim_a=0.76,
        p_sim_b=0.24,
        p_analytic_a=0.60,
        p_analytic_b=0.40,
        price_a=-110,
        price_b=-110,
        use_layer1_offset_logit_fuse=True,
        offset_fuse_weight=0.25,
        hmnn_regime_meta={"regime_head": "high_altitude_den_uta"},
    )
    assert fused_ok["decision"] != "PASS_MODEL_DIVERGENCE_AUDIT"
    assert fused_ok["wave2_calibration_meta"]["layer1_offset_logit_fuse"]["kernel_id"] == "BK-581"
    assert fused_ok["wave2_calibration_meta"]["hmnn_regime"]["regime_head"] == "high_altitude_den_uta"

    # 2. _price_game_stage5_against_pinnacle wires HMNN + seasonal pool + offset_logit_fuse
    n_w = 200
    twa = {
        "home_pts": np.full(n_w, 116.0),
        "away_pts": np.full(n_w, 108.0),
    }
    per_wa = {
        "Q1": {"home_pts": np.full(n_w, 29.0), "away_pts": np.full(n_w, 27.0)},
        "Q2": {"home_pts": np.full(n_w, 29.0), "away_pts": np.full(n_w, 27.0)},
    }
    sim_mock = {
        "n_worlds": n_w,
        "team_world_arrays": twa,
        "period_world_arrays": per_wa,
        "player_world_arrays": {},
        "player_summary": {},
    }
    pkt_mock = {
        "layers": {
            "L01_nba_schedule_and_tipoff": {"signals": {"neutral_site": False}},
            "L03_nba_net_rating_and_lrapm": {"signals": {"home_net_rtg_adj": 4.2, "away_net_rtg_adj": -1.1}},
            "L05_nba_rest_b2b_travel_altitude": {"signals": {"home_is_b2b": False, "away_is_b2b": True}},
            "L25_nba_80_rules_interactions_and_treecomp": {"signals": {"rules_80_net_firewall_adjustment": 0.2}},
        }
    }
    pin_mock = {
        "source": "pinnacle_arcadia_487",
        "fetched_at_utc": "2026-12-04T01:00:00Z",
        "markets": [
            {
                "home_team": "DEN",
                "away_team": "LAL",
                "period": 0,
                "market_type": "spread",
                "side_a": "home",
                "side_b": "away",
                "points_a": -4.5,
                "points_b": 4.5,
                "price_a": -110,
                "price_b": -110,
                "cutoff_at": "2026-12-04T02:00:00Z",
            }
        ],
        "player_props": [],
    }
    priced = _price_game_stage5_against_pinnacle(
        game_id="g_den_lal",
        away_team="LAL",
        home_team="DEN",
        kickoff_utc="2026-12-04T02:00:00Z",
        packet=pkt_mock,
        sim_result=sim_mock,
        board={},
        pinnacle_data=pin_mock,
        home_gp=20,
        away_gp=20,
    )
    assert priced["wave2_offset_logit_fuse_enabled"] is True
    assert priced["wave2_hmnn_posterior"]["regime_head"] == "high_altitude_den_uta"
    assert priced["wave2_seasonal_pool"] == "b2b_altitude_stress_pool"

    # 3. Fail-closed TIER_B gate preserved
    gate = select_slate_paper_plays(
        priced["evaluations"],
        slate_date="2026-12-04",
        frozen_at_utc="2026-12-04T01:55:00Z",
        historical_oos_passed=True,
        live_pinnacle_487_paper_n=0,
        live_pinnacle_487_sample_passed=False,
    )
    assert gate["readiness_tier"] == TIER_B_READINESS_LABEL
    assert gate["publish_official_picks_allowed"] is False

    # 4. Walkforward calibration suite exposes Wave 2 symbols
    assert hasattr(wf_suite, "fit_predict_4block_cascading_fwl")
    assert hasattr(wf_suite, "NbaSequentialHMNNFilter")
    assert hasattr(wf_suite, "cross_venn_abers_calibrate")
    assert hasattr(wf_suite, "asymmetric_time_adaptive_cqr")
    assert hasattr(wf_suite, "conformal_5pool_seasonal_predict")
    assert hasattr(wf_suite, "nba_betting_martingale_e_process")
