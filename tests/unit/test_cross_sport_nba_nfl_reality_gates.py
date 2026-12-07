"""Cross-sport parity tests for bidirectional NFL <-> NBA empirical reality gates."""
from __future__ import annotations

from intelligence.guardrails.empirical_basketball_reality_gate import (
    assert_zero_overlap_tickets,
    check_book_pulled_prop_canary,
    check_nba_data_freshness,
    check_nba_extreme_model_disagreement,
    check_nba_minutes_floor,
    check_nba_t30m_lineup_and_heavy_juice_gate,
    compute_nba_creator_out_ortg_haircut,
    compute_nba_realistic_usage_weight,
    compute_nba_situational_fatigue_penalty,
    detect_nba_rotation_committee,
    normalize_nba_player_name,
)
from intelligence.guardrails.empirical_football_reality_gate import (
    check_book_pulled_prop_canary as nfl_book_pulled_canary,
)
from intelligence.guardrails.empirical_football_reality_gate import (
    check_t90m_inactive_and_heavy_juice_gate,
)


def test_nfl_r9_r10_book_pulled_canary_heavy_juice_and_t90m_injury() -> None:
    ok_pull, msg_pull = nfl_book_pulled_canary(
        player_name="Tank Dell",
        side="OVER",
        expected_starter_or_core=True,
        has_live_sharp_two_sided_prop=False,
    )
    assert not ok_pull
    assert "R9_BOOK_PULLED_PROP_CANARY" in msg_pull

    ok_juice, msg_juice = check_t90m_inactive_and_heavy_juice_gate(
        minutes_to_kickoff=45.0,
        injury_status="ACTIVE",
        side="OVER",
        american_odds=-275,
    )
    assert not ok_juice
    assert "R10_HEAVY_JUICE_FIREWALL" in msg_juice

    ok_q_over, msg_q_over = check_t90m_inactive_and_heavy_juice_gate(
        minutes_to_kickoff=50.0,
        injury_status="Questionable",
        side="OVER",
        american_odds=-115,
    )
    assert not ok_q_over
    assert "R10_UNCONFIRMED_T90M_INJURY_OVER" in msg_q_over

    ok_q_under, _ = check_t90m_inactive_and_heavy_juice_gate(
        minutes_to_kickoff=50.0,
        injury_status="Questionable",
        side="UNDER",
        american_odds=-115,
    )
    assert ok_q_under

    ok_out_under, msg_out_under = check_t90m_inactive_and_heavy_juice_gate(
        minutes_to_kickoff=120.0,
        injury_status="OUT",
        side="UNDER",
        american_odds=-115,
    )
    assert not ok_out_under
    assert "R10_INACTIVE_PLAYER_BLOCKED" in msg_out_under


def test_nba_r1_through_r10_bidirectional_guardrails() -> None:
    assert normalize_nba_player_name("Nikola Joki\u0107") == "nikola jokic"
    assert normalize_nba_player_name("P. J. Washington Jr.") == "pj washington"

    assert any("NBA_R1_STALE_LOGS" in v for v in check_nba_data_freshness(72.0))
    assert check_nba_data_freshness(72.0, has_live_espn_overlay=True) == []

    fat = compute_nba_situational_fatigue_penalty(
        {"is_b2b": True, "is_3_in_4": True, "is_road_team": True, "home_team": "DEN"}
    )
    assert -0.12 <= fat <= -0.07

    assert (
        compute_nba_realistic_usage_weight(
            recent_stat_avg=0.0, season_stat_avg=0.0, minutes_avg=8.0, role_floor_cap=12.0
        )
        < 1.0
    )
    assert (
        compute_nba_realistic_usage_weight(
            recent_stat_avg=0.0, season_stat_avg=0.0, minutes_avg=28.0, role_floor_cap=12.0
        )
        == 12.0
    )

    ok_min, msg_min = check_nba_minutes_floor(side="OVER 14.5", minutes_avg=12.5)
    assert not ok_min
    assert "NBA_R4_LOW_MINUTES_OVER" in msg_min
    assert check_nba_minutes_floor(side="UNDER 14.5", minutes_avg=12.5)[0]

    comm = detect_nba_rotation_committee(
        [
            {"name": "Starter C", "minutes_l2": {1: 22.0, 2: 26.0}, "is_starter": True},
            {"name": "Backup C", "minutes_l2": {1: 26.0, 2: 24.0}, "is_starter": False},
        ]
    )
    assert comm["is_committee"] is True

    hc = compute_nba_creator_out_ortg_haircut(
        active_pg="Backup Guard",
        primary_creator="Star PG",
        active_ast_share=0.18,
        team_base_ortg_delta=0.04,
    )
    assert -0.085 <= hc <= -0.04

    overlap = assert_zero_overlap_tickets(
        [
            {"ticket_id": "t1", "legs": ["P. J. Washington Jr."]},
            {"ticket_id": "t2", "legs": ["P.J. Washington"]},
        ]
    )
    assert len(overlap) == 1

    ok_r8, msg_r8 = check_nba_extreme_model_disagreement(
        raw_model_prob=0.68, fair_market_prob=0.50
    )
    assert not ok_r8
    assert "R8_EXTREME_DISAGREEMENT" in msg_r8

    ok_r9, msg_r9 = check_book_pulled_prop_canary(
        player_name="Luka Doncic",
        side="MORE",
        expected_starter_or_core=True,
        has_live_sharp_two_sided_prop=False,
    )
    assert not ok_r9
    assert "R9_BOOK_PULLED_PROP_CANARY" in msg_r9

    ok_r10, msg_r10 = check_nba_t30m_lineup_and_heavy_juice_gate(
        minutes_to_tipoff=20.0,
        injury_status="QUESTIONABLE",
        side="OVER",
        american_odds=-115,
        t30_starting5_confirmed=False,
    )
    assert not ok_r10
    assert "NBA_R10_T30M_STARTER_UNCONFIRMED_OVER" in msg_r10
