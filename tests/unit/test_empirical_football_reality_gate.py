"""Regression tests for Empirical Football Reality Gates (R1-R7), NGS alias, and scanner."""
from __future__ import annotations

from datetime import UTC, datetime

import pytest
from intelligence.guardrails.empirical_football_reality_gate import (
    EmpiricalRealityGateError,
    assert_zero_overlap_tickets,
    check_data_freshness,
    check_extreme_model_disagreement,
    check_prop_snap_floor,
    check_weather_integrity,
    compute_qb_swap_epa_haircut,
    compute_realistic_player_share_weight,
    compute_weather_log_odds_penalty,
    detect_backfield_committee,
    is_indoor_venue,
    is_severe_weather,
    run_empirical_football_reality_gate,
)
from scripts.ops.live_sharp_pickem_scanner import (
    estimate_calibrated_line_gap_prob,
    parse_pinnacle_arcadia_specials,
)


def test_r1_stale_week10_parquet_fails_unless_live_espn_overlay_covers_week12() -> None:
    """Stale W1-W10 parquet on Week 13 without overlay must raise EmpiricalRealityGateError."""
    errs = check_data_freshness(10, 13, has_live_espn_overlay=False)
    assert len(errs) == 1
    assert "R1_STALE_DATA" in errs[0]

    with pytest.raises(EmpiricalRealityGateError):
        run_empirical_football_reality_gate(
            max_parquet_week=10,
            current_week=13,
            has_live_espn_overlay=False,
            strict=True,
        )

    assert check_data_freshness(10, 13, has_live_espn_overlay=True, max_overlay_week=12) == []


def test_r2_silent_54f_7mph_placeholder_weather_and_roof_mismatch_fail() -> None:
    """Collapsed 54F/7mph fallback across outdoor games and ARI roof mismatch must fail loud."""
    bad_wx = [
        {
            "matchup": "JAX @ CHI",
            "home_team": "CHI",
            "roof": "outdoors",
            "is_dome": False,
            "source": "blueprint_fallback",
            "status": "fallback",
            "temp_f": 54.0,
            "wind_mph": 7.0,
        },
        {
            "matchup": "CIN @ CLE",
            "home_team": "CLE",
            "roof": "outdoors",
            "is_dome": False,
            "source": "open_meteo_live",
            "status": "ok",
            "temp_f": 54.0,
            "wind_mph": 7.0,
        },
        {
            "matchup": "WAS @ TEN",
            "home_team": "TEN",
            "roof": "outdoors",
            "is_dome": False,
            "source": "open_meteo_live",
            "status": "ok",
            "temp_f": 54.0,
            "wind_mph": 7.0,
        },
        {
            "matchup": "PHI @ ARI",
            "home_team": "ARI",
            "roof": "outdoors",
            "is_dome": False,
            "source": "open_meteo_live",
            "status": "ok",
            "temp_f": 63.2,
            "wind_mph": 5.4,
        },
    ]
    errs = check_weather_integrity(bad_wx)
    assert any("R2_WEATHER_FALLBACK(JAX @ CHI)" in e for e in errs)
    assert any("R2_COLLAPSED_OUTDOOR_WEATHER" in e for e in errs)
    assert any("R2_ROOF_MISMATCH(PHI @ ARI)" in e for e in errs)
    assert is_indoor_venue("ARI") is True


def test_r2_severe_weather_blocks_storm_and_rain_passing_overs_with_nonzero_penalty() -> None:
    """Severe storms/heavy rain/gusts trigger severe flag and non-zero log-odds penalty."""
    cin_cle = {
        "is_dome": False,
        "temp_f": 60.1,
        "wind_mph": 14.8,
        "wind_gust_mph": 31.8,
        "precip_pct": 49.0,
        "precip_in": 0.0,
    }
    hou_pit = {
        "is_dome": False,
        "temp_f": 55.9,
        "wind_mph": 11.9,
        "wind_gust_mph": 29.3,
        "precip_pct": 86.0,
        "precip_in": 0.30,
    }
    det_atl = {"is_dome": True, "temp_f": 70.0, "wind_mph": 0.0, "precip_pct": 0.0}

    sev_cin, _ = is_severe_weather(cin_cle)
    sev_hou, _ = is_severe_weather(hou_pit)
    sev_det, _ = is_severe_weather(det_atl)
    assert sev_cin is True
    assert sev_hou is True
    assert sev_det is False
    assert compute_weather_log_odds_penalty(cin_cle) < -0.02
    assert compute_weather_log_odds_penalty(hou_pit) < -0.04
    assert compute_weather_log_odds_penalty(det_atl) == 0.0


