from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict

import pytest

from intelligence.engine.continuous_multigrain_learning_loop import (
    grade_completed_game_snaps_and_plays,
    load_team_multigrain_posterior,
    predict_presnap_state_distribution,
    update_multigrain_empirical_bayes_priors,
)


def _mock_espn_summary() -> Dict[str, Any]:
    """Deterministic chronological ESPN /summary payload with scrimmage + special teams plays."""
    return {
        "header": {
            "competitions": [
                {
                    "competitors": [
                        {"homeAway": "away", "team": {"id": "7", "abbreviation": "DEN"}},
                        {"homeAway": "home", "team": {"id": "23", "abbreviation": "PIT"}},
                    ]
                }
            ]
        },
        "drives": {
            "previous": [
                {
                    "id": "d1",
                    "team": {"id": "7", "abbreviation": "DEN"},
                    "plays": [
                        {
                            "id": "p1",
                            "sequenceNumber": "1",
                            "period": {"number": 1},
                            "clock": {"displayValue": "14:55"},
                            "type": {"text": "Rush"},
                            "text": "J.Williams left tackle to DEN 33 for 8 yards.",
                            "start": {"down": 1, "distance": 10, "yardsToEndzone": 75, "team": {"id": "7"}},
                            "end": {"down": 2, "distance": 2, "yardsToEndzone": 67, "team": {"id": "7"}},
                            "statYardage": 8,
                            "awayScore": 0,
                            "homeScore": 0,
                            "scoringPlay": False,
                        },
                        {
                            "id": "p2",
                            "sequenceNumber": "2",
                            "period": {"number": 1},
                            "clock": {"displayValue": "14:15"},
                            "type": {"text": "Pass Reception"},
                            "text": "B.Nix pass deep right to C.Sutton for 22 yards, 1ST DOWN.",
                            "start": {"down": 2, "distance": 2, "yardsToEndzone": 67, "team": {"id": "7"}},
                            "end": {"down": 1, "distance": 10, "yardsToEndzone": 45, "team": {"id": "7"}},
                            "statYardage": 22,
                            "awayScore": 0,
                            "homeScore": 0,
                            "scoringPlay": False,
                        },
                        {
                            "id": "p3",
                            "sequenceNumber": "3",
                            "period": {"number": 1},
                            "clock": {"displayValue": "13:30"},
                            "type": {"text": "Sack"},
                            "text": "B.Nix sacked at 50 for -5 yards (T.Watt).",
                            "start": {"down": 3, "distance": 7, "yardsToEndzone": 45, "team": {"id": "7"}},
                            "end": {"down": 4, "distance": 12, "yardsToEndzone": 50, "team": {"id": "7"}},
                            "statYardage": -5,
                            "awayScore": 0,
                            "homeScore": 0,
                            "scoringPlay": False,
                        },
                        {
                            "id": "p4",
                            "sequenceNumber": "4",
                            "period": {"number": 1},
                            "clock": {"displayValue": "12:52"},
                            "type": {"text": "Punt"},
                            "text": "R.Dixon punts 41 yards to PIT 9, fair catch.",
                            "start": {"down": 4, "distance": 12, "yardsToEndzone": 50, "team": {"id": "7"}},
                            "end": {"down": 1, "distance": 10, "yardsToEndzone": 91, "team": {"id": "23"}},
                            "statYardage": 41,
                            "awayScore": 0,
                            "homeScore": 0,
                            "scoringPlay": False,
                        },
                    ],
                },
                {
                    "id": "d2",
                    "team": {"id": "23", "abbreviation": "PIT"},
                    "plays": [
                        {
                            "id": "p5",
                            "sequenceNumber": "5",
                            "period": {"number": 2},
                            "clock": {"displayValue": "11:40"},
                            "type": {"text": "Rushing Touchdown"},
                            "text": "J.Warren up the middle for 14 yards, TOUCHDOWN.",
                            "start": {"down": 1, "distance": 10, "yardsToEndzone": 14, "team": {"id": "23"}},
                            "end": {"down": 0, "distance": 0, "yardsToEndzone": 0, "team": {"id": "23"}},
                            "statYardage": 14,
                            "awayScore": 0,
                            "homeScore": 7,
                            "scoringPlay": True,
                        },
                        {
                            "id": "p6",
                            "sequenceNumber": "6",
                            "period": {"number": 4},
                            "clock": {"displayValue": "01:12"},
                            "type": {"text": "Field Goal Good"},
                            "text": "C.Boswell 38 yard field goal is GOOD.",
                            "start": {"down": 4, "distance": 6, "yardsToEndzone": 20, "team": {"id": "23"}},
                            "end": {"down": 0, "distance": 0, "yardsToEndzone": 0, "team": {"id": "23"}},
                            "statYardage": 38,
                            "awayScore": 0,
                            "homeScore": 10,
                            "scoringPlay": True,
                        },
                    ],
                },
            ]
        },
    }


