"""Tests for OpenAlex Official CLI, Streamable HTTP MCP Connector, V66 Harvest & Secret Hygiene."""
from __future__ import annotations

import json
import pytest
from pathlib import Path

from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer
from scripts.ops.gse_ecosystem_connectors_and_credits_auditor import assert_zero_secrets_in_text
from scripts.ops.gse_openalex_cli_and_mcp_harvester import (
    DOSSIER_MD_OUT,
    HARVEST_JSON_OUT,
    OPENALEX_MCP_URL,
    TRAINER_FEED_OUT,
    assert_no_key_leak,
    canonical_public_api_url,
    reconstruct_abstract,
    verify_mcp_connector_config,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_zero_hardcoded_openalex_keys_across_legacy_scripts_and_docs() -> None:
    scrubbed_targets = [
        REPO_ROOT / "scripts" / "ops" / "harvest_openalex_arxiv_master.py",
        REPO_ROOT / "scripts" / "ops" / "scrape_openalex_academic_corpus.py",
        REPO_ROOT / "scripts" / "ops" / "scrape_openalex_nfl_corpus.py",
        REPO_ROOT / "scripts" / "ops" / "quad_engine_live_edge_researcher.py",
        REPO_ROOT / "docs" / "arxiv-program" / "research" / "2026-10-28" / "OPENALEX_ARXIV_NFL_COACHING_SCHEME_FIT_CORPUS.md",
    ]
    for path in scrubbed_targets:
        text = path.read_text(encoding="utf-8")
        assert_zero_secrets_in_text(text)
        # Ensure no literal api_key=<alphanumeric_token> query parameter remains
        assert "api_key=vl5" not in text
        assert '"vl5' not in text


def test_openalex_helpers_and_fail_closed_leak_guard() -> None:
    inv = {"Venn-Abers": [0], "multiprobability": [1], "calibration": [2], "guarantees": [3]}
    assert reconstruct_abstract(inv) == "Venn-Abers multiprobability calibration guarantees"
    assert reconstruct_abstract(None) == ""

    dummy_secret = "dummy_" + "key_" + ("x" * 16)
    pub_url = canonical_public_api_url(
        "works",
        {"filter": "topics.id:T12072,publication_year:>2019", "api_key": dummy_secret},
    )
    assert dummy_secret not in pub_url
    assert "api_key" not in pub_url
    assert pub_url == "https://api.openalex.org/works?filter=topics.id:T12072,publication_year:>2019"

    with pytest.raises(ValueError, match="SECRET_LEAK_BLOCKED"):
        assert_no_key_leak(f"url?api_key={dummy_secret}", dummy_secret)


def test_mcp_connector_and_gse_intelligence_mcp_server_openalex_tools() -> None:
    mcp_status = verify_mcp_connector_config()
    assert mcp_status["configured"] is True
    assert mcp_status["url"] == OPENALEX_MCP_URL
    assert mcp_status["tool_count_documented"] == 17

    # Backward-compatible default tool count (104 for V61..V66-Props) + 106 with OpenAlex extensions
    tools_v66p = GSEIntelligenceMCPServer.list_tools(
        include_v61_extensions=True,
        include_v62_extensions=True,
        include_v63_extensions=True,
        include_v64_extensions=True,
        include_v65_extensions=True,
        include_v66_extensions=True,
        include_v66_props_extensions=True,
    )
    assert len(tools_v66p) == 104

    tools_with_oa = GSEIntelligenceMCPServer.list_tools(
        include_v61_extensions=True,
        include_v62_extensions=True,
        include_v63_extensions=True,
        include_v64_extensions=True,
        include_v65_extensions=True,
        include_v66_extensions=True,
        include_v66_props_extensions=True,
        include_openalex_extensions=True,
    )
    assert len(tools_with_oa) == 113

    srv = GSEIntelligenceMCPServer()
    st_resp = srv.call_tool("gse_openalex_connector_and_cli_status", {})
    assert st_resp["isError"] is False
    st_payload = json.loads(st_resp["content"][0]["text"])
    assert st_payload["openalex_streamable_http_mcp_configured"] is True

    q_resp = srv.call_tool("gse_openalex_search_harvested_v66_corpus", {"query": "Venn-Abers", "limit": 5})
    assert q_resp["isError"] is False
    q_payload = json.loads(q_resp["content"][0]["text"])
    assert q_payload["count"] >= 1
    assert any("W2232432533" == r["work_id"] for r in q_payload["results"])


def test_openalex_v66_harvest_artifacts_ascii_and_credits_registry() -> None:
    assert HARVEST_JSON_OUT.is_file()
    assert DOSSIER_MD_OUT.is_file()
    assert TRAINER_FEED_OUT.is_file()

    for p in (HARVEST_JSON_OUT, DOSSIER_MD_OUT, TRAINER_FEED_OUT):
        raw = p.read_text(encoding="ascii")
        assert_zero_secrets_in_text(raw)

    harvest = json.loads(HARVEST_JSON_OUT.read_text(encoding="ascii"))
    assert harvest["schema"] == "gse.openalex_v66_cli_and_mcp_harvest.v1"
    assert harvest["mcp_connector"]["configured"] is True
    assert harvest["cli_bulk_download_proof"]["executed"] is True
    assert harvest["cli_bulk_download_proof"]["downloaded_json_count"] == 10
    assert harvest["markdown_record_twin_probe"]["ok"] is True

    verified_dois = [f for f in harvest["foundational_sovereign_citations_verified"] if f.get("verified")]
    assert len(verified_dois) == 6
    verified_ids = {f["work_id"] for f in verified_dois}
    assert {"W2232432533", "W2773235741", "W2172229041", "W1588819017", "W1480768621", "W2787615756"} == verified_ids
    assert harvest["total_unique_works_harvested"] >= 60
    assert len(harvest["source_urls"]) == harvest["total_unique_works_harvested"]

    credits = json.loads(
        (REPO_ROOT / "data" / "ops" / "startup_credits_partners_and_connectors_master_2026.json").read_text(
            encoding="ascii"
        )
    )
    progs = {p["id"]: p for p in credits["startup_funds"]["programs"]}
    assert "supp-2026-openalex-daily-api-and-mcp" in progs
    assert progs["supp-2026-openalex-daily-api-and-mcp"]["bucket"] == "APPROVED_LIVE"
    assert progs["supp-2026-openalex-daily-api-and-mcp"]["daily_free_budget_usd"] == 1.0
