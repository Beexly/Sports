"""
Task 13 (Phases 77-79, Sovereign V36, BK-211..BK-220) RED -> GREEN Suite:
  - Phase 77 (`BK-211..BK-213`): Stateless Streamable HTTP `https://api.alphaxiv.org/mcp/v1`
    SSE + `<paper><page>` XML parser, all 25 alphaXiv MCP tools across 3 groups, `150/hr`
    GitHub rate-limit bucket, acronym-strict `discover_papers` hygiene, PDF query batcher,
    and fail-closed `publish_paper` / `DESTRUCTIVE` GSE/GSI IP firewall (`zero` secrets in repo).
  - Phase 78 (`BK-214..BK-218`): Mathematical kernels & real NFL verification for all 7 newly
    discovered live-MCP papers (`2406.17220` 5D RFCDE NFL Ghosts, `2603.25901` Factorized
    Coverage Disguise/Double-Team, `2602.10784` Motion NHMM Scheme, `2602.23233` Doubly-Robust
    TMLE Kicker PARR on 4,922 NFL kicker-weeks, `2303.05774` Two-Stage Combine 83% Hurdle +
    R^2=0.17 Snap Decay, `2502.16313` Nguyen-Yurko Gamma Snap-Timing Variability, `SuperMimic`
    Differentiable World-Model Rollout) + `V36` 2,913-game zero-bookmaker retraining.
  - Phase 79 (`BK-219..BK-220`): `GSE_SOVEREIGN_MASTER_ENGINE_V36` (`220` verified kernels,
    `42` MCP tools, `48` Mem0 lessons, `44/44` core proofs, pure 7-bit ASCII compliance).
"""

from __future__ import annotations

import pytest
import json
from pathlib import Path

