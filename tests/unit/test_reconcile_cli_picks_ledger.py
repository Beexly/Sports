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
            "patrick mahomes": {"qb_tds": 2.0, "rush_yds": 8.0},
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

    # Missing stat (no _appeared flag) must stay unresolved, whereas explicit 0.0 settles.
    partial_game = {
        "away": "KC",
        "home": "LAR",
        "away_score": 17,
        "home_score": 10,
        "total_points": 27,
        "players": {
            "patrick mahomes": {"qb_tds": 2.0},
            "rashee rice": {"rush_yds": 0.0},
        },
    }
    res_missing, val_missing = mod.grade_player_prop(
        "Patrick Mahomes", "UNDER", 10.5, "Rush Yds", partial_game
    )
    assert res_missing is None and val_missing is None
    res_zero, val_zero = mod.grade_player_prop(
        "Rashee Rice", "UNDER", 0.5, "Rush Yds", partial_game
    )
    assert res_zero == "WIN" and val_zero == 0.0


def test_market_classification_ignores_parenthetical_and_dedupe_is_structured() -> None:
    """Parenthetical alternate-pick notes must not override primary market family."""
    assert (
        mod.normalize_market_family(
            "Receiving Props",
            "Christian Watson OVER 4.5 receptions (alt rec yds 49.5)",
        )
        == "receptions"
    )
    assert (
        mod.normalize_market_family(
            "Receiving Props",
            "Emmett Johnson Rec Yds OVER 15.5 (or Rush+Rec OVER 42.5)",
        )
        == "rec_yds"
    )
    k1 = mod.make_dedupe_key(11, "MIA@BUF", "Ray Davis", "rush_yds", "UNDER 20.5 Ray Davis")
    k2 = mod.make_dedupe_key(11, "MIA@BUF", "Ray Davis", "rush_yds", "UNDER 20.5 UNDER 20.5")
    k_alt = mod.make_dedupe_key(11, "MIA@BUF", "Ray Davis", "rush_yds", "UNDER 19.5 Ray Davis")
    assert k1 == k2
    assert k1 != k_alt


def test_incomplete_sgp_rejected_and_official_scope_respected(tmp_path: Path) -> None:
    """Reject SGPs with unparsed legs and keep W12 supplemental props off official_staked."""
    card_dir = tmp_path / "docs" / "predictions" / "research" / "2026-11-29"
    card_dir.mkdir(parents=True)
    gl_hdr = "| Rank | Window | Matchup | Market | Play | Odds | Sim | Model | Fair | Edge |"
    gl_row = (
        "| 1 | EARLY | `KC@LAR` | SPREAD | **KC -1.5** | `-110` | `KC` | `0.55` | `0.50` "
        "| `+0.05` | **72/100** | `1.00u` | ok |"
    )
    pr_hdr = "| Rank | Window | Matchup | Fam | Player | Play | Odds | Sim | Cal | Fair | Edge |"
    pr_row = (
        "| 1 | EARLY | `KC@LAR` | `REC` | `Rashee Rice` | **OVER 42.5 rec_yds** | `-110` "
        "| `50` | `0.60` | `0.50` | `+0.10` | **70/100** | `0.50u` |"
    )
    sgp_hdr = "| Rank | Window | Matchup | Legs | JP | Fair | Odds | EV | Conf | Units |"
    sgp_row = (
        "| 1 | EARLY | `KC@LAR` | `Rashee Rice O 42.5 rec_yds` + unbackticked missing leg "
        "| `0.40` | `+150` | `+220` | `+0.2` | **65/100** | `0.15u` |"
    )
    (card_dir / "GARRETT-PERSONAL-WEEK12-CONFIDENCE-CARD-2026-11-29.md").write_text(
        "\n".join(
            [
                "## 1. Game Lines",
                f"{gl_hdr} Conf | Units | Note |",
                "|---:|---|---|---|---|---|---|---|---|---:|---|---|---|",
                gl_row,
                "## 2. Props",
                f"{pr_hdr} Conf | Units |",
                "|---:|---|---|---|---|---|---:|---:|---:|---:|---:|---|---|",
                pr_row,
                "## 3. SGPs",
                sgp_hdr,
                "|---:|---|---|---|---|---|---:|---:|---|---|",
                sgp_row,
                "## 5. End",
            ]
        ),
        encoding="utf-8",
    )
    espn = {
        "KC@LAR": {
            "away": "KC",
            "home": "LAR",
            "away_score": 24,
            "home_score": 17,
            "total_points": 41,
            "players": {"rashee rice": {"rec_yds": 60.0}},
        }
    }
    recs = mod.grade_week12_personal_card(tmp_path, espn)
    assert len(recs) == 2
    game_rec = next(r for r in recs if r.market_family == "spread")
    prop_rec = next(r for r in recs if r.market_family == "rec_yds")
    assert game_rec.is_official_staked is True
    assert prop_rec.is_official_staked is False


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
    """Validate committed unified CLI ledger is pure ASCII and holds deduplicated graded picks."""
    ledger_path = mod.DEFAULT_OUT
    assert ledger_path.exists()
    raw_bytes = ledger_path.read_bytes()
    raw_bytes.decode("ascii")
    payload = json.loads(raw_bytes.decode("ascii"))
    assert payload["schema"] == "gse-cli-unified-graded-ledger-v1"
    # Structured deduplication removed 372 double-counted W11 rows from the earlier 1,104 raw union.
    assert payload["all_cli_graded"]["total"] >= 700
    assert payload["all_cli_graded"]["total"] == len(payload["records"])
    assert payload["newly_graded_w12_sun_and_w13_tnf"]["count"] == 45
    assert "KC Chiefs -1.5" in " ".join(
        str(p.get("selection", ""))
        for p in payload["newly_graded_w12_sun_and_w13_tnf"]["plays"]
    )


def test_make_dedupe_key_preserves_distinct_parlays_sharing_anchor() -> None:
    """Two parlays sharing an over/under anchor leg must not collapse into one dedupe key."""
    k1 = mod.make_dedupe_key(
        12,
        "IND@KC",
        "IND@KC",
        "parlay_sgp",
        "Alt Total Under 52.5 (-295) + Jonathan Taylor 60+ Rush Yds (-165)",
    )
    k2 = mod.make_dedupe_key(
        12,
        "IND@KC",
        "IND@KC",
        "parlay_sgp",
        "Alt Total Under 52.5 (-295) + Patrick Mahomes 225+ Pass Yds (-140)",
    )
    assert k1 != k2
