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
            "pass": 18,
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
            "pass": 12,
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
            {"week": 13, "counts": {"evaluated": 1, "publish": 0, "abstain": 0, "pass": 1}},
            weather_notes=["a" * 300],
        )
