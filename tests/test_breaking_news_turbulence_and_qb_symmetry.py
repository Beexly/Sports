"""Tests for the 37-Signal Universal Breaking News & Situational Radar + Stage0/Workflow Symmetry."""
from __future__ import annotations

import math
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.kernels.breaking_news_and_locker_room_turbulence import (  # noqa: E402
    SIGNAL_CATALOG,
    is_short_week_kickoff,
    score_team_turbulence_signals,
)
from scripts.ops.build_live_stage0_truth import (  # noqa: E402
    merge_breaking_news_roster_shocks,
)


def test_signal_catalog_has_all_37_signals_across_9_families() -> None:
    assert len(SIGNAL_CATALOG) == 37
    families = {v["family"] for v in SIGNAL_CATALOG.values()}
    assert families == {
        "QB_AVAILABILITY",
        "COACHING_LOCKER_ROOM",
        "DISCIPLINE_OFF_FIELD",
        "SKILL_TRENCH_SHOCKS",
        "POSITIVE_ACTIVATIONS",
        "SPECIAL_TEAMS",
        "SCHEDULE_TRAVEL_FATIGUE",
        "NARRATIVE_STAKES_REGIME",
        "WEATHER_ATMOSPHERE",
    }
    for sig_id, meta in SIGNAL_CATALOG.items():
        for num_k in ("weight", "off_epa", "def_epa", "sack_mult", "int_mult", "def_sack_mult", "pass_rate", "fg_prob", "cqr"):
            assert math.isfinite(float(meta[num_k])), f"{sig_id}.{num_k} not finite"


def test_steelers_rodgers_release_podcast_fallout_triggers_critical_circuit_breaker() -> None:
    now = datetime(2026, 11, 26, 1, 0, tzinfo=timezone.utc)
    txs = [
        {
            "date": "2026-11-25T08:00Z",
            "team": {"abbreviation": "PIT"},
            "description": "PIT: Released QB Aaron Rodgers.",
        }
    ]
    headlines = [
        {
            "published": "2026-11-25T22:59:05Z",
            "headline": "Mike McCarthy defends himself amid accusations from Aaron Rodgers",
        },
        {
            "published": "2026-11-25T22:28:19Z",
            "headline": "Aaron Rodgers' comments on 'The Pat McAfee Show' draw NFL reaction",
        },
        {
            "published": "2026-11-25T23:10:11Z",
            "headline": "Steelers turn to Mason Rudolph as starting quarterback after benching Rodgers",
        },
    ]
    res = score_team_turbulence_signals(
        "PIT", txs, headlines, kickoff_utc="2026-11-27T20:00Z", as_of_utc=now, known_qb1="Aaron Rodgers"
    )
    assert res["severity"] == "CRITICAL"
    assert res["turbulence_score"] >= 0.85
    assert res["block_backing_turbulent_team"] is True
    assert res["off_epa_penalty"] < -0.06
    assert res["cqr_interval_width_mult"] >= 1.18
    assert any("Aaron Rodgers" in p["name"] for p in res["released_players"])
    assert "QB1_RELEASED_OR_CUT_MIDWEEK" in res["flags"]
    assert "COACHING_LOCKER_ROOM_TURBULENCE" in res["flags"]
    assert "SHORT_WEEK_COMPOUNDING" in res["flags"]


def test_bal_kedon_slovis_waiver_does_not_trigger_qb1_release_false_positive() -> None:
    now = datetime(2026, 11, 26, 1, 0, tzinfo=timezone.utc)
    txs = [
        {
            "date": "2026-11-25T08:00Z",
            "team": {"abbreviation": "BAL"},
            "description": "Waived QB Kedon Slovis and WR LaJohntay Wester.",
        }
    ]
    res = score_team_turbulence_signals(
        "BAL", txs, [], known_qb1="Jacoby Brissett", as_of_utc=now
    )
    assert "QB1_RELEASED_OR_CUT_MIDWEEK" not in res["flags"]
    assert res["released_players"] == []
    assert any("DEPTH_QB_TRANSACTION" in x for x in res["audit_ignored_transactions"])
    assert res["off_epa_penalty"] == 0.0


