import re
import pytest

from scripts.ops.commit_sniper_slate_to_neon_and_r2 import (
    build_merkle_slate_commitment,
    compute_pick_content_hash,
)
from scripts.ops.platform_health_and_hook_doctor import (
    diagnose_platform_connectors_and_hooks,
)


def test_merkle_commitment_enforces_pre_kickoff_and_deterministic_hash():
    plays = [
        {
            "pickId": "pick_w11_mnf_01",
            "gameId": "2026_11_CIN_WAS",
            "market": "TOTAL",
            "selection": "UNDER 55.0",
            "lockLine": 55.0,
            "lockPrice": -110,
            "grade": "STRONG_PLAY",
            "kickoff_utc": "2026-11-24T01:15:00Z",
        },
        {
            "pickId": "pick_w11_mnf_02",
            "gameId": "2026_11_CIN_WAS",
            "market": "PROP_REC_YDS",
            "selection": "Ja'Marr Chase OVER 88.5",
            "lockLine": 88.5,
            "lockPrice": -115,
            "grade": "ELITE_PLAY",
            "kickoff_utc": "2026-11-24T01:15:00Z",
        },
    ]
    res = build_merkle_slate_commitment(plays, frozen_at_utc="2026-11-23T23:00:00Z")
    assert res["committed_count"] == 2
    assert len(res["merkle_root"]) == 64
    h0 = compute_pick_content_hash(plays[0]["pickId"], plays[0])
    assert res["leaves"][0]["contentHash"] == h0
    # Post-kickoff commit must be rejected cleanly
    with pytest.raises(ValueError, match="kickoff"):
        build_merkle_slate_commitment(plays, frozen_at_utc="2026-11-24T02:00:00Z")


def test_connector_doctor_redacts_secrets_and_inspects_soc_gate():
    diag = diagnose_platform_connectors_and_hooks()
    serialized = str(diag)
    # Never print secret values (Stripe sk_live/sk_test, Bearer tokens, passwords)
    assert not re.search(r"sk_(live|test)_[A-Za-z0-9]{10,}", serialized)
    assert not re.search(r"postgres(ql)?://[^:]+:[^@]+@", serialized)
    assert "windows_hook_diagnosis" in diag
    assert "connectors" in diag
