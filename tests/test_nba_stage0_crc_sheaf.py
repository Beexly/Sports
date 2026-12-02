"""Comprehensive unit tests for NBA Stage-0 Roster, CRC Sheaf Integrity, and Lineup Gate."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import types

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.nba.nba_stage0_roster_and_lineup_gate import (  # noqa: E402
    Stage0NbaRosterContaminationError,
    assert_nba_t30m_starting5_and_allowlist,
    assert_zero_nba_roster_contamination,
    build_and_write_stage0_truth,
    detect_nba_book_pulled_stars,
    guard_nba_questionable_returners,
    normalize_nba_team,
    normalize_player_name,
    run_nba_crc_sheaf_audit,
    run_nba_temporal_sheaf_audit,
    status_to_stalk,
)


def test_stalk_encoding_exact_values() -> None:
    assert status_to_stalk("OUT") == (0.0, 0.0)
    assert status_to_stalk("G-League - On Assignment") == (0.0, 0.0)
    assert status_to_stalk("Two-Way") == (0.0, 0.0)
    assert status_to_stalk("DOUBTFUL") == (0.25, 0.25)
    assert status_to_stalk("QUESTIONABLE") == (0.50, 0.65)
    assert status_to_stalk("PROBABLE") == (0.85, 0.90)
    assert status_to_stalk("ACTIVE") == (1.0, 1.0)


def test_crc_sheaf_self_consistent_wrong_vs_ledger_priority_100() -> None:
    """ESPN+PP+UD all say Active [1.0, 1.0] while Official NBA PDF says OUT [0.0, 0.0]."""
    tables = {
        "nba_official_injury_pdf": [
            {"entity_id": "nikola jokic", "availability_score": 0.0, "starter_role_score": 0.0},
            {"entity_id": "jamal murray", "availability_score": 1.0, "starter_role_score": 1.0},
        ],
        "espn_injuries": [
            {"entity_id": "nikola jokic", "availability_score": 1.0, "starter_role_score": 1.0},
            {"entity_id": "jamal murray", "availability_score": 1.0, "starter_role_score": 1.0},
        ],
        "prizepicks_board": [
            {"entity_id": "nikola jokic", "availability_score": 1.0, "starter_role_score": 1.0},
            {"entity_id": "jamal murray", "availability_score": 1.0, "starter_role_score": 1.0},
        ],
        "underdog_board": [
            {"entity_id": "nikola jokic", "availability_score": 1.0, "starter_role_score": 1.0},
            {"entity_id": "jamal murray", "availability_score": 1.0, "starter_role_score": 1.0},
        ],
    }
    audit = run_nba_crc_sheaf_audit(tables=tables)
    assert audit["summary"]["n_fraud_flagged"] == 1
    assert audit["summary"]["n_clean"] == 1

    jokic = audit["by_entity"]["nikola jokic"]
    assert jokic["relative"] == "self_consistent_wrong_vs_ledger"
    assert jokic["priority"] == 100
    assert audit["fraud_candidates"][0]["entity_id"] == "nikola jokic"

    murray = audit["by_entity"]["jamal murray"]
    assert murray["relative"] == "aligned_with_reference"
    assert murray["priority"] == 0


def test_crc_sheaf_from_raw_feeds_and_inconsistent_priority_40() -> None:
    official = {
        "status": "ok",
        "records": [
            {"player_name": "Star A", "team": "LAL", "status": "OUT", "reason": "Knee"},
            {"player_name": "Star B", "team": "LAL", "status": "OUT", "reason": "Ankle"},
        ],
    }
    espn = [
        {"name": "Star A", "team": "LAL", "status": "Active"},
        {"name": "Star B", "team": "LAL", "status": "Questionable"},
    ]
    pp = [
        {"player_name": "Star A", "team": "LAL"},
        {"player_name": "Star B", "team": "LAL"},
    ]
    ud = [
        {"player_name": "Star A", "team": "LAL"},
        {"player_name": "Star B", "team": "LAL"},
    ]

    audit = run_nba_crc_sheaf_audit(
        official_injury_report=official,
        espn_injuries=espn,
        prizepicks_lines=pp,
        underdog_lines=ud,
    )
    star_a = audit["by_entity"]["star a"]
    star_b = audit["by_entity"]["star b"]
    assert star_a["relative"] == "self_consistent_wrong_vs_ledger"
    assert star_a["priority"] == 100
    assert star_b["relative"] == "inconsistent_and_mismatched"
    assert star_b["priority"] == 40


def test_temporal_sheaf_audit_wrapper() -> None:
    from crc import EdgeMap  # type: ignore[import-not-found]

    windows = [
        {
            "label": "t_minus_120m",
            "nodes": ["espn", "pp", "ud"],
            "maps": [
                EdgeMap("espn", "pp", "same", 0.0),
                EdgeMap("pp", "ud", "same", 0.0),
            ],
            "feats": {
                "espn": np.array([1.0, 1.0]),
                "pp": np.array([1.0, 1.0]),
                "ud": np.array([1.0, 1.0]),
            },
            "reference": {
                "espn": np.array([1.0, 1.0]),
                "pp": np.array([1.0, 1.0]),
                "ud": np.array([1.0, 1.0]),
            },
        },
        {
            "label": "t_minus_45m",
            "nodes": ["espn", "pp", "ud"],
            "maps": [
                EdgeMap("espn", "pp", "same", 0.0),
                EdgeMap("pp", "ud", "same", 0.0),
            ],
            "feats": {
                "espn": np.array([1.0, 1.0]),
                "pp": np.array([1.0, 1.0]),
                "ud": np.array([1.0, 1.0]),
            },
            "reference": {
                "espn": np.array([0.0, 0.0]),
                "pp": np.array([0.0, 0.0]),
                "ud": np.array([0.0, 0.0]),
            },
        },
    ]
    res = run_nba_temporal_sheaf_audit(windows)
    assert res["mode"] == "temporal_relative"
    assert res["first_fraud_window"] == 1


def test_detect_nba_book_pulled_stars() -> None:
    expected_starters = {
        "BOS": [
            {"name": "Jayson Tatum", "position": "PF", "usage_rank": 1, "is_starter": True},
            {"name": "Jaylen Brown", "position": "SG", "usage_rank": 2, "is_starter": True},
            {"name": "Derrick White", "position": "PG", "usage_rank": 3, "is_starter": True},
            {"name": "Jrue Holiday", "position": "PG", "usage_rank": 4, "is_starter": True},
        ],
        "DET": [
            {"name": "Cade Cunningham", "position": "PG", "usage_rank": 1, "is_starter": True},
        ],
    }
    pp_lines = [
        {"player_name": "Jaylen Brown", "team": "BOS"},
        {"player_name": "Derrick White", "team": "BOS"},
        {"player_name": "Cade Cunningham", "team": "DET"},
    ]
    ud_lines = [
        {"player_name": "Jrue Holiday", "team": "BOS"},
    ]
    flagged = detect_nba_book_pulled_stars(
        expected_starters,
        prizepicks_lines=pp_lines,
        underdog_lines=ud_lines,
        min_team_props=3,
    )
    assert len(flagged) == 1
    assert flagged[0]["normalized_name"] == "jayson tatum"
    assert flagged[0]["team"] == "BOS"
    assert flagged[0]["status"] == "BOOK_PULLED_LIKELY_OUT"
    assert flagged[0]["team_board_prop_count"] == 3


def test_guard_nba_questionable_returners_preserves_zero_game_star() -> None:
    excluded = [
        {
            "name": "Kawhi Leonard",
            "team": "LAC",
            "prior_games": 0,
            "reason": "Auto-excluded: 0 prior games played this season",
        },
        {
            "name": "Bench GLeague",
            "team": "LAC",
            "status": "G-League - On Assignment",
            "reason": "G-League assignment",
        },
        {
            "name": "Injured Center",
            "team": "LAC",
            "prior_games": 0,
            "reason": "0 recent appearances; knee surgery",
        },
    ]
    live_statuses = [
        {"name": "Kawhi Leonard", "team": "LAC", "status": "Questionable"},
        {"name": "Bench GLeague", "team": "LAC", "status": "G-League - On Assignment"},
        {"name": "Injured Center", "team": "LAC", "status": "OUT"},
    ]
    kept, restored = guard_nba_questionable_returners(excluded, live_statuses)
    restored_names = [r["normalized_name"] for r in restored]
    kept_names = [normalize_player_name(k["name"]) for k in kept]

    assert restored_names == ["kawhi leonard"]
    assert restored[0]["restored_live_status"] == "QUESTIONABLE"
    assert "bench gleague" in kept_names
    assert "injured center" in kept_names


def test_contamination_blocks_out_doubtful_gleague_twoway_and_book_pulled() -> None:
    truth = {
        "scratched_players": ["joel embiid", "two way rookie", "gleague wing"],
        "doubtful_players": ["tyrese maxey"],
        "book_pulled_stars": [{"name": "Paul George", "team": "PHI", "status": "BOOK_PULLED_LIKELY_OUT"}],
        "team_allowlists": {"PHI": ["caleb martin", "andre drummond"]},
    }

    # Clean payload passes
    clean_card = {
        "picks": [
            {"player_name": "Caleb Martin", "team": "PHI", "status": "ACTIVE"},
        ]
    }
    assert assert_zero_nba_roster_contamination(clean_card, truth)["passed"] is True

    # Truth dict itself passes (audit containers skipped)
    assert assert_zero_nba_roster_contamination(truth, truth)["passed"] is True

    # OUT player fails closed
    with pytest.raises(Stage0NbaRosterContaminationError):
        assert_zero_nba_roster_contamination(
            {"picks": [{"player_name": "Joel Embiid", "team": "PHI"}]},
            truth,
        )

    # DOUBTFUL player fails closed
    with pytest.raises(Stage0NbaRosterContaminationError):
        assert_zero_nba_roster_contamination(
            {"picks": [{"player_name": "Tyrese Maxey", "team": "PHI"}]},
            truth,
        )

    # BOOK_PULLED_LIKELY_OUT player fails closed
    with pytest.raises(Stage0NbaRosterContaminationError):
        assert_zero_nba_roster_contamination(
            {"picks": [{"player_name": "Paul George", "team": "PHI"}]},
            truth,
        )

    # Row with explicit G-League / Two-Way status fails closed even without truth
    with pytest.raises(Stage0NbaRosterContaminationError):
        assert_zero_nba_roster_contamination(
            {"picks": [{"player_name": "Random Prospect", "team": "PHI", "status": "Two-Way"}]}
        )
    with pytest.raises(Stage0NbaRosterContaminationError):
        assert_zero_nba_roster_contamination(
            {"picks": [{"player_name": "Random Wing", "team": "PHI", "status": "G-League"}]}
        )


def test_t30m_starting5_gate_enforced_and_contradiction_blocked() -> None:
    truth = {
        "scratched_players": ["anthony davis"],
        "doubtful_players": [],
        "book_pulled_stars": [],
        "confirmed_starters_by_game": {
            "401700001": {
                "teams": {
                    "LAL": {
                        "starters": [
                            "dangelo russell",
                            "austin reaves",
                            "rui hachimura",
                            "lebron james",
                            "jaxson hayes",
                        ]
                    }
                }
            }
        },
        "team_allowlists": {
            "LAL": [
                "dangelo russell",
                "austin reaves",
                "rui hachimura",
                "lebron james",
                "jaxson hayes",
            ]
        },
    }

    # Valid T-15m payload passes
    receipt = assert_nba_t30m_starting5_and_allowlist(
        {
            "picks": [{"player_name": "LeBron James", "team": "LAL"}],
            "projected_starters": {
                "LAL": [
                    "D'Angelo Russell",
                    "Austin Reaves",
                    "Rui Hachimura",
                    "LeBron James",
                    "Jaxson Hayes",
                ]
            },
        },
        truth,
        game_id="401700001",
        team="LAL",
        minutes_to_tipoff=15.0,
    )
    assert receipt["passed"] is True
    assert receipt["t30m_enforced"] is True

    # Contradicted projected starter at T-15m fails closed
    with pytest.raises(Stage0NbaRosterContaminationError):
        assert_nba_t30m_starting5_and_allowlist(
            {
                "projected_starters": {
                    "LAL": [
                        "D'Angelo Russell",
                        "Austin Reaves",
                        "Rui Hachimura",
                        "LeBron James",
                        "Gabe Vincent",
                    ]
                }
            },
            truth,
            game_id="401700001",
            team="LAL",
            minutes_to_tipoff=15.0,
        )

    # Incomplete starters (<5) at T-10m fails closed
    incomplete_truth = {
        "scratched_players": [],
        "confirmed_starters_by_game": {
            "401700002": {"teams": {"BOS": {"starters": ["jayson tatum", "jaylen brown"]}}}
        },
    }
    with pytest.raises(Stage0NbaRosterContaminationError):
        assert_nba_t30m_starting5_and_allowlist(
            {"picks": []},
            incomplete_truth,
            game_id="401700002",
            team="BOS",
            minutes_to_tipoff=10.0,
        )


def test_build_and_write_stage0_truth_and_live_feeds_wrapper(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify full truth generation, JSON artifact output, ASCII purity, and live-feed wrapper."""
    fake_mod = types.ModuleType("intelligence.nba.nba_live_feeds")
    fake_mod.normalize_nba_team = lambda s: {"GS": "GSW", "NO": "NOP"}.get(s.upper(), s.upper())
    fake_mod.normalize_player_name = lambda s: " ".join(s.lower().replace(".", "").split())
    fake_mod.fetch_official_nba_injury_report = lambda use_cache=True: {
        "status": "ok",
        "records": [
            {"player_name": "Stephen Curry", "team": "GS", "status": "OUT", "reason": "Ankle"},
            {"player_name": "Zion Williamson", "team": "NO", "status": "Doubtful", "reason": "Hamstring"},
            {"player_name": "Kawhi Leonard", "team": "LAC", "status": "Questionable", "reason": "Knee"},
        ],
    }
    fake_mod.fetch_espn_scoreboard = lambda date_yyyymmdd=None, use_cache=True: {
        "events": [
            {
                "id": "401800001",
                "date": "2026-12-03T01:00:00Z",
                "shortName": "GSW @ NOP",
                "status": {"type": {"state": "pre"}},
                "competitions": [
                    {
                        "date": "2026-12-03T01:00:00Z",
                        "competitors": [
                            {"homeAway": "away", "team": {"abbreviation": "GS"}},
                            {"homeAway": "home", "team": {"abbreviation": "NO"}},
                        ],
                    }
                ],
            }
        ]
    }
    fake_mod.fetch_espn_injuries = lambda use_cache=True: [
        {"name": "Stephen Curry", "team": "GSW", "status": "Active"},
        {"name": "Kawhi Leonard", "team": "LAC", "status": "Questionable"},
    ]
    fake_mod.fetch_espn_game_summary = lambda event_id, use_cache=True: {
        "id": event_id,
        "boxscore": {
            "players": [
                {
                    "team": {"abbreviation": "GSW"},
                    "statistics": [
                        {
                            "athletes": [
                                {"athlete": {"displayName": "Brandin Podziemski"}, "starter": True},
                                {"athlete": {"displayName": "Buddy Hield"}, "starter": True},
                                {"athlete": {"displayName": "Andrew Wiggins"}, "starter": True},
                                {"athlete": {"displayName": "Draymond Green"}, "starter": True},
                                {"athlete": {"displayName": "Trayce Jackson-Davis"}, "starter": True},
                            ]
                        }
                    ],
                },
                {
                    "team": {"abbreviation": "NOP"},
                    "statistics": [
                        {
                            "athletes": [
                                {"athlete": {"displayName": "Dejounte Murray"}, "starter": True},
                                {"athlete": {"displayName": "CJ McCollum"}, "starter": True},
                                {"athlete": {"displayName": "Brandon Ingram"}, "starter": True},
                                {"athlete": {"displayName": "Herb Jones"}, "starter": True},
                                {"athlete": {"displayName": "Yves Missi"}, "starter": True},
                            ]
                        }
                    ],
                },
            ]
        },
    }
    fake_mod.fetch_prizepicks_nba = lambda use_cache=True: [
        {"player_name": "Stephen Curry", "team": "GSW"},
        {"player_name": "Brandin Podziemski", "team": "GSW"},
        {"player_name": "Andrew Wiggins", "team": "GSW"},
        {"player_name": "Draymond Green", "team": "GSW"},
    ]
    fake_mod.fetch_underdog_nba = lambda use_cache=True: [
        {"player_name": "Stephen Curry", "team": "GSW"},
        {"player_name": "Buddy Hield", "team": "GSW"},
    ]

    monkeypatch.setitem(sys.modules, "intelligence.nba.nba_live_feeds", fake_mod)
    assert normalize_nba_team("GS") == "GSW"
    assert normalize_player_name("C.J. McCollum") == "cj mccollum"

    truth = build_and_write_stage0_truth(
        slate_date="2026-12-02",
        output_dir=tmp_path,
        write_files=True,
    )

    assert "stephen curry" in truth["scratched_players"]
    assert "zion williamson" in truth["doubtful_players"]
    assert any(r["normalized_name"] == "kawhi leonard" for r in truth["questionable_returners"])
    assert any(r["normalized_name"] == "trayce jackson davis" for r in truth["book_pulled_stars"])

    # Curry was flagged as self_consistent_wrong_vs_ledger (ESPN+PP+UD Active vs Official PDF OUT)
    fraud_ids = [f["entity_id"] for f in truth["sheaf_audit"]["fraud_candidates"]]
    assert "stephen curry" in fraud_ids

    # Scratched / doubtful / book-pulled players have zero overlap with team allowlists
    gsw_allow = set(truth["team_allowlists"]["GSW"])
    assert "stephen curry" not in gsw_allow
    assert "trayce jackson davis" not in gsw_allow
    assert "brandin podziemski" in gsw_allow

    dated = tmp_path / "stage0_truth_2026-12-02.json"
    latest = tmp_path / "stage0_truth_latest.json"
    assert dated.is_file()
    assert latest.is_file()
    assert all(b < 128 for b in dated.read_bytes())
    assert all(b < 128 for b in latest.read_bytes())

    loaded = json.loads(latest.read_text(encoding="ascii"))
    for key in (
        "scratched_players",
        "doubtful_players",
        "questionable_returners",
        "book_pulled_stars",
        "sheaf_audit",
        "confirmed_starters_by_game",
        "team_allowlists",
        "generated_at_utc",
    ):
        assert key in loaded