def test_bal_real_lamar_absence_skid_and_henry_concussion_protocol() -> None:
    now = datetime(2026, 11, 26, 1, 0, tzinfo=timezone.utc)
    headlines = [
        {"published": "2026-11-25T18:00Z", "headline": "Ryans says Texans are focused on winning each week as Ravens limp in on 6-game skid without Jackson"},
        {"published": "2026-11-25T19:00Z", "headline": "RB Derrick Henry in concussion protocol but Ravens expect him to play Sunday"},
    ]
    res = score_team_turbulence_signals("BAL", [], headlines, as_of_utc=now)
    assert "QB1_OUT_OR_IR_MULTI_WEEK" in res["flags"]
    assert "COACHING_HOT_SEAT_OR_LOSING_SKID_SPIRAL" in res["flags"]
    assert "RB1_OUT_SUSPENDED_OR_CONCUSSION" in res["flags"]
    assert res["off_epa_delta"] < -0.05


def test_ari_dc_fired_routes_strictly_to_defense_epa_with_zero_offense_penalty() -> None:
    now = datetime(2026, 11, 26, 1, 0, tzinfo=timezone.utc)
    headlines = [
        {"published": "2026-11-25T17:00Z", "headline": "Cardinals fire DC Nick Rallis; Teryl Austin takes over on interim basis"}
    ]
    res = score_team_turbulence_signals("ARI", [], headlines, as_of_utc=now)
    assert "DC_FIRED_OR_INTERIM_DC_TAKEOVER" in res["flags"]
    assert res["off_epa_penalty"] == 0.0
    assert res["def_epa_delta"] > 0.02
    assert res["def_sack_rate_mult_delta"] < 0.0


def test_den_jk_dobbins_conduct_detrimental_suspension() -> None:
    now = datetime(2026, 11, 26, 1, 0, tzinfo=timezone.utc)
    txs = [{"date": "2026-11-25T08:00Z", "team": {"abbreviation": "DEN"}, "description": "Placed RB J.K. Dobbins on the reserve/suspended list."}]
    headlines = [{"published": "2026-11-24T19:00Z", "headline": "Broncos suspended RB J.K. Dobbins one game for conduct detrimental to the team"}]
    res = score_team_turbulence_signals("DEN", txs, headlines, as_of_utc=now)
    assert "CONDUCT_DETRIMENTAL_TEAM_SUSPENSION" in res["flags"]
    assert "RB1_OUT_SUSPENDED_OR_CONCUSSION" in res["flags"]
    assert any("J.K. Dobbins" in p["name"] for p in res["suspended_players"])


def test_kc_walker_out_and_buf_five_starters_questionable() -> None:
    now = datetime(2026, 11, 26, 1, 0, tzinfo=timezone.utc)
    kc_res = score_team_turbulence_signals(
        "KC",
        [],
        [{"published": "2026-11-25T20:00Z", "headline": "Chiefs rule RB Kenneth Walker III (groin) out for showdown vs. Bills"}],
        as_of_utc=now,
    )
    assert "RB1_OUT_SUSPENDED_OR_CONCUSSION" in kc_res["flags"]
    assert kc_res["pass_rate_delta"] > 0.0

    buf_res = score_team_turbulence_signals(
        "BUF",
        [],
        [{"published": "2026-11-25T20:00Z", "headline": "Bills TE Kincaid, CB Benford among 5 starters who are questionable vs. Chiefs"}],
        injuries=[
            {"player": "Dalton Kincaid", "position": "TE", "status": "Questionable"},
            {"player": "Christian Benford", "position": "CB", "status": "Questionable"},
            {"player": "Dawson Knox", "position": "TE", "status": "Questionable"},
            {"player": "Ed Oliver", "position": "DT", "status": "Questionable"},
            {"player": "Matt Milano", "position": "LB", "status": "Questionable"},
        ],
        as_of_utc=now,
    )
    assert "STARTER_CLUSTER_INJURY_WAVE" in buf_res["flags"]
    assert buf_res["cqr_interval_width_mult"] > 1.05


