"""Tests for NBA Wave 2 Trap, Gravity, Survival, Shrinkage & Drift Firewalls."""
from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pytest

from intelligence.nba.nba_trap_and_gravity_firewalls import (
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


def test_audit_nba_prop_blocks_low_minute_bench_over() -> None:
    res = audit_nba_prop_candidate_traps(
        {
            "role": "bench",
            "stat_key": "pts",
            "lean": "OVER",
            "line": 9.5,
            "projected_minutes": 15.5,
            "usage_pct": 21.0,
        }
    )
    assert res["passed"] is False
    assert "TRAP_NBA_LOW_MINUTE_BENCH_OVER" in res["traps"]


def test_audit_nba_prop_blocks_cardio_spacer_pts_over() -> None:
    res = audit_nba_prop_candidate_traps(
        {
            "role": "starter",
            "stat_key": "points",
            "lean": "OVER",
            "line": 11.5,
            "projected_minutes": 31.0,
            "usage_pct": 0.118,
        }
    )
    assert res["passed"] is False
    assert "TRAP_NBA_CARDIO_SPACER_PTS_OVER" in res["traps"]


def test_audit_nba_prop_blocks_hot_sixth_man_under() -> None:
    logs = [
        {"minutes": 26.0, "pts": 19.0},
        {"minutes": 27.5, "pts": 21.0},
        {"minutes": 25.0, "pts": 18.0},
        {"minutes": 28.0, "pts": 14.0},
    ]
    res = audit_nba_prop_candidate_traps(
        {
            "role": "sixth_man",
            "stat_key": "pts",
            "lean": "UNDER",
            "line": 16.5,
        },
        recent_logs=logs,
    )
    assert res["passed"] is False
    assert "TRAP_NBA_HOT_SIXTH_MAN_UNDER" in res["traps"]
    assert res["l4_over_hits"] == 3


def test_audit_nba_prop_blocks_adverse_steam_over_and_under() -> None:
    res_over = audit_nba_prop_candidate_traps(
        {
            "role": "starter",
            "stat_key": "pts",
            "lean": "OVER",
            "open_line": 22.5,
            "line": 24.0,
            "projected_minutes": 34.0,
            "usage_pct": 26.0,
        }
    )
    assert res_over["passed"] is False
    assert "TRAP_NBA_ADVERSE_STEAM_1_5PT" in res_over["traps"]

    res_under = audit_nba_prop_candidate_traps(
        {
            "role": "starter",
            "stat_key": "reb",
            "lean": "UNDER",
            "open_line": 10.5,
            "line": 8.5,
            "projected_minutes": 32.0,
            "usage_pct": 19.0,
        }
    )
    assert res_under["passed"] is False
    assert "TRAP_NBA_ADVERSE_STEAM_1_5PT" in res_under["traps"]


def test_audit_nba_prop_clean_candidate_passes() -> None:
    res = audit_nba_prop_candidate_traps(
        {
            "role": "starter",
            "stat_key": "pts",
            "lean": "OVER",
            "open_line": 24.5,
            "line": 24.5,
            "projected_minutes": 35.0,
            "usage_pct": 28.5,
            "confidence_score": "72/100",
        }
    )
    assert res["passed"] is True
    assert res["traps"] == []


def test_tan_ids_bk557_561_pass_veto_and_psi_drift() -> None:
    rng = np.random.default_rng(42)
    n_tr = 160
    X_clean = rng.normal(0.0, 0.5, size=(n_tr // 2, 4))
    X_trap = rng.normal(2.2, 0.5, size=(n_tr // 2, 4))
    X_tr = np.vstack([X_clean, X_trap])
    y_tr = np.array([0] * (n_tr // 2) + [1] * (n_tr // 2), dtype=np.int64)

    # Clean eval batch -> passes
    X_eval_clean = rng.normal(0.0, 0.5, size=(60, 4))
    res_clean = evaluate_nba_tan_ids_drift_firewall(
        X_tr,
        y_tr,
        X_eval_clean,
        second_opinion_trap_probs=[0.20] * 60,
        psi_reference=X_clean[:, 0],
        psi_current=X_eval_clean[:, 0],
    )
    assert res_clean["kernel_ids"] == ["BK-557", "BK-558", "BK-559", "BK-560", "BK-561"]
    assert res_clean["drift_quarantined"] is False
    assert len(res_clean["vetoed_indices"]) == 0
    assert res_clean["passed"] is True

    # Shifted trap batch -> vetoed & drift quarantined
    X_eval_shift = rng.normal(4.0, 0.3, size=(40, 4))
    res_shift = evaluate_nba_tan_ids_drift_firewall(
        X_tr,
        y_tr,
        X_eval_shift,
        second_opinion_trap_probs=[0.85] * 40,
        psi_reference=X_clean[:, 0],
        psi_current=X_eval_shift[:, 0],
    )
    assert res_shift["drift_quarantined"] is True
    assert len(res_shift["vetoed_indices"]) > 0
    assert res_shift["passed"] is False


def test_yara_ast_bk589_catches_handler_return_yield_and_juice() -> None:
    res_trap = evaluate_nba_yara_ast_firewall(
        {
            "side": "OVER",
            "ast_per_36": 7.5,
            "potential_ast_per_36": 10.0,
            "usage_pct": 24.0,
            "teammate_primary_handler_returning": True,
            "ast_usage_haircut_pct": 0.18,
            "american_odds": -260,
        }
    )
    rule_ids = {r["rule_id"] for r in res_trap["matched_rules"]}
    assert res_trap["kernel_id"] == "BK-589"
    assert res_trap["passed"] is False
    assert {"NBA-YARA-AST-01", "NBA-YARA-AST-02", "NBA-YARA-AST-03"}.issubset(rule_ids)

    res_clean = evaluate_nba_yara_ast_firewall(
        {
            "side": "OVER",
            "ast_per_36": 6.0,
            "potential_ast_per_36": 11.5,
            "usage_pct": 27.0,
            "american_odds": -115,
        }
    )
    assert res_clean["passed"] is True
    assert res_clean["matched_rules"] == []


def test_sportrxiv_1059_bk606_b2b_neutrality_and_bench_surge() -> None:
    res_b2b = evaluate_nba_b2b_spread_neutrality_and_bench_surge(
        rest_days=0.0,
        opponent_rest_days=2.0,
        claimed_b2b_spread_edge=0.045,
        unpriced_injury_or_lineup_catalyst=False,
        starter_baseline_minutes=34.0,
        bench_baseline_minutes=14.0,
    )
    assert res_b2b["kernel_id"] == "BK-606"
    assert res_b2b["is_b2b_or_short_rest"] is True
    assert res_b2b["b2b_spread_neutrality_triggered"] is True
    assert res_b2b["permitted_b2b_spread_edge"] == 0.0
    assert res_b2b["bench_minutes_adjusted"] > 14.0
    assert res_b2b["conserved_minute_transfer"] > 0.0

    res_cat = evaluate_nba_b2b_spread_neutrality_and_bench_surge(
        rest_days=0.0,
        claimed_b2b_spread_edge=0.045,
        unpriced_injury_or_lineup_catalyst=True,
    )
    assert res_cat["b2b_spread_neutrality_triggered"] is False
    assert res_cat["permitted_b2b_spread_edge"] == pytest.approx(0.045, abs=1e-6)


def test_sportrxiv_1062_bk605_magnet_star_gravity_and_ts_tax() -> None:
    # Player 0 is tightly shadowed (2.5ft, 3.2ft); teammates have wide spacing
    defender_distances = [
        [2.5, 3.2, 11.0, 14.0, 16.0],
        [9.5, 11.0, 12.5, 15.0, 18.0],
        [10.0, 12.0, 13.0, 16.0, 19.0],
        [11.0, 13.0, 14.0, 17.0, 20.0],
    ]
    res = evaluate_nba_magnet_star_gravity_and_ts_tax(
        defender_distances,
        base_usage_shares=[0.34, 0.24, 0.22, 0.20],
        base_ts_pcts=[0.61, 0.57, 0.56, 0.55],
        validation_tier="predictive_oos_calibrated",
    )
    assert res["kernel_id"] == "BK-605"
    assert res["magnet_player_index"] == 0
    assert res["share_conservation_error"] < 1e-9
    assert res["ts_tax_applied"] is True
    assert res["magnet_ts_tax_bps"] > 0.0
    assert res["adjusted_ts_pcts"][0] < 0.61
    assert res["adjusted_ts_pcts"][1] > 0.57


def test_kalkhoven_4q_rmst_bk610_fatigue_and_foul_risk() -> None:
    res_healthy = evaluate_nba_kalkhoven_4q_rmst(
        declared_active=True,
        shootaround_codes=("FP", "FP", "FP"),
        recent_minutes=(32.0, 33.0, 32.5, 33.0),
        is_b2b=False,
        foul_rate_per_36=2.2,
    )
    assert res_healthy["kernel_id"] == "BK-610"
    assert res_healthy["decoy_or_4q_exit_veto"] is False
    assert res_healthy["rmst_fraction"] > 0.72

    res_risk = evaluate_nba_kalkhoven_4q_rmst(
        declared_active=True,
        shootaround_codes=("DNP", "LP", "LP"),
        recent_minutes=(28.0, 29.0, 30.0, 41.0),
        is_b2b=True,
        foul_rate_per_36=4.8,
        within_person_fatigue_z=2.0,
    )
    assert res_risk["decoy_or_4q_exit_veto"] is True
    assert res_risk["rmst_fraction"] < res_healthy["rmst_fraction"]
    assert res_risk["q4_hazard_prob"] > res_healthy["q4_hazard_prob"]


def test_split_lrt_bk502_bimodal_returner_decoy_veto() -> None:
    # Bimodal minute-share samples: 50% decoy (~0.16) and 50% full-go (~0.80)
    # Paired so both even (d0) and odd (d1) split halves contain both modes
    bimodal_samples = [
        0.15, 0.16, 0.80, 0.79, 0.17, 0.14, 0.82, 0.78,
        0.18, 0.15, 0.77, 0.81, 0.16, 0.17, 0.80, 0.78,
        0.14, 0.16, 0.83, 0.79, 0.15, 0.18, 0.81, 0.77,
    ]
    res_bi = evaluate_nba_split_lrt_bimodal_returner_veto(bimodal_samples, alpha=0.05, lean="OVER")
    assert res_bi["kernel_id"] == "BK-502"
    assert res_bi["reject_unimodal_null"] is True
    assert res_bi["bimodal_decoy_veto"] is True

    # Unimodal stable starter minute-shares (~0.72)
    unimodal_samples = [0.70, 0.72, 0.71, 0.73, 0.69, 0.74, 0.72, 0.71, 0.73, 0.70, 0.72, 0.71]
    res_uni = evaluate_nba_split_lrt_bimodal_returner_veto(unimodal_samples, alpha=0.05, lean="OVER")
    assert res_uni["reject_unimodal_null"] is False
    assert res_uni["bimodal_decoy_veto"] is False


def test_efron_tweedie_bk03_shrinks_outliers() -> None:
    raw = [42.0, 24.0, 22.0, 20.0, 18.0, 6.0]
    res = apply_nba_efron_tweedie_shrinkage(raw, prior_means=[22.0] * len(raw))
    assert res["kernel_id"] == "BK-03"
    assert res["shrinkage_applied"] is True
    shrunk = res["shrunk_projections"]
    assert shrunk[0] < raw[0]
    assert shrunk[-1] > raw[-1]
    assert res["shrunk_std"] < res["raw_std"]


def test_15day_embargoed_cpcv_bk122_and_ks_distribution_shift_gate() -> None:
    start = date(2026, 1, 1)
    dates = [start + timedelta(days=i * 2) for i in range(60)]  # 120-day span
    cpcv = generate_15day_embargoed_cpcv_splits(dates, n_groups=6, k_test_groups=2, embargo_days=15)
    assert cpcv["kernel_id"] == "BK-122"
    assert cpcv["n_splits"] == 15  # C(6, 2)
    assert cpcv["embargo_verified"] is True
    assert cpcv["min_gap_days_observed"] >= 15
    for sp in cpcv["splits"]:
        assert set(sp["train_indices"]).isdisjoint(set(sp["test_indices"]))

    rng = np.random.default_rng(7)
    ref = rng.normal(0.0, 1.0, size=500)
    cur_ok = rng.normal(0.02, 1.0, size=500)
    ks_ok = evaluate_ks_distribution_shift_gate(ref, cur_ok, max_d_ks=0.08)
    assert ks_ok["d_ks"] <= 0.08
    assert ks_ok["passed"] is True
    assert ks_ok["shift_quarantined"] is False

    cur_bad = rng.normal(0.85, 1.0, size=500)
    ks_bad = evaluate_ks_distribution_shift_gate(ref, cur_bad, max_d_ks=0.08)
    assert ks_bad["d_ks"] > 0.08
    assert ks_bad["passed"] is False
    assert ks_bad["shift_quarantined"] is True
