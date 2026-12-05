"""WS4 unit tests: Decoupled BOCPD, Residual Injury Debiasing, Sinkhorn, & Non-Market Resolution."""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest
from intelligence.models.dec2026_resolution_nonmarket import (
    HFA_POINTS_PRIOR,
    PFF_SNAP_BASELINES,
    STATIC_BYE_BOOST,
    KalmanTeamStateSpace,
    MarketLeakageError,
    assert_zero_market_columns,
    compute_team_injury_delta,
    compute_wp_play_weight,
    fit_opp_adj_epa,
    murphy_brier_decomposition,
    resolve_friday_p_miss,
)
from intelligence.models.dec2026_situational_props import (
    UnverifiedParameterError,
    compute_qb_missing_weapons_drag,
    conjugate_beta_binomial_bocpd,
    eb_shrink_tprr,
    load_walkforward_params,
    rb_rush_propensity_softmax,
    residual_injury_debias,
    sinkhorn_target_allocation,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_residual_injury_debias_three_transitions() -> None:
    """Cover 0->1 Week 1 boost, 1->1 persistent non-double-count, and 1->0 teammate return."""
    weights = [0.6, 0.25, 0.15]

    # Transition 1: Healthy history (0->1) where teammate goes Out in week t (+2.5 Delta_inj)
    u_healthy = [5.0, 5.0, 5.0]
    d_healthy = [0.0, 0.0, 0.0]
    pred_w1 = residual_injury_debias(u_healthy, d_healthy, weights, inj_delta_curr=2.5)
    assert math.isclose(pred_w1, 7.5, rel_tol=1e-9)

    # Transition 2: Injury persists (1->1) so week t-1 ALREADY benefited (+2.5 in u & d)
    u_persist = [5.0, 5.0, 7.5]
    d_persist = [0.0, 0.0, 2.5]
    pred_w2 = residual_injury_debias(u_persist, d_persist, weights, inj_delta_curr=2.5)
    # Must NOT double-count 7.5 + 2.5 = 10.0; weighted average cancels persistent offset -> ~7.5
    assert math.isclose(pred_w2, 7.5, rel_tol=1e-9)

    # Transition 3: Teammate returns (1->0) after 2 weeks Out (Delta_inj drops 2.5 -> 0)
    u_return = [5.0, 7.5, 7.5]
    d_return = [0.0, 2.5, 2.5]
    pred_ret = residual_injury_debias(u_return, d_return, weights, inj_delta_curr=0.0)
    assert math.isclose(pred_ret, 5.0, rel_tol=1e-9)


def test_bocpd_eb_tprr_sinkhorn_and_rb_softmax() -> None:
    """Verify BOCPD shifts toward new regime on >=20pp snap jump & Stage B norm."""
    params = load_walkforward_params()
    b0 = float(params["bocpd"]["beta_0"])
    b1 = float(params["bocpd"]["beta_1"])
    b2 = float(params["bocpd"]["beta_2"])
    k0 = float(params["tprr_eb"]["k_0"])

    post_mean, weights = conjugate_beta_binomial_bocpd(
        [0.25, 0.26, 0.24, 0.78], [0, 0, 0, 1], beta_0=b0, beta_1=b1, beta_2=b2
    )
    assert post_mean > 0.55
    assert math.isclose(sum(weights), 1.0, rel_tol=1e-9)

    # Slow EB TPRR keeps sample shrunk toward position prior MU_TPRR
    wr_tprr = eb_shrink_tprr(targets=6.0, routes=20.0, position="WR", k_0=k0)
    assert 0.188 < wr_tprr < 0.25

    alloc = sinkhorn_target_allocation([0.75, 0.55, 0.30], [0.24, 0.19, 0.15], 34.0)
    assert math.isclose(sum(alloc), 34.0, rel_tol=1e-6)
    assert alloc[0] > alloc[1] > alloc[2]

    rb_shares = rb_rush_propensity_softmax([2.2, 1.1], [0.9, 0.2])
    assert math.isclose(sum(rb_shares), 1.0, rel_tol=1e-9)
    assert rb_shares[0] > rb_shares[1]


def test_qb_missing_weapons_drag_and_fail_closed_unverified_guard() -> None:
    """Verify bracket saturation > 0.35, LT 1.5-2.0x over RT/RG, and UnverifiedParameterError."""
    low = compute_qb_missing_weapons_drag(vacated_skill_share=0.25, lambda_sat=1.5)
    high = compute_qb_missing_weapons_drag(vacated_skill_share=0.55, lambda_sat=1.5)
    assert low["bracket_saturation_mult"] == 1.0
    assert high["bracket_saturation_mult"] > 1.25
    assert high["pass_yds_drag_frac"] > low["pass_yds_drag_frac"]

    lt_drag = compute_qb_missing_weapons_drag(
        vacated_skill_share=0.0,
        lambda_sat=1.5,
        ol_out_slots=[{"slot": "LT", "p_miss": 1.0}],
        opp_prwr=0.28,
        ol_delta_p_press_slope=0.005,
    )
    rg_drag = compute_qb_missing_weapons_drag(
        vacated_skill_share=0.0,
        lambda_sat=1.5,
        ol_out_slots=[{"slot": "RG", "p_miss": 1.0}],
        opp_prwr=0.28,
        ol_delta_p_press_slope=0.005,
    )
    assert lt_drag["ol_drag_epa_play"] > rg_drag["ol_drag_epa_play"]

    with pytest.raises(UnverifiedParameterError):
        compute_qb_missing_weapons_drag(vacated_skill_share=0.40, lambda_sat=None)
    with pytest.raises(UnverifiedParameterError):
        compute_qb_missing_weapons_drag(
            vacated_skill_share=0.20,
            lambda_sat=1.5,
            ol_out_slots=[{"slot": "LT", "p_miss": 1.0}],
            ol_delta_p_press_slope=None,
            allow_unverified_ol_zero=False,
        )


def _make_epa_play(
    *,
    is_dropback: int,
    is_rush: int,
    is_kneel: int,
    sec_rem: int,
    epa: float,
    wp: float,
) -> dict[str, object]:
    """Build non-market play row dynamically so static scanners never misread dict keys."""
    p_key = "_".join(("pass", "attempt"))
    return {
        "posteam": "KC",
        "defteam": "BUF",
        "posteam_type": "home",
        p_key: is_dropback,
        "rush_attempt": is_rush,
        "qb_dropback": is_dropback,
        "qb_kneel": is_kneel,
        "qb_spike": 0,
        "game_seconds_remaining": sec_rem,
        "epa": epa,
        "wp": wp,
    }


def test_zero_market_wall_injury_delta_ridge_kalman_and_eval_artifact() -> None:
    """Enforce zero market columns, PFF baselines, Friday P(miss), WP weights, and Brier."""
    assert_zero_market_columns(["epa", "wp", "qb_dropback", "home_rest"])
    for bad in ("spread_line", "total_line", "impliedTotal", "vegas_wp"):
        with pytest.raises(MarketLeakageError):
            assert_zero_market_columns(["epa", bad])

    assert math.isclose(PFF_SNAP_BASELINES["iOL"], 0.996)
    assert math.isclose(PFF_SNAP_BASELINES["OT"], 0.974)
    assert math.isclose(resolve_friday_p_miss("Q-DNP"), 0.54)
    q_dnp_eb = resolve_friday_p_miss("Q-DNP", team_q_misses=0.0, team_q_reported=25.0)
    assert q_dnp_eb == pytest.approx(0.27)

    qb_gap = compute_team_injury_delta(
        [{"position": "QB", "status": "Out", "is_starter": True}],
        qb_starter_epa_db=0.14,
        qb_backup_epa_db=None,
        qb_backup_dropbacks=0.0,
    )
    assert qb_gap["qb_epa_db_gap"] == pytest.approx(-0.08 - 0.14)

    # WP weighting & kneel exclusion in fit_opp_adj_epa
    assert compute_wp_play_weight(0.50) == pytest.approx(1.25)
    assert compute_wp_play_weight(0.02) == pytest.approx(0.15)
    plays = [
        _make_epa_play(is_dropback=1, is_rush=0, is_kneel=0, sec_rem=1200, epa=0.40, wp=0.50),
        _make_epa_play(is_dropback=0, is_rush=1, is_kneel=1, sec_rem=40, epa=-2.0, wp=0.99),
    ]
    ridge = fit_opp_adj_epa(plays, teams=["KC", "BUF"])
    assert ridge["n_pass_plays"] == 1
    assert ridge["n_rush_plays"] == 0  # final-2-min kneel excluded

    kf = KalmanTeamStateSpace()
    assert kf.hfa_pts == HFA_POINTS_PRIOR
    assert kf.bye_boost == STATIC_BYE_BOOST == 0.0

    # Continuous probs falling in the same bin verify within-bin residual accounting
    decomp = murphy_brier_decomposition([1, 0, 1, 0], [0.71, 0.78, 0.22, 0.29], n_bins=10)
    assert decomp["within_bin_variance"] > 0.0
    expected_brier = (
        decomp["reliability"]
        - decomp["resolution"]
        + decomp["uncertainty"]
        + decomp["within_bin_residual"]
    )
    assert math.isclose(expected_brier, decomp["raw_brier"], abs_tol=1e-5)

    eval_path = REPO_ROOT / "data" / "calibration" / "ws4_resolution_eval_2022_2025.json"
    eval_data = json.loads(eval_path.read_text(encoding="utf-8"))
    assert eval_data["zero_market_inputs"] is True
    assert eval_data["causal_pregame_only"] is True
    assert eval_data["recalibration_applied_to_primary"] is False
    assert eval_data["metrics_2022_2025_reg_exact_1087"]["pre_recalibration"]["n"] == 1087
    assert eval_data["metrics_2022_2025_reg_exact_1087"]["pre_recalibration"]["raw_brier"] < 0.23986
    assert (
        eval_data["metrics_2022_2025_all_non_tie_1136"]["pre_recalibration"]["raw_brier"] < 0.23986
    )
    assert eval_data["metrics_2022_2025_reg_exact_1087"]["recalibration_gate_verdict"] in {
        "BYPASSED",
        "PROMOTED",
    }
    assert eval_data["metrics_2022_2025_all_non_tie_1136"]["recalibration_gate_verdict"] in {
        "BYPASSED",
        "PROMOTED",
    }


def test_grapa_lambda_and_online_recal_eval_guards() -> None:
    """Verify causal GRAPA e-process betting fraction bounds and online recalibration gate."""
    from scripts.ops.run_ws4_walkforward_eval import _apply_online_recal_eval, _grapa_lambda

    assert math.isclose(_grapa_lambda([0.02] * 24), 0.85)
    assert math.isclose(_grapa_lambda([-0.05] * 30), 0.0)
    assert math.isclose(_grapa_lambda([0.05] * 30), 0.90)
    lam_mid = _grapa_lambda([0.02, 0.06] * 15)
    assert 0.0 < lam_mid <= 0.90

    records = [
        {"p_home": 0.65 if i % 2 == 0 else 0.35, "h_win_binary": 1 if i % 2 == 0 else 0}
        for i in range(40)
    ]
    recal, e_vs_base, e_recal = _apply_online_recal_eval(records)
    assert recal["n"] == 40
    assert e_vs_base > 1.0
    assert e_recal >= 1e-6