def test_sf_purdy_dnp_and_rt_mckivitz_ir_plus_gb_parsons_reinstated_and_ne_doubs_window() -> None:
    now = datetime(2026, 11, 26, 1, 0, tzinfo=timezone.utc)
    sf_res = score_team_turbulence_signals(
        "SF",
        [{"date": "2026-11-25T08:00Z", "team": {"abbreviation": "SF"}, "description": "Placed RT Colton McKivitz on injured reserve."}],
        [{"published": "2026-11-26T00:10Z", "headline": "49ers QB Brock Purdy has ankle injury, sits out practice Wednesday"}],
        known_qb1="Brock Purdy",
        as_of_utc=now,
    )
    assert "QB1_CONCUSSION_OR_DNP_MIDWEEK" in sf_res["flags"]
    assert "OL_STARTER_OUT_OR_IR_MIDWEEK" in sf_res["flags"]
    assert sf_res["sack_rate_mult_delta"] >= 0.14

    gb_res = score_team_turbulence_signals(
        "GB",
        [{"date": "2026-11-24T08:00Z", "team": {"abbreviation": "GB"}, "description": "Reinstated DE Micah Parsons from the physically unable to perform list."}],
        [],
        as_of_utc=now,
    )
    assert "STARTER_REINSTATED_FROM_IR_PUP" in gb_res["flags"]
    assert gb_res["def_epa_delta"] < 0.0
    assert gb_res["def_sack_rate_mult_delta"] > 0.05
    assert any("Micah Parsons" in p["name"] for p in gb_res["reinstated_players"])

    ne_res = score_team_turbulence_signals(
        "NE",
        [{"date": "2026-11-25T08:00Z", "team": {"abbreviation": "NE"}, "description": "Designated WR Romeo Doubs to return from injured reserve."}],
        [],
        as_of_utc=now,
    )
    assert "DESIGNATED_TO_RETURN_PRACTICE_WINDOW" in ne_res["flags"]
    assert "STARTER_REINSTATED_FROM_IR_PUP" not in ne_res["flags"]
    assert ne_res["off_epa_delta"] == 0.0


def test_special_teams_distraction_scheme_grudge_schedule_and_weather_families() -> None:
    now = datetime(2026, 11, 26, 1, 0, tzinfo=timezone.utc)
    mia_res = score_team_turbulence_signals(
        "MIA",
        [{"date": "2026-11-25T08:00Z", "team": {"abbreviation": "MIA"}, "description": "Signed P Jack Browning from the practice squad to the active roster."}],
        [],
        as_of_utc=now,
    )
    assert "PUNTER_OR_LONG_SNAPPER_DISRUPTION" in mia_res["flags"]
    assert mia_res["fg_make_prob_delta"] < 0.0

    atl_res = score_team_turbulence_signals(
        "ATL", [], [{"published": "2026-11-25T18:00Z", "headline": "Falcons 'aware' of insinuations Pearce still trying to contact ex Jackson"}], as_of_utc=now
    )
    assert "OFF_FIELD_LEGAL_OR_PERSONAL_DISTRACTION" in atl_res["flags"]

    jax_res = score_team_turbulence_signals(
        "JAX", [], [{"published": "2026-11-26T00:00Z", "headline": "Jaguars are simplifying the operation in hopes of bouncing back against the woeful Titans"}], as_of_utc=now
    )
    assert "SCHEME_SIMPLIFICATION_MIDWEEK" in jax_res["flags"]

    det_res = score_team_turbulence_signals(
        "DET",
        [],
        [{"published": "2026-11-25T18:00Z", "headline": "Lions and Bears kick off NFL's Thanksgiving Day tripleheader, playing for first place in NFC North"}],
        schedule_ctx={
            "week": 12, "is_home": True, "rest_days": 10.0, "days_span_last_3_games": 11.0,
            "prev_game_went_ot": True, "tz_shift_hours": 3.0, "altitude_shock": False,
            "is_divisional": True, "win_pct": 0.72, "wins": 8, "losses": 3, "departed_oc_grudge": True,
        },
        weather_ctx={"is_indoor": False, "wind_mph": 22.0, "temp_f": 21.0, "precip_in": 0.2},
        kickoff_utc="2026-11-26T17:30Z",
        as_of_utc=now,
    )
    for expected in (
        "REVENGE_OR_DEPARTED_COORDINATOR_GRUDGE",
        "DIVISIONAL_FIRST_PLACE_OR_MUST_WIN_STAKES",
        "POST_BYE_PREPARATION_BOOST",
        "THREE_GAMES_IN_11_DAYS_COMPRESSION",
        "POST_OVERTIME_SHORT_RECOVERY",
        "CROSS_COUNTRY_CIRCADIAN_OR_ALTITUDE_SHOCK",
        "SEVERE_WEATHER_WIND_COLD_PRECIP_SHOCK",
        "HOME_PRIMETIME_ATMOSPHERE_SPOT",
    ):
        assert expected in det_res["flags"]


