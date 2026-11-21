"""Tests for Stream 16D: causal OOS gating, null holds, antisymmetry, and Week >= 11 PFR guard."""

from __future__ import annotations

import math

from intelligence.coaching.penalty_discipline_and_defender_coverage_16d import (
    compute_causal_16d_profiles,
    evaluate_causal_16d_penalty_coverage_matchup,
    evaluate_causal_16d_walkforward_oos,
    get_week11_plus_pfr_player_coverage_penalty_overlay,
)


def test_stream_16d_profiles_and_swap_antisymmetry() -> None:
    w4 = compute_causal_16d_profiles(as_of_week=4)
    w10 = compute_causal_16d_profiles(as_of_week=10)
    assert w4["available"] is True and w4["team_count"] == 32
    assert w10["available"] is True and w10["team_count"] == 32
    assert w4["teams"]["IND"]["off_yac_share_resilience"] != w10["teams"]["IND"]["off_yac_share_resilience"]

    ab = evaluate_causal_16d_penalty_coverage_matchup("IND", "HOU", {"is_indoor": True, "wind_mph": 0.0}, as_of_week=10)
    ba = evaluate_causal_16d_penalty_coverage_matchup("HOU", "IND", {"is_indoor": True, "wind_mph": 0.0}, as_of_week=10)
    assert ab["available"] is True
    assert ab["stream_16d_away_null_hold_edge"] == 0.0
    assert ab["stream_16d_home_null_hold_edge"] == 0.0
    for ka, kh in (
        ("stream_16d_away_yac_resilience_edge", "stream_16d_home_yac_resilience_edge"),
        ("stream_16d_away_def_yac_suppression_edge", "stream_16d_home_def_yac_suppression_edge"),
        ("stream_16d_away_def_pbu_edge", "stream_16d_home_def_pbu_edge"),
    ):
        assert math.isclose(ab[ka], ba[kh], abs_tol=1e-6)
        assert math.isclose(ab[kh], ba[ka], abs_tol=1e-6)
    assert math.isclose(ab["stream_16d_net_pen_cov_diff"], -ba["stream_16d_net_pen_cov_diff"], abs_tol=1e-6)

    unk = evaluate_causal_16d_penalty_coverage_matchup("ZZZ", "YYY", as_of_week=10)
    assert unk["available"] is False
    assert unk["stream_16d_net_pen_cov_diff"] == 0.0


def test_stream_16d_walkforward_oos_and_week11_causal_guard() -> None:
    oos = evaluate_causal_16d_walkforward_oos()
    assert oos["n_team_games"] >= 190
    assert oos["all_promoted_components_beat_baseline"] is True
    comps = oos["components"]
    for name in ("off_yac_share_resilience", "def_yac_per_cmp_suppression", "def_pass_breakup_rate"):
        assert comps[name]["beats_baseline"] is True
        assert comps[name]["production_weight"] == 1.0
    for null_name in ("off_penalty_discipline_epa", "def_dpi_roughing_rate"):
        assert comps[null_name]["production_weight"] == 0.0

    w10 = get_week11_plus_pfr_player_coverage_penalty_overlay("IND", "HOU", target_week=10)
    assert w10["causal_eligible"] is False
    assert w10["net_overlay"] == 0.0

    w11_ab = get_week11_plus_pfr_player_coverage_penalty_overlay("IND", "HOU", target_week=11)
    w11_ba = get_week11_plus_pfr_player_coverage_penalty_overlay("HOU", "IND", target_week=11)
    assert w11_ab["causal_eligible"] is True
    assert w11_ab["away_summary"]["total_penalties_flagged"] > 0.0
    assert math.isclose(w11_ab["net_overlay"], -w11_ba["net_overlay"], abs_tol=1e-6)
