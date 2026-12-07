"""Unit tests for salted Merkle v2 and Neon member sniper card publisher."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys

import pytest

from intelligence.verification.salted_merkle import (
    SALTED_MERKLE_SCHEMA_V2,
    build_public_salted_commitment,
    canonicalize_pick_payload,
    compute_merkle_root,
    compute_salted_leaf_hash,
    generate_leaf_salt_hex,
    verify_salted_merkle_commitment,
)
from scripts.ops.commit_sniper_slate_to_neon_and_r2 import (
    build_merkle_slate_commitment as build_v1_commitment,
)
from scripts.ops.publish_member_card_to_neon import (
    NEON_MEMBER_CARD_PACKET_ID,
    build_member_neon_packet,
    publish_member_card_to_neon,
)

REPO_ROOT = Path(__file__).resolve().parents[2]

GOLDEN_PLAYS = [
    {
        "pickId": "golden_pick_1",
        "gameId": "2026_13_DAL_SEA",
        "matchup": "DAL @ SEA",
        "market": "RUSH_YDS",
        "selection": "Javonte Williams UNDER 59.5",
        "line": 59.5,
        "american_odds": -110,
        "grade": "A+",
        "kickoff_utc": "2026-12-08T01:15Z",
    },
    {
        "pickId": "golden_pick_2",
        "gameId": "2026_13_BUF_NE",
        "matchup": "BUF @ NE",
        "market": "TOTAL",
        "selection": "Total OVER 44.5",
        "lockLine": 44.5,
        "lockPrice": 100,
        "grade": "STRONG_PLAY",
        "kickoffUtc": "2026-12-06T21:25Z",
    },
]
GOLDEN_SALTS = {
    "golden_pick_1": "0123456789abcdef0123456789abcdef",
    "golden_pick_2": "fedcba9876543210fedcba9876543210",
}
GOLDEN_LEAF_0 = "01238210c18db833805c6a48c3e85c6e26de0dd69b0c9db4659e06b31545a6a4"
GOLDEN_LEAF_1 = "4be13f7aecf6c3f7e575b6b1d57d70fb6f714cfa85a18877a9db83189b017d43"
GOLDEN_ROOT = "54deb8300909f5b8a95d1a9830c5413b079a2db59487d500feac67c4687d3c72"


def test_cross_language_golden_vector_salted_merkle_v2():
    c0 = canonicalize_pick_payload(GOLDEN_PLAYS[0])
    c1 = canonicalize_pick_payload(GOLDEN_PLAYS[1])
    assert c0 == "2026_13_DAL_SEA|RUSH_YDS|Javonte Williams UNDER 59.5|59.5|-110|A+|2026-12-08T01:15Z"
    assert c1 == "2026_13_BUF_NE|TOTAL|Total OVER 44.5|44.5|100|STRONG_PLAY|2026-12-06T21:25Z"

    assert compute_salted_leaf_hash("golden_pick_1", GOLDEN_SALTS["golden_pick_1"], c0) == GOLDEN_LEAF_0
    assert compute_salted_leaf_hash("golden_pick_2", GOLDEN_SALTS["golden_pick_2"], c1) == GOLDEN_LEAF_1
    assert compute_merkle_root([GOLDEN_LEAF_0, GOLDEN_LEAF_1]) == GOLDEN_ROOT

    commitment = build_public_salted_commitment(
        GOLDEN_PLAYS,
        GOLDEN_SALTS,
        frozen_at_utc="2026-12-06T16:51:09Z",
        slate_key="golden_slate",
    )
    assert commitment["schema"] == SALTED_MERKLE_SCHEMA_V2
    assert commitment["merkle_root"] == GOLDEN_ROOT
    assert verify_salted_merkle_commitment(commitment, GOLDEN_PLAYS, GOLDEN_SALTS)["valid"] is True

    # Public commitment MUST be completely free of selections, canonicalPayload, and salts.
    serialized = json.dumps(commitment)
    assert "Javonte Williams" not in serialized
    assert "Total OVER 44.5" not in serialized
    assert GOLDEN_SALTS["golden_pick_1"] not in serialized
    assert "canonicalPayload" not in serialized


def test_salted_merkle_rejects_short_salt_tampered_play_and_enforces_pre_kickoff():
    commitment = build_public_salted_commitment(
        GOLDEN_PLAYS,
        GOLDEN_SALTS,
        frozen_at_utc="2026-12-06T16:51:09Z",
        slate_key="golden_slate",
    )
    with pytest.raises(ValueError, match="32"):
        compute_salted_leaf_hash("golden_pick_1", "deadbeef", canonicalize_pick_payload(GOLDEN_PLAYS[0]))

    with pytest.raises(ValueError, match="Pre-kickoff violation"):
        build_public_salted_commitment(
            GOLDEN_PLAYS,
            GOLDEN_SALTS,
            frozen_at_utc="2026-12-07T00:00:00Z",
            slate_key="golden_slate",
        )

    tampered = [dict(GOLDEN_PLAYS[0], line=60.5), GOLDEN_PLAYS[1]]
    verdict = verify_salted_merkle_commitment(commitment, tampered, GOLDEN_SALTS)
    assert verdict["valid"] is False
    assert "LEAF_HASH_MISMATCH" in verdict["reason"]

    missing_salt = verify_salted_merkle_commitment(commitment, GOLDEN_PLAYS, {"golden_pick_1": GOLDEN_SALTS["golden_pick_1"]})
    assert missing_salt["valid"] is False
    assert "MISSING_SALT" in missing_salt["reason"]

    assert len(generate_leaf_salt_hex(16)) == 32


def test_salted_merkle_verifies_legacy_v1_receipt_backward_compatible():
    v1_plays = [
        {
            "pickId": "v1_pick_1",
            "gameId": "2026_13_CIN_CLE",
            "market": "1Q_TOTAL",
            "selection": "Total 1st Quarter OVER 7.5",
            "line": 7.5,
            "american_odds": 119,
            "grade": "A+",
            "kickoff_utc": "2026-12-06T18:00Z",
        }
    ]
    v1_bundle = build_v1_commitment(v1_plays, frozen_at_utc="2026-12-06T16:51:09Z", slate_key="w13")
    assert verify_salted_merkle_commitment(v1_bundle, v1_plays)["valid"] is True


def test_publish_member_card_honors_neon_sleep_window_and_cli_dry_run():
    packet = build_member_neon_packet(
        plays=GOLDEN_PLAYS,
        slate_key="golden_slate",
        frozen_at_utc="2026-12-06T16:51:09Z",
        season=2026,
        week=13,
        salts=GOLDEN_SALTS,
    )
    assert packet["id"] == NEON_MEMBER_CARD_PACKET_ID
    assert packet["public_commitment"]["merkle_root"] == GOLDEN_ROOT

    sleep_res = publish_member_card_to_neon(
        packet,
        now_utc=datetime(2026, 12, 7, 10, 0, tzinfo=timezone.utc),
        database_url="postgresql://unused:unused@127.0.0.1:5432/gse",
    )
    assert sleep_res["persisted"] is False
    assert sleep_res["skipped_reason"] == "NEON_SLEEP_WINDOW_0830_1230_UTC"

    cli_proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "ops" / "publish_member_card_to_neon.py"), "--dry-run"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert cli_proc.returncode == 0, cli_proc.stderr
    cli_json = json.loads(cli_proc.stdout)
    assert cli_json["schema"] == SALTED_MERKLE_SCHEMA_V2
    assert cli_json["skipped_reason"] == "DRY_RUN"
    assert cli_json["committed_count"] >= 1