def test_r3_r4_evan_hull_zero_volume_weight_and_low_snap_over_block() -> None:
    """0.0 rushing avg with 5% snap gets tiny residual <= 1.0 (not 20.0) and OVER is blocked."""
    w = compute_realistic_player_share_weight(
        recent_stat_avg=0.0, season_stat_avg=0.0, snap_pct=5.0
    )
    assert 0.05 <= w <= 1.0

    ok_over, reason_over = check_prop_snap_floor(pos="RB", side="OVER", snap_pct=5.0)
    ok_under, _ = check_prop_snap_floor(pos="RB", side="UNDER", snap_pct=5.0)
    assert ok_over is False
    assert "R4_LOW_SNAP_RB_OVER" in reason_over
    assert ok_under is True


def test_r5_chase_brown_vs_samaje_perine_committee_detection() -> None:
    """Perine out-carrying Brown (14 vs 12 in Wk12) flags CIN as COMMITTEE_SPLIT."""
    res = detect_backfield_committee(
        [
            {"name": "Chase Brown", "carries_l2": [6, 12], "is_depth_rb1": True},
            {"name": "Samaje Perine", "carries_l2": [6, 14], "is_depth_rb1": False},
        ]
    )
    assert res["is_committee"] is True
    assert res["lead_l2"] == "Samaje Perine"
    assert "R5_COMMITTEE_SPLIT" in res["reason"]


def test_r6_drake_maye_out_tommy_devito_start_applies_epa_haircut() -> None:
    """Tommy DeVito replacing Drake Maye must carry negative EPA adjustment, not Maye's prior."""
    haircut = compute_qb_swap_epa_haircut(
        active_qb="Tommy DeVito",
        season_primary_qb="Drake Maye",
        active_qb_share_of_team_att=0.08,
        team_base_off_epa=0.06,
    )
    assert haircut <= -0.04


def test_r7_zero_overlap_tickets_catches_reused_players() -> None:
    """Multi-slip overlap check blocks reusing the same player across boost tickets."""
    overlapping = [
        {"ticket_id": "pick6_purple", "legs": [{"player": "Jared Goff"}, {"player": "Jake Bates"}]},
        {
            "ticket_id": "prizepicks_30",
            "legs": [{"player": "Jared Goff"}, {"player": "Brock Purdy"}],
        },
    ]
    errs = assert_zero_overlap_tickets(overlapping, max_exposure=1)
    assert len(errs) == 1
    assert "jared goff" in errs[0]

    disjoint = [
        {"ticket_id": "pick6_purple", "legs": [{"player": "Jared Goff"}, {"player": "Jake Bates"}]},
        {
            "ticket_id": "prizepicks_30",
            "legs": [{"player": "J.J. McCarthy"}, {"player": "Omarion Hampton"}],
        },
    ]
    assert assert_zero_overlap_tickets(disjoint, max_exposure=1) == []


def test_ngs_fetch_helper_has_no_all_aliases_nameerror() -> None:
    """Verify `live_360_market_board.py` no longer references undefined `all_aliases`."""
    import inspect

    from intelligence.data_sources import live_360_market_board as board

    src = inspect.getsource(board.fetch_live_ngs_matchup_profiles)
    assert "all_aliases" not in src
    assert "aliases_a + aliases_h" in src


def test_calibrated_line_gap_prob_avoids_naive_ratio_inflation() -> None:
    """A 1.5-2.0 yard line gap on an NFL yardage prop must stay realistic (< 0.65), not 0.74."""
    p = estimate_calibrated_line_gap_prob(
        p_ref_side=0.5215,
        ref_line=11.5,
        app_line=13.5,
        side="LOWER",
        stat_key="rush_yds",
    )
    assert 0.50 < p < 0.65


