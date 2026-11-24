"""
Phase 46 (V17) Unit & Integration Tests:
  - GSE-Omega v2.0 First-Principles Engine (BK-93..BK-96)
  - Discrete Key-Number Margin PMF, Boole-Frechet 100% Coherence, Graph R_eff & XX/100 Conviction, ACI Bands
  - 96 Verified Kernels, 26 MCP Tools, 26 Mem0 Rules, GSE_SOVEREIGN_MASTER_ENGINE_V17
"""

from __future__ import annotations

import json
from pathlib import Path

from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer
from intelligence.models.gse_omega_v2_engine import (
    GSEOmegaNFLEngine,
    bk93_key_number_ats_and_ml_probs,
    bk95_schedule_graph_effective_resistance_and_laplacian,
    bk96_adaptive_conformal_inference_bands,
    check_boole_frechet_coherence,
    compute_conviction_badge,
    run_self_test,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_gse_omega_v2_builtin_self_test_and_bk93_bk96():
    assert run_self_test() == 0

    # BK-93 Key-Number PMF: +3 and +7 carry elevated mass and exact push probability on -3.0
    kn = bk93_key_number_ats_and_ml_probs(mu_home_margin=4.2, home_spread_line=-3.0)
    assert kn["p_home_ml"] > 0.58
    assert kn["p_ats_push"] > 0.04
    assert kn["key_number_3_mass"] > 0.08

    # BK-94 Boole-Frechet coherence projection corrects contradictory prob/margin pairs
    p_coh, ok = check_boole_frechet_coherence(p_home=0.42, mu_margin=3.5, pmf_win_prob=0.61)
    assert ok is True
    assert p_coh > 0.50

    # BK-95 Schedule Graph R_eff & Keynesian XX/100 badge shrinkage
    games = [("BUF", "MIA", 14.0), ("KC", "BUF", 3.0), ("BAL", "KC", -4.0), ("MIA", "BAL", -10.0)]
    gr = bk95_schedule_graph_effective_resistance_and_laplacian(games, "KC", "MIA")
    assert gr["lap_diff"] > 0.0
    assert gr["r_eff"] > 0.0
    c_tight, b_tight = compute_conviction_badge(0.75, effective_resistance=0.11)
    c_thin, b_thin = compute_conviction_badge(0.75, effective_resistance=0.40)
    assert c_tight > c_thin
    assert b_tight.endswith("/100") and b_thin.endswith("/100")

    # BK-96 ACI sequential bands hit target coverage cleanly
    aci = bk96_adaptive_conformal_inference_bands([float((i * 7) % 23) for i in range(150)], target_alpha=0.20)
    assert aci["valid"] is True
    assert 72.0 <= aci["realized_aci_coverage_pct"] <= 88.0


def test_phase46_causal_oos_proof_and_96_kernels_26_mcp_26_mem0():
    p = REPO_ROOT / "data" / "engine" / "phase46_gse_omega_v2_causal_proof_v17_2026_11_23.json"
    assert p.exists()
    d = json.loads(p.read_text(encoding="utf-8"))
    assert d["zero_bookmaker_anchoring"] is True
    assert d["oos_2020_2026_summary"]["n_oos_games"] >= 1700
    assert d["oos_2020_2026_summary"]["all_games_ml_hit_pct"] >= 64.0
    assert d["oos_2020_2026_summary"]["boole_frechet_coherence_pass_pct"] == 100.0
    assert abs(d["bk96_aci_80_conformal_bands"]["coverage_gap_pp"]) < 1.5
    assert abs(d["bk96_aci_90_conformal_bands"]["coverage_gap_pp"]) < 1.5
    assert d["bk93_key_number_ats_brier_audit"]["pmf_beats_gaussian_on_key_numbers"] is True

    # Monotonic XX/100 conviction ladder check
    hits = [t["hit_pct"] for t in d["keynesian_xx100_conviction_ladder"]]
    assert hits == sorted(hits)
    assert hits[-1] >= 80.0

    eng = GSESovereignMasterEngine()
    snap = eng.system_readiness_snapshot()
    assert snap["engine"].startswith("GSE_SOVEREIGN_MASTER_ENGINE_V1")
    assert snap["verified_kernels_count"] >= 96
    assert snap["mem0_lessons_count"] >= 26
    assert snap["all_core_proofs_present"] is True

    srv = GSEIntelligenceMCPServer()
    names = {t["name"] for t in srv.list_tools()}
    assert len(names) >= 26
    assert "evaluate_bk93_bk96_gse_omega_v2_pmf_coherence_aci" in names

    r = srv.call_tool(
        "evaluate_bk93_bk96_gse_omega_v2_pmf_coherence_aci",
        {
            "away_team": "MIA",
            "home_team": "BUF",
            "feature_dict": {"elo_diff": 9.5, "ts_diff": 8.2, "lap_diff": 8.0, "qb_epa_diff": 0.08, "r_eff": 0.125},
            "home_spread_line": -6.5,
        },
    )
    assert r["isError"] is False
    payload = json.loads(r["content"][0]["text"])
    assert payload["omega_forecast"]["boole_frechet_coherent"] is True
    assert payload["omega_forecast"]["conviction_score"].endswith("/100")
    assert payload["bk93_key_number_ats"]["p_home_ml"] > 0.50
