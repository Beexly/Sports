"""Tests for generate_leaderboard_submission_packet.py (paywall safety, ASCII, hashes)."""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import generate_leaderboard_submission_packet as pkt  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
WEEK13_BLUEPRINTS = REPO_ROOT / "reports" / "game-blueprints" / "week13"
PLAYBOOK_PATH = REPO_ROOT / "docs" / "ops" / "THIRD_PARTY_LEADERBOARD_VERIFICATION_PLAYBOOK_2026-12-02.md"
BANNED_TERMS = (
    "Sinkhorn",
    "JEV",
    "Romano CQR",
    "10,000 worlds",
    "10-Layer",
    "Cholesky",
    "62-23-1",  # voided_nov_5_batch - never cite
    "31-11",
    "14-6",
    "GRIND PACE",
    "GROUND & CLOCK CONTROL",
)


def test_filter_free_showcase_picks_blocks_all_paid_and_pass_rows() -> None:
    candidates = [
        {"id": "p1", "game_id": "2026_13_KC_LA", "tier": "paid", "publish_allowed": True, "paywalled": True},
        {"id": "p2", "game_id": "2026_13_KC_LA", "tier": "pro", "publish_allowed": True},
        {"id": "p3", "game_id": "2026_13_KC_LA", "tier": "premium", "public_free_showcase": True, "publish_allowed": True},
        {"id": "p4", "game_id": "2026_13_KC_LA", "tier": "member", "publish_allowed": True},
        {"id": "p5", "game_id": "2026_13_KC_LA", "tier": "sniper", "publish_allowed": True},
        {"id": "p6", "game_id": "2026_13_DAL_SEA", "tier": "free", "publish_allowed": False, "paywalled": False},
        {"id": "p7", "game_id": "2026_13_DAL_SEA", "tier": "free", "publish_allowed": True, "paywalled": True},
        {
            "id": "free-ok",
            "game_id": "2026_13_HOU_PIT",
            "matchup": "HOU @ PIT",
            "market": "Game Total",
            "selection": "Under 43.5",
            "odds": "-110",
            "tier": "free",
            "publish_allowed": True,
            "paywalled": False,
        },
    ]
    eligible, blocked = pkt.filter_free_showcase_picks(candidates)
    assert [row["id"] for row in eligible] == ["free-ok"]
    assert len(blocked) == 7
    reasons = {row["id"]: row["reason"] for row in blocked}
    assert reasons["p1"] == "paywalled_flag_set"
    assert reasons["p2"] == "paid_or_non_free_tier"
    assert reasons["p3"] == "paid_or_non_free_tier"
    assert reasons["p6"] == "stage5_gate_not_cleared"
    assert reasons["p7"] == "paywalled_flag_set"


def test_real_week13_packet_generation_ascii_zero_leak_and_sha256(tmp_path: Path) -> None:
    out_dir = tmp_path / "out"
    dl_dir = tmp_path / "downloads"
    manifest = pkt.generate_packet(
        week=13,
        blueprints_dir=WEEK13_BLUEPRINTS,
        out_dir=out_dir,
        downloads_dir=dl_dir,
        playbook_path=PLAYBOOK_PATH,
    )

    assert manifest["schema"] == "gse_leaderboard_submission_packet_v1"
    assert manifest["baseline_status"] == "PRE_5STAGE_SEASON_BASELINE_HOLD_UNTIL_WED_INJURY_AND_ODDS_RUN"
    assert "README_START_HERE.txt" in manifest["artifacts"]
    assert manifest["games_count"] == 14
    assert manifest["free_showcase_eligible_count"] == 0
    assert manifest["paywall_leak_count"] == 0
    assert manifest["draft_only"] is True

    csv_path = out_dir / "prediction_tracker_week13.csv"
    with csv_path.open("r", encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 14
    assert rows[0]["lane"] == "SEALED_PREKICKOFF_MODEL_BOARD"
    for row in rows:
        away_pts = float(row["proj_away_pts"])
        home_pts = float(row["proj_home_pts"])
        total = float(row["proj_total"])
        spread = float(row["proj_home_spread"])
        assert 10.0 <= away_pts <= 45.0
        assert 10.0 <= home_pts <= 45.0
        assert 25.0 <= total <= 75.0
        assert total == round(away_pts + home_pts, 1)
        assert spread == round(-(home_pts - away_pts), 1)

    showcase = json.loads((out_dir / "free_showcase_social_week13.json").read_text(encoding="utf-8"))
    assert showcase["status"] == "HOLD_ZERO_FREE_SHOWCASE_PLAYS_NO_PAYWALL_LEAK"
    assert showcase["paywall_leak_count"] == 0
    assert showcase["eligible_count"] == 0

    for fname, meta in manifest["artifacts"].items():
        written = out_dir / fname
        copied = dl_dir / fname
        assert written.is_file()
        assert copied.is_file()
        assert hashlib.sha256(written.read_bytes()).hexdigest() == meta["sha256"]
        text = written.read_text(encoding="utf-8")
        assert all(ord(ch) < 128 for ch in text), f"Non-ASCII char found in {fname}"
        for term in BANNED_TERMS:
            assert term not in text, f"Banned term {term!r} found in {fname}"
