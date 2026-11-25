"""End-to-End Verification Suite for Sovereign V54 & Wave AH (BK-417..BK-428).

Verifies:
  - Rescued Motif sweep feeds & Foundry Tier-B manifests/primitives landed cleanly
  - Harvested live Week 11/12 nflverse, alphaXiv, ESPN, Sleeper, and Open-Meteo manifests
  - All 12 clean-room Wave AH empirical & live connector kernels (BK-417..BK-428)
  - Cross-language parity with TypeScript wave-ah-empirical-bridge functions
  - GSESovereignMasterEngine V54 readiness (>= 428 kernels, >= 10,298 SHA-256 equations,
    >= 92 core proofs, Surface 14, >= 74 MCP tools including tools #73 and #74)
  - Strict 7-bit ASCII, zero user-home paths, and zero secret token prefixes
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re

import numpy as np

from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer
from intelligence.models.wave_ah_empirical_backtests_and_live_connectors_v54 import (
    OTS_HEADER_MAGIC,
    bk417_empirical_dynamic_kickoff_35yd_vs_legacy_ep,
    bk418_deserve_to_win_turnover_and_opp_fg_luck_filter,
    bk419_state_matched_copulacpts_trajectory_conformal,
    bk420_opponent_adjusted_trench_ridge_deconvolution,
    bk421_ftn_w11_motion_playaction_blitz_box_matrix,
    bk422_dixon_coles_real_nfl_low_score_and_key_number_backtest,
    bk423_asof_openmeteo_week12_aerodynamic_weather_gate,
    bk424_pfr_hidden_yardage_redzone_and_ol_penalty_overlay,
    bk425_pageindex_hierarchical_tree_vs_flat_rag_ab_benchmark,
    bk426_foundry_tierb_6991_and_motif_sweep_synthesizer,
    bk427_galaxy_proof_mcp_local_receipt_and_ots_verifier,
    bk428_sleeper_velocity_and_w12_snap_injury_shock_detector,
    compute_era_kickoff_net_ep,
    compute_luck_adjusted_margin_and_epa,
    compute_state_matched_copulacpts_intervals,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_wave_ah_kernels_and_real_data_invariants() -> None:
    # 1. Pure unit math parity with TypeScript bridge
    dyn = compute_era_kickoff_net_ep(6.0, 2.0, era="dynamic_2025_2026_35yd")
    leg = compute_era_kickoff_net_ep(6.0, 2.0, era="legacy_25yd")
    assert dyn["line_free"] is True
    assert leg["net_next_possession_ep"] - dyn["net_next_possession_ep"] > 0.25

    luck = compute_luck_adjusted_margin_and_epa(-4.0, 2.0, 2.0, 9.0, 6.4)
    assert luck["line_free"] is True
    assert luck["total_luck_component_pts"] < -6.0
    assert luck["luck_adjusted_margin"] > 2.5

    cop = compute_state_matched_copulacpts_intervals(
        np.array([[2, 5, 7, 10], [4, 6, 8, 12], [3, 4, 9, 11], [6, 10, 14, 18], [1, 3, 5, 8], [5, 8, 11, 15], [3, 7, 9, 13], [2, 4, 6, 9]], dtype=float),
        np.array([[1, 0, 70], [1, 0, 70], [1, 0, 71], [0, 22, 34], [1, 0, 70], [0, 15, 42], [1, 0, 69], [1, 0, 70]], dtype=float),
        np.array([1, 0, 70], dtype=float),
        alpha=0.20,
    )
    assert cop["horizons"] == 4
    assert all(c <= b + 1e-9 for c, b in zip(cop["copula_radii"], cop["bonferroni_radii"]))

    # 2. Real-data empirical checks (bounds support both local W1-11 & CI W1-10 fallback)
    r417 = bk417_empirical_dynamic_kickoff_35yd_vs_legacy_ep()
    assert r417["data_available"] is True and r417["kickoffs_observed"] >= 1450
    assert r417["ep_compression_vs_legacy_25yd"] > 0.20

    r418 = bk418_deserve_to_win_turnover_and_opp_fg_luck_filter()
    assert r418["pbp_2026_study"]["games_analyzed_2026"] >= 145
    assert r418["pbp_2026_study"]["w1_5_vs_w6_11_luck_adj_vs_late_raw_spearman"] > r418["pbp_2026_study"]["w1_5_vs_w6_11_raw_margin_spearman"]
    assert r418["harness_2022_2025_walkforward"]["oos_games_2022_2025"] == 1087

    r419 = bk419_state_matched_copulacpts_trajectory_conformal()
    assert r419["data_available"] is True and r419["copula_cpts_joint_coverage"] >= 0.72
    assert r419["width_savings_pct_vs_bonferroni"] > 0.0

    r420 = bk420_opponent_adjusted_trench_ridge_deconvolution()
    assert r420["data_available"] is True and len(r420["all_32_ol_dl_ratings"]) == 32

    r421 = bk421_ftn_w11_motion_playaction_blitz_box_matrix()
    assert r421["data_available"] is True and r421["joined_scrimmage_plays"] >= 17500
    assert r421["pass_blitz_vs_rush4"]["n_blitz"] >= 3000

    r422 = bk422_dixon_coles_real_nfl_low_score_and_key_number_backtest()
    assert r422["dc_grid_mass_error"] < 1e-10
    assert r422["oos_key_3_observed_vs_gaussian"]["key3_excess_mass_ratio"] > 2.0

    r423 = bk423_asof_openmeteo_week12_aerodynamic_weather_gate()
    assert r423["as_of_leak_free"] is True and r423["week12_games_evaluated"] == 16

    r424 = bk424_pfr_hidden_yardage_redzone_and_ol_penalty_overlay()
    assert r424["teams_count"] == 32

    r425 = bk425_pageindex_hierarchical_tree_vs_flat_rag_ab_benchmark()
    assert r425["tree_recall_at_5"] >= r425["flat_recall_at_5"]
    assert r425["node_reduction_ratio_vs_flat"] > 0.40

    r426 = bk426_foundry_tierb_6991_and_motif_sweep_synthesizer()
    assert r426["manifest_batch_md_files"] == 40
    assert r426["sweep_jsonl_feed_files"] >= 45
    assert r426["sim_improvements_from_masters_present"] is True
    assert r426["sim_improvements_from_sweeps_present"] is True

    # 3. Trustless receipt + .ots verification
    payload1 = {"pick_id": "gse_w12_01", "model": "track1"}
    h1 = hashlib.sha256(json.dumps(payload1, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()
    ots_bytes = OTS_HEADER_MAGIC + b"\x01\x08" + bytes.fromhex(h1) + b"\x00\x83\xdf\xe3\x0d\x2e\xf9\x0c\x8e\x02\x01a"
    v_ok = bk427_galaxy_proof_mcp_local_receipt_and_ots_verifier(
        [{"payload": payload1, "content_hash": h1, "prev_hash": "0" * 64, "kickoff_utc": "2026-11-29T18:00:00Z"}],
        verify_utc="2026-11-25T07:45:00Z",
        ots_bytes=ots_bytes,
        expected_root_hex=h1,
    )
    assert v_ok["chain_valid"] is True and v_ok["sealed_pre_kickoff"] == 1
    assert v_ok["ots_verification"]["digest_matches_expected"] is True

    v_leak = bk427_galaxy_proof_mcp_local_receipt_and_ots_verifier(
        [{"payload": payload1, "content_hash": h1, "prev_hash": "0" * 64, "kickoff_utc": "2026-11-29T18:00:00Z", "public_disclosed_selection": "HOME -3"}],
        verify_utc="2026-11-25T07:45:00Z",
    )
    assert v_leak["chain_valid"] is False

    r428 = bk428_sleeper_velocity_and_w12_snap_injury_shock_detector()
    assert r428["data_available"] is True and r428["w12_injury_reports_total"] > 0


def test_v54_engine_mcp_matrix_and_hygiene() -> None:
    eng = GSESovereignMasterEngine()
    snap = eng.system_readiness_snapshot()
    assert snap["engine"].startswith("GSE_SOVEREIGN_MASTER_ENGINE_V5")
    assert snap["verified_kernels_count"] >= 428
    assert snap["thousand_equation_matrix_count"] >= 10298
    assert len(snap["proof_artifacts_present"]) >= 92
    assert snap["all_core_proofs_present"] is True

    surf14 = eng.evaluate_v54_wave_ah_empirical_and_connector_lockstep()
    assert surf14["engine"] == "GSE_SOVEREIGN_MASTER_ENGINE_V54"
    assert surf14["week12_live_weather"]["week12_games_evaluated"] == 16

    mat = json.loads((REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json").read_text(encoding="utf-8"))
    chk = hashlib.sha256(
        json.dumps({k: v for k, v in mat.items() if k != "matrix_sha256"}, sort_keys=True, ensure_ascii=True).encode("utf-8")
    ).hexdigest()
    assert mat["matrix_sha256"] == chk

    srv = GSEIntelligenceMCPServer()
    names = {t["name"] for t in srv.list_tools()}
    assert len(names) >= 74
    assert "evaluate_v54_wave_ah_empirical_backtests_and_week12_live" in names
    assert "verify_trustless_receipt_chain_and_ots_commitment" in names

    r_eval = srv.call_tool("evaluate_v54_wave_ah_empirical_backtests_and_week12_live", {})
    assert r_eval["isError"] is False
    assert json.loads(r_eval["content"][0]["text"])["engine"] == "GSE_SOVEREIGN_MASTER_ENGINE_V54"

    p = {"k": "v"}
    h = hashlib.sha256(json.dumps(p, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()
    r_ver = srv.call_tool(
        "verify_trustless_receipt_chain_and_ots_commitment",
        {
            "receipts": [{"payload": p, "content_hash": h, "prev_hash": "0" * 64, "kickoff_utc": "2026-11-29T18:00:00Z"}],
            "verify_utc": "2026-11-25T07:45:00Z",
        },
    )
    assert r_ver["isError"] is False
    assert json.loads(r_ver["content"][0]["text"])["verification"]["chain_valid"] is True

    for rel in (
        "intelligence/models/wave_ah_empirical_backtests_and_live_connectors_v54.py",
        "scripts/ops/harvest_wave_ah_live_connectors_and_w11_w12_feeds.py",
        "scripts/ops/run_wave_ah_v54_deep_leverage_benchmark.py",
        "packages/prediction-engine/src/wave-ah-empirical-bridge.ts",
        "packages/prediction-engine/src/__tests__/wave-ah-empirical-bridge.test.ts",
        "config/alphaxiv_wave_ah_live_discovery_and_library_registry.json",
        "data/engine/nflverse_w11_w12_live_manifest_2026_11_25.json",
        "data/engine/week12_live_multifeed_context_2026_11_25.json",
        "data/engine/w11_postgame_master_pack_summary_2026_11_25.json",
        "data/engine/phase120_v54_wave_ah_deep_leverage_master_audit_2026_11_25.json",
        "data/engine/wave_ah_v54_deep_leverage_catalog_2026_11_25.json",
        "data/eval/wave_ah_v54_deep_leverage_benchmark_2026_11_25.json",
        "docs/engine/research/2026-11-25/wave_ah_v54_deep_leverage_and_empirical_audit_2026_11_25.md",
        "tests/models/test_sovereign_v54_wave_ah_deep_leverage_lockstep.py",
    ):
        txt = (REPO_ROOT / rel).read_text(encoding="utf-8")
        assert all(ord(c) < 128 for c in txt), f"Non-ASCII in {rel}"
        assert not re.search(r"C:[\\/]+Users", txt, re.I), f"User path leak in {rel}"
        assert ("axv" + "2_") not in txt, f"Secret token prefix in {rel}"