def test_r8_extreme_model_disagreement_quarantines_simulator_bugs() -> None:
    """Gate R8 quarantines huge raw model vs market gaps instead of clamping to +0.092 #1."""
    ok_core, reason_core = check_extreme_model_disagreement(
        raw_model_prob=0.94, fair_market_prob=0.72, is_core_market=True
    )
    assert ok_core is False
    assert "R8_EXTREME_DISAGREEMENT" in reason_core

    ok_prop, reason_prop = check_extreme_model_disagreement(
        raw_model_prob=0.95, fair_market_prob=0.50, is_core_market=False
    )
    assert ok_prop is False
    assert "R8_EXTREME_DISAGREEMENT" in reason_prop

    ok_good, reason_good = check_extreme_model_disagreement(
        raw_model_prob=0.58, fair_market_prob=0.50, is_core_market=False
    )
    assert ok_good is True
    assert reason_good == ""


def test_pinnacle_arcadia_participant_id_and_total_stat_parser() -> None:
    """Verify Arcadia specials resolve participantId Over/Under, embedded parents, and futures."""
    matchups = [
        {
            "id": 1001,
            "type": "special",
            "special": {
                "category": "Player Props",
                "description": "Mason Rudolph Total Passing Yards",
            },
            "units": "Passing Yards",
            "startTime": "2026-12-07T01:20:00Z",
            "parent": {
                "participants": [
                    {"alignment": "away", "name": "Houston Texans"},
                    {"alignment": "home", "name": "Pittsburgh Steelers"},
                ]
            },
            "participants": [{"id": 11, "name": "Over"}, {"id": 12, "name": "Under"}],
        },
        {
            "id": 1002,
            "type": "special",
            "special": {
                "category": "Player Props",
                "description": "Started Player Total Rush Yards",
            },
            "units": "Rushing Yards",
            "startTime": "2026-12-06T18:00:00Z",
            "parent": {
                "participants": [
                    {"alignment": "away", "name": "Detroit Lions"},
                    {"alignment": "home", "name": "Atlanta Falcons"},
                ]
            },
            "participants": [{"id": 21, "name": "Over"}, {"id": 22, "name": "Under"}],
        },
        {
            "id": 1003,
            "type": "special",
            "special": {"category": "Futures", "description": "AFC West Winner"},
            "startTime": "2026-12-07T01:20:00Z",
            "participants": [{"id": 31, "name": "Denver Broncos"}],
        },
    ]
    markets = [
        {
            "matchupId": 1001,
            "type": "total",
            "isAlternate": False,
            "prices": [
                {"participantId": 11, "points": 158.5, "price": -107},
                {"participantId": 12, "points": 158.5, "price": -113},
            ],
        },
        {
            "matchupId": 1002,
            "type": "total",
            "isAlternate": False,
            "prices": [
                {"participantId": 21, "points": 75.5, "price": -110},
                {"participantId": 22, "points": 75.5, "price": -110},
            ],
        },
        {
            "matchupId": 1003,
            "type": "moneyline",
            "prices": [{"participantId": 31, "price": -120}],
        },
    ]
    now = datetime(2026, 12, 6, 20, 0, 0, tzinfo=UTC)
    upcoming = parse_pinnacle_arcadia_specials(matchups, markets, upcoming_only=True, now_utc=now)
    assert len(upcoming) == 1
    assert upcoming[0]["player"] == "Mason Rudolph"
    assert upcoming[0]["stat"] == "pass_yds"
    assert upcoming[0]["line"] == 158.5
    assert upcoming[0]["matchup"] == "Houston Texans @ Pittsburgh Steelers"
    assert upcoming[0]["over_odds"] == -107
    assert upcoming[0]["under_odds"] == -113

    all_rows = parse_pinnacle_arcadia_specials(matchups, markets, upcoming_only=False, now_utc=now)
    assert len(all_rows) == 2
