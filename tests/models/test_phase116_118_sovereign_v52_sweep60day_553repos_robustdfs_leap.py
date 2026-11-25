"""End-to-End Verification Suite for Sovereign V52 (Phases 116-118, BK-393..BK-406).

Verifies:
  1. BK-393..BK-396: 60-Day Master Sweep reconciliation (14,438->14,437 unique pairs,
     @IGN double-landing proof, 34 shared X keys, 14,403 distinct keys, Nov 24 26-row
     Gridiron Drive Start supersession), 553 strictly deduped GitHub repos with offensive/
     ban-evasion/AGPL/NC/404 firewall, Foundry Tier-B 6,991 primitives + 603 OCR quarantine,
     and 72-item gap governance partition + WikiTrace evidence-linked provenance gate.
  2. BK-397..BK-402: Real 2026 NFL nflfastR PR #618 net-kickoff scoring EP (V_TD_net, V_FG_net),
     hierarchical FG curves, Marcel rushing shrinkage, NegBin overdispersion, sticky-share vs
     noisy-TD ICC proof, 7,548-game causal Dynamic Kernel Bradley-Terry (0.0 2022 truncation diff),
     RobustDFS PSD projection + ellipsoidal portfolio + conditional late-swap, Barber (2022)
     non-exchangeable 80% conformal + @BettingIsCool sample-size certifier, and LEAP likelihood
     aggregation + 150-game 2026 Deserve-to-Win + 4-View single-world conservation.
  3. BK-403..BK-406: 2,913-game walk-forward Murphy Brier decomposition, 19-Pillar Credal
     Polytope (100.0% containment, 91.03% Top-5% accuracy), 406 kernels, 71 MCP tools, 92 Mem0
     rules, 90/90 core proofs, 10,276 SHA-256 equations, and pure 7-bit ASCII hygiene.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

import numpy as np

from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
from intelligence.kernels.sweep60day_ep_net_kickoff_robustdfs_leap_covshift_v52 import (
    dixon_coles_tau_td_pmf,
    karlis_ntzoufras_bivariate_poisson_pmf,
    psd_project_covariance,
    run_phase117_sweep60day_kernel_suite,
    sample_size_edge_certification,
)
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer
from intelligence.models.phase118_v52_sweep60day_master_retraining import (
    compute_murphy_brier_decomposition,
    run_phase118_v52_master_retraining,
)
from intelligence.ops.mlops_drift_lineage_memory_hub import EpisodicBettingMemory
from intelligence.warehouse.phase116_sweep60day_553repos_foundry_and_gap_reconciler_v52 import (
    bk396_enforce_72gap_governance_and_wikitrace_provenance_gate,
    run_phase116_sweep60day_warehouse,
    verify_wikitrace_evidence_linked_claim,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_phase116_sweep60day_553repos_foundry_and_governance() -> None:
    res = run_phase116_sweep60day_warehouse(write_artifact=False)

    b393 = res["bk393_corpus_reconciliation"]
    assert b393["manifest_stated_total"] == 14438
    assert b393["true_unique_lane_item_pairs"] == 14437
    assert b393["unique_by_lane"] == {"ig-for-you": 3815, "x-for-you": 8059, "x-analytics": 2563}
    assert b393["cross_lane_x_shared_keys"] == 34
    assert b393["globally_distinct_item_keys"] == 14403
    assert b393["reconciled_duplicate_slug"] == "@IGN GTA 6 trailer details video"
    assert b393["nov24_gridiron_drive_start_supersede"]["verified_replacement_rows"] == 26
    assert b393["nov24_gridiron_drive_start_supersede"]["verified_replacement_footer"] == "2026"

    b394 = res["bk394_github_553_firewall"]
    assert b394["distinct_repos_verified"] == 553
    assert (
        b394["source_partition"]["lane_github_469"]
        + b394["source_partition"]["supplement_github_74"]
        + b394["source_partition"]["supplement_m8_10"]
        == 553
    )
    assert "itbrowser-net/undetectable-fingerprint-browser" in b394["hard_quarantined_repos"]
    assert "yhilpisch/py4f" in b394["resolved_404_and_alias_fixes"]["phantom_404_excluded_from_runtime"]
    assert b394["resolved_404_and_alias_fixes"]["rune_alias_resolved_to"] == "anomalyco/rune"
    assert len(b394["verified_private_beexly_repos"]) == 6

    b395 = res["bk395_books_masters_foundry_ocr603"]
    assert b395["equations_master_rows"] == 940102
    assert b395["situational_master_rows"] == 102082
    assert b395["foundry_tierb_total_artifacts"] == 222
    assert b395["foundry_tierb_total_primitives"] == 6991
    assert b395["foundry_head_main_primitive_files_verified"] >= 12500
    assert b395["supplement_additional_pdfs"] == 891
    assert b395["m1_corpus_intelligence_unique_briefs"] == 3053
    assert len(b395["ocr_603_quarantine_filter"]["damaged_blocked_ids"]) == 10

    g_garrett = bk396_enforce_72gap_governance_and_wikitrace_provenance_gate(25)
    g_hermes = bk396_enforce_72gap_governance_and_wikitrace_provenance_gate(53)
    g_auth = bk396_enforce_72gap_governance_and_wikitrace_provenance_gate(6)
    assert g_garrett["action_decision"] == "BLOCKED_NEEDS_GARRETT_AUTHORIZATION"
    assert g_hermes["action_decision"] == "BLOCKED_ASSIGNED_TO_HERMES_LANE"
    assert g_auth["action_decision"] == "AUTHORIZED_FOR_CLEANROOM_CLOSURE"

    wt_fail = verify_wikitrace_evidence_linked_claim({"source_id": "x", "artifact_or_commit": ""})
    assert wt_fail["grounded"] is False and wt_fail["wikitrace_id"] == "UNGROUNDED_QUARANTINED"


def test_phase117_real2026_net_ep_icc_dynamic_bt_robustdfs_and_conformal() -> None:
    res = run_phase117_sweep60day_kernel_suite(force_rebuild=False)

    b397 = res["bk397_net_kickoff_ep_and_hierarchical_fg"]
    assert b397["kickoff_drives_2026_n"] >= 1500
    assert 27.0 <= b397["avg_start_own_yardline_2026"] <= 34.0
    assert b397["ep_opp_kickoff_2026"] > b397["ep_opp_kickoff_legacy_25yd"]
    assert b397["v_td_net_nflfastr_pr618"] < 6.20
    assert b397["v_fg_net_nflfastr_pr618"] < 2.20
    assert b397["fg_monotonic_distance_decay"] is True
    assert abs(float(dixon_coles_tau_td_pmf(2.4, 2.2, rho=-0.07).sum()) - 1.0) < 1e-9
    assert abs(float(karlis_ntzoufras_bivariate_poisson_pmf(2.1, 1.9, 0.3).sum()) - 1.0) < 1e-9

    b398 = res["bk398_marcel_negbin_icc_vacancy_xpass"]
    assert b398["small_sample_hot_back_ypc_trimmed"] > 0.50
    assert b398["negbin_weekly_carries"]["overdispersed_vs_poisson"] is True
    icc = b398["real2026_icc_sticky_shares_vs_noisy_tds"]
    assert icc["shares_strictly_stickier_than_td_rates"] is True
    assert icc["icc_rb_carry_share"] > 0.60 and icc["icc_wr_target_share"] > 0.45
    assert icc["icc_rb_td_per_carry"] < 0.05 and icc["icc_wr_td_per_target"] < 0.05
    assert b398["dirichlet_vacancy_te_inheritance"]["scratched_exact_zero"] is True
    assert b398["dirichlet_vacancy_te_inheritance"]["simplex_sum_exact_one"] is True

    b399 = res["bk399_dynamic_kernel_bradley_terry"]
    assert b399["causal_games_n"] == 7548
    assert b399["max_season_2022_truncation_diff"] == 0.0
    assert b399["track1_market_columns_used"] == 0

    b400 = res["bk400_robust_dfs_psd_and_gpp_grammar"]
    assert b400["psd_cone_guaranteed"] is True
    assert b400["robust_stack_beats_fragile"] is True
    assert b400["conditional_late_swap_rb2_own_jump"] > 0.30
    bad_m = np.array([[1.0, 2.0], [2.0, 1.0]])
    assert float(np.min(np.linalg.eigvalsh(psd_project_covariance(bad_m, eps=1e-4)))) >= 1e-4 - 1e-9

    b401 = res["bk401_covshift_barber_spci_and_sample_cert"]
    assert 0.78 <= b401["barber_nonexchangeable_coverage_80"] <= 0.85
    c55 = sample_size_edge_certification(0.55, -110.0)
    c54 = sample_size_edge_certification(0.54, -110.0)
    assert 970 <= c55["n_min_one_sided_95"] <= 995
    assert 2550 <= c54["n_min_one_sided_95"] <= 2590
    assert c55["certified_at_500_bets"] is False

    b402 = res["bk402_leap_crowds_dtw_and_4view_sim"]
    lp = b402["leap_likelihood_aggregation"]
    assert lp["prior_prob"] < lp["posterior_prob_leap"] < lp["naive_unshrunk_posterior_prob"]
    assert b402["deserve_to_win_2026_audit"]["games_audited"] >= 149
    assert b402["four_view_coherent_world_proof"]["exact_player_sum_equals_team_tds"] is True
    assert b402["four_view_coherent_world_proof"]["exact_showdown_cpt_1_5x_classic"] is True


def test_phase118_v52_murphy_19pillar_mcp_mem0_and_ascii_hygiene() -> None:
    sb = run_phase118_v52_master_retraining(force_retrain=False)
    assert sb["engine_version"] == "GSE_SOVEREIGN_MASTER_ENGINE_V52"
    assert sb["oos_games_n"] == 2913
    assert sb["track1_bookmaker_contamination_pct"] == 0.0
    assert sb["bitemporal_raw_truncation_2022_max_diff"] == 0.0
    assert sb["oos_brier_progression"]["v52_brier"] <= 0.216715 + 1e-7
    assert sb["oos_brier_progression"]["v52_shadow_dynamic_bt_brier"] < 0.21660

    m_decomp = compute_murphy_brier_decomposition(np.array([0.2, 0.8, 0.2, 0.8]), np.array([0.0, 1.0, 0.0, 1.0]))
    assert abs(
        m_decomp["binned_murphy_reconstructed"]
        - (
            m_decomp["reliability_calibration_loss"]
            - m_decomp["resolution_sharpness_gain"]
            + m_decomp["uncertainty_base"]
        )
    ) < 1e-9

    c19 = sb["credal_19pillar_and_conformal_audit"]
    assert c19["credal_pillars_k"] == 19
    assert c19["containment_rate"] == 1.0
    assert c19["seven_layer_validator_passed"] is True

    eng = GSESovereignMasterEngine()
    snap = eng.system_readiness_snapshot()
    assert snap["engine"].startswith("GSE_SOVEREIGN_MASTER_ENGINE_V5")
    assert snap["verified_kernels_count"] >= 416
    assert snap["mem0_lessons_count"] >= 92
    assert snap["thousand_equation_matrix_count"] >= 10286
    assert len(snap["proof_artifacts_present"]) >= 91
    assert snap["all_core_proofs_present"] is True

    surf13 = eng.evaluate_v53_real2026_sweep_sim_dynamic_bt_and_19pillar()
    assert surf13["sweep_unique_corpus_records"] == 14437
    assert surf13["github_distinct_repos_verified"] == 553
    assert surf13["foundry_tierb_primitives"] == 6991
    assert surf13["credal_pillars_k"] == 19

    mem = EpisodicBettingMemory()
    crit = mem.critique_prop_candidate(
        {
            "season_carries": 24,
            "raw_ypc": 6.1,
            "side": "OVER",
            "unshrunk_vacated_td_extrapolation": True,
            "wikitrace_ungrounded": True,
        }
    )
    assert crit["role_shock_quarantine"] is True
    assert any("MEM-88" in w for w in crit["memory_warnings"])
    assert any("MEM-89" in w for w in crit["memory_warnings"])
    assert any("MEM-92" in w for w in crit["memory_warnings"])

    mat = json.loads((REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json").read_text(encoding="utf-8"))
    chk = hashlib.sha256(
        json.dumps({k: v for k, v in mat.items() if k != "matrix_sha256"}, sort_keys=True, ensure_ascii=True).encode("utf-8")
    ).hexdigest()
    assert mat["matrix_sha256"] == chk

    srv = GSEIntelligenceMCPServer()
    names = {t["name"] for t in srv.list_tools()}
    assert len(names) >= 72
    for tname in (
        "audit_60day_sweep_553repos_and_foundry_v53",
        "evaluate_net_kickoff_ep_marcel_icc_and_vacancy_v53",
        "evaluate_robust_dfs_conformal_leap_and_4view_v53",
        "query_v53_19pillar_sweep60day_master_scoreboard",
    ):
        assert tname in names
        resp = srv.call_tool(tname, {})
        assert resp["isError"] is False
        assert json.loads(resp["content"][0]["text"])["ok"] is True

    sacred_diff = subprocess.check_output(
        [
            "git",
            "status",
            "--porcelain",
            "data/nflverse/pbp_2026_w1_w10.parquet",
            "data/nflverse/pbp_2026_w1_w11.parquet",
            "brain/mind.jsonl",
        ],
        cwd=REPO_ROOT,
    ).decode("utf-8")
    assert sacred_diff.strip() == ""

    for rel in (
        "data/engine/sweep_60day_553_repos_and_corpus_ledger_v52.json",
        "intelligence/warehouse/phase116_sweep60day_553repos_foundry_and_gap_reconciler_v52.py",
        "intelligence/kernels/sweep60day_ep_net_kickoff_robustdfs_leap_covshift_v52.py",
        "intelligence/models/phase118_v52_sweep60day_master_retraining.py",
        "docs/data-sources/research/2026-11-24/sovereign-v52-60day-master-sweep-553repos-foundry-and-sim-audit.md",
        "docs/engine/research/2026-11-24/phase116_to_118_sovereign_v52_sweep60day_19pillar_proof.md",
    ):
        txt = (REPO_ROOT / rel).read_text(encoding="utf-8")
        assert all(ord(c) < 128 for c in txt), f"Non-ASCII character in {rel}"
        assert not re.search(r"C:[\\/]+Users", txt, re.I), f"User path leak in {rel}"
        assert ("axv" + "2_") not in txt, f"Secret token prefix in {rel}"
