from pathlib import Path
import re

from scripts.ops.build_investor_and_grant_proof_pack import (
    BANNED_PUBLIC_JARGON_RE,
    build_verified_grant_and_investor_packet,
)


def test_grant_and_investor_packet_clean_and_backed_by_live_routes():
    repo = Path(__file__).resolve().parents[2]
    pkt = build_verified_grant_and_investor_packet(repo)
    assert pkt["total_non_dilutive_target_usd"] >= 350_000
    assert len(pkt["programs"]) >= 5
    serialized = str(pkt)
    assert not BANNED_PUBLIC_JARGON_RE.search(serialized)
    assert not re.search(r"62-23-1|10,000 worlds|Sinkhorn|Cholesky|\bJEV\b", serialized, re.IGNORECASE)
    for route in ("/llms.txt", "/api/proof/ledger", "/pricing", "/packages"):
        assert route in serialized
    assert len(pkt["social_funnel_posts"]) >= 2
    # Must not leak paid pick selections in social funnel drafts
    assert not re.search(r"publishAllowed[\"']?:\s*true", serialized, re.IGNORECASE)
    vb = pkt["verification_benchmarks"]
    assert vb["galaxy_math_core"]["version"] == "1.0.0"
    assert len(vb["galaxy_math_core"]["determinism_sha256"]) == 64
    assert vb["gsi_research"]["firmware_sram_bytes"] == 264
    assert vb["gsi_research"]["mmp13_excluded"] is True
    assert len(vb["gse_gsi"]["frozen_scorer_sha256"]) == 64