def test_presnap_distribution_causal_and_sensitive_without_hindsight() -> None:
    short_leading = predict_presnap_state_distribution(
        {
            "offense": "PIT",
            "defense": "DEN",
            "quarter": 2,
            "down": 1,
            "ydstogo": 1,
            "yardline_100": 55,
            "score_diff": 14,
            "wind_mph": 4.0,
            "precipitation_active": False,
            "is_dome": False,
            "game_seconds_remaining": 1200,
        }
    )
    long_trailing = predict_presnap_state_distribution(
        {
            "offense": "DEN",
            "defense": "PIT",
            "quarter": 3,
            "down": 3,
            "ydstogo": 12,
            "yardline_100": 62,
            "score_diff": -14,
            "wind_mph": 4.0,
            "precipitation_active": False,
            "is_dome": True,
            "game_seconds_remaining": 1100,
        }
    )
    # Injecting hindsight fields must produce exact identical prediction (zero leakage)
    with_future_noise = predict_presnap_state_distribution(
        {
            "offense": "DEN",
            "defense": "PIT",
            "quarter": 3,
            "down": 3,
            "ydstogo": 12,
            "yardline_100": 62,
            "score_diff": -14,
            "wind_mph": 4.0,
            "precipitation_active": False,
            "is_dome": True,
            "game_seconds_remaining": 1100,
            "actual_playcall": "punt",
            "statYardage": 48,
            "future_touchdown": True,
        }
    )
    assert with_future_noise == long_trailing
    assert long_trailing["pass_prob"] > short_leading["pass_prob"] + 0.15
    assert sum(long_trailing["playcall_probs"].values()) == pytest.approx(1.0, abs=1e-6)

    rain_outdoor = predict_presnap_state_distribution(
        {
            "offense": "DEN",
            "defense": "PIT",
            "quarter": 2,
            "down": 2,
            "ydstogo": 6,
            "yardline_100": 50,
            "score_diff": 0,
            "wind_mph": 22.0,
            "precipitation_active": True,
            "is_dome": False,
            "game_seconds_remaining": 1500,
        }
    )
    calm_dome = predict_presnap_state_distribution(
        {
            "offense": "DEN",
            "defense": "PIT",
            "quarter": 2,
            "down": 2,
            "ydstogo": 6,
            "yardline_100": 50,
            "score_diff": 0,
            "wind_mph": 0.0,
            "precipitation_active": False,
            "is_dome": True,
            "game_seconds_remaining": 1500,
        }
    )
    assert rain_outdoor["pass_prob"] < calm_dome["pass_prob"]
    assert rain_outdoor["explosive_prob"] < calm_dome["explosive_prob"]

    fourth_punt = predict_presnap_state_distribution(
        {
            "offense": "DEN",
            "defense": "PIT",
            "quarter": 1,
            "down": 4,
            "ydstogo": 12,
            "yardline_100": 60,
            "score_diff": 0,
            "wind_mph": 5.0,
            "precipitation_active": False,
            "is_dome": False,
            "game_seconds_remaining": 3100,
        }
    )
    fourth_go_late = predict_presnap_state_distribution(
        {
            "offense": "DEN",
            "defense": "PIT",
            "quarter": 4,
            "down": 4,
            "ydstogo": 2,
            "yardline_100": 35,
            "score_diff": -5,
            "wind_mph": 5.0,
            "precipitation_active": False,
            "is_dome": False,
            "game_seconds_remaining": 90,
        }
    )
    assert fourth_punt["playcall_probs"]["punt"] > 0.65
    assert fourth_go_late["go_for_it_prob"] > fourth_punt["go_for_it_prob"] + 0.35


