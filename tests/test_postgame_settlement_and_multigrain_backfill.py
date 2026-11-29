"""Non-mocked regression tests for Black Friday DEN@PIT settlement, W11 MNF CIN@WAS
multigrain posterior backfill (156 -> 157 games), and 2026-11-28 pure-ASCII artifacts.
"""

from __future__ import annotations

import json
import math
import shutil
import sys
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = REPO_ROOT / "src"
for _p in (REPO_ROOT, SRC_ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from gse_engine.ingestion.feed_guard import verify_feed_payload  # noqa: E402
from scripts.ops.run_post_window_settlement_and_autopsy import (  # noqa: E402
    _grade_local_pbp_game_snaps,
    _hydrate_unsettled_events_from_local_live_games,
    parse_game_scores_and_market,
    resolve_window_for_event,
    run_post_window_settlement_and_autopsy,
)


def _assert_finite_numbers(obj: Any, path: str = "root") -> None:
    if isinstance(obj, float):
        assert not (math.isnan(obj) or math.isinf(obj)), f"Non-finite float at {path}: {obj}"
    elif isinstance(obj, dict):
        for k, v in obj.items():
            _assert_finite_numbers(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for idx, v in enumerate(obj):
            _assert_finite_numbers(v, f"{path}[{idx}]")


def test_local_pbp_hydration_and_snap_grading_on_real_w11_mnf_cin_was(tmp_path: Path) -> None:
    """Directly exercise _hydrate_unsettled_events_from_local_live_games, _grade_local_pbp_game_snaps,
    and run_post_window_settlement_and_autopsy on real local W11 MNF 401873078 (CIN 20 @ WAS 22, 133 snaps).
    """
    sb_path = REPO_ROOT / "data" / "engine" / "espn_2026_week11_scoreboard.json"
    sb_doc = json.loads(sb_path.read_text(encoding="utf-8"))
    mnf_events = [
        ev for ev in (sb_doc.get("events") or []) if resolve_window_for_event(ev) == "mnf"
    ]
    assert len(mnf_events) == 1
    parsed_mnf = parse_game_scores_and_market(mnf_events[0])
    assert parsed_mnf["event_id"] == "401873078"
    assert parsed_mnf["away_team"] == "CIN"
    assert parsed_mnf["home_team"] == "WAS"
    # Frozen scoreboard snapshot had MNF in pre-kickoff state before hydration
    assert parsed_mnf["is_completed"] is False

    window_games = [dict(parsed_mnf)]
    hydrated_count = _hydrate_unsettled_events_from_local_live_games(
        window_games, repo_root=REPO_ROOT, season=2026, week=11
    )
    assert hydrated_count == 1
    assert window_games[0]["is_completed"] is True
    assert window_games[0]["away_score"] == 20
    assert window_games[0]["home_score"] == 22
    assert window_games[0]["status_name"] == "STATUS_FINAL"

    priors_live = json.loads(
        (REPO_ROOT / "data" / "calibration" / "multigrain_snap_play_game_priors_2026.json").read_text(
            encoding="utf-8"
        )
    )
    autopsy = _grade_local_pbp_game_snaps(
        "401873078",
        season=2026,
        week=11,
        away_team="CIN",
        home_team="WAS",
        team_priors=priors_live.get("teams"),
        repo_root=REPO_ROOT,
    )
    assert autopsy is not None
    assert autopsy["schema"] == "gse.multigrain_snap_autopsy.v1"
    assert autopsy["event_id"] == "401873078"
    assert autopsy["away_team"] == "CIN"
    assert autopsy["home_team"] == "WAS"
    assert autopsy["total_snaps_graded"] == 133
    assert autopsy["by_team"]["WAS"]["snaps"] == 71
    assert autopsy["by_team"]["CIN"]["snaps"] == 62
    assert 0.05 <= autopsy["snap_playcall_brier"] <= 0.30
    _assert_finite_numbers(autopsy)

    # End-to-end isolated repo run proving 156 -> 157 backfill via run_post_window_settlement_and_autopsy
    iso_repo = tmp_path / "repo"
    (iso_repo / "data" / "engine").mkdir(parents=True)
    (iso_repo / "data" / "calibration").mkdir(parents=True)
    (iso_repo / "data" / "nflverse" / "pbp" / "w11_w12_live").mkdir(parents=True)
    shutil.copy2(sb_path, iso_repo / "data" / "engine" / "espn_2026_week11_scoreboard.json")
    for pq_name in ("games.parquet", "play_by_play_2026.parquet"):
        src_pq = REPO_ROOT / "data" / "nflverse" / "pbp" / "w11_w12_live" / pq_name
        (iso_repo / "data" / "nflverse" / "pbp" / "w11_w12_live" / pq_name).symlink_to(src_pq)

    seed_priors = json.loads(json.dumps(priors_live))
    seed_priors["graded_event_ids"] = [
        eid for eid in seed_priors["graded_event_ids"] if eid != "401873078"
    ]
    seed_priors["games_graded"] = 156
    seed_priors["total_snaps_graded"] = 20985
    seed_priors["teams"]["CIN"]["games"] = 9
    seed_priors["teams"]["WAS"]["games"] = 9
    iso_priors_path = iso_repo / "data" / "calibration" / "multigrain_snap_play_game_priors_2026.json"
    iso_priors_path.write_text(json.dumps(seed_priors, indent=2), encoding="utf-8")

    iso_feed = iso_repo / "brain" / "feeds" / "2026-11-28" / "mnf_test_feed.jsonl"
    res = run_post_window_settlement_and_autopsy(
        season=2026,
        week=11,
        window="mnf",
        scoreboard_path=iso_repo / "data" / "engine" / "espn_2026_week11_scoreboard.json",
        output_feed_path=iso_feed,
        date_str="2026-11-28",
        repo_root=iso_repo,
        live_refresh=False,
        fetch_boxscore=False,
        sync_grading_corpus=False,
        sync_multigrain_priors=True,
        hydrate_from_live_pbp=True,
    )
    assert res["status"] == "PASS"
    assert res["completed_games_graded"] == 1
    assert res["multigrain_snap_learning"]["snaps_graded_in_run"] == 133
    assert res["multigrain_snap_learning"]["total_games_in_priors"] == 157

    updated_iso = json.loads(iso_priors_path.read_text(encoding="utf-8"))
    assert updated_iso["games_graded"] == 157
    assert "401873078" in updated_iso["graded_event_ids"]
    assert updated_iso["teams"]["CIN"]["games"] == 10
    assert updated_iso["teams"]["WAS"]["games"] == 10


def test_black_friday_den_pit_postgame_settlement_matches_espn_scoreboard() -> None:
    """Verify week12_den_pit_postgame_settlement_2026_11_27.json against ESPN 401873083 final."""
    settle_path = REPO_ROOT / "data" / "engine" / "week12_den_pit_postgame_settlement_2026_11_27.json"
    sb12_path = REPO_ROOT / "data" / "engine" / "espn_2026_week12_scoreboard.json"
    assert settle_path.is_file()
    raw_bytes = settle_path.read_bytes()
    assert all(b <= 127 for b in raw_bytes)

    doc = json.loads(raw_bytes.decode("utf-8"))
    _assert_finite_numbers(doc)
    assert doc["schema"] == "gse.postgame_settlement_and_autopsy.v1"
    assert doc["season"] == 2026
    assert doc["week"] == 12
    assert doc["event_id"] == "401873083"
    assert doc["matchup"] == "DEN @ PIT"

    sb12 = json.loads(sb12_path.read_text(encoding="utf-8"))
    ev_bf = next(ev for ev in sb12["events"] if str(ev.get("id")) == "401873083")
    parsed_bf = parse_game_scores_and_market(ev_bf)
    assert parsed_bf["is_completed"] is True
    assert doc["final_score"]["DEN"] == parsed_bf["away_score"] == 5
    assert doc["final_score"]["PIT"] == parsed_bf["home_score"] == 27
    assert doc["final_score"]["total"] == 32
    assert doc["final_score"]["margin_home"] == 22

    sniper = doc["graded_surfaces"]["merkle_sniper_card"]
    assert sniper["record"] == "1-0-0"
    assert sniper["risked_units"] == pytest.approx(0.5)
    assert sniper["net_units"] == pytest.approx(0.4132, abs=1e-4)
    assert len(sniper["plays"]) == 1
    play = sniper["plays"][0]
    assert play["pick_id"] == "w12_bf_2026_12_den_pit_total_under_37_5"
    assert play["selection"] == "Under 37.5"
    assert play["american_odds"] == -121
    assert play["recommended_kelly_units"] == pytest.approx(0.141)
    assert play["confidence"] == "72/100"
    assert play["actual_total"] == 32
    assert play["status"] == "WIN"
    assert play["profit_units"] == pytest.approx(0.4132, abs=1e-4)

    rollup = sniper["holiday_window_rollup"]
    assert rollup["thu_fri_merkle_sniper"]["record"] == "3-0-0"
    assert rollup["thu_fri_merkle_sniper"]["net_units"] == pytest.approx(1.3223, abs=1e-4)
    assert rollup["wed_fri_holiday_window_merkle_sniper"]["record"] == "3-1-0"
    assert rollup["wed_fri_holiday_window_merkle_sniper"]["net_units"] == pytest.approx(0.8223, abs=1e-4)

    singles = doc["graded_surfaces"]["official_tracked_singles"]
    assert singles["ranked_comparisons_screened"] == 55
    assert singles["qualified_singles_count"] == 0
    assert singles["plays"] == []

    spread_audit = doc["pregame_model_surfaces"]["coach_first_10k_dossier"]["spread_audit"]
    assert spread_audit["decision"] == "PASS"
    assert "Rule 103" in spread_audit["gate_reason"]


def test_multigrain_priors_157_games_and_pure_ascii_research_and_feed() -> None:
    """Verify live multigrain priors (157 games, CIN=10, WAS=10, 0 NaNs, bounded deltas)
    and pure 7-bit ASCII + schema validity on 2026-11-28 research doc and trainer feed.
    """
    priors_path = REPO_ROOT / "data" / "calibration" / "multigrain_snap_play_game_priors_2026.json"
    raw_priors = priors_path.read_bytes()
    assert all(b <= 127 for b in raw_priors)
    priors = json.loads(raw_priors.decode("utf-8"))
    _assert_finite_numbers(priors)

    assert priors["schema"] == "gse.multigrain_snap_play_game_priors.v1"
    assert priors["games_graded"] == 157
    assert priors["total_snaps_graded"] == 21118
    graded_ids = priors["graded_event_ids"]
    assert len(graded_ids) == 157 == len(set(graded_ids))
    assert "401873078" in graded_ids
    assert "401873083" in graded_ids

    teams = priors["teams"]
    assert len(teams) == 32
    assert teams["CIN"]["games"] == 10
    assert teams["CIN"]["snaps_graded"] == 648
    assert teams["WAS"]["games"] == 10
    assert teams["WAS"]["snaps_graded"] == 684
    for tm, row in teams.items():
        for k in (
            "pass_rate_delta",
            "explosive_delta",
            "disruption_delta",
            "fourth_down_aggression_delta",
            "game_residual_shrinkage",
        ):
            assert -0.08 <= float(row[k]) <= 0.08, f"{tm}.{k} out of bounds: {row[k]}"

    doc_path = (
        REPO_ROOT
        / "docs"
        / "predictions"
        / "research"
        / "2026-11-28"
        / "recent-picks-grading-root-causes-and-sunday-w12-lessons.md"
    )
    doc_bytes = doc_path.read_bytes()
    assert len(doc_bytes) > 5000
    assert all(b <= 127 for b in doc_bytes), "Research markdown must be pure 7-bit ASCII"
    doc_text = doc_bytes.decode("ascii")
    for token in (
        "IND 3 @ HOU 26",
        "152",
        "401873078",
        "GB 13 @ LAR 26",
        "CHI 39 @ DET 35",
        "PHI 39 @ DAL 38",
        "KC 10 @ BUF 13",
        "DEN 5 @ PIT 27",
        "w12_bf_2026_12_den_pit_total_under_37_5",
        "Rule 103",
        "file:///home/antigravity/Beexly/Sports/",
    ):
        assert token in doc_text, f"Missing required forensic provenance token: {token}"

    feed_path = (
        REPO_ROOT
        / "brain"
        / "feeds"
        / "2026-11-28"
        / "2026-11-28-w11-w12-holiday-picks-lessons-and-sunday-calibration.jsonl"
    )
    feed_bytes = feed_path.read_bytes()
    assert all(b <= 127 for b in feed_bytes), "Trainer feed JSONL must be pure 7-bit ASCII"
    lines = [ln for ln in feed_bytes.splitlines() if ln.strip()]
    assert len(lines) >= 6
    for idx, raw_ln in enumerate(lines):
        parsed_ln = json.loads(raw_ln.decode("ascii"))
        _assert_finite_numbers(parsed_ln, f"feed[{idx}]")
        verdict = verify_feed_payload(raw_ln, "json")
        assert verdict.ok, f"Feed line {idx} failed feed_guard: {verdict}"
