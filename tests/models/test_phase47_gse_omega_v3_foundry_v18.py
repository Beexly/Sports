"""
Phase 47 (V18) Unit & Integration Tests:
  - GSE-Omega v3.0 Autoresearch-MCTS-AcmeKL-Foundry Engine (BK-97..BK-100)
  - Acme KL+GRPO-LOO, BrowseConf 5-Node Quadrature + Fail-Closed Guard, Agent-R MCTS Splice +
    RD-Agent Gram-Schmidt Orth, PROBAST Cox Calibration + Vickers-Elkin DCA + Paired DM Audit
  - 100 Verified Kernels (BK-01..BK-100), 27 MCP Tools, 27 Mem0 Rules, GSE_SOVEREIGN_MASTER_ENGINE_V18
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer
from intelligence.models.gse_omega_v3_foundry_engine import (
    GSEOmegaV3FoundryEngine,
    QUARANTINED_NON_PREDICTIVE_REPOS,
    acme_kl_grpo_loo_weights,
    agent_r_detect_first_error_and_splice,
    bk98_fail_closed_market_contamination_guard,
    bk99_rd_agent_gram_schmidt_orthogonalize,
    bk100_probast_cox_calibration_and_dm_audit,
    browseconf_epistemic_score_pmf,
    run_self_test,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_gse_omega_v3_foundry_self_test_and_bk97_bk100():
    assert run_self_test() == 0
    assert len(QUARANTINED_NON_PREDICTIVE_REPOS) == 5

    # BK-97: Acme KL-trust-region + GRPO-LOO puts higher mass on lower-loss family
    w = acme_kl_grpo_loo_weights([0.2171, 0.2173, 0.2180, 0.2225])
    assert abs(float(np.sum(w)) - 1.0) < 1e-9
    assert w[0] > w[3]

    # BK-98: Fail-closed market contamination guard blocks spread_line / total_line
    with pytest.raises(ValueError):
        bk98_fail_closed_market_contamination_guard({"elo_diff": 3.0, "spread_line": -3.5})
    p_quad, pmf_q = browseconf_epistemic_score_pmf(mu_margin=6.5, epistemic_sd=2.4)
    assert 0.55 < p_quad < 0.85
    assert abs(float(np.sum(pmf_q)) - 1.0) < 1e-9

    # BK-99: Agent-R first-error-step detector + causal Gram-Schmidt orthogonalizer
    assert agent_r_detect_first_error_and_splice([0.21684, 0.21646, 0.21644, 0.21677]) == 3
    rng = np.random.default_rng(42)
    X_tr = rng.normal(size=(120, 3))
    c_tr = 2.0 * X_tr[:, 0] + rng.normal(scale=0.5, size=120)
    X_ev = rng.normal(size=(40, 3))
    c_ev = 2.0 * X_ev[:, 0] + rng.normal(scale=0.5, size=40)
    o_tr, o_ev = bk99_rd_agent_gram_schmidt_orthogonalize(X_tr, c_tr, X_ev, c_ev)
    assert abs(float(np.corrcoef(X_tr[:, 0], o_tr)[0, 1])) < 0.02
    assert len(o_ev) == 40

    # BK-100: PROBAST Cox calibration + Vickers-Elkin DCA + paired DM test
    p_m = np.clip(rng.uniform(0.20, 0.85, size=400), 0.05, 0.95)
    y = (rng.uniform(0.0, 1.0, size=400) < p_m).astype(float)
    p_base = np.full(400, 0.50)
    audit = bk100_probast_cox_calibration_and_dm_audit(y, p_m, p_baseline=p_base)
    assert 0.70 <= audit["probast_cal_slope"] <= 1.30
    assert audit["dca"]["pt_65"]["positive_net_benefit"] is True
    assert audit["dm_z_vs_baseline"] < -2.0


def test_phase47_causal_proof_100_kernels_27_mcp_27_mem0():
    p = REPO_ROOT / "data" / "engine" / "phase47_gse_omega_v3_foundry_causal_proof_v18_2026_11_24.json"
    assert p.exists()
    d = json.loads(p.read_text(encoding="utf-8"))
    assert d["zero_bookmaker_anchoring"] is True
    assert d["github_25_repos_audit"]["active_dual_use_gse_gsi"] == 20
    assert len(d["github_25_repos_audit"]["quarantined_non_predictive"]) == 5

    # Track A: NFL games coherence, positive DCA across 55..75%, tight ACI coverage
    ta = d["track_a_nfl_games_2020_2026"]
    assert ta["n_oos_games"] >= 1700
    assert ta["v3_foundry"]["boole_frechet_coherence_pass_pct"] == 100.0
    for pt in ("pt_55", "pt_60", "pt_65", "pt_70", "pt_75"):
        assert ta["v3_foundry"]["dca"][pt]["positive_net_benefit"] is True
    assert abs(ta["aci_80_bands"]["coverage_gap_pp"]) < 1.5
    assert abs(ta["aci_90_bands"]["coverage_gap_pp"]) < 1.5

    # Track B: Real Stadium RFID receiver props (Meta-ARE HL=4.5 + Huber beats v2 OLS decisively!)
    tb = d["track_b_rfid_receiver_props_2018_2026"]
    assert tb["oos_player_weeks"] >= 9500
    assert tb["v3_beats_v2_on_rfid_mae"] is True
    assert tb["dm_z_mae_v3_huber_vs_v2_ols"] < -6.0
    assert abs(tb["aci_80_bands"]["coverage_gap_pp"]) < 1.0
    assert abs(tb["aci_90_bands"]["coverage_gap_pp"]) < 1.0

    # Platform totals: >= 100 verified kernels, >= 27 MCP tools, >= 27 Mem0 rules, V1x engine
    eng = GSESovereignMasterEngine()
    snap = eng.system_readiness_snapshot()
    assert snap["engine"].startswith("GSE_SOVEREIGN_MASTER_ENGINE_V1")
    assert snap["verified_kernels_count"] >= 100
    assert snap["mem0_lessons_count"] >= 27
    assert snap["all_core_proofs_present"] is True

    srv = GSEIntelligenceMCPServer()
    names = {t["name"] for t in srv.list_tools()}
    assert len(names) >= 27
    assert "evaluate_bk97_bk100_gse_omega_v3_foundry_kl_dca" in names

    r = srv.call_tool(
        "evaluate_bk97_bk100_gse_omega_v3_foundry_kl_dca",
        {
            "away_team": "BAL",
            "home_team": "HOU",
            "raw_features": {"elo_diff": 7.8, "ts_diff": 6.9, "qb_epa_diff": 0.072, "qb_pass_epa_diff": 0.068, "r_eff": 0.13},
            "family_losses": [0.21715, 0.21727, 0.21781, 0.22190],
            "trajectory_briers": [0.21684, 0.21646, 0.21644, 0.21677],
        },
    )
    assert r["isError"] is False
    payload = json.loads(r["content"][0]["text"])
    assert payload["omega_v3_forecast"]["boole_frechet_coherent"] is True
    assert payload["omega_v3_forecast"]["fail_closed_gate_passed"] is True
    assert payload["omega_v3_forecast"]["conviction_score"].endswith("/100")
    assert payload["bk99_agent_r_first_error_step"] == 3
    assert payload["bk97_acme_kl_grpo_weights"][0] > payload["bk97_acme_kl_grpo_weights"][3]