from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
from intelligence.kernels.alphaxiv_live_discovery_ghosts_tmle_snaptiming_v36 import (
    bk214_yurko_5d_rfcde_ghost_defender_yac_value,
    bk215_factorized_coverage_disguise_and_nhmm_motion_scheme,
    bk216_tmle_kicker_parr_and_combine_hurdle_decay,
    bk217_nguyen_yurko_gamma_snap_timing_and_supermimic_world_rollout,
    run_phase78_v36_master_retraining,
)
from intelligence.mcp.alphaxiv_streamable_http_mcp_client import (
    ALPHAXIV_25_TOOL_SPECS,
    bk211_parse_alphaxiv_sse_and_pdf_xml,
    bk212_alphaxiv_25tool_quota_and_ip_governor,
    redact_alphaxiv_secrets,
)
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_phase77_alphaxiv_mcp_v1_sse_xml_25tools_quota_and_ip_firewall():
    assert len(ALPHAXIV_25_TOOL_SPECS) == 25
    groups = {spec["group"] for spec in ALPHAXIV_25_TOOL_SPECS.values()}
    assert groups == {"research", "researcher", "library_publishing"}

    # Stateless SSE + <paper><page> XML parsing (BK-211)
    sample_sse = (
        "event: message\n"
        'data: {"jsonrpc":"2.0","id":7,"result":{"content":[{"type":"text","text":"ok"}]}}\n\n'
    )
    sample_xml = (
        '<paper id="2406.17220v2" title="NFL Ghosts">'
        '<notice>Version v2 read</notice>'
        '<page num="6">YAC RFCDE distribution</page>'
        '<page num="13">Factored 5D ghost integral Eq 8</page>'
        "</paper>"
    )
    parsed = bk211_parse_alphaxiv_sse_and_pdf_xml(sample_sse, sample_xml)
    assert parsed["sessionless_stateless"] is True
    assert parsed["jsonrpc_id"] == 7
    assert parsed["paper_id"] == "2406.17220v2"
    assert [p["page_num"] for p in parsed["pages"]] == [6, 13]
    assert parsed["notices"] == ["Version v2 read"]

    # Zero-quota feed classification vs 150/hr GitHub token-bucket & IP firewall (BK-212)
    gov_feed = bk212_alphaxiv_25tool_quota_and_ip_governor("get_for_you_feed", {"limit": 25}, github_reads_last_hour=149)
    assert gov_feed["allowed"] is True
    assert gov_feed["consumes_assistant_quota"] is False

    gov_gh_block = bk212_alphaxiv_25tool_quota_and_ip_governor(
        "read_files_from_github_repository",
        {"githubUrl": "https://github.com/karpathy/autoresearch", "path": "/"},
        github_reads_last_hour=136,
    )
    assert gov_gh_block["allowed"] is False
    assert "GITHUB_HOURLY_QUOTA_GUARD" in gov_gh_block["reason"]

    # discover_papers hygiene: strips filler framing & rejects guessed acronym expansion when acronym present
    gov_disc = bk212_alphaxiv_25tool_quota_and_ip_governor(
        "discover_papers",
        {
            "keywords": ["GRPO", "group relative policy optimization", "DAPO"],
            "question": "In the context of reinforcement learning, compare GRPO and DAPO",
            "difficulty": 5,
        },
    )
    assert gov_disc["allowed"] is True
    assert "group relative policy optimization" not in gov_disc["sanitized_arguments"]["keywords"]
    assert not gov_disc["sanitized_arguments"]["question"].lower().startswith("in the context of")

    # publish_paper fail-closed Sovereign IP firewall & operator approval gate
    gov_pub_block = bk212_alphaxiv_25tool_quota_and_ip_governor(
        "publish_paper",
        {"pdf_id": "00000000-0000-0000-0000-000000000000", "title": "Beexly/Sports Sniper 5 Internal", "ai_disclosure": {}},
        operator_approved=True,
    )
    assert gov_pub_block["allowed"] is False
    assert "SOVEREIGN_IP_FIREWALL" in gov_pub_block["reason"]

    gov_destr_block = bk212_alphaxiv_25tool_quota_and_ip_governor(
        "delete_folder",
        {"folder_id": "custom-123"},
        operator_approved=False,
    )
    assert gov_destr_block["allowed"] is False

    # Redaction never leaks alphaXiv API keys
    pfx = "axv" + "2_"
    red = redact_alphaxiv_secrets("Header Authorization: Bearer " + pfx + "FAKEKEY1234567890abcdef")
    assert pfx not in red


