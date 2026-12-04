"""Unit tests for scripts/ops/build_matchup_hubs.py and generated snapshot."""

from __future__ import annotations

import json
import re

import pytest
from scripts.ops.build_matchup_hubs import (
    REPO_ROOT,
    build_matchup_slug,
    compute_betting_trends,
    compute_h2h,
    compute_starter_fingerprint,
    verify_editorial_entities,
)


def _sample_stage0() -> dict:
    return {
        "confirmed_qb1": {
            "BUF": "Josh Allen",
            "NE": "Tommy DeVito",
            "WAS": "Jayden Daniels",
            "TEN": "Cam Ward",
        },
        "excluded_players": [
            {"name": "Drake Maye", "team": "NE", "position": "QB", "status": "Out"},
            {"name": "Stefon Diggs", "team": "WAS", "position": "WR", "status": "IR"},
        ],
        "traded_players": [
            {"name": "Greg Dortch", "from": "ARI", "to": "BUF", "position": "WR"},
        ],
    }


def test_build_matchup_slug_format() -> None:
    assert (
        build_matchup_slug("Carolina Panthers", "Minnesota Vikings")
        == "carolina-panthers-vs-minnesota-vikings"
    )
    assert (
        build_matchup_slug("Buffalo Bills", "New England Patriots")
        == "buffalo-bills-vs-new-england-patriots"
    )


def test_entity_verifier_blocks_excluded_and_traded_players() -> None:
    stage0 = _sample_stage0()

    # Passes with confirmed active starters
    verify_editorial_entities(
        ["Josh Allen leads Buffalo against Tommy DeVito and New England."],
        "BUF",
        "NE",
        stage0,
    )

    # Fails if excluded NE QB Drake Maye is named as active starter
    with pytest.raises(ValueError, match="blocked_entity:drake maye"):
        verify_editorial_entities(
            ["Drake Maye starts for New England against Josh Allen."],
            "BUF",
            "NE",
            stage0,
        )

    # Fails if excluded WAS WR Stefon Diggs appears
    with pytest.raises(ValueError, match="blocked_entity:stefon diggs"):
        verify_editorial_entities(
            ["Jayden Daniels targets Stefon Diggs downfield."],
            "WAS",
            "TEN",
            stage0,
        )

    # Fails if traded former QB appears for former team
    with pytest.raises(ValueError, match="blocked_entity:sam darnold"):
        verify_editorial_entities(
            ["Sam Darnold takes snaps for Minnesota."],
            "CAR",
            "MIN",
            stage0,
        )


def test_entity_verifier_blocks_banned_copy_and_streaks() -> None:
    stage0 = _sample_stage0()
    with pytest.raises(ValueError, match="banned_phrase:ai writeup"):
        verify_editorial_entities(["AI Writeup for BUF vs NE"], "BUF", "NE", stage0)

    with pytest.raises(ValueError, match="banned_streak_claim"):
        verify_editorial_entities(["Buffalo hit 6 of last 7 spreads."], "BUF", "NE", stage0)

    with pytest.raises(ValueError, match="banned_word:lock"):
        verify_editorial_entities(["This spread is a lock."], "BUF", "NE", stage0)


def test_h2h_omits_zero_percent_draws_unless_ties_gt_zero() -> None:
    games_no_ties = [
        {
            "game_id": "2025_01_BUF_NE",
            "season": 2025,
            "week": 1,
            "gameday": "2025-09-07",
            "away_team": "BUF",
            "home_team": "NE",
            "away_score": 27,
            "home_score": 17,
            "spread_line": -3.5,
            "total_line": 44.5,
        },
        {
            "game_id": "2024_14_NE_BUF",
            "season": 2024,
            "week": 14,
            "gameday": "2024-12-08",
            "away_team": "NE",
            "home_team": "BUF",
            "away_score": 14,
            "home_score": 31,
            "spread_line": 6.5,
            "total_line": 45.5,
        },
    ]
    res = compute_h2h(games_no_ties, "BUF", "NE")
    assert res["ties"] == 0
    assert "tieSharePct" not in res
    assert res["awayWins"] == 2
    assert res["homeWins"] == 0

    games_with_tie = [
        *games_no_ties,
        {
            "game_id": "2023_05_BUF_NE",
            "season": 2023,
            "week": 5,
            "gameday": "2023-10-08",
            "away_team": "BUF",
            "home_team": "NE",
            "away_score": 20,
            "home_score": 20,
            "spread_line": -4.0,
            "total_line": 42.5,
        },
    ]
    res_tie = compute_h2h(games_with_tie, "BUF", "NE")
    assert res_tie["ties"] == 1
    assert res_tie["tieSharePct"] == 33.3


def test_betting_trends_formatting_and_thresholds() -> None:
    games = [
        {
            "game_id": f"2026_{w:02d}_CAR_MIN",
            "season": 2026,
            "week": w,
            "gameday": f"2026-10-{w:02d}",
            "away_team": "CAR",
            "home_team": "MIN",
            "away_score": 28,
            "home_score": 17,
            "spread_line": 3.5,
            "total_line": 42.5,
        }
        for w in range(1, 7)
    ]
    categories = compute_betting_trends(games, "CAR", "MIN")
    assert len(categories) == 3
    all_items = [item for cat in categories for item in cat["items"]]
    assert len(all_items) > 0
    for item in all_items:
        assert item["ratePct"] >= 75.0
        assert item["isHot"] is (item["ratePct"] >= 85.0)
        assert not re.search(r"\b(?:hit|won|cash(?:ed)?)\s+\d+\s+of\s+", item["text"], re.I)


def test_starter_fingerprint_changes_when_qb_flips() -> None:
    fp1 = compute_starter_fingerprint("BUF", "NE", "Josh Allen", "Tommy DeVito", [], [])
    fp2 = compute_starter_fingerprint("BUF", "NE", "Josh Allen", "Drake Maye", [], [])
    assert len(fp1) == 64
    assert fp1 != fp2


def test_committed_matchup_hubs_snapshot_integrity() -> None:
    snap_path = REPO_ROOT / "apps" / "web" / "lib" / "matchups" / "matchup-hubs-snapshot.json"
    raw = snap_path.read_text(encoding="utf-8")
    # Pure 7-bit ASCII
    assert all(ord(ch) <= 127 for ch in raw)
    assert "0% draws" not in raw.lower()
    assert "ai writeup" not in raw.lower()
    assert "ai-generated" not in raw.lower()

    data = json.loads(raw)
    assert data["gamesCount"] == 14
    assert len(data["games"]) == 14
    slugs = [g["slug"] for g in data["games"]]
    assert len(set(slugs)) == 14
    assert "carolina-panthers-vs-minnesota-vikings" in slugs
    assert "buffalo-bills-vs-new-england-patriots" in slugs
    for g in data["games"]:
        assert re.fullmatch(r"[a-z0-9-]+-vs-[a-z0-9-]+", g["slug"])
        assert len(g["starterFingerprintSha256"]) == 64
        if g["h2h"]["ties"] == 0:
            assert "tieSharePct" not in g["h2h"]
