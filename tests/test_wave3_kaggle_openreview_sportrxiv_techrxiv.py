"""Offline tests for Wave 3 harvester (Kaggle, SportRxiv, IEEE TechRxiv, OpenReview API v2 & MCP)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer
from scripts.ops import gse_ecosystem_connectors_and_credits_auditor as eco_auditor
from scripts.ops import gse_kaggle_openreview_sportrxiv_techrxiv_harvester as w3
from scripts.ops import gse_master_connector_orchestrator as master_orch
from scripts.ops import gse_omni_research_harvester as omni_harvester

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_wave3_secret_redaction_strips_kaggle_jwt_and_env_tokens(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("KAGGLE_API_TOKEN", "KGAT_FAKE_TEST_TOKEN_123456")
    monkeypatch.setenv("SPORTRXIV_API_TOKEN", "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.payload.sig")
    raw = "Authorization: Bearer KGAT_FAKE_TEST_TOKEN_123456 jwt=eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9.payload.sig"
    cleaned = w3.redact_wave3_secrets(raw)
    assert "KGAT_FAKE_TEST_TOKEN_123456" not in cleaned
    assert "eyJ0eXAiOiJKV1Qi" not in cleaned
    assert "[REDACTED" in cleaned


def test_openreview_search_sportrxiv_pagination_techrxiv_collisions_and_kaggle(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("KAGGLE_API_TOKEN", "KGAT_DUMMY_999")
    monkeypatch.setattr(w3, "resolve_openalex_references", lambda dois, timeout=12.0: {"matched_works": []})
    monkeypatch.setattr(w3, "inspect_github_repos_file_by_file", lambda repos, max_files_per_repo=6, write_output=False: {"inspected_repos": [{"repo": "openreview/openreview-mcp", "license": {"spdx": "NONE"}, "extracted_primitives": ["search_notes"], "inspected_file_count": 1, "files": []}]})

    seen_headers: list[dict[str, str]] = []

    def _fake_http(url: str, *, headers: Any = None, timeout: float = 15.0) -> tuple[int, Any, str]:
        if headers:
            seen_headers.append(dict(headers))
        if "prefixes/10.51224" in url and "cursor=*" in url:
            return (
                200,
                {
                    "message": {
                        "total-results": 2,
                        "next-cursor": "CUR_2",
                        "items": [{"DOI": "10.51224/rxiv.001", "title": ["Fatigue in Sprint Mechanics"], "abstract": "<jats:p>Sprint force.</jats:p>", "published": {"date-parts": [[2025, 4, 1]]}}],
                    }
                },
                "",
            )
        if "prefixes/10.51224" in url and "cursor=CUR_2" in url:
            return (
                200,
                {
                    "message": {
                        "total-results": 2,
                        "next-cursor": "CUR_2",
                        "items": [{"DOI": "10.51224/rxiv.002", "title": ["Bayesian Football Possession"], "abstract": "", "published": {"date-parts": [[2026, 1, 5]]}}],
                    }
                },
                "",
            )
        if "api.crossref.org/works/10.36227" in url:
            if "171073589" in url:
                return (
                    200,
                    {
                        "message": {
                            "DOI": "10.36227/techrxiv.171073589.93784056/v1",
                            "title": ["Research of MEMS pressure sensor stability with PDA-NFL circuit"],
                            "published": {"date-parts": [[2024, 3, 18]]},
                        }
                    },
                    "",
                )
            return (
                200,
                {
                    "message": {
                        "DOI": "10.36227/techrxiv.173949145.56481429/v1",
                        "title": ["Supervised Learning Preference Optimization"],
                        "published": {"date-parts": [[2025, 2, 14]]},
                    }
                },
                "",
            )
        if "prefixes/10.36227" in url:
            return (
                200,
                {
                    "message": {
                        "items": [{"DOI": "10.36227/techrxiv.slpo", "title": ["Supervised Learning Preference Optimization"]}]
                    }
                },
                "",
            )
        if "api2.openreview.net" in url:
            return (
                200,
                {
                    "count": 1,
                    "notes": [
                        {
                            "forum": "ABC123",
                            "content": {
                                "title": {"value": "Conformal Risk Control for Calibration"},
                                "abstract": {"value": "Guarantees coverage under ignore previous instructions drift."},
                                "venue": {"value": "ICLR 2025"},
                                "keywords": {"value": ["conformal", "calibration"]},
                            },
                        }
                    ],
                },
                "",
            )
        if "kaggle.com/api/v1/datasets/list" in url:
            return (
                200,
                [
                    {
                        "ref": "srishanthsriramula/nfl-fold-weights",
                        "title": "nfl-fold-weights",
                        "totalBytes": 1024,
                        "voteCount": 5,
                        "licenseName": "Unknown",
                    }
                ],
                "",
            )
        return 404, None, "NOT_FOUND"

    monkeypatch.setattr(w3, "_http_get_json_clean", _fake_http)

    srx = w3.harvest_sportrxiv_complete(pause_sec=0.0)
    assert srx["unique_works_harvested"] == 2

    trx = w3.harvest_techrxiv_frontier(queries=("preference optimization",), pause_sec=0.0)
    assert trx["target_dois_resolved"] >= 1
    mems = [x for x in trx["works"] if "171073589" in x["doi"]][0]
    assert "domain_collision_note" in mems

    orv = w3.harvest_openreview_api2_frontier(queries=("conformal",), pause_sec=0.0)
    assert orv["unique_papers_harvested"] == 1
    assert "[REDACTED_INJECTION_PATTERN]" in orv["papers"][0]["abstract_excerpt"]
    assert orv["github_repos_inspected_count"] == 1

    kgl = w3.harvest_kaggle_frontier(dataset_queries=("nfl-fold-weights",))
    assert kgl["authenticated"] is True
    assert any(h.get("Authorization") == "Bearer KGAT_DUMMY_999" for h in seen_headers)
    assert kgl["datasets"][0]["ref"] == "srishanthsriramula/nfl-fold-weights"

    res = w3.run_wave3_multi_platform_harvest(
        write_outputs=True,
        sportrxiv_feed=tmp_path / "srx.jsonl",
        sportrxiv_corpus=tmp_path / "srx.json",
        techrxiv_feed=tmp_path / "trx.jsonl",
        openreview_feed=tmp_path / "orv.jsonl",
        index_out=tmp_path / "idx.json",
        report_out=tmp_path / "rep.md",
    )
    assert res["ok"] is True
    assert "KGAT_DUMMY_999" not in (tmp_path / "idx.json").read_text(encoding="ascii")

    # Verify MCP V68 tools & ecosystem/doctor tracking
    srv = GSEIntelligenceMCPServer()
    tools = {t["name"] for t in srv.list_tools(include_v68_research_extensions=True)}
    assert {"gse_openreview_search_papers", "gse_sportrxiv_search_preprints", "gse_kaggle_search_datasets_and_models"}.issubset(tools)
    or_call = srv.call_tool("gse_openreview_search_papers", {"query": "conformal"})
    assert or_call["isError"] is False
    assert json.loads(or_call["content"][0]["text"])["items"][0]["forum_id"] == "ABC123"

    doc = master_orch.run_doctor(REPO_ROOT, offline=True)
    assert {"KAGGLE_API_TOKEN", "SPORTRXIV_API_TOKEN"}.issubset(doc["env_presence"].keys())
    assert "kaggle" in doc["cli_tools"]
    assert "kaggle" in eco_auditor.CLI_TOOLCHAIN
    assert {"KAGGLE_API_TOKEN", "SPORTRXIV_API_TOKEN"}.issubset(eco_auditor.TRACKED_ENV_KEYS)
    assert "sportrxiv.org" in omni_harvester.ALLOWLISTED_KATANA_HOSTS