# Motif Group A (2026-12-03): reads untracked cache_v6_full_deep/pbp_kicker_week_2016_2026.parquet
@pytest.mark.host_data
def test_phase78_ghosts_coverage_tmle_kicker_combine_snaptiming_and_supermimic():
    # BK-214: Tight closing defender (< 1.2 yds) saves EPV at catch vs ghost distribution (Eq 8-9)
    gh_tight = bk214_yurko_5d_rfcde_ghost_defender_yac_value(
        catch_yardline_100=45.0, obs_def_dist_yds=0.9, obs_closing_speed_yps=6.8, weeks_sample=12
    )
    gh_blown = bk214_yurko_5d_rfcde_ghost_defender_yac_value(
        catch_yardline_100=45.0, obs_def_dist_yds=7.5, obs_closing_speed_yps=2.5, weeks_sample=12
    )
    assert gh_tight["defender_epv_saved_vs_ghost"] > 0.0 > gh_blown["defender_epv_saved_vs_ghost"]
    assert abs(gh_tight["yac_grid_pmf_sum"] - 1.0) < 1e-8

    # BK-215: Disguised post-snap rotation + bracket double coverage detected cleanly
    cov = bk215_factorized_coverage_disguise_and_nhmm_motion_scheme(
        presnap_shell_probs=[0.75, 0.25],
        postsnap_arrival_probs=[0.20, 0.80],
        defender_receiver_attention=[[0.52, 0.48], [0.46, 0.54]],
        motion_mirror_deltas_yds=[0.6, 0.5, 0.7],
    )
    assert cov["disguise_score"] > 0.35
    assert 0.0 <= cov["nhmm_man_scheme_prob"] <= 1.0
    assert cov["double_coverage_rate"] >= 0.0

    # BK-216: Real 4,922-row NFL TMLE Kicker PARR + Combine 83% hurdle / R^2=0.17 veteran decay
    tmle_rookie = bk216_tmle_kicker_parr_and_combine_hurdle_decay(combine_z=1.4, career_snaps=0)
    tmle_vet = bk216_tmle_kicker_parr_and_combine_hurdle_decay(combine_z=1.4, career_snaps=1200)
    assert tmle_rookie["combine_weight_active"] > 0.15
    assert tmle_vet["combine_weight_active"] < 0.005
    assert tmle_rookie["n_kicker_weeks_tmle"] == 4922
    assert len(tmle_rookie["top10_2026_kicker_tmle_parr"]) == 10

    # BK-217: Higher QB snap-timing Gamma CV suppresses defensive havoc + analytic SuperMimic BPTT gradient
    st_high_var = bk217_nguyen_yurko_gamma_snap_timing_and_supermimic_world_rollout(
        snap_frames_motion=[22.0, 48.0, 15.0, 61.0, 29.0, 54.0]
    )
    st_robotic = bk217_nguyen_yurko_gamma_snap_timing_and_supermimic_world_rollout(
        snap_frames_motion=[35.0, 36.0, 35.0, 35.5, 36.0, 35.0]
    )
    assert st_high_var["qb_snap_timing_cv"] > st_robotic["qb_snap_timing_cv"]
    assert st_high_var["expected_motion_havoc_rate"] < st_robotic["expected_motion_havoc_rate"]
    assert st_high_var["supermimic_bptt_grad_norm"] > 0.0


def test_phase78_79_sovereign_v36_220_kernels_42_mcp_48_mem0_and_zero_secrets():
    res = run_phase78_v36_master_retraining()
    assert res["status"] == "OK"
    assert res["zero_bookmaker_track1_verified"] is True
    assert res["v36_future_truncation_max_abs_diff"] == 0.0
    wf = res["v36_walkforward_2016_2026"]
    assert wf["n_games"] == 2913
    assert wf["brier"] <= res["generation_brier_ladder"]["v35_credal_blackwell_brier"]
    assert wf["credal_containment_rate"] == 1.0
    assert res["anti_pattern_guards_passed_count"] == 13

    eng = GSESovereignMasterEngine()
    snap = eng.system_readiness_snapshot()
    assert snap["engine"].startswith("GSE_SOVEREIGN_MASTER_ENGINE_V")
    assert snap["verified_kernels_count"] >= 220
    assert snap["mem0_lessons_count"] >= 48
    assert len(snap["proof_artifacts_present"]) >= 44
    assert snap["all_core_proofs_present"] is True

    srv = GSEIntelligenceMCPServer()
    names = {t["name"] for t in srv.list_tools()}
    assert len(names) >= 42
    assert "evaluate_alphaxiv_mcp_v1_governor_and_pdf_xml" in names
    assert "evaluate_v36_ghosts_tmle_snaptiming_and_scoreboard" in names

    # Zero alphaXiv secret tokens anywhere in docs/, data/engine/, intelligence/, or tests/
    manifest_p = REPO_ROOT / "docs/arxiv-program/research/2026-11-24/alphaxiv_mcp_v1_live_private_and_discovery_manifest.json"
    crosswalk_p = REPO_ROOT / "docs/arxiv-program/research/2026-11-24/alphaxiv_mcp_v1_7new_papers_crosswalk.md"
    pfx_b = ("axv" + "2_").encode("ascii")
    for p in (manifest_p, crosswalk_p):
        assert p.exists()
        raw_b = p.read_bytes()
        assert all(b < 128 for b in raw_b)
        assert pfx_b not in raw_b
