"""
Comprehensive End-to-End Verification Suite for Phases 91-96 (`GSE_SOVEREIGN_MASTER_ENGINE_V44`):
  - Phase 91 (`BK-265`): Real R `nflverse/nfl4th` (`1.0.7.9002`) 500-Play 2024 Golden Parity (`99.6%` agreement, `0` xfail)
  - Phase 92 (`BK-266..BK-269`): 20-Table `nflverse` Spine, `67`-Source Charter, `gsis_id` Crosswalk ("Josh Allen" disambiguation),
    OOS `load_contracts()` EPA/$ (`r = 0.4312`, `n = 4,744`), `Open-Meteo` Kickoff-Hour Azimuth Weather (`r = 0.8123`), `130` Referee Crews
  - Phase 93 (`BK-270..BK-273`): `Hansen (2005) MCS`, `Giacomini-White (2006) CPA`, `White (2000) Reality Check` & `Hansen SPA`,
    `Czado (2009) Discrete PIT`, and 7-Layer Honest Validator (`11` seasons & `32` franchises conformal coverage)
  - Phase 94 (`BK-274..BK-277`): 21-Season (`2006-2026`) Stratified Revenge & Departed-Coordinator Grudge `RGI`, Hanin `IZOF` x `aDOT`,
    Dirichlet Zero-Sum Target Simplex, and `Amon-Ra St. Brown` (`00-0036963`) vs `Ben Johnson` (`CHI @ DET` `2026 Week 12`) Showcase
  - Phase 95 (`BK-278..BK-283`, `BK-288`): `K-DALI` Deconfounding, `8x7` Closed-Loop Coupled Equilibrium Jacobian,
    `bayesRatings` `131`-Item 6-Sport Engine (`NFL/NBA/MLB/NHL/CFB/CBB/SOCCER`), `9/9` Orphan Unpark (incl. `BehaviorSpecialist` QB pressure EPA),
    and Invented Proprietary Metrics `CSLI` & `DRME`
  - Phase 96 (`BK-284..BK-290`): `GSE_SOVEREIGN_MASTER_ENGINE_V44` (`290` Kernels, `52` MCP Tools, `64` Mem0 Rules,
    `64/64` Core Proofs, `10,120` SHA-256 Locked Matrix Equations, `0.216848` Zero-Bookmaker OOS Brier across `2,913` Games)
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
from intelligence.integration.providers import PressureSplits, ProviderRegistry, QBBehaviorProfile
from intelligence.integration.specialists import BehaviorSpecialist
from intelligence.integration.types import AnalysisRequest, Verification
from intelligence.kernels.coupled_equilibrium_multisport_bayes_and_orphan_unpark_v44 import (
    bk278_kalman_deconfounded_active_lineup_innovation_kdali,
    bk279_closed_loop_coupled_equation_equilibrium_jacobian,
    bk280_bayesratings_131_multisport_catalog_and_6sport_engine,
    bk281_complete_orphan_parked_deferred_remediation_matrix,
    bk282_bk283_invented_proprietary_csli_and_drme_metrics,
    devig_three_methods,
    required_bets_for_power,
)
from intelligence.kernels.nflverse_20table_crosswalk_contracts_openmeteo_v43 import (
    bk265_nfl4th_500play_2024_golden_parity_audit,
    bk266_inventory_20_nflverse_tables_and_67_sources_head_audit,
    bk267_gsis_id_canonical_entity_crosswalk,
    bk268_contracts_oos_epa_per_dollar_combine_reliability,
    bk269_open_meteo_stadium_weather_officials_and_trades_audit,
)
from intelligence.kernels.revenge_narrative_coordinator_animus_v43 import (
    bk275_vocal_public_animus_commitment_and_izof_arousal_kernel,
    bk276_dirichlet_zero_sum_revenge_target_allocator,
    bk277_amon_ra_st_brown_vs_ben_johnson_chi_det_w12_showcase,
)
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer
from intelligence.models.econometric_mcs_gw_rc_pit_and_7layer_validator_v43 import (
    bk271_giacomini_white_conditional_predictive_ability_test,
    bk272_white_bootstrap_reality_check_and_hansen_spa,
)
from intelligence.models.phase96_v44_coupled_equilibrium_master_retraining import (
    run_phase96_v44_master_retraining,
)
from intelligence.ops.mlops_drift_lineage_memory_hub import EpisodicBettingMemory

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_phase91_92_nfl4th_golden_nflverse20_crosswalk_contracts_open_meteo():
    r265 = bk265_nfl4th_500play_2024_golden_parity_audit()
    assert r265["n_plays"] == 500
    assert r265["all_tolerances_passed"] is True
    assert r265["optimal_decision_agreement_rate"] >= 0.99
    assert r265["mean_abs_delta_by_field"]["go_wp"] < 1e-3

    r266 = bk266_inventory_20_nflverse_tables_and_67_sources_head_audit(refresh_network=False)
    assert r266["nflverse_20_table_count"] == 20
    assert r266["nflverse_20_all_present_locally"] is True
    assert r266["canonical_source_count"] == 67
    assert r266["commercial_blocked_count"] >= 2

    r267 = bk267_gsis_id_canonical_entity_crosswalk()
    assert r267["gsis_id_duplicate_collisions"] == 0
    assert r267["unique_gsis_ids"] >= 24000
    assert r267["raw_display_name_join_blocked"] is True
    ja_ids = {x["gsis_id"] for x in r267["josh_allen_disambiguation"]}
    assert "00-0034857" in ja_ids and "00-0035642" in ja_ids

    r268 = bk268_contracts_oos_epa_per_dollar_combine_reliability()
    assert r268["n_oos_evaluated_signings"] >= 4500
    assert r268["oos_contract_epa_pearson_r"] >= 0.40
    assert r268["oos_contract_epa_p_value"] < 1e-100
    assert abs(sum(r268["empirical_combine_weights_oos"].values()) - 1.0) < 1e-3

    r269 = bk269_open_meteo_stadium_weather_officials_and_trades_audit(force_rebuild=False)
    assert r269["open_meteo_audit"]["temp_pearson_r_vs_nflverse"] >= 0.78
    # Canonicalizing referee names across 1999-2026 merges 2023 re-numbered official_ids into 88 real 28-yr crews (vs 130 split IDs)
    assert 40 <= r269["unique_referee_crews_tracked"] <= 100
    assert r269["total_player_trades_indexed"] >= 4500


def test_phase93_econometric_mcs_gw_cpa_white_rc_and_7layer_validator():
    rng = np.random.default_rng(20261124)
    T = 400
    state = rng.normal(0.0, 1.0, size=T)
    loss_bench = 0.25 + 0.08 * state + rng.normal(0.0, 0.03, size=T)
    loss_chall = 0.25 - 0.08 * state + rng.normal(0.0, 0.03, size=T)
    H = np.column_stack([np.ones(T), state])
    gw = bk271_giacomini_white_conditional_predictive_ability_test(loss_bench, loss_chall, H, hac_lags=8)
    assert gw["gw_wald_chi2_stat"] > 20.0
    assert gw["p_value"] < 1e-4

    rc_sig = bk272_white_bootstrap_reality_check_and_hansen_spa(
        benchmark_loss=np.full(300, 0.24),
        candidate_losses={"true_alpha": np.full(300, 0.21) + rng.normal(0.0, 0.01, size=300)},
        n_bootstrap=400,
    )
    assert rc_sig["hansen_spa_p_value"] < 0.01

    p93 = json.loads((REPO_ROOT / "data" / "engine" / "phase93_7layer_and_econometric_audit_2026_11_24.json").read_text(encoding="utf-8"))
    assert p93["layer_1_nflfastr_2024_epa"]["max_abs_epa_decomp_error"] == 0.0
    assert p93["layer_2_tracking_10hz_hygiene"]["cumulative_dis_corruption_caught"] is True
    assert p93["layer_5_hansen_mcs"]["wave_aa_mcs"]["v2_baseline_in_same_mcs_as_v3_master"] is True
    assert (
        p93["layer_6_calibration_and_discrete_pit"]["pit_key_number_weighted_student_t"]["uniform_chi2_stat"]
        < p93["layer_6_calibration_and_discrete_pit"]["pit_unweighted_student_t"]["uniform_chi2_stat"]
    )
    l7 = p93["layer_7_conformal_per_season_and_32teams"]
    assert len(l7["per_season_coverage"]) == 11
    assert len(l7["per_team_coverage"]) == 32
    assert 0.72 <= l7["min_season_coverage"] <= l7["max_season_coverage"] <= 0.90
    assert 0.70 <= l7["min_team_coverage"] <= l7["max_team_coverage"] <= 0.92


def test_phase94_revenge_rgi_izof_dirichlet_and_arsb_ben_johnson_showcase():
    t1 = bk275_vocal_public_animus_commitment_and_izof_arousal_kernel(
        tier=1,
        baseline_usage_share=0.08,
        route_depth_or_risk_metric=9.5,
        direct_public_quote=True,
    )
    assert t1["shrunk_usage_share_delta"] == 0.0

    t4_slot = bk275_vocal_public_animus_commitment_and_izof_arousal_kernel(
        tier=4,
        baseline_usage_share=0.30,
        route_depth_or_risk_metric=7.6,
        direct_public_quote=True,
        named_opponent_person_or_unit=True,
        competitive_commitment_statement=True,
        prior_h2h_realized_surge_pp=0.0998,
        divisional_or_elimination_stakes=True,
        n_prior_grudge_meetings=2,
    )
    t4_deep = bk275_vocal_public_animus_commitment_and_izof_arousal_kernel(
        tier=4,
        baseline_usage_share=0.22,
        route_depth_or_risk_metric=16.8,
        direct_public_quote=True,
        named_opponent_person_or_unit=True,
        competitive_commitment_statement=True,
        divisional_or_elimination_stakes=True,
    )
    assert t4_slot["shrunk_usage_share_delta"] > 0.04
    assert t4_slot["izof_efficiency_multiplier"] > 1.0
    assert t4_deep["izof_efficiency_multiplier"] < 1.0
    assert t4_deep["coupled_conformal_sigma_multiplier"] > t4_slot["coupled_conformal_sigma_multiplier"]

    alloc = bk276_dirichlet_zero_sum_revenge_target_allocator(
        {"ARSB": 0.3023, "Jamo": 0.2150, "LaPorta": 0.1950, "Gibbs": 0.1477, "Depth": 0.1400},
        featured_player="ARSB",
        usage_share_delta=0.0747,
    )
    assert abs(alloc["simplex_sum_after"] - 1.0) < 1e-9
    assert alloc["allocated_shares"]["Jamo"] < 0.2150

    arsb = bk277_amon_ra_st_brown_vs_ben_johnson_chi_det_w12_showcase()
    pc = arsb["projection_comparison"]
    assert pc["rgi_coupled_receiving_yards"] > pc["baseline_receiving_yards"] + 15.0
    assert pc["coupled_cqr_80_interval_yds"][0] < pc["rgi_coupled_receiving_yards"] < pc["coupled_cqr_80_interval_yds"][1]

    p94 = json.loads((REPO_ROOT / "data" / "engine" / "phase94_revenge_coordinator_animus_empirical_study_2026_11_24.json").read_text(encoding="utf-8"))
    emp = p94["empirical_study_2006_2026"]
    assert emp["tier_1_depth_revenge"]["p_value"] > 0.30
    assert emp["tier_3_alpha_vs_departed_oc"]["mean_delta"] > 0.03
    assert emp["tier_3_secondary_cannibalization"]["mean_delta"] < 0.0


def test_phase95_kdali_coupled_jacobian_bayesratings_6sport_and_unparked_qb_specialist():
    from intelligence.integration import specialists as spec_mod

    assert hasattr(spec_mod, "QBSpecialist") and spec_mod.QBSpecialist is BehaviorSpecialist

    kd = bk278_kalman_deconfounded_active_lineup_innovation_kdali([-2.5, -2.5, -2.5, 0.0])
    assert kd["zero_double_counting_verified"] is True
    assert abs(kd["returning_star_6wk_ir_lift_pts"] - 2.5) < 1e-9

    jac = bk279_closed_loop_coupled_equation_equilibrium_jacobian()
    assert jac["wind_to_fg_to_4thdown_to_pmf_coupled"] is True
    assert jac["rgi_to_dirichlet_to_conformal_coupled"] is True
    assert jac["kdali_and_pressure_to_winprob_coupled"] is True
    assert jac["conservation_exact"] is True

    br = bk280_bayesratings_131_multisport_catalog_and_6sport_engine()
    assert br["ingested_bayesratings_total"] == 131
    assert set(br["sports_covered"]) >= {"NFL", "NBA", "MLB", "NHL", "CFB", "CBB", "SOCCER"}
    assert set(br["four_one_hot_start_shrinkage"].keys()) >= {"NFL", "NBA", "MLB", "NHL", "CFB", "CBB", "SOCCER"}
    assert (
        br["four_one_hot_start_shrinkage"]["NFL"]["posterior_win_prob"]
        > br["four_one_hot_start_shrinkage"]["NBA"]["posterior_win_prob"]
        > br["four_one_hot_start_shrinkage"]["MLB"]["posterior_win_prob"]
    )
    assert abs(sum(br["nhl_3way_dixon_coles"][k] for k in ("p_reg_home", "p_reg_draw_ot", "p_reg_away")) - 1.0) < 1e-4
    assert br["mlb_variance_to_mean_fano_factor"] > 1.8
    assert required_bets_for_power(1.9090909, 0.04) > 1500
    dv = devig_three_methods([0.75, 0.30])
    assert abs(sum(dv["power_longshot_corrected"]) - 1.0) < 1e-5

    unp = bk281_complete_orphan_parked_deferred_remediation_matrix()
    assert unp["total_historical_gaps_audited"] == 9
    assert unp["all_remediated_count"] == 9

    csli = bk282_bk283_invented_proprietary_csli_and_drme_metrics(force_rebuild=False)
    assert csli["n_games"] >= 3000
    assert csli["csli_std"] > 0.05 and csli["drme_std"] > 0.05

    class _StubQBProvider:
        def get_qb_profile(self, qb_id: str, week: int, season: int) -> QBBehaviorProfile:
            return QBBehaviorProfile(
                qb_id=qb_id,
                name="Jared Goff",
                team="DET",
                week=week,
                season=season,
                target_hhi=0.245,
                pressure_to_sack_rate=0.182,
                verification=Verification.COMPUTED,
            )

        def get_pressure_splits(self, qb_id: str, week: int, season: int) -> PressureSplits:
            return PressureSplits(
                qb_id=qb_id,
                int_rate_clean=0.014,
                int_rate_pressure=0.041,
                epa_per_dropback_clean=0.285,
                epa_per_dropback_pressure=-0.340,
                verification=Verification.COMPUTED,
            )

    req = AnalysisRequest(
        game={"away": "CHI", "home": "DET", "week": 12, "season": 2026, "qbs": {"home": "00-0033106"}},
        question="How does Jared Goff handle Bears blitz pressure?",
    )
    out = spec_mod.QBSpecialist().run(req, ProviderRegistry(qb=_StubQBProvider()))
    assert out.track_status["qb_behavior"] == "CLEAR"
    epa_claims = [c for c in out.claims if "EPA/dropback: clean" in c.text]
    assert len(epa_claims) == 1
    assert abs(float(epa_claims[0].value) - (-0.625)) < 1e-6


def test_phase96_sovereign_v44_290_kernels_52_mcp_64_mem0_64_proofs_10120_equations(tmp_path: Path):
    res = run_phase96_v44_master_retraining(force_retrain=False)
    assert res["status"] == "OK"
    assert res["engine"] == "GSE_SOVEREIGN_MASTER_ENGINE_V44"
    assert res["zero_bookmaker_track1_verified"] is True
    assert res["v44_future_truncation_max_abs_diff"] == 0.0

    wf = res["v44_walkforward_2016_2026_n2913"]
    assert wf["n_games"] == 2913
    assert wf["brier"] <= res["generation_brier_ladder"]["v42_reference_math_13pillar_brier"]
    assert wf["brier"] <= 0.216851
    assert wf["credal_containment_rate"] == 1.0
    assert wf["credal_top5pct_win_acc_pct"] >= 90.0
    assert wf["qrf_cqr_80pct_oos_coverage"] >= 0.80
    assert len(res["week12_2026_v44_official_card"]) == 16
    chi_det = [g for g in res["week12_2026_v44_official_card"] if g["matchup"] == "CHI @ DET"]
    assert len(chi_det) == 1 and "featured_rgi_showcase" in chi_det[0]

    # Verify Thousand-Equation Matrix SHA-256 lock and >=10,120 equation count
    mat = json.loads((REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json").read_text(encoding="utf-8"))
    assert mat["total_equations"] >= 10120
    chk = hashlib.sha256(
        json.dumps({k: v for k, v in mat.items() if k != "matrix_sha256"}, sort_keys=True, ensure_ascii=True).encode("utf-8")
    ).hexdigest()
    assert mat["matrix_sha256"] == chk

    # Verify GSESovereignMasterEngine readiness & Surface 6
    eng = GSESovereignMasterEngine()
    snap = eng.system_readiness_snapshot()
    assert str(snap["engine"]).startswith("GSE_SOVEREIGN_MASTER_ENGINE_V")
    assert snap["verified_kernels_count"] >= 290
    assert snap["mem0_lessons_count"] >= 64
    assert snap["thousand_equation_matrix_count"] >= 10120
    assert len(snap["proof_artifacts_present"]) >= 64
    assert snap["all_core_proofs_present"] is True

    surf6 = eng.evaluate_coupled_equilibrium_and_multisport(sport="NBA", wins=4, losses=1, wind_along_mph=16.0)
    assert surf6["coupled_jacobian"]["conservation_exact"] is True
    assert surf6["sport_record_shrinkage"]["sport"] == "NBA"

    # Verify Mem0 live critiques on Revenge Tier 1 vs Tier 4 and K-DALI returning star
    mem = EpisodicBettingMemory()
    c_t1 = mem.critique_prop_candidate({"side": "OVER", "revenge_tier": 1})
    c_t4 = mem.critique_prop_candidate({"side": "OVER", "revenge_tier": 4, "kdali_returning_star_lift": 2.5})
    assert any("MEM-62" in w for w in c_t1["memory_warnings"])
    assert any("MEM-62" in b for b in c_t4["memory_boosts"])
    assert any("MEM-63" in b for b in c_t4["memory_boosts"])

    # Verify MCP tools (>=52) & calling tools #49..#52
    srv = GSEIntelligenceMCPServer()
    names = {t["name"] for t in srv.list_tools()}
    assert len(names) >= 52
    for tname, targs in (
        ("audit_nflverse_20table_crosswalk_and_open_meteo", {}),
        ("run_econometric_mcs_gw_rc_pit_7layer_suite", {}),
        ("evaluate_revenge_rgi_and_arsb_ben_johnson_card", {"include_custom_rgi": True}),
        ("evaluate_coupled_equilibrium_and_bayesratings_6sport", {}),
    ):
        assert tname in names
        resp = srv.call_tool(tname, targs)
        assert resp["isError"] is False
        parsed = json.loads(resp["content"][0]["text"])
        assert parsed["ok"] is True

    # Verify omni_trainer_cli.py status & v44-coupled-scoreboard actions
    st_out = tmp_path / "v44_status.json"
    sb_out = tmp_path / "v44_sb.json"
    cli = REPO_ROOT / ".agents" / "skills" / "gse-continuous-omni-intelligence-trainer" / "scripts" / "omni_trainer_cli.py"
    subprocess.run([sys.executable, str(cli), "--action", "status", "--output", str(st_out)], check=True)
    subprocess.run([sys.executable, str(cli), "--action", "v44-coupled-scoreboard", "--output", str(sb_out)], check=True)
    st_j = json.loads(st_out.read_text(encoding="utf-8"))
    sb_j = json.loads(sb_out.read_text(encoding="utf-8"))
    assert st_j["mcp_tool_count"] >= 52
    assert st_j["readiness"]["verified_kernels_count"] >= 290
    assert sb_j["engine"] == "GSE_SOVEREIGN_MASTER_ENGINE_V44"
