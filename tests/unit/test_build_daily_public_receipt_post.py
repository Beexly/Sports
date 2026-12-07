"""Unit tests for scripts/ops/build_daily_public_receipt_post.py."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[2]
_OPS_DIR = _REPO_ROOT / "scripts" / "ops"
for _p in (str(_OPS_DIR), str(_REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from build_daily_public_receipt_post import (  # noqa: E402
    build_daily_receipt_draft,
    lint_public_post_text,
)


def test_build_draft_for_zero_publish_pass_slate() -> None:
    slate = {
        "week": 13,
        "counts": {
            "evaluated": 21,
            "publish": 0,
            "abstain": 3,
            "pass": 18,  # nosec B105
            "total_markets_scanned": 3752,
        },
    }
    draft = build_daily_receipt_draft(slate, weather_notes=["Buf/Den winds watched pregame"])
    assert draft["mode"] == "draft_only"
    assert draft["publish_allowed"] is False
    assert draft["lint_passed"] is True
    assert len(draft["posts"]) == 3
    for post in draft["posts"]:
        assert post["text"].isascii()
        assert post["char_count"] <= 280
        assert lint_public_post_text(post["text"]) == []


def test_build_draft_for_live_publish_slate_never_leaks_selections() -> None:
    slate = {
        "week": 13,
        "counts": {
            "evaluated": 14,
            "publish": 2,
            "abstain": 0,
            "pass": 12,  # nosec B105
            "total_markets_scanned": 1950,
        },
        "main": [{"selection": "SECRET_PLAYER Over 64.5", "decision": "PLAY"}],
    }
    draft = build_daily_receipt_draft(
        slate,
        scanner_summary={
            "sports": {
                "NFL": {"pinnacle_props_count": 204, "matched_edges_count": 95},
                "NBA": {"pinnacle_props_count": 239, "matched_edges_count": 60},
            }
        },
    )
    joined = " ".join(p["text"] for p in draft["posts"])
    assert "SECRET_PLAYER" not in joined
    assert "64.5" not in joined
    assert "95" in joined
    assert draft["publish_allowed"] is False


def test_lint_rejects_banned_math_jargon() -> None:
    terms = (
        "Sinkhorn weight shift",
        "Full JEV snap tree",
        "10,000 worlds",
        "Romano CQR",
        "Cholesky",
    )
    for term in terms:
        violations = lint_public_post_text(f"Updated today with {term} analysis.")
        assert "BANNED_INTERNAL_MATH_JARGON" in violations


def test_lint_rejects_voided_records_pct_emdash_and_paywall_leaks() -> None:
    assert "VOIDED_LEGACY_RECORD_REFERENCE" in lint_public_post_text("Sitting on 62-23-1 run!")
    assert "VOIDED_LEGACY_RECORD_REFERENCE" in lint_public_post_text("Hot 31-11 streak")
    assert "VOIDED_LEGACY_RECORD_REFERENCE" in lint_public_post_text("16-5 record")
    assert "CONFIDENCE_AS_PERCENTAGE_BANNED" in lint_public_post_text("Confidence: 78% play")
    assert "NON_ASCII_CHARACTER_FOUND" in lint_public_post_text("Dash test \u2014 clean")
    assert "PAYWALL_PICK_OR_HYPE_LEAK" in lint_public_post_text("Play Over 64.5 rec yards")
    assert "PAYWALL_PICK_OR_HYPE_LEAK" in lint_public_post_text("Take KC ML -145")


def test_lint_rejects_oversized_post() -> None:
    too_long = "x" * 281
    violations = lint_public_post_text(too_long)
    assert any(v.startswith("EXCEEDS_280_CHARS") for v in violations)

    with pytest.raises(ValueError):
        build_daily_receipt_draft(
            {
                "week": 13,
                "counts": {"evaluated": 1, "publish": 0, "abstain": 0, "pass": 1},  # nosec B105
            },
            weather_notes=["a" * 300],
        )


def test_lint_blocks_spreads_odds_halves_directions_hype_units_records_and_pct() -> None:
    leaks = (
        "Bills -3.5 looks good",
        "Lions +7.5 spot",
        "Price is -110 right now",
        "Dog at +145 value",
        "Total sitting at 46.5 today",
        "Line o/u 44.5 is soft",
        "Bet o46.5 early",
        "Play u218 tonight",
        "Higher than 245 yards",
        "Less 4.5 catches",
        "Hammer this board now",
        "Tail our slate card",
        "Fade public side",
        "Already locked in",
        "Following sharp money",
        "Tracking smart money",
        "Top AI picks today",
        "Up +2.5u on TNF",
        "Risk 3 units here",
        "Hot 11-4 run",
        "Run of 9-2-1 lately",
    )
    for txt in leaks:
        assert "PAYWALL_PICK_OR_HYPE_LEAK" in lint_public_post_text(txt), txt

    assert "PERCENTAGE_BANNED" in lint_public_post_text("58.2% win rate")
    clean_date = "Slate log for 2026-12-06 covers five pregame checks cleanly."
    assert lint_public_post_text(clean_date) == []


def test_draft_post_two_uses_before_every_kickoff_without_lock_word() -> None:
    slate = {
        "week": 13,
        "counts": {
            "evaluated": 10,
            "publish": 0,
            "abstain": 2,
            "pass": 8,  # nosec B105
            "total_markets_scanned": 500,
        },
    }
    draft = build_daily_receipt_draft(slate)
    post_two = draft["posts"][1]["text"]
    assert "before every kickoff." in post_two
    assert "lock" not in post_two.lower()


def test_lint_blocks_short_ou_whole_spreads_and_permits_decimal_range_weather() -> None:
    for bad in ("o5.5 catches today", "Bills -3 looks crisp", "KC O 45 total"):
        assert "PAYWALL_PICK_OR_HYPE_LEAK" in lint_public_post_text(bad), bad

    draft = build_daily_receipt_draft(
        {
            "week": 13,
            "counts": {
                "evaluated": 12,
                "publish": 0,
                "abstain": 2,
                "pass": 10,  # nosec B105
                "total_markets_scanned": 1200,
            },
        },
        weather_notes=["20.5 mph winds at BUF", "20-25 mph gusts at PIT"],
    )
    assert draft["lint_passed"] is True
    assert "20.5 mph" in draft["posts"][1]["text"]
    assert "20-25 mph" in draft["posts"][1]["text"]