def test_grade_completed_game_snaps_and_plays_chronological() -> None:
    autopsy = grade_completed_game_snaps_and_plays(
        "401772999",
        _mock_espn_summary(),
        home_team="PIT",
        away_team="DEN",
        wind_mph=8.0,
        precipitation_active=False,
        is_dome=False,
    )
    assert autopsy["event_id"] == "401772999"
    assert autopsy["total_snaps_graded"] == 6
    assert autopsy["total_plays_graded"] == 6
    assert 0.0 <= autopsy["snap_playcall_brier"] <= 1.0
    assert set(autopsy["by_team"].keys()) == {"DEN", "PIT"}
    assert autopsy["by_team"]["DEN"]["snaps"] == 4
    assert autopsy["by_team"]["PIT"]["snaps"] == 2
    assert "1" in autopsy["by_quarter"]
    assert "2" in autopsy["by_quarter"]
    assert "4" in autopsy["by_quarter"]
    # Verify p5 (PIT rushing TD from 0-0 -> 0-7) was evaluated BEFORE score became 7
    p5_sample = [s for s in autopsy["sample_snap_predictions"] if s["play_id"] == "p5"][0]
    assert p5_sample["presnap_score_diff"] == 0


def test_update_multigrain_priors_idempotent_and_bounded(tmp_path: Path) -> None:
    priors_file = tmp_path / "multigrain_priors.json"
    autopsy = grade_completed_game_snaps_and_plays(
        "401772999",
        _mock_espn_summary(),
        home_team="PIT",
        away_team="DEN",
    )

    first = update_multigrain_empirical_bayes_priors(priors_file, autopsy)
    assert first["games_graded"] == 1
    assert first["total_snaps_graded"] == 6
    assert first["graded_event_ids"] == ["401772999"]
    assert not first.get("idempotent_skip", False)

    # Repeat same event_id -> strictly idempotent
    second = update_multigrain_empirical_bayes_priors(priors_file, autopsy)
    assert second["games_graded"] == 1
    assert second["total_snaps_graded"] == 6
    assert second["idempotent_skip"] is True

    # Force huge extreme snap counts to verify strict [-0.08, +0.08] shrinkage ceiling
    extreme_autopsy: Dict[str, Any] = {
        "event_id": "401779999",
        "total_snaps_graded": 500,
        "by_team": {
            "DEN": {
                "snaps": 500,
                "pass_actual": 500.0,
                "pass_expected": 0.0,
                "explosive_actual": 500.0,
                "explosive_expected": 0.0,
                "disruption_actual": 0.0,
                "disruption_expected": 500.0,
                "fourth_down_attempts": 100,
                "fourth_down_go_actual": 100.0,
                "fourth_down_go_expected": 0.0,
                "brier_sum": 120.0,
            }
        },
    }
    third = update_multigrain_empirical_bayes_priors(priors_file, extreme_autopsy)
    assert third["games_graded"] == 2
    den_post = load_team_multigrain_posterior("DEN", priors_path=priors_file)
    for key in (
        "pass_rate_delta",
        "explosive_delta",
        "disruption_delta",
        "fourth_down_aggression_delta",
        "game_residual_shrinkage",
    ):
        assert -0.08 <= den_post[key] <= 0.08

    # Missing/unseen team returns clean zero defaults
    neutral = load_team_multigrain_posterior("NE", priors_path=priors_file)
    assert neutral["snaps_graded"] == 0
    assert neutral["pass_rate_delta"] == 0.0
    assert json.loads(priors_file.read_text(encoding="utf-8"))["games_graded"] == 2


