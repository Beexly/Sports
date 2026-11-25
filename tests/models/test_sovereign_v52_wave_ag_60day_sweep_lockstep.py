"""End-to-End Verification Suite for Sovereign V52 60-Day Master Sweep & Wave AG (BK-393..BK-402).

Verifies:
  - All 10 triple-checked 60-Day Master Sweep files (9f578373b) landed with exact byte sizes
  - Reconciliation registry invariants: 14,438 MANIFEST -> 14,437 unique (lane, item_key),
    14,403 globally distinct keys, 553 deduplicated GitHub repos (469 + 74 + 10),
    21 missed collections M1..M21, and 72 gap-audit items (41 + 7 + 3 + 21)
  - All 10 clean-room Wave AG kernels (BK-393..BK-402) and mathematical laws
  - GSESovereignMasterEngine V52 readiness (>= 402 kernels, >= 10,258 SHA-256 equations,
    >= 87 proofs, Surface 12 evaluation, >= 68 MCP tools)
  - Strict 7-bit ASCII, zero user-home paths, and zero secret token prefixes on Wave AG files
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re

from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer
from intelligence.models.wave_ag_60day_master_sweep_reconciliation_kernels import (
    bk393_corpus_lane_normalizer_and_superseding_reconciler,
    bk394_nflfastr_pr618_net_next_possession_ep_kernel,
    bk395_github_553_repo_provenance_and_404_gist_firewall,
    bk396_skillware_capability_selector_and_mcphallu_guard,
    bk397_flow_matching_uncached_2step_trajectory_integrator,
    bk398_reliance_representation_drift_and_evolvinginfra_governor,
    bk399_dixon_coles_low_score_tau_and_exponential_time_decay,
    bk400_thorp_continuous_simultaneous_kelly_and_drawdown_cap,
    bk401_spatial_weather_hazard_and_winprob_patent_cleanroom_kernel,
    bk402_gap72_triage_and_foundry_21refusal_honesty_gate,
)
from scripts.ops.run_wave_ag_v52_60day_master_sweep_benchmark import EXPECTED_SWEEP_BYTES, SWEEP_REL_DIR

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_landed_60day_sweep_files_and_reconciliation_registry() -> None:
    sweep_dir = REPO_ROOT / SWEEP_REL_DIR
    for fname, exp_len in EXPECTED_SWEEP_BYTES.items():
        fp = sweep_dir / fname
        assert fp.is_file(), f"Missing sweep file {fname}"
        assert fp.stat().st_size == exp_len

    reg = json.loads((REPO_ROOT / "config" / "sweep_60day_master_reconciliation_registry.json").read_text(encoding="utf-8"))
    cr = reg["corpus_reconciliation"]
    assert cr["manifest_running_total"] == 14438
    assert cr["deduped_unique_lane_item_count"] == 14437
    assert cr["x_for_you_unique"] + cr["x_analytics_unique"] + cr["ig_for_you_unique"] == 14437
    assert cr["globally_distinct_item_keys"] == 14403
    assert cr["cross_lane_shared_keys"] == 34

    gh = reg["github_census"]
    assert gh["base_lane_github_count"] == 469
    assert gh["supplement_github_net_new"] == 74
    assert gh["m8_repos_lane_net_new"] == 10
    assert gh["total_deduped_repos"] == 553
    assert len(gh["all_553_repos"]) == 553

    assert [m["id"] for m in reg["missed_collections_m1_to_m21"]] == [f"M{i}" for i in range(1, 22)]
    gp = reg["gap_audit_partition"]
    assert gp["authorized_closable"] + gp["founder_gated"] + gp["hermes_lane"] + gp["closed_by_design_or_source_loss"] == 72


def test_wave_ag_clean_room_kernels_math_and_firewalls() -> None:
    r1 = bk393_corpus_lane_normalizer_and_superseding_reconciler(
        records=[
            {"lane": "x_for_you", "item_key": "@IGN GTA 6 trailer details video", "verdict": "INVENTORIED-NO-ID", "run_date": "2026-11-14"},
            {"lane": "x-for-you", "item_key": "@IGN GTA 6 trailer details video", "verdict": "", "run_date": "2026-11-16"},
            {"lane": "ig_for_you", "item_key": "DfM7Zv-DRBn", "verdict": "TEST", "run_date": "2026-11-02"},
        ],
        analytics_snapshots=[
            {"metric_family": "gridiron_drive_start", "footer_season": 2025, "captured_date": "2026-11-23", "row_count": 24},
            {"metric_family": "gridiron_drive_start", "footer_season": 2026, "captured_date": "2026-11-24", "row_count": 26},
        ],
    )
    assert r1["raw_record_count"] == 3
    assert r1["unique_lane_item_count"] == 2
    assert r1["duplicate_in_lane_count"] == 1
    assert r1["superseded_analytics_snapshots"][0]["stale_footer_season"] == 2025
    assert r1["active_analytics_snapshots"][0]["footer_season"] == 2026

    ep = bk394_nflfastr_pr618_net_next_possession_ep_kernel(raw_score_pts=6.0, pre_snap_ep=2.0)
    assert ep["line_free"] is True
    assert ep["net_next_possession_ep"] < ep["legacy_25yd_net_ep"] < ep["gross_expected_pts"]
    assert ep["dynamic_kickoff_ep_compression"] > 0.25

    for bad in ("yhilpisch/py4f", "anthropics/mcp-adapter", "anomalyco/rune-runtime", "karpathy/442a6", "pachterlab.github.io/Manimble", "nfl.com/trends", "Joaquinvesapa/", "itbrowser-net/undetectable-fingerprint-browser"):
        res_bad = bk395_github_553_repo_provenance_and_404_gist_firewall(bad, commercial_runtime_requested=True)
        assert res_bad["allowed"] is False
    assert bk395_github_553_repo_provenance_and_404_gist_firewall("ProjectPhysX/FluidX3D", license_spdx="NOASSERTION", commercial_runtime_requested=True)["allowed"] is False
    assert bk395_github_553_repo_provenance_and_404_gist_firewall("ProjectPhysX/FluidX3D", license_spdx="NOASSERTION", commercial_runtime_requested=False)["allowed"] is True

    sw = bk396_skillware_capability_selector_and_mcphallu_guard([0.3, 0.5, 0.6], [200, 300, 400], 500, 0.9, 0.9, False)
    assert sw["selected_indices"] == [0, 1] and abs(sw["selected_utility"] - 0.8) < 1e-12
    assert sw["wikitrace_lesson_allowed"] is False and sw["mcphallu_joint_risk"] == 1.0

    hm = bk397_flow_matching_uncached_2step_trajectory_integrator([1.0, -0.5])
    assert hm["line_free"] is True
    assert hm["heun_beats_stale_cache"] is True
    assert hm["heun_l2_error"] < 0.1 * hm["cached_l2_error"]

    dr_ok = bk398_reliance_representation_drift_and_evolvinginfra_governor([[0.0, 1.0], [0.1, 1.1]], [[0.02, 1.01], [0.09, 1.08]], 16, 0.20)
    dr_hi = bk398_reliance_representation_drift_and_evolvinginfra_governor([[0.0, 1.0], [0.1, 1.1]], [[2.5, -2.0], [3.0, -2.5]], 16, 0.20)
    assert dr_ok["drift_alert"] is False and dr_ok["evolving_infra_tier"] == "FREE_WORKHORSE"
    assert dr_hi["drift_alert"] is True and dr_hi["evolving_infra_tier"] == "FRONTIER_REASONING"

    dc = bk399_dixon_coles_low_score_tau_and_exponential_time_decay(2.3, 2.0, rho_dc=-0.08, days_ago=[0.0, 100.0])
    assert dc["raw_pmf_mass_error"] < 1e-9
    assert dc["row_marginal_max_error"] < 1e-9
    assert dc["col_marginal_max_error"] < 1e-9
    assert abs(dc["p_home_win"] + dc["p_draw"] + dc["p_away_win"] - 1.0) < 1e-12
    assert dc["time_decay_weights"][0] == 1.0 and dc["time_decay_weights"][1] < 0.6

    th = bk400_thorp_continuous_simultaneous_kelly_and_drawdown_cap([0.05, 0.04], [[0.20, 0.02], [0.02, 0.18]], max_drawdown_prob=0.05)
    assert th["track"] == "TRACK_2_EXECUTION_ONLY" and th["track1_contamination"] == 0.0
    assert th["drawdown_bound_satisfied"] is True and th["portfolio_expected_growth"] > 0.0

    wp_win = bk401_spatial_weather_hazard_and_winprob_patent_cleanroom_kernel(7.0, 0.0, wind_gust_samples_mph=[15.0, 25.0])
    wp_loss = bk401_spatial_weather_hazard_and_winprob_patent_cleanroom_kernel(-3.0, 0.0)
    assert wp_win["terminal_consistent_win_prob"] == 1.0 and wp_loss["terminal_consistent_win_prob"] == 0.0
    assert wp_win["pitch_control_spd"] is True and wp_win["gust_exceedance_prob"] == 0.5
    gh = bk402_gap72_triage_and_foundry_21refusal_honesty_gate(ocr_quality_tier="DAMAGED", source_accessible=False)
    assert gh["gap_total_verified"] is True and gh["refuse_primitive_fabrication"] is True


def test_v52_engine_mcp_matrix_sha_and_hygiene() -> None:
    eng = GSESovereignMasterEngine()
    snap = eng.system_readiness_snapshot()
    assert snap["engine"].startswith("GSE_SOVEREIGN_MASTER_ENGINE_V")
    assert snap["verified_kernels_count"] >= 402
    assert snap["thousand_equation_matrix_count"] >= 10258
    assert len(snap["proof_artifacts_present"]) >= 87
    assert snap["all_core_proofs_present"] is True

    surf12 = eng.evaluate_v52_60day_master_sweep_lockstep()
    assert surf12["engine"] == "GSE_SOVEREIGN_MASTER_ENGINE_V52"
    assert surf12["unique_corpus_records"] == 14437
    assert surf12["deduped_github_repos"] == 553
    assert surf12["thorp_track1_contamination"] == 0.0
    assert surf12["foundry_honesty_gate_pass"] is True

    mat = json.loads((REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json").read_text(encoding="utf-8"))
    chk = hashlib.sha256(
        json.dumps({k: v for k, v in mat.items() if k != "matrix_sha256"}, sort_keys=True, ensure_ascii=True).encode("utf-8")
    ).hexdigest()
    assert mat["matrix_sha256"] == chk

    srv = GSEIntelligenceMCPServer()
    names = {t["name"] for t in srv.list_tools()}
    assert len(names) >= 68
    assert "evaluate_v52_60day_master_sweep_and_reconciliation" in names
    resp = srv.call_tool("evaluate_v52_60day_master_sweep_and_reconciliation", {})
    assert resp["isError"] is False
    parsed = json.loads(resp["content"][0]["text"])
    assert parsed["ok"] is True and parsed["engine"] == "GSE_SOVEREIGN_MASTER_ENGINE_V52"

    for rel in (
        "intelligence/models/wave_ag_60day_master_sweep_reconciliation_kernels.py",
        "scripts/ops/run_wave_ag_v52_60day_master_sweep_benchmark.py",
        "config/sweep_60day_master_reconciliation_registry.json",
        "tests/models/test_sovereign_v52_wave_ag_60day_sweep_lockstep.py",
        "docs/data-sources/research/2026-11-25/wave_ag_v52_60day_master_sweep_reconciliation_2026_11_25.md",
    ):
        txt = (REPO_ROOT / rel).read_text(encoding="utf-8")
        assert all(ord(c) < 128 for c in txt), f"Non-ASCII in {rel}"
        assert not re.search(r"C:[\\/]+Users", txt, re.I), f"User path leak in {rel}"
        assert ("axv" + "2_") not in txt, f"Secret token prefix in {rel}"
