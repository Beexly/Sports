"""Sovereign V62 Test Suite: Clean-Room Bayesian TAN CMI Trap Detector, Monotone Log-Odds
Recalibrator, Asymmetric Second-Opinion Gate, 4-Bin 99.5% Benign-Surprise Novelty Tail,
Per-Source PSI + Spherical Stadium Glare Drift, Trap-Firewall Wiring, MCP Tool & 20-Repo
Clean-Room/Offensive Quarantine (`BK-557..BK-562`).
"""
from __future__ import annotations

import numpy as np
import pytest

from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
from intelligence.kernels.recent_snap_role_trap_firewall import (
    audit_board_tan_second_opinion_and_psi_drift,
    audit_prop_candidate_traps,
)
from intelligence.kernels.sovereign_v62_tan_ids_second_opinion_and_drift_firewall import (
    TWENTY_REPO_WAVE_GOVERNANCE_TABLE,
    bk557_fit_tan_cmi_bayesian_network,
    bk557_score_tan_posteriors_and_trap_logodds,
    bk558_apply_monotone_logodds_recalibrator,
    bk558_fit_monotone_logodds_recalibrator,
    bk559_evaluate_asymmetric_second_opinion_gate,
    bk560_fit_and_score_coarse_benign_surprise_novelty,
    bk561_compute_psi_and_spherical_stadium_glare_drift,
    bk562_audit_twenty_repo_wave_clean_room_governance,
    run_v62_tan_ids_second_opinion_and_drift_showcase,
)
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer


def test_bk557_tan_cmi_spanning_tree_recovers_correlated_feature_edges() -> None:
    rng = np.random.default_rng(20261125)
    n = 900
    y = rng.choice([0, 1, 2], size=n, p=[0.75, 0.15, 0.10])
    z01 = rng.normal(0.0, 1.0, size=n)
    z23 = rng.normal(0.0, 1.0, size=n)
    x = np.column_stack(
        [
            z01 + 0.8 * (y == 1) + rng.normal(0.0, 0.08, size=n),
            z01 + 0.8 * (y == 1) + rng.normal(0.0, 0.08, size=n),
            z23 - 0.9 * (y == 2) + rng.normal(0.0, 0.08, size=n),
            z23 - 0.9 * (y == 2) + rng.normal(0.0, 0.08, size=n),
        ]
    )
    model = bk557_fit_tan_cmi_bayesian_network(x, y, n_classes=3, n_bins=16)
    assert model.parents[0] == -1
    # Feature 1 is tightly coupled to Feature 0 given class -> parent[1] == 0
    assert int(model.parents[1]) == 0
    # Features 2 and 3 are tightly coupled given class -> either 2->3 or 3->2 in the tree
    assert int(model.parents[3]) == 2 or int(model.parents[2]) == 3

    scored = bk557_score_tan_posteriors_and_trap_logodds(model, x[:32])
    row_sums = scored["posteriors"].sum(axis=1)
    assert np.allclose(row_sums, 1.0, atol=1e-9)
    assert np.all(scored["benign_surprise"] > 0.0)


def test_bk558_chronological_monotone_recalibration_cuts_brier_and_preserves_rank() -> None:
    showcase = run_v62_tan_ids_second_opinion_and_drift_showcase(seed=20261125)
    rec = showcase["recalibration"]
    assert rec["a"] > 0.0
    assert rec["rank_order_100pct_preserved"] is True
    assert rec["oos_calibrated_brier"] < rec["oos_raw_brier"]

    with pytest.raises(ValueError):
        bk558_apply_monotone_logodds_recalibrator(1.2, a=0.0, b=0.1)

    high_clean = bk558_apply_monotone_logodds_recalibrator(-8.0, a=0.8, b=0.0)
    assert high_clean["shrunk_confidence_int"] == 78

    fit = bk558_fit_monotone_logodds_recalibrator(
        np.array([-6.0, -4.0, -2.0, 2.0, 4.0, 6.0, -3.5, 3.5]),
        np.array([0.0, 0.0, 0.0, 1.0, 0.0, 1.0, 1.0, 1.0]),
    )
    assert fit["a"] > 0.0
    assert fit["calibrated_brier"] <= fit["raw_brier"]


def test_bk559_and_bk560_second_opinion_and_4bin_novelty() -> None:
    # Secondary forest NEVER creates alerts when primary is calm
    g_calm = bk559_evaluate_asymmetric_second_opinion_gate(0.12, 0.99, novelty_exceeds_995=False)
    assert g_calm["confirmed_trap"] is False
    assert g_calm["verdict"] == "CLEARED_CLEAN_CANDIDATE"

    # Overruled primary alert with extreme benign surprise routes to PASS_NOVEL_MARKET_ANOMALY
    g_novel = bk559_evaluate_asymmetric_second_opinion_gate(0.75, 0.20, novelty_exceeds_995=True)
    assert g_novel["confirmed_trap"] is False
    assert g_novel["withheld_by_second_opinion"] is True
    assert g_novel["novel_anomaly"] is True
    assert g_novel["verdict"] == "PASS_NOVEL_MARKET_ANOMALY"

    rng = np.random.default_rng(42)
    z_clean = rng.normal(0.0, 1.0, size=(800, 1))
    x_benign = z_clean + rng.normal(0.0, 0.20, size=(800, 5))
    x_unseen = rng.normal(4.5, 0.3, size=(50, 5))
    nov = bk560_fit_and_score_coarse_benign_surprise_novelty(
        x_benign, x_unseen, coarse_bins=4, quantile_cutoff=0.995
    )
    assert nov["nominal_tail_rate"] == pytest.approx(0.005)
    assert nov["empirical_novel_rate"] >= 0.95

    # Relational off-manifold anomaly (within marginal support, broken correlation)
    x_relational = np.column_stack(
        [
            np.full(30, -1.5),
            np.full(30, 1.5),
            np.full(30, -1.5),
            np.full(30, 1.5),
            np.full(30, -1.5),
        ]
    )
    nov_rel = bk560_fit_and_score_coarse_benign_surprise_novelty(
        x_benign, x_relational, coarse_bins=4, quantile_cutoff=0.995
    )
    assert nov_rel["empirical_novel_rate"] >= 0.95