def test_rule_106_ml_origin_veto_and_canonical_play_spine(tmp_path: Path) -> None:
    from intelligence.engine.canonical_unified_engine import evaluate_play_on_canonical_spine
    from intelligence.engine.unified_stack_orchestrator import evaluate_permanent_lessons_firewall

    fw = evaluate_permanent_lessons_firewall(
        market="SPREAD",
        lean="AWAY",
        american_odds=-110.0,
        ml_origin_against_candidate=True,
    )
    assert fw["blocked"] is True
    assert "RULE_106_ML_ORIGIN_CONFLICT_ON_SPREAD_VETO" in fw["vetoes"]

    priors_file = tmp_path / "data" / "calibration" / "multigrain_snap_play_game_priors_2026.json"
    autopsy = grade_completed_game_snaps_and_plays("401772999", _mock_espn_summary(), home_team="PIT", away_team="DEN")
    update_multigrain_empirical_bayes_priors(priors_file, autopsy)

    play_vetoed = evaluate_play_on_canonical_spine(
        {
            "game_id": "2026_12_ATL_MIN",
            "matchup": "ATL@MIN",
            "away_team": "ATL",
            "home_team": "MIN",
            "gameday": "2026-11-29",
            "week": 12,
            "market": "SPREAD",
            "selection": "ATL +7",
            "candidate_side": "AWAY",
            "side_american": -110.0,
            "opp_american": -110.0,
            "posted_home_spread": -7.0,
            "ml_home_american": -340.0,
            "ml_away_american": 270.0,
            "p_situational_raw": 0.59,
            "p_sit_low_90": 0.56,
            "p_sit_high_90": 0.62,
            "environment": "outdoor",
        },
        repo_root=tmp_path,
    )
    assert play_vetoed["approved"] is False
    assert "RULE_106_ML_ORIGIN_CONFLICT_ON_SPREAD_VETO" in play_vetoed["vetoes"]

    play_clean = evaluate_play_on_canonical_spine(
        {
            "game_id": "2026_12_DEN_PIT",
            "matchup": "DEN@PIT",
            "away_team": "DEN",
            "home_team": "PIT",
            "gameday": "2026-11-29",
            "week": 12,
            "market": "SPREAD",
            "selection": "PIT -3",
            "candidate_side": "HOME",
            "side_american": -110.0,
            "opp_american": -110.0,
            "posted_home_spread": -3.0,
            "ml_home_american": -165.0,
            "ml_away_american": 140.0,
            "p_situational_raw": 0.59,
            "p_sit_low_90": 0.565,
            "p_sit_high_90": 0.615,
            "environment": "outdoor",
            "env_base_rate": 0.50,
        },
        repo_root=tmp_path,
    )
    assert play_clean["approved"] is True
    assert play_clean["multigrain_team_posteriors"]["home"]["snaps_graded"] == 2
    assert play_clean["p_low_90"] < play_clean["p_mean"] < play_clean["p_high_90"]


def test_black_friday_window_inv15_and_post_window_cadence(tmp_path: Path) -> None:
    from scripts.ops.run_gameday_cadence_pipeline import build_gameday_cadence_schedule, run_post_window_autopsy_cadence
    from scripts.ops.run_post_window_settlement_and_autopsy import resolve_window_for_event
    from scripts.ops.run_pregame_consistency_gate import inv_15_multigrain_snap_play_game_learning_loop

    assert resolve_window_for_event({"date": "2026-11-27T20:00:00Z"}) == "black_friday"
    assert resolve_window_for_event({"date": "2026-11-27T01:15:00Z"}) == "tnf"
    assert resolve_window_for_event({"date": "2026-11-28T18:00:00Z"}) == "sat"

    sched = build_gameday_cadence_schedule(season=2026, week=12)
    assert all("post_window_trigger_utc" in w and "post_window_steps" in w for w in sched["windows"])
    post_dry = run_post_window_autopsy_cadence("sun_early", season=2026, week=12, dry_run=True)
    assert post_dry["status"] == "DRY_RUN_PLANNED"
    assert "run_post_window_settlement_and_autopsy.py" in " ".join(post_dry["steps"][0]["command"])

    # inv_15 blocks when priors missing or when scoreboard has ungraded final events
    missing = inv_15_multigrain_snap_play_game_learning_loop(tmp_path, 2026, 12)
    assert missing["passed"] is False and missing["blocking"] is True

    priors_file = tmp_path / "data" / "calibration" / "multigrain_snap_play_game_priors_2026.json"
    # Populate 60 snaps so min_snaps threshold clears
    sb_dir = tmp_path / "data" / "engine"
    sb_dir.mkdir(parents=True)
    (sb_dir / "espn_2026_week12_scoreboard.json").write_text(
        json.dumps({"events": [{"id": "401772999", "status": {"type": {"name": "STATUS_FINAL"}}}]}),
        encoding="utf-8",
    )
    large_autopsy = {
        "event_id": "401772999",
        "total_snaps_graded": 65,
        "by_team": {
            "DEN": {
                "snaps": 35,
                "pass_actual": 20.0,
                "pass_expected": 19.0,
                "explosive_actual": 4.0,
                "explosive_expected": 3.8,
                "disruption_actual": 4.0,
                "disruption_expected": 3.5,
                "fourth_down_attempts": 2,
                "fourth_down_go_actual": 1.0,
                "fourth_down_go_expected": 0.5,
                "brier_sum": 8.0,
            }
        },
    }
    update_multigrain_empirical_bayes_priors(priors_file, large_autopsy)
    passed_15 = inv_15_multigrain_snap_play_game_learning_loop(tmp_path, 2026, 12)
    assert passed_15["passed"] is True
    assert passed_15["details"]["ungraded_completed_events"] == []
