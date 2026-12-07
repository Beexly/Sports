"""Regression tests for Empirical Football Reality Gates (R1-R7), NGS alias, and scanner."""
from __future__ import annotations

import math
from datetime import UTC, datetime

import httpx
import pytest
from intelligence.guardrails import (
    check_stage5_banned_market_and_pinnacle_benchmark,
    reject_naive_combo_median_sum,
)
from intelligence.guardrails.empirical_football_reality_gate import (
    CANONICAL_NFL_STADIUM_COORDS,
    CANONICAL_NFL_STADIUM_ROOFS,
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
    normalize_player_name,
    run_empirical_football_reality_gate,
)
from scripts.ops import live_sharp_pickem_scanner as scanner_mod
from scripts.ops.live_sharp_pickem_scanner import (
    _parse_pinnacle_description,
    canonical_stat,
    devig_two_sided,
    estimate_calibrated_line_gap_prob,
    fetch_underdog_v2_lines,
    match_sharp_edges,
    parse_pinnacle_arcadia_specials,
    run_scan,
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


def test_nan_inf_inputs_fail_closed_across_reality_gates() -> None:
    nan = float("nan")
    inf = float("inf")
    assert any(
        "R2_NON_FINITE_INPUT" in v
        for v in check_weather_integrity(
            [{"home_team": "BUF", "is_dome": False, "temp_f": nan, "wind_mph": 12.0}]
        )
    )
    assert compute_realistic_player_share_weight(
        recent_stat_avg=nan, season_stat_avg=10.0, snap_pct=60.0
    ) == 0.05
    ok_r4, reason_r4 = check_prop_snap_floor(pos="WR", side="OVER", snap_pct=inf)
    assert not ok_r4
    assert "R4_NON_FINITE_INPUT" in reason_r4
    assert compute_qb_swap_epa_haircut(
        active_qb="Backup",
        season_primary_qb="Starter",
        active_qb_share_of_team_att=nan,
        team_base_off_epa=0.05,
    ) <= -0.04
    ok_r8, reason_r8 = check_extreme_model_disagreement(
        raw_model_prob=nan, fair_market_prob=0.5, is_core_market=True
    )
    assert not ok_r8
    assert "R8_NON_FINITE_INPUT" in reason_r8


def test_normalize_player_name_accents_and_spaced_initials() -> None:
    assert normalize_player_name("A. J. Brown") == "aj brown"
    assert normalize_player_name("A.J. Brown") == "aj brown"
    assert normalize_player_name("\u00c9ric S\u00e1enz Jr.") == "eric saenz"


def test_weather_integrity_aliases_missing_home_false_dome_and_espn_fallback() -> None:
    for abbr in ("JAC", "LVR", "OAK"):
        assert abbr in CANONICAL_NFL_STADIUM_ROOFS
        assert abbr in CANONICAL_NFL_STADIUM_COORDS

    errs = check_weather_integrity(
        [
            {"matchup": "Missing Home", "is_dome": False, "temp_f": 45.0, "wind_mph": 8.0},
            {
                "homeTeam": "BUF",
                "is_dome": True,
                "source": "espn_live_fallback",
                "temp_f": 52.0,
                "wind_mph": 6.0,
            },
            {"home": "LVR", "is_dome": True, "source": "open_meteo", "temp_f": 70.0},
        ]
    )
    assert any("R2_MISSING_HOME_TEAM" in e for e in errs)
    assert any("R2_ROOF_MISMATCH" in e for e in errs)
    assert any("R2_WEATHER_FALLBACK" in e for e in errs)
    assert not any("LVR" in e for e in errs)


def test_r3_role_floor_cap_requires_25_pct_snap_and_r4_matches_more_higher_yes() -> None:
    assert (
        compute_realistic_player_share_weight(
            recent_stat_avg=0.0, season_stat_avg=0.0, snap_pct=15.0, role_floor_cap=5.0
        )
        < 2.0
    )
    assert (
        compute_realistic_player_share_weight(
            recent_stat_avg=0.0, season_stat_avg=0.0, snap_pct=30.0, role_floor_cap=5.0
        )
        == 5.0
    )
    for side in ("OVER 12.5", "MORE 4.5", "HIGHER", "YES"):
        ok, reason = check_prop_snap_floor(pos="WR", side=side, snap_pct=18.0)
        assert not ok
        assert "R4_LOW_SNAP_WR_OVER" in reason


def test_scanner_aliases_shin_devig_pinnacle_parser_and_period_exotic_filters() -> None:
    assert canonical_stat("Pts & Rebs & Asts") == "pra"
    assert canonical_stat("Ints Thrown") == "interceptions"
    assert canonical_stat("3-Pointers Made") == "threes"
    assert canonical_stat("Passing + Rushing Yards") == "pass_rush_yds"  # nosec B105

    p_o, p_u = devig_two_sided(-120, -102)
    assert math.isclose(p_o + p_u, 1.0, abs_tol=1e-3)
    assert p_o > p_u

    assert _parse_pinnacle_description("Patrick Mahomes (KC) (Passing Yards)") == (
        "Patrick Mahomes",
        "Passing Yards",
    )

    now = datetime(2026, 12, 6, 18, 0, 0, tzinfo=UTC)
    matchups = [
        {
            "id": 1,
            "type": "special",
            "special": {
                "category": "Player Props",
                "description": "Patrick Mahomes Total 1st Quarter Passing Yards",
            },
            "units": "Passing Yards",
            "startTime": "2026-12-07T01:20:00Z",
            "participants": [{"id": 11, "name": "Over"}, {"id": 12, "name": "Under"}],
        },
        {
            "id": 2,
            "type": "special",
            "special": {
                "category": "Player Props",
                "description": "Josh Allen (BUF) (Passing Touchdowns)",
            },
            "units": "Passing Touchdowns",
            "startTime": "2026-12-07T01:20:00Z",
            "participants": [{"id": 21, "name": "Over"}, {"id": 22, "name": "Under"}],
        },
    ]
    markets = [
        {
            "matchupId": 1,
            "type": "total",
            "isAlternate": False,
            "period": 0,
            "prices": [
                {"participantId": 11, "points": 60.5, "price": -110},
                {"participantId": 12, "points": 60.5, "price": -110},
            ],
        },
        {
            "matchupId": 2,
            "type": "total",
            "isAlternate": False,
            "period": 1,
            "prices": [
                {"participantId": 21, "points": 0.5, "price": -120},
                {"participantId": 22, "points": 0.5, "price": -110},
            ],
        },
        {
            "matchupId": 2,
            "type": "total",
            "isAlternate": False,
            "period": 0,
            "prices": [
                {"participantId": 21, "points": 1.5, "price": -115},
                {"participantId": 22, "points": 1.5, "price": -115},
            ],
        },
    ]
    parsed = parse_pinnacle_arcadia_specials(matchups, markets, upcoming_only=True, now_utc=now)
    assert len(parsed) == 1
    assert parsed[0]["player"] == "Josh Allen"
    assert parsed[0]["stat"] == "pass_tds"  # nosec B105
    assert parsed[0]["line"] == 1.5


def test_scanner_underdog_filter_poisson_discrete_gap_and_both_side_scan(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    payload = {
        "appearances": [
            {"id": "a1", "player_id": "p1", "match_id": "g_future"},
            {"id": "a2", "player_id": "p1", "match_id": "g_past"},
            {"id": "a3", "player_id": "p1", "match_id": "g_future"},
        ],
        "players": [{"id": "p1", "sport_id": "NFL", "first_name": "Josh", "last_name": "Allen"}],
        "games": [
            {
                "id": "g_future",
                "abbreviated_title": "BUF @ LA",
                "scheduled_at": "2026-12-07T01:20:00Z",
            },
            {
                "id": "g_past",
                "abbreviated_title": "BUF @ LA",
                "scheduled_at": "2026-12-06T17:00:00Z",
            },
        ],
        "over_under_lines": [
            {
                "status": "active",
                "stat_value": 1.0,
                "over_under": {"appearance_stat": {"appearance_id": "a1", "stat": "passing_tds"}},
                "options": [
                    {"choice": "higher", "payout_multiplier": 1.0},
                    {"choice": "lower", "payout_multiplier": 1.0},
                ],
            },
            {
                "status": "active",
                "stat_value": 55.5,
                "over_under": {
                    "appearance_stat": {"appearance_id": "a3", "stat": "1q_passing_yards"}
                },
                "options": [
                    {"choice": "higher", "payout_multiplier": 1.0},
                    {"choice": "lower", "payout_multiplier": 1.0},
                ],
            },
            {
                "status": "active",
                "stat_value": 245.5,
                "over_under": {
                    "appearance_stat": {"appearance_id": "a2", "stat": "passing_yards"}
                },
                "options": [
                    {"choice": "higher", "payout_multiplier": 1.0},
                    {"choice": "lower", "payout_multiplier": 1.0},
                ],
            },
        ],
    }

    class _Resp:
        status_code = 200

        def json(self) -> dict[str, object]:
            return payload

    monkeypatch.setattr(httpx, "get", lambda *args, **kwargs: _Resp())
    now = datetime(2026, 12, 6, 18, 0, 0, tzinfo=UTC)
    status, lines = fetch_underdog_v2_lines("NFL", upcoming_only=True, now_utc=now)
    assert status == "OK"
    assert len(lines) == 1
    assert lines[0]["stat"] == "pass_tds"  # nosec B105

    p_discrete = estimate_calibrated_line_gap_prob(
        p_ref_side=0.58, ref_line=0.5, app_line=1.0, side="LOWER", stat_key="interceptions"
    )
    assert 0.05 <= p_discrete <= 0.72
    assert p_discrete < 0.70

    edges = match_sharp_edges(
        [
            {
                "player": "Josh Allen",
                "player_norm": "josh allen",
                "stat": "pass_tds",  # nosec B105
                "line": 2.0,
                "is_flat_1x": True,
                "matchup": "BUF @ LA",
            }
        ],
        [
            {
                "player": "Josh Allen",
                "player_norm": "josh allen",
                "stat": "pass_tds",  # nosec B105
                "line": 1.5,
                "over_odds": 115,
                "under_odds": -145,
                "p_fair_over": 0.44,
                "p_fair_under": 0.56,
            }
        ],
        min_leg_prob=0.545,
    )
    assert len(edges) == 1
    assert edges[0]["side"] == "LOWER"
    assert edges[0]["calibrated_p_est"] >= 0.545

    monkeypatch.setattr(
        scanner_mod, "fetch_underdog_v2_lines", lambda *a, **k: ("OK", list(lines))
    )
    monkeypatch.setattr(
        scanner_mod,
        "fetch_pinnacle_arcadia_props",
        lambda *a, **k: (
            "OK",
            [
                {
                    "player": "Josh Allen",
                    "player_norm": "josh allen",
                    "stat": "pass_tds",  # nosec B105
                    "line": 1.5,
                    "over_odds": -145,
                    "under_odds": 115,
                    "p_fair_over": 0.58,
                    "p_fair_under": 0.42,
                }
            ],
        ),
    )
    strict_res = run_scan(sport="nfl", min_leg_prob=0.90)
    assert strict_res["sports"]["NFL"]["matched_edges_count"] == 0


def test_poisson_zero_gap_symmetry_unequal_r5_carries_and_nan_weather_penalty() -> None:
    p_even = estimate_calibrated_line_gap_prob(
        p_ref_side=0.50,
        ref_line=5.0,
        app_line=5.0,
        side="OVER",
        stat_key="receptions",
    )
    assert math.isclose(p_even, 0.50, abs_tol=1e-4)

    p_better = estimate_calibrated_line_gap_prob(
        p_ref_side=0.50,
        ref_line=5.0,
        app_line=4.5,
        side="OVER",
        stat_key="receptions",
    )
    assert p_better > 0.52

    r5_unequal = detect_backfield_committee(
        [
            {"name": "Starter RB1", "carries_l2": [4.0, 20.0], "is_depth_rb1": True},
            {"name": "Late Backup", "carries_l2": [8.0], "is_depth_rb1": False},
        ]
    )
    assert r5_unequal["is_committee"] is False

    r5_week_map = detect_backfield_committee(
        [
            {"name": "Starter RB1", "carries_l2": {11: 4.0, 12: 20.0}, "is_depth_rb1": True},
            {"name": "Late Backup", "carries_l2": {11: 0.0, 12: 8.0}, "is_depth_rb1": False},
        ]
    )
    assert r5_week_map["is_committee"] is False

    pen = compute_weather_log_odds_penalty(
        {"is_dome": False, "wind_mph": float("nan"), "precip_pct": float("inf"), "snow_in": "bad"}
    )
    assert pen == 0.0


def test_r1_empty_espn_player_overlay_raises_and_error_handles_string() -> None:
    """Empty ESPN player overlay on stale parquet must fail loud even with week overlay."""
    err_str = EmpiricalRealityGateError("single_violation_msg")
    assert err_str.violations == ["single_violation_msg"]
    assert "EmpiricalRealityGateError (1): single_violation_msg" in str(err_str)

    err_list = EmpiricalRealityGateError(["v1", "v2"])
    assert err_list.violations == ["v1", "v2"]

    with pytest.raises(EmpiricalRealityGateError, match="R1_EMPTY_ESPN_PLAYER_OVERLAY"):
        check_data_freshness(
            10,
            13,
            has_live_espn_overlay=True,
            max_overlay_week=12,
            overlay_player_rows=0,
        )

    with pytest.raises(EmpiricalRealityGateError, match="R1_EMPTY_ESPN_PLAYER_OVERLAY"):
        run_empirical_football_reality_gate(
            max_parquet_week=10,
            current_week=13,
            has_live_espn_overlay=True,
            max_overlay_week=12,
            overlay_player_rows=-1,
            strict=False,
        )

    assert (
        check_data_freshness(
            10,
            13,
            has_live_espn_overlay=True,
            max_overlay_week=12,
            overlay_player_rows=42,
        )
        == []
    )
    assert (
        check_data_freshness(
            12,
            13,
            has_live_espn_overlay=False,
            overlay_player_rows=0,
        )
        == []
    )


def test_r11_reject_naive_combo_median_sum() -> None:
    """Combo props must never be benchmarked against summed component medians."""
    for market in (
        "Passing + Rushing Yards",
        "Rush + Rec Yards",
        "pass_rush_yds",
        "rush_rec_yds",
        "Rushing + Receiving Yards",
    ):
        for src in ("summed_medians", "pinnacle_summed_medians", "NAIVE_SUM"):
            ok, reason = reject_naive_combo_median_sum(market=market, benchmark_source=src)
            assert ok is False
            assert reason == "R11_NAIVE_COMBO_MEDIAN_SUM_FORBIDDEN"

    assert reject_naive_combo_median_sum(
        market="Rush + Rec Yards", benchmark_source="pinnacle_direct_combo"
    ) == (True, "OK")
    assert reject_naive_combo_median_sum(
        market="Passing Yards", benchmark_source="summed_medians"
    ) == (True, "OK")


def test_r12_stage5_banned_markets_heavy_ml_edge_ci_and_pinnacle_line() -> None:
    """Verify every branch of R12 Stage-5 banned market, ML, edge, CI, and Pinnacle checks."""
    base_kwargs = {
        "side": "OVER",
        "edge": 0.055,
        "p_low_90": 0.560,
        "market_breakeven": 0.5238,
        "american_odds": -110,
    }

    for banned in (
        "1Q_SPREAD",
        "1Q_TOTAL",
        "1Q_MONEYLINE",
        "1Q_TEAM_TOTAL",
        "1Q BTTS",
        "1st Quarter Spread",
        "Pass Attempts",
        "Pass Att",
        "Passing Yards",
        "Pass Yds",
        "Field Goals Made",
        "FG Made",
    ):
        ok, reason = check_stage5_banned_market_and_pinnacle_benchmark(
            market=banned, **base_kwargs
        )
        assert ok is False
        assert reason == f"STAGE5_BANNED_MARKET:{banned}"

    # Un-catalyzed game TOTAL UNDER is banned; catalyzed TOTAL UNDER and TOTAL OVER are eligible.
    ok_uncat, reason_uncat = check_stage5_banned_market_and_pinnacle_benchmark(
        market="TOTAL",
        side="UNDER",
        edge=0.055,
        p_low_90=0.560,
        market_breakeven=0.5238,
        american_odds=-110,
        has_weather_or_injury_catalyst=False,
    )
    assert ok_uncat is False
    assert reason_uncat == "STAGE5_BANNED_MARKET:TOTAL"

    assert check_stage5_banned_market_and_pinnacle_benchmark(
        market="TOTAL",
        side="UNDER",
        edge=0.055,
        p_low_90=0.560,
        market_breakeven=0.5238,
        american_odds=-110,
        has_weather_or_injury_catalyst=True,
    ) == (True, "OK")
    assert check_stage5_banned_market_and_pinnacle_benchmark(
        market="TOTAL",
        side="OVER",
        edge=0.055,
        p_low_90=0.560,
        market_breakeven=0.5238,
        american_odds=-110,
        has_weather_or_injury_catalyst=False,
    ) == (True, "OK")

    # Heavy ML block (< -175), while -175 passes.
    assert check_stage5_banned_market_and_pinnacle_benchmark(
        market="MONEYLINE",
        side="HOME",
        edge=0.050,
        p_low_90=0.680,
        market_breakeven=0.6377,
        american_odds=-176,
    ) == (False, "STAGE5_HEAVY_ML_BLOCKED")
    assert check_stage5_banned_market_and_pinnacle_benchmark(
        market="MONEYLINE",
        side="HOME",
        edge=0.050,
        p_low_90=0.680,
        market_breakeven=0.6364,
        american_odds=-175,
    ) == (True, "OK")

    # Edge > 0.120 quarantines; edge < 0.035 blocks.
    assert check_stage5_banned_market_and_pinnacle_benchmark(
        market="RUSH_YDS",
        side="OVER",
        edge=0.121,
        p_low_90=0.600,
        market_breakeven=0.5238,
        american_odds=-110,
    ) == (False, "PASS_MODEL_DIVERGENCE_AUDIT")
    assert check_stage5_banned_market_and_pinnacle_benchmark(
        market="RUSH_YDS",
        side="OVER",
        edge=0.034,
        p_low_90=0.550,
        market_breakeven=0.5238,
        american_odds=-110,
    ) == (False, "STAGE5_EDGE_BELOW_MIN")

    # Credible interval lower bound below breakeven + 0.015 blocks.
    assert check_stage5_banned_market_and_pinnacle_benchmark(
        market="REC_YDS",
        side="OVER",
        edge=0.050,
        p_low_90=0.538,
        market_breakeven=0.5238,
        american_odds=-110,
    ) == (False, "STAGE5_CREDIBLE_INTERVAL_BELOW_BREAKEVEN_MARGIN")

    # Worse-than-Pinnacle spread / 1H spread blocks (e.g. DAL 1H +3.5 vs Pinnacle +4.0).
    assert check_stage5_banned_market_and_pinnacle_benchmark(
        market="1H_SPREAD",
        side="AWAY",
        edge=0.055,
        p_low_90=0.550,
        market_breakeven=0.4950,
        american_odds=102,
        book_line=3.5,
        pinnacle_line=4.0,
    ) == (False, "R12_WORSE_THAN_PINNACLE_LINE")
    assert check_stage5_banned_market_and_pinnacle_benchmark(
        market="SPREAD",
        side="HOME",
        edge=0.055,
        p_low_90=0.550,
        market_breakeven=0.5238,
        american_odds=-110,
        book_line=-6.5,
        pinnacle_line=-6.0,
    ) == (False, "R12_WORSE_THAN_PINNACLE_LINE")

    # Equal or better Pinnacle line passes, and Passing + Rushing Yards is not misclassified.
    assert check_stage5_banned_market_and_pinnacle_benchmark(
        market="1H_SPREAD",
        side="AWAY",
        edge=0.055,
        p_low_90=0.550,
        market_breakeven=0.4950,
        american_odds=102,
        book_line=4.0,
        pinnacle_line=4.0,
    ) == (True, "OK")
    assert check_stage5_banned_market_and_pinnacle_benchmark(
        market="Passing + Rushing Yards",
        side="OVER",
        edge=0.045,
        p_low_90=0.545,
        market_breakeven=0.5238,
        american_odds=-110,
    ) == (True, "OK")


def test_finite_float_none_with_non_finite_default_and_qb_swap_none_share() -> None:
    """None + non-finite default fails finite check; starter None share skips fake haircut."""
    from intelligence.guardrails.empirical_football_reality_gate import _finite_float

    ok_nan, _ = _finite_float(None, float("nan"))
    assert ok_nan is False
    ok_zero, val_zero = _finite_float(None, 0.0)
    assert ok_zero is True
    assert val_zero == 0.0

    assert (
        check_extreme_model_disagreement(
            raw_model_prob=None,  # type: ignore[arg-type]
            fair_market_prob=0.50,
            is_core_market=True,
        )[0]
        is False
    )
    assert (
        compute_qb_swap_epa_haircut(
            active_qb="C.J. Stroud",
            season_primary_qb="C.J. Stroud",
            active_qb_share_of_team_att=None,
            team_base_off_epa=0.05,
        )
        == 0.0
    )

