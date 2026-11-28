from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict

import pytest

from intelligence.engine.canonical_unified_engine import (
    evaluate_game_on_canonical_unified_spine,
    evaluate_play_on_canonical_spine,
)
from intelligence.engine.continuous_multigrain_learning_loop import (
    DEFAULT_MULTIGRAIN_PRIORS_PATH,
    grade_nflverse_pbp_and_ftn_2026_chronologically,
)
from intelligence.engine.stranded_modules_dynamic_bridge import (
    discover_and_verify_rescued_modules,
)
from intelligence.engine.unified_stack_orchestrator import (
    evaluate_permanent_lessons_firewall,
)
from intelligence.engine.unified_xsituational_and_settlement_bridge import (
    audit_game_xsituational_and_settlement,
    audit_venue_settlement_series,
    compute_leverage_adjusted_epa_py,
    evaluate_ol_attrition_cluster_py,
    validate_feature_against_misleading_stats_py,
)
from intelligence.equations.full_21419_equation_accountability_engine import (
    evaluate_canonical_271_shape_features,
)
from intelligence.markets.cross_venue_ladder_join import (
    compute_asynchronous_cross_venue_leadlag,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_32team_pbp_ftn_chronological_priors_and_xsweep_profiles(tmp_path: Path) -> None:
    pbp_p = REPO_ROOT / "data" / "nflverse" / "pbp_2026_w1_w10.parquet"
    ftn_p = REPO_ROOT / "data" / "nflverse" / "ftn_charting_2026_w1_w10.parquet"
    off_p = REPO_ROOT / "data" / "nflverse" / "officials_through_2026_w10.parquet"
    sched_p = REPO_ROOT / "data" / "nflverse" / "schedules_2026.csv"
    priors_tmp = tmp_path / "priors.json"
    prof_tmp = tmp_path / "profiles.json"

    res = grade_nflverse_pbp_and_ftn_2026_chronologically(
        pbp_p,
        ftn_p,
        priors_tmp,
        officials_path=off_p,
        schedules_path=sched_p,
        profiles_out_path=prof_tmp,
    )
    assert res["teams_count"] == 32
    assert res["walkforward_snaps"] >= 15000
    assert 0.0 <= res["walkforward_playcall_brier"] <= 0.35

    saved_priors = json.loads(priors_tmp.read_text(encoding="utf-8"))
    assert len(saved_priors["teams"]) == 32
    for tm, row in saved_priors["teams"].items():
        for k in (
            "pass_rate_delta",
            "explosive_delta",
            "disruption_delta",
            "fourth_down_aggression_delta",
            "game_residual_shrinkage",
        ):
            assert -0.08 <= float(row[k]) <= 0.08, f"{tm}.{k}={row[k]}"

    saved_prof = json.loads(prof_tmp.read_text(encoding="utf-8"))
    assert len(saved_prof["teams"]) == 32
    assert len(saved_prof["referees"]) >= 12


def test_all_271_ast_shapes_execute_across_all_5_domains() -> None:
    out = evaluate_canonical_271_shape_features(
        {
            "spread_home": -3.5,
            "total_line": 46.5,
            "wind_mph": 12.0,
            "rest_diff": 0.2,
            "trench_diff": 0.4,
            "luck_diff": -0.1,
            "weather_suppression": 0.15,
        },
        repo_root=REPO_ROOT,
    )
    assert out["shapes_executed_count"] == 271
    dom_counts = out["domain_executed_counts"]
    assert sum(dom_counts.values()) == 271
    for dom in (
        "DOMAIN_A_PREGAME_TEAM_MATCHUP_NFL",
        "DOMAIN_B_MARKET_MICROSTRUCTURE_AND_COPULA",
        "DOMAIN_C_CONFORMAL_CALIBRATION_AND_TRANSPORT",
        "DOMAIN_D_TRACKING_KINEMATICS_AND_NGS_BIOMECH",
        "DOMAIN_E_INJURY_HAZARD_LANE_B_AND_THEORY",
    ):
        assert dom_counts.get(dom, 0) >= 3
        assert dom in out["domain_mean_outputs"]
    assert out["gated_delta_logit"] == 0.0
    assert -0.02 <= out["watch_situational_logit_signal"] <= 0.02


def test_xsituational_80rules_12laws_q51_settlement_and_rules_108_to_112() -> None:
    # Theme 1 garbage-time EPA suppression
    garbage = compute_leverage_adjusted_epa_py(
        wp_before=0.96, ep_before=2.0, ep_after=4.5, quarter=4, half_seconds_remaining=90
    )
    assert garbage["garbage_time_weight"] == 0.0
    assert garbage["leverage_adjusted_epa"] == 0.0

    # Theme 6C OL attrition cluster (>= 2 OL starters out)
    ol_cluster = evaluate_ol_attrition_cluster_py(
        [
            "T. Jenkins (OG): Out",
            "J. Jones (LT): Doubtful",
            "D. Smith (WR): Questionable",
        ]
    )
    assert ol_cluster["ol_starters_out"] == 2
    assert ol_cluster["cluster_triggered"] is True
    assert ol_cluster["pressure_surge_mult"] >= 1.28

    # Theme 8 misleading raw stats firewall
    mis = validate_feature_against_misleading_stats_py(
        is_raw_unadjusted_sack_count=True, uses_garbage_time_stats=True
    )
    assert mis["passed"] is False
    assert len(mis["violations"]) >= 2

    # Settlement series audit (560 Kalshi series)
    ok_series = audit_venue_settlement_series("KXHIGHTOKC", repo_root=REPO_ROOT)
    assert ok_series["found"] is True and ok_series["risk_veto"] is False

    # Game-level audit bridges Q1-Q51 (51), LAW_S1-S12 (12), 560 series, 24 divergence rules
    gm_audit = audit_game_xsituational_and_settlement(
        away_team="NE",
        home_team="LAC",
        injuries_by_team={"NE": [], "LAC": ["R. Slater (OT): Out", "T. Pipkins (OT): Out"]},
        repo_root=REPO_ROOT,
    )
    assert gm_audit["laws_evaluated_count"] == 12
    assert gm_audit["q1_to_q51_all_present"] is True
    assert gm_audit["settlement_series_count"] == 560
    assert gm_audit["divergence_rules_count"] == 24

    # Rules 108-112 firewall enforcement
    fw_vetoed = evaluate_permanent_lessons_firewall(
        market="PASS_YDS",
        lean="OVER",
        american_odds=-110.0,
        ol_starters_out=2,
        settlement_series_risk_veto=True,
        misleading_stat_violation=True,
        decoy_or_qb3_trap_veto=True,
        referee_or_rule_divergence_flag=True,
    )
    assert fw_vetoed["blocked"] is True
    for code in (
        "RULE_108_SETTLEMENT_SOURCE_DEAD_PAYWALLED_OR_MULTISOURCE_VETO",
        "RULE_109_OL_ATTRITION_CLUSTER_PASS_OVER_VETO",
        "RULE_110_MISLEADING_RAW_STAT_WITHOUT_NEUTRAL_LEVERAGE_FILTER_VETO",
        "RULE_111_DECOY_PITCH_COUNT_AND_EMERGENCY_QB3_TRAP_VETO",
    ):
        assert code in fw_vetoed["vetoes"]
    assert "RULE_112_REFEREE_CREW_AND_HOUSE_RULE_DIVERGENCE_WARNING" in fw_vetoed["warnings"]

    # Dynamic bridge loads all newly registered situational modules without errors
    bridge = discover_and_verify_rescued_modules(REPO_ROOT)
    assert bridge["errors"] == []
    assert "intelligence/coaching/x_situational_layer2_compiler.py" in bridge["loaded_modules"]
    assert "intelligence/coaching/x_sweep_production_signals.py" in bridge["loaded_modules"]

    # Canonical spine passes OL attrition + settlement vetoes cleanly
    play_blocked = evaluate_play_on_canonical_spine(
        {
            "game_id": "2026_12_NE_LAC",
            "matchup": "NE@LAC",
            "away_team": "NE",
            "home_team": "LAC",
            "gameday": "2026-11-29",
            "week": 12,
            "market": "PASS_YDS",
            "selection": "J. Herbert OVER 245.5",
            "candidate_side": "OVER",
            "p_situational_raw": 0.60,
            "p_sit_low_90": 0.56,
            "p_sit_high_90": 0.64,
            "ol_starters_out": 2,
            "settlement_series_risk_veto": True,
        },
        repo_root=REPO_ROOT,
    )
    assert play_blocked["approved"] is False
    assert "RULE_108_SETTLEMENT_SOURCE_DEAD_PAYWALLED_OR_MULTISOURCE_VETO" in play_blocked["vetoes"]
    assert "RULE_109_OL_ATTRITION_CLUSTER_PASS_OVER_VETO" in play_blocked["vetoes"]


def test_asynchronous_push_bridged_cross_venue_leadlag_and_inv16(tmp_path: Path) -> None:
    from scripts.ops.run_pregame_consistency_gate import (
        inv_15_multigrain_snap_play_game_learning_loop,
        inv_16_xsituational_271shapes_settlement_and_leadlag_alignment,
    )

    # Venue A (Pinnacle half-point) updates every 3s; Venue B (Kalshi integer -3) lags by +12s on 6s cadence
    base_ts = 1795800000.0
    quotes_pin = []
    quotes_kal = []
    for k in range(30):
        t = base_ts + k * 3.0
        p_move = 0.50 + (0.08 if k >= 10 else 0.0) + 0.002 * (k % 3)
        quotes_pin.append({"ts": t, "quoted_team": "LAC", "quoted_line": 2.5, "p_yes": min(0.95, p_move), "venue": "pinnacle", "kickoff_ts": base_ts + 7200})
        quotes_pin.append({"ts": t, "quoted_team": "LAC", "quoted_line": 3.5, "p_yes": min(0.95, p_move + 0.07), "venue": "pinnacle", "kickoff_ts": base_ts + 7200})
    for m in range(15):
        tk = base_ts + m * 6.0
        # Reflects move after 12s (at m*6 >= 42s vs Pin k*3 >= 30s -> lag = +12s)
        p_lag = 0.42 if tk < base_ts + 42.0 else 0.34
        quotes_kal.append({"ts": tk, "quoted_team": "NE", "quoted_line": -3.0, "p_yes": p_lag, "venue": "kalshi", "kickoff_ts": base_ts + 7200})

    res = compute_asynchronous_cross_venue_leadlag(
        quotes_pin,
        quotes_kal,
        away_team="NE",
        home_team="LAC",
        game_date_utc="2026-11-29",
        target_home_spread=3.0,
        max_lag_sec=30,
        max_staleness_sec=10.0,
        reference_ts=base_ts,
    )
    assert res["available"] is True
    assert res["abs_corr"] >= 0.65
    assert res["leading_venue"] == "pinnacle"
    assert res["optimal_lag_sec"] > 0

    inv15_live = inv_15_multigrain_snap_play_game_learning_loop(REPO_ROOT, 2026, 12)
    assert inv15_live["passed"] is True
    assert inv15_live["details"]["teams_count"] == 32

    inv16_live = inv_16_xsituational_271shapes_settlement_and_leadlag_alignment(REPO_ROOT)
    assert inv16_live["passed"] is True and inv16_live["blocking"] is True

    inv16_missing = inv_16_xsituational_271shapes_settlement_and_leadlag_alignment(tmp_path)
    assert inv16_missing["passed"] is False and inv16_missing["blocking"] is True