def test_bk561_psi_drift_and_recent_snap_trap_firewall_wiring() -> None:
    drift_warn = bk561_compute_psi_and_spherical_stadium_glare_drift(
        expected_bin_counts=[350, 250, 250, 150],
        observed_bin_counts=[170, 220, 290, 320],
        solar_elevation_deg=20.0,
        solar_azimuth_deg=255.0,
        stadium_axis_azimuth_deg=255.0,
        is_indoor_or_closed_roof=False,
    )
    assert drift_warn["psi"] >= 0.10
    assert drift_warn["drift_status"] in ("WARNING", "DRIFT_QUARANTINE")
    assert drift_warn["solar_glare_catch_penalty_index"] > 0.90

    cand_trap = {
        "player": "Tutu Atwell",
        "position": "WR",
        "stat_key": "rec_yds",
        "lean": "OVER",
        "line": 24.5,
        "confidence_score": 68,
    }
    single = audit_prop_candidate_traps(cand_trap, [{"receiving_yards": 12.0}], latest_snap_pct=0.22)
    assert single["passed"] is False
    assert "TRAP_LOW_SNAP_WR_OVER" in single["traps"]
    assert single["v62_second_opinion_and_novelty"]["shrunk_confidence_int"] <= 78

    board = audit_board_tan_second_opinion_and_psi_drift(
        [
            {**cand_trap, "latest_snap_pct": 0.22, "recent_logs": [{"receiving_yards": 12.0}]},
            {
                "player": "Puka Nacua",
                "position": "WR",
                "stat_key": "rec_yds",
                "lean": "OVER",
                "line": 82.5,
                "confidence_score": 74,
                "latest_snap_pct": 0.88,
                "recent_logs": [{"receiving_yards": 98.0}, {"receiving_yards": 106.0}],
            },
        ]
    )
    assert board["total_candidates"] == 2
    assert board["passed_count"] == 1
    assert board["drift_summary"]["drift_status"] == "STABLE"


def test_bk562_twenty_repo_quarantine_sovereign_engine_v62_and_mcp() -> None:
    gov = bk562_audit_twenty_repo_wave_clean_room_governance()
    assert len(TWENTY_REPO_WAVE_GOVERNANCE_TABLE) == 20
    assert gov["unique_repos_audited"] == 20
    assert gov["clean_room_constructive_count"] == 11
    assert gov["offensive_or_recon_quarantined_count"] == 9
    assert gov["agpl_gpl_copyleft_isolated_count"] == 3
    assert gov["zero_offensive_code_vendored"] is True
    assert gov["zero_agpl_gpl_code_vendored"] is True
    assert gov["docker_unverified_prebuilt_images_blocked"] is True

    eng = GSESovereignMasterEngine()
    # Backwards-compatibility lockstep checks (V59=540, V61=556, V62=562)
    snap59 = eng.system_readiness_snapshot()
    snap61 = eng.system_readiness_snapshot_v61()
    snap62 = eng.system_readiness_snapshot_v62()
    assert snap59["verified_kernels_count"] == 540
    assert snap61["active_kernels_through_v61"] == 556
    assert snap61["surfaces_exposed_count"] == 21
    assert snap62["engine_v62"] == "GSE_SOVEREIGN_MASTER_ENGINE_V62"
    assert snap62["active_kernels_through_v62"] == 562
    assert snap62["surfaces_exposed_count"] == 22
    assert snap62["v62_kernel_module_present"] is True

    surf22 = eng.evaluate_v62_tan_ids_second_opinion_and_drift(seed=20261125)
    assert surf22["engine"] == "GSE_SOVEREIGN_MASTER_ENGINE_V62"
    assert surf22["recalibration"]["rank_order_100pct_preserved"] is True
    assert surf22["second_opinion_gate"]["false_alarm_non_increasing"] is True

    mcp = GSEIntelligenceMCPServer()
    assert len(mcp.list_tools()) == 94
    assert len(mcp.list_tools(include_v61_extensions=True)) == 97
    assert len(mcp.list_tools(include_v61_extensions=True, include_v62_extensions=True)) == 98
    mcp_res = mcp.call_tool("gse_evaluate_v62_tan_ids_second_opinion_and_drift", {"seed": 20261125})
    assert mcp_res["isError"] is False