def test_off_slate_team_not_falsely_marked_active_on_official_pdf() -> None:
    official = {
        "report_url": "https://official.nba.com/example.pdf",
        "records": [
            {"player": "Caleb Martin", "norm_team": "PHI", "status": "Doubtful", "reason": "Back"},
        ],
        "not_yet_submitted": [],
    }
    espn = [
        {"player": "Caleb Martin", "norm_team": "PHI", "status": "DAY-TO-DAY"},
        {"player": "Off Slate Star", "norm_team": "GSW", "status": "OUT"},
    ]
    audit = run_nba_crc_sheaf_audit(
        official_injury_report=official,
        espn_injuries=espn,
        prizepicks_lines=[{"player": "Caleb Martin", "team": "PHI", "status": "pre_game"}],
        underdog_lines=[],
        slate_teams=["PHI", "DEN"],
    )
    assert audit["by_entity"]["caleb martin"]["relative"] == "inconsistent_and_mismatched"
    assert audit["by_entity"]["caleb martin"]["priority"] == 40
    assert audit["by_entity"]["off slate star"]["relative"] == "no_sot_available"


def test_live_stage0_truth_latest_artifact_schema_and_ascii() -> None:
    latest_path = REPO_ROOT / "data" / "nba" / "stage0_truth_latest.json"
    assert latest_path.is_file(), "Run nba_stage0_roster_and_lineup_gate.py to generate live stage0_truth_latest.json"
    raw_bytes = latest_path.read_bytes()
    assert all(b < 128 for b in raw_bytes), "stage0_truth_latest.json must be pure 7-bit ASCII"

    truth = json.loads(raw_bytes.decode("ascii"))
    for key in (
        "schema",
        "slate_date",
        "generated_at_utc",
        "scratched_players",
        "doubtful_players",
        "questionable_returners",
        "book_pulled_stars",
        "sheaf_audit",
        "confirmed_starters_by_game",
        "team_allowlists",
        "feed_status",
        "stage0_receipt_sha256",
    ):
        assert key in truth

    # Verify zero intersection between blocked sets and team allowlists
    blocked = (
        set(truth["scratched_players"])
        | set(truth["doubtful_players"])
        | set(truth.get("book_pulled_star_names") or [])
    )
    for tm, allow in (truth.get("team_allowlists") or {}).items():
        overlap = blocked & set(allow)
        assert not overlap, f"Contamination overlap on {tm}: {overlap}"

    assert assert_zero_nba_roster_contamination(truth, truth)["passed"] is True

