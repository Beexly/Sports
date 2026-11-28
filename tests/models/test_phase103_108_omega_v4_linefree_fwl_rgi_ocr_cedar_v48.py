"""
End-to-End Verification Suite for Phases 103-108 (`GSE_SOVEREIGN_MASTER_ENGINE_V48`, `BK-317..BK-342`):
  - Phase 103 (`BK-317..BK-321`): `GSE-Omega v4.0` Switching-LDS (`0.64/0.972` QB decay, `0.58x`
    `<130`-play backup loss damping), `Nov 19 TNF` (`2026_11_IND_HOU`) standings leak subtraction,
    Online Two-Team FTN Ridge Deconvolution (`<= 10.617` modern FTN Total MAE), Harvey (1976)
    Multiplicative-Heteroskedastic `N-ACI` (`>= 2.18` yd Winkler reduction across `7,166` OOS RFID
    player-weeks), and `arXiv:2501.05873` + `2606.03332` / `2608.28482` Schervish proper scoring.
  - Phase 104 (`BK-322..BK-325`): Line-Free Spec `K01` (`SCOP` monotone survival density) & `K07`
    (`FWL` internal state-space orthogonalization + drive-clustered Marchenko-Pastur + Lowdin + PID).
  - Phase 105 (`BK-326..BK-329`): Closed-Loop `16x12` Revenge `RGI` Equilibrium (`Min-Cost Flow`
    target conservation, `Hanin IZOF` over-arousal damping, and `2025 W2/W18` `ARSB` vs `Ben Johnson`
    asymmetric ex-coordinator familiarity decay).
  - Phase 106 (`BK-330..BK-334`): `alibaba/open-code-review` `ocr delegate`, `axv2_` `0600` air-gap,
    `AWS Cedar` + `SymPy` symbolic proofs, `ModelOpt INT8 PTQ` drift, `OpenAlex` canonical works,
    and `NFL Big Data Bowl 2027` clean-room commercial block.
  - Phases 107-108 (`BK-335..BK-342`): `GSE_SOVEREIGN_MASTER_ENGINE_V48` (`< 0.216812` OOS Brier,
    `342` Kernels, `60` MCP Tools, `76` Mem0 Rules, `76/76` Core Proofs, `10,184` SHA-256 Equations).
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
from intelligence.kernels.closed_loop_rgi_ortools_izof_familiarity_jacobian_v47 import (
    bk326_min_cost_flow_target_conservation,
    bk327_hanin_izof_over_arousal_damping,
    run_phase105_closedloop_rgi_suite,
)
from intelligence.kernels.linefree_k01_k07_fwl_mp_lowdin_pid_v47 import (
    bk322_k01_linefree_scop_survival_density,
    run_phase104_linefree_k01_k07_suite,
)
from intelligence.kernels.omega_v4_reconciliation_and_harvey_naci_v47 import (
    run_phase103_omega_v4_and_harvey_naci_suite,
)
from intelligence.mcp.alphaxiv_streamable_http_mcp_client import (
    resolve_alphaxiv_api_key,
    seal_alphaxiv_env_file,
)
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer
from intelligence.models.gse_omega_v4_dynamic_engine import (
    STANDALONE_V4_BUNDLE_JSON,
    run_self_test,
)
from intelligence.models.phase107_v48_omega_fwl_closedloop_master_retraining import (
    run_phase107_v48_master_retraining,
)
from intelligence.ops.deterministic_ocr_cedar_tricorder_modelopt_openalex_v47 import (
    evaluate_cedar_policy_decision,
    run_phase106_governance_and_openalex_suite,
)
from intelligence.ops.mlops_drift_lineage_memory_hub import EpisodicBettingMemory

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_phase103_omega_v4_switching_lds_tnf_leak_ftn_deconv_harvey_naci_and_schervish():
    p103 = run_phase103_omega_v4_and_harvey_naci_suite(force_rebuild=False)
    assert p103["games_covered"] == 7548
    assert p103["bitemporal_raw_truncation_2022_max_diff"] == 0.0

    tnf = p103["bk318_tnf_standings_leak_audit"]
    assert "2026_11_IND_HOU" in tnf["week11_2026_tnf_game_ids"]
    assert tnf["detected_uncleaned_point_diff_leak"] == 14.0
    assert tnf["post_subtraction_standings_leak_diff"] == 0.0
    assert tnf["pre_week11_asof_clean"] is True

    tot = p103["bk319_fast_regime_ftn_deconv_totals"]
    assert tot["modern_ftn_deconv_total_mae_pts"] <= 10.617
    assert tot["modern_ftn_deconv_total_mae_pts"] < tot["phase54_prior_total_mae_pts"]
    assert tot["modern_ftn_deconv_total_mae_pts"] < tot["naive_total_mae_pts"]

    har = p103["bk320_harvey_naci_ngs_receiving"]
    assert har["oos_rfid_player_weeks_evaluated"] >= 7000
    assert 0.78 <= har["coverage_80_harvey_naci"] <= 0.82
    assert 0.88 <= har["coverage_90_harvey_naci"] <= 0.92
    assert har["winkler_80_reduction_yds"] >= 2.18
    assert har["winkler_90_reduction_yds"] >= 2.18
    assert har["exceeds_2p18_yd_winkler_reduction_bar"] is True

    sch = p103["bk321_alphaxiv_distributional_and_schervish"]
    assert abs(sch["soccer_1x2_probs"]["simplex_sum"] - 1.0) < 1e-7
    assert sch["schervish_tailored_proper_scoring"]["strict_propriety_verified"] is True

    bundle = json.loads(STANDALONE_V4_BUNDLE_JSON.read_text(encoding="utf-8"))
    st = run_self_test(bundle)
    assert st["self_test_passed"] is True
    assert st["gbdt_45tree_max_diff"] < 1e-12
    assert st["boole_frechet_pass_count"] == 16


def test_phase104_linefree_k01_scop_and_k07_fwl_mp_lowdin_pid():
    with pytest.raises(ValueError):
        bk322_k01_linefree_scop_survival_density(
            passed_feature_names=("qb_epa_exp_diff", "closing_spread_line"),
            allow_track2_market=False,
        )

    p104 = run_phase104_linefree_k01_k07_suite(force_rebuild=False)
    assert p104["games_covered"] == 7548
    assert p104["track1_market_basis_replaced_with_internal_spine"] is True
    assert p104["k01_failclosed_market_block_verified"] is True
    assert p104["bitemporal_raw_truncation_2022_max_diff"] == 0.0

    k01 = p104["bk322_k01_linefree_scop_surface"]
    assert k01["strict_monotonicity_verified"] is True
    assert k01["unit_mass_error"] < 1e-10

    diag = p104["bk323_bk324_k07_fwl_mp_lowdin_diagnostics"]
    assert diag["max_internal_spine_dot_whitened"] < 1e-5
    assert diag["cross_pillar_orthonormality_max_err"] < 1e-10
    assert p104["bk325_pid_synergy"]["non_negative_pid_atoms_verified"] is True


def test_phase105_closedloop_rgi_mincost_flow_izof_familiarity_and_16x12_jacobian():
    mcf = bk326_min_cost_flow_target_conservation(arsb_target_share_boost=0.042, team_pass_attempts=35.0)
    assert mcf["share_delta_conservation_abs_err"] < 1e-12
    assert mcf["targets_sum_conservation_abs_err"] < 1e-12
    assert mcf["integer_milp_delta_targets_sum"] == 0

    izof = bk327_hanin_izof_over_arousal_damping(arousal_a=0.72)
    assert izof["inverted_u_rollover_verified"] is True
    assert izof["extreme_animus_yards_a1p00"] < izof["peak_zone_yards_a0p68"]

    p105 = run_phase105_closedloop_rgi_suite(force_rebuild=False)
    fam = p105["bk328_ex_coordinator_familiarity_decay"]
    assert len(fam["empirical_2025_det_vs_chi_rematches"]) == 2
    assert fam["empirical_ts_shift_w2_to_w18"] > 0.02
    assert fam["empirical_epa_per_tgt_shift_w2_to_w18"] < -0.50
    assert fam["empirical_asymmetry_confirmed"] is True

    jac = p105["bk329_closed_loop_16x12_jacobian"]
    assert jac["jacobian_shape"] == [16, 12]
    assert jac["jacobian_rank"] == 12
    assert jac["coupled_invariants"]["target_share_zero_sum_max_jacobian_err"] < 1e-12
    assert jac["coupled_invariants"]["all_6_cross_surface_signs_verified"] is True


def test_phase106_ocr_delegate_cedar_sympy_modelopt_openalex_and_alphaxiv_airgap(tmp_path: Path):
    scan_src = (REPO_ROOT / "scripts" / "guardrails" / "secret-scan.mjs").read_text(encoding="utf-8")
    assert "alphaxiv.bearer-token" in scan_src
    assert "axv2_" in scan_src

    seal = seal_alphaxiv_env_file()
    assert seal["sealed"] is True
    assert seal["outside_git_repo"] is True
    if os.name == "posix":
        assert seal["permissions_octal"] == "0o600"
        bad_env = tmp_path / "world_readable_alphaxiv.env"
        bad_env.write_text("ALPHAXIV_API_KEY=\n", encoding="utf-8")
        os.chmod(bad_env, 0o644)
        with pytest.raises(PermissionError):
            resolve_alphaxiv_api_key(explicit_env={}, env_file_override=bad_env)

    p106 = run_phase106_governance_and_openalex_suite(force_rebuild=False)
    assert p106["bk330_ocr_delegate_and_alphaxiv_airgap"]["ocr_binary_outside_git_repo"] is True
    assert p106["bk331_cedar_symbolic_and_tricorder"]["sympy_all_3_identities_proved"] is True
    assert p106["bk331_cedar_symbolic_and_tricorder"]["cedar_8_policy_vectors_verified"] is True
    assert p106["bk331_cedar_symbolic_and_tricorder"]["zero_sacred_or_storefront_mutations"] is True
    assert p106["bk332_nvidia_modelopt_ptq_drift"]["ptq_calibration_gate_pass"] is True
    assert p106["bk333_openalex_and_alphaxiv_26_papers"]["openalex_license_notice_present"] is True
    assert p106["bk333_openalex_and_alphaxiv_26_papers"]["alphaxiv_26_papers_wired_count"] == 26
    assert p106["bk333_openalex_and_alphaxiv_26_papers"]["alphaxiv_manifest_titles_verified"] is True
    manifest_j = json.loads(
        (
            REPO_ROOT
            / "docs"
            / "arxiv-program"
            / "research"
            / "2026-11-24"
            / "alphaxiv_26_papers_ingestion_and_equation_manifest.json"
        ).read_text(encoding="utf-8")
    )
    synth_md = (
        REPO_ROOT
        / "docs"
        / "arxiv-program"
        / "research"
        / "2026-11-24"
        / "openalex_and_alphaxiv_proper_scoring_synthesis.md"
    ).read_text(encoding="utf-8")
    for p_entry in manifest_j["papers"]:
        clean_title = (
            str(p_entry["title"]).replace("\u2014", "--").replace("\u2013", "-").encode("ascii", "replace").decode("ascii")
        )
        assert clean_title in synth_md
    assert p106["bk334_bdb2027_clean_room_isolation"]["clean_room_isolation_verified"] is True
    assert p106["cf17_cf18_cf21_reconciliation"]["cf17_rules_ringfenced"] is True
    assert p106["cf17_cf18_cf21_reconciliation"]["cf18_archive_and_non_clinical_kinematics_verified"] is True
    assert p106["cf17_cf18_cf21_reconciliation"]["cf21_services_verified_count"] == 10
    assert p106["cf17_cf18_cf21_reconciliation"]["cf21_gitea_schema_isolated"] is True
    assert p106["cf17_cf18_cf21_reconciliation"]["cf21_secret_scan_zero_hits"] is True
    dec, _ = evaluate_cedar_policy_decision("serve_commercial_gse", {"dataset": "nfl_bdb_2027_kaggle"})
    assert dec == "DENY"


def test_phase107_108_sovereign_v48_342_kernels_60_mcp_76_mem0_76_proofs_10184_equations(tmp_path: Path):
    sb = run_phase107_v48_master_retraining(force_retrain=False)
    assert sb["engine_version"] == "GSE_SOVEREIGN_MASTER_ENGINE_V48"
    assert sb["oos_games_n"] == 2913
    assert sb["track1_bookmaker_contamination_pct"] == 0.0
    assert sb["bitemporal_raw_truncation_2022_max_diff"] == 0.0

    prog = sb["oos_brier_progression"]
    assert prog["v48_brier"] < prog["v46_brier"]
    assert prog["v48_brier"] < 0.21680
    assert prog["v48_schervish_beta_loss"] < prog["v46_schervish_beta_loss"]
    assert prog["v48_beats_or_ties_v46"] is True

    cred = sb["credal_16pillar_and_conformal_audit"]
    assert cred["credal_pillars_k"] == 16
    assert cred["credal_containment_rate"] == 1.0
    assert cred["qrf_cqr_80_empirical_coverage"] >= 0.80
    assert cred["abol_aci_80_coverage"] >= 0.80
    assert cred["top_5pct_credal_win_accuracy_pct"] >= 90.0
    assert sb["week12_margin_lean_sign_coherence_count"] == 16
    assert len(sb["coupled_equation_dag_12_hubs"]) == 12

    for row in sb["week12_2026_v48_official_card"]:
        away_tm, home_tm = [x.strip() for x in row["matchup"].split("@")]
        if row["lean_winner"] == home_tm:
            assert row["v48_fair_home_margin"] > 0.0
            assert row["v48_home_win_prob"] >= 0.5
        else:
            assert row["lean_winner"] == away_tm
            assert row["v48_fair_home_margin"] < 0.0
            assert row["v48_home_win_prob"] < 0.5

    mat = json.loads((REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json").read_text(encoding="utf-8"))
    assert mat["total_equations"] >= 10184
    chk = hashlib.sha256(
        json.dumps({k: v for k, v in mat.items() if k != "matrix_sha256"}, sort_keys=True, ensure_ascii=True).encode("utf-8")
    ).hexdigest()
    assert mat["matrix_sha256"] == chk

    eng = GSESovereignMasterEngine()
    snap = eng.system_readiness_snapshot()
    assert snap["engine"].startswith("GSE_SOVEREIGN_MASTER_ENGINE_V")
    assert snap["verified_kernels_count"] >= 342
    assert snap["mem0_lessons_count"] >= 76
    assert snap["thousand_equation_matrix_count"] >= 10184
    assert len(snap["proof_artifacts_present"]) >= 76
    assert snap["all_core_proofs_present"] is True

    surf8 = eng.evaluate_v48_closedloop_rgi_and_linefree_k07()
    assert surf8["closed_loop_16x12_jacobian"]["all_6_cross_surface_signs_verified"] is True
    assert surf8["linefree_k01_scop"]["strict_monotonicity_verified"] is True

    mem = EpisodicBettingMemory()
    crit = mem.critique_prop_candidate(
        {"side": "OVER", "arousal_a": 0.90, "ex_oc_rematch_familiarity": True, "prop_stat": "receiving_yards"}
    )
    assert sum(1 for w in crit["memory_warnings"] if "MEM-74" in w) == 2

    srv = GSEIntelligenceMCPServer()
    names = {t["name"] for t in srv.list_tools()}
    assert len(names) >= 60
    for tname, targs in (
        ("evaluate_omega_v4_slds_ftn_deconv_and_harvey_naci", {"p_pred": 0.585}),
        ("evaluate_linefree_k01_k07_fwl_mp_lowdin_pid", {"mu_internal_margin": 2.65}),
        ("evaluate_closedloop_rgi_16x12_jacobian_and_mincost_flow", {"arsb_target_share_boost": 0.0378}),
        ("audit_ocr_cedar_modelopt_openalex_and_v48_scoreboard", {"action": "train_track1", "has_market_col": False}),
    ):
        assert tname in names
        resp = srv.call_tool(tname, targs)
        assert resp["isError"] is False
        parsed = json.loads(resp["content"][0]["text"])
        assert parsed["ok"] is True

    st_out = tmp_path / "v48_status.json"
    sb_out = tmp_path / "v48_sb.json"
    cli = REPO_ROOT / ".agents" / "skills" / "gse-continuous-omni-intelligence-trainer" / "scripts" / "omni_trainer_cli.py"
    subprocess.run([sys.executable, str(cli), "--action", "status", "--output", str(st_out)], check=True)
    subprocess.run([sys.executable, str(cli), "--action", "v48-master-scoreboard", "--output", str(sb_out)], check=True)
    st_j = json.loads(st_out.read_text(encoding="utf-8"))
    sb_j = json.loads(sb_out.read_text(encoding="utf-8"))
    assert st_j["mcp_tool_count"] >= 60
    assert st_j["readiness"]["verified_kernels_count"] >= 342
    assert sb_j["engine_version"] == "GSE_SOVEREIGN_MASTER_ENGINE_V48"
