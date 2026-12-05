"""Unit tests for the automated CLI pick reconciler and live ESPN grader."""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
OPS_DIR = REPO_ROOT / "scripts" / "ops"
if str(OPS_DIR) not in sys.path:
    sys.path.insert(0, str(OPS_DIR))

import reconcile_cli_picks_ledger as mod  # noqa: E402


def test_parse_helpers_and_american_pnl() -> None:
    """Verify confidence normalization, float unit parsing, and American odds PnL."""
    assert mod.parse_confidence("72/100") == 72.0
    assert mod.parse_confidence("0.68") == 68.0
    assert mod.parse_confidence("85%") == 85.0
    assert mod.parse_confidence("") is None

    assert mod.parse_float("0.5u") == 0.5
    assert mod.parse_float("`1.25u`") == 1.25
    assert mod.parse_float(None, 0.25) == 0.25

    assert mod.american_pnl("WIN", 106, 0.75) == 0.795
    assert mod.american_pnl("WIN", -110, 1.0) == 0.9091
    assert mod.american_pnl("LOSS", 150, 0.5) == -0.5
    assert mod.american_pnl("PUSH", -110, 1.0) == 0.0


def test_grade_game_line_covers_spread_ml_total_and_chiefs_alias() -> None:
    """Grade W13 Chiefs -1.5, Chiefs ML, and game total against mock ESPN boxscore."""
    game = {
        "away": "KC",
        "home": "LAR",
        "away_score": 17,
        "home_score": 10,
        "total_points": 27,
        "players": {},
    }
    assert mod.grade_game_line("SPREAD", "Spread KC Chiefs -1.5", game) == "WIN"
    assert mod.grade_game_line("SPREAD", "KC -1.5", game) == "WIN"
    assert mod.grade_game_line("SPREAD", "LAR +1.5", game) == "LOSS"
    assert mod.grade_game_line("MONEYLINE", "Moneyline KC Chiefs", game) == "WIN"
    assert mod.grade_game_line("MONEYLINE", "LAR Rams ML", game) == "LOSS"
    assert mod.grade_game_line("TOTAL", "Under 47.5", game) == "WIN"
    assert mod.grade_game_line("TOTAL", "Over 27.0", game) == "PUSH"


def test_grade_player_prop_uses_normalized_names_and_stats() -> None:
    """Grade QB/WR/K/IDP player props deterministically against synthetic ESPN stats."""
    game = {
        "away": "KC",
        "home": "LAR",
        "away_score": 17,
        "home_score": 10,
        "total_points": 27,
        "players": {
            "patrick mahomes": {"pass_tds": 2.0, "rush_yds": 8.0},
            "rashee rice": {"rec_yds": 55.0},
            "justin tucker": {"kicking_pts": 5.0},
            "chamarri conner": {"tackles_solo": 2.0},
        },
    }
    res_tds, val_tds = mod.grade_player_prop("Patrick Mahomes", "OVER", 1.5, "Pass TDs", game)
    assert res_tds == "WIN" and val_tds == 2.0

    res_rush, _ = mod.grade_player_prop("Patrick Mahomes", "UNDER", 10.5, "Rush Yds", game)
    assert res_rush == "WIN"

    res_rice, _ = mod.grade_player_prop("Rashee Rice", "OVER", 42.5, "Rec Yds", game)
    assert res_rice == "WIN"

    res_kick, _ = mod.grade_player_prop("Justin Tucker", "OVER", 6.5, "Kicking Pts", game)
    assert res_kick == "LOSS"

    res_idp, _ = mod.grade_player_prop("Chamarri Conner", "UNDER", 2.5, "Solo Tackles", game)
    assert res_idp == "WIN"


def test_parse_week12_personal_card_and_summarize_tiers() -> None:
    """Parse Week 12 personal confidence card sections cleanly and summarize tiers."""
    card_path = (
        REPO_ROOT
        / "docs"
        / "predictions"
        / "research"
        / "2026-11-29"
        / "GARRETT-PERSONAL-WEEK12-CONFIDENCE-CARD-2026-11-29.md"
    )
    if card_path.exists():
        parsed = mod.parse_week12_personal_card_markdown(card_path.read_text(encoding="utf-8"))
        assert len(parsed["game_lines"]) == 6
        assert len(parsed["props"]) == 20
        assert len(parsed["sgps"]) == 5
        assert len(parsed["parlays"]) == 4

    sample_recs = [
        mod.GradedRecord(
            week=12,
            slate="S1",
            matchup="IND@KC",
            entity="IND",
            market_family="spread",
            selection="IND +1.5",
            odds=-110,
            confidence=72.0,
            units_staked=1.0,
            outcome="WIN",
            unit_pnl=0.9091,
            is_official_staked=True,
            source_file="synthetic",
        ),
        mod.GradedRecord(
            week=12,
            slate="S1",
            matchup="KC@LAR",
            entity="KC",
            market_family="moneyline",
            selection="KC ML",
            odds=-108,
            confidence=82.0,
            units_staked=1.0,
            outcome="LOSS",
            unit_pnl=-1.0,
            is_official_staked=True,
            source_file="synthetic",
        ),
    ]
    summary = mod.summarize_bucket_records(sample_recs)
    assert summary["total"] == 2
    assert summary["wins"] == 1
    assert summary["losses"] == 1
    assert summary["by_confidence_tier_10pt"]["70-79"]["hit_rate"] == 1.0
    assert summary["by_confidence_tier_10pt"]["80-89"]["hit_rate"] == 0.0
    assert summary["by_confidence_threshold"][">=70"]["decided"] == 2


def test_committed_unified_cli_ledger_is_ascii_and_complete() -> None:
    """Validate committed unified CLI ledger is pure ASCII and holds 1,100+ graded picks."""
    ledger_path = mod.DEFAULT_OUT
    assert ledger_path.exists()
    raw_bytes = ledger_path.read_bytes()
    raw_bytes.decode("ascii")
    payload = json.loads(raw_bytes.decode("ascii"))
    assert payload["schema"] == "gse-cli-unified-graded-ledger-v1"
    assert payload["all_cli_graded"]["total"] >= 1104
    assert payload["newly_graded_w12_sun_and_w13_tnf"]["count"] == 45
    assert "KC Chiefs -1.5" in " ".join(
        str(p.get("selection", ""))
        for p in payload["newly_graded_w12_sun_and_w13_tnf"]["plays"]
    )