def test_routine_team_news_returns_normal_zero_penalty() -> None:
    now = datetime(2026, 11, 26, 1, 0, tzinfo=timezone.utc)
    res = score_team_turbulence_signals(
        "CHI",
        [
            {"date": "2026-11-25T08:00Z", "team": {"abbreviation": "CHI"}, "description": "Released QB Miller Moss from the practice squad."},
            {"date": "2026-11-25T08:00Z", "team": {"abbreviation": "CHI"}, "description": "Signed WR to practice squad."},
        ],
        [{"published": "2026-11-25T18:00Z", "headline": "Bears hold crisp Wednesday walkthrough ahead of Detroit Thanksgiving"}],
        kickoff_utc="2026-11-26T17:30Z",
        as_of_utc=now,
    )
    assert res["severity"] == "NORMAL"
    assert res["turbulence_score"] == 0.0
    assert res["block_backing_turbulent_team"] is False
    assert res["off_epa_penalty"] == 0.0
    assert res["cqr_interval_width_mult"] == 1.0


def test_stage0_merge_breaking_news_roster_shocks() -> None:
    excl = [{"name": "Micah Parsons", "team": "GB", "position": "DE", "reason": "0 snaps recent"}]
    ret: dict[str, dict[str, object]] = {}
    scan = {
        "teams": {
            "PIT": {"team": "PIT", "released_players": [{"name": "Aaron Rodgers", "team": "PIT", "position": "QB"}], "suspended_players": [], "reinstated_players": []},
            "DEN": {"team": "DEN", "released_players": [], "suspended_players": [{"name": "J.K. Dobbins", "team": "DEN", "position": "RB"}], "reinstated_players": []},
            "GB": {"team": "GB", "released_players": [], "suspended_players": [], "reinstated_players": [{"name": "Micah Parsons", "team": "GB", "position": "DE"}]},
        }
    }
    new_ex, new_ret, summary = merge_breaking_news_roster_shocks(excl, ret, scan)
    ex_names = {r["name"] for r in new_ex}
    assert "Aaron Rodgers" in ex_names
    assert "J.K. Dobbins" in ex_names
    assert "Micah Parsons" not in ex_names
    assert "Micah Parsons" in new_ret
    assert summary["added_exclusions_count"] == 2
    assert summary["lifted_reinstatements_count"] == 1


def test_short_week_kickoff_helper_thursday_and_friday_vs_sunday() -> None:
    assert is_short_week_kickoff("2026-11-27T20:00Z") is True   # Black Friday
    assert is_short_week_kickoff("2026-11-26T17:30Z") is True   # Thanksgiving Thursday
    assert is_short_week_kickoff("2026-11-29T18:00Z") is False  # Sunday


def test_workflow_enforces_home_and_away_qb2_backup_symmetry() -> None:
    wf_src = (REPO_ROOT / "scripts" / "ops" / "gse_connected_game_workflow.py").read_text(encoding="utf-8")
    assert 'env_cfg.get("away_qb_tier") in {"QB2_BACKUP", "EMERGENCY_QB3_UDFA"}' in wf_src
    assert 'env_cfg.get("home_qb_tier") in {"QB2_BACKUP", "EMERGENCY_QB3_UDFA"}' in wf_src
    assert "STAGE5_TURBULENCE_CIRCUIT_BREAKER" in wf_src
    assert "STAGE5_RADAR_PLAYER_UNAVAILABLE" in wf_src
