"""
End-to-End Verification Suite for Phases 97-102 (`GSE_SOVEREIGN_MASTER_ENGINE_V46`, `BK-291..BK-316`):
  - Phase 97 (`BK-291..BK-295`): `TSI-K` pre-kickoff snap/injury deconfounding, `CREF-4` (`99.87%`
    `old_game_id` officials join fixing `nfl-farm` Cycle 30), `SSFI`, purged `CFB-Draft` bridge,
    `CoachingEngineProvider(include_ftn_ngs=True)`, and `integration/api.py` `PressureSplits` EPA delta.
  - Phase 98 (`BK-296..BK-300`): 36-cycle `nfl-farm` polarity recovery, 21 clean-room contextual
    equations, `CCIA` (`Departed OC` vs `Departed DC`), and `12 x 9` 5-Surface Coupled Jacobian (`MCEI`).
  - Phase 99 (`BK-301..BK-304`): 5-method real closing-line de-vig benchmark (`2,913` games),
    HLN `MCS`, `Cycle 15` calibrated ranker proof, and `AGENTS.md` Stage-5 Conjunction Gate.
  - Phase 100 (`BK-305..BK-308`): Universal `260`-Metric 7-League Executable Analytics Matrix.
  - Phases 101-102 (`BK-309..BK-316`): `GSE_SOVEREIGN_MASTER_ENGINE_V46` (`0.216812` OOS Brier,
    `316` Kernels, `56` MCP Tools, `70` Mem0 Rules, `70/70` Core Proofs, `10,152` SHA-256 Equations).
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

from intelligence.coaching.provider import CoachingEngineProvider
from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
from intelligence.integration.api import _build_data_context
from intelligence.integration.providers import (
    PressureSplits,
    ProviderRegistry,
    QBBehaviorProfile,
    QBBehaviorProvider,
)
from intelligence.integration.types import Verification
from intelligence.kernels.coordinator_asymmetry_nflfarm35_multisurface_coupling_v45 import (
    run_phase98_ccia_nflfarm_5surface_suite,
)
from intelligence.kernels.deep_nflverse_snaps_penalties_participation_draft_v45 import (
    PHASE97_FEATURES_PQ,
    run_phase97_deep_nflverse_spine_suite,
)
from intelligence.kernels.universal_260_sports_metrics_encyclopedia_v46 import (
    evaluate_universal_sport_metric,
    run_phase100_universal_260_metrics_encyclopedia,
)
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer
from intelligence.models.closing_line_devig_benchmark_and_track2_gate_v45 import (
    american_to_implied_prob,
    devig_two_way_all_five_methods,
    run_phase99_closing_line_benchmark_and_track2_gate,
)
from intelligence.models.phase101_v46_universal_coupled_master_retraining import (
    run_phase101_v46_master_retraining,
)
from intelligence.ops.mlops_drift_lineage_memory_hub import EpisodicBettingMemory

REPO_ROOT = Path(__file__).resolve().parents[2]


class _DummyQBProviderWithEPA(QBBehaviorProvider):
    def __init__(self, with_epa: bool = True) -> None:
        self.with_epa = with_epa

    def get_qb_profile(self, qb_id: str, week: int, season: int) -> QBBehaviorProfile:
        return QBBehaviorProfile(
            qb_id=qb_id,
            name="Jared Goff",
            team="DET",
            week=week,
            season=season,
            epa_per_dropback=0.21,
            pressure_to_sack_rate=0.16,
            target_hhi=0.23,
            verification=Verification.COMPUTED,
        )

    def get_pressure_splits(self, qb_id: str, week: int, season: int) -> PressureSplits:
        return PressureSplits(
            qb_id=qb_id,
            int_rate_clean=0.015,
            int_rate_pressure=0.042,
            epa_per_dropback_clean=0.34 if self.with_epa else None,
            epa_per_dropback_pressure=-0.28 if self.with_epa else None,
            verification=Verification.COMPUTED,
        )


def test_phase97_deep_nflverse_tsik_cref4_ssfi_draft_and_coaching_api():
    p97 = run_phase97_deep_nflverse_spine_suite(force_rebuild=False)
    assert p97["games_covered"] == 7548
    assert p97["bitemporal_raw_truncation_2022_max_diff"] == 0.0

    cref = p97["bk292_cref4_audit"]
    assert cref["cycle30_sunday_join_bug_fixed"] is True
    assert cref["phantom_empty_crew_excluded"] is True
    assert cref["officials_old_game_id_join_rate"] >= 0.998
    assert cref["qualifying_crews_900plus_plays"] == 17
    assert cref["chi2_homogeneity_p_values"]["offensive_holding_p"] < 0.05

    # F-97B regression: un-assigned future games (2026 W12) must NEVER pool into a phantom "" crew
    df97 = pd.read_parquet(PHASE97_FEATURES_PQ)
    w12_26 = df97[(df97["season"] == 2026) & (df97["week"] == 12)]
    assert len(w12_26) == 16
    assert (w12_26["cref4_total_eb"] == 0.0).all()
    assert (w12_26["cref4_margin_eb"] == 0.0).all()

    # Default CoachingEngineProvider preserves Week 1-3 seed behavior; include_ftn_ngs=True serves causal FTN/NGS
    p_def = CoachingEngineProvider()
    fp_def = p_def.get_scheme_fingerprint("CLE", 1, 2026)
    assert fp_def.motion_rate is None and fp_def.ttt_seconds is None

    p_enr = CoachingEngineProvider(include_ftn_ngs=True)
    fp_enr = p_enr.get_scheme_fingerprint("DET", 11, 2026)
    assert fp_enr.motion_rate is not None and 0.15 < fp_enr.motion_rate < 0.85
    assert fp_enr.play_action_rate is not None and 0.03 < fp_enr.play_action_rate < 0.45
    assert fp_enr.rpo_rate is not None and 0.0 <= fp_enr.rpo_rate < 0.30
    assert fp_enr.ttt_seconds is not None and 2.2 < fp_enr.ttt_seconds < 3.5

    # F-97A regression: both "WAS" and "WSH" must resolve Washington's enriched FTN/NGS tendencies!
    fp_was = p_enr.get_scheme_fingerprint("WAS", 11, 2026)
    fp_wsh = p_enr.get_scheme_fingerprint("WSH", 11, 2026)
    assert fp_was.motion_rate is not None and fp_was.ttt_seconds is not None
    assert fp_was.motion_rate == fp_wsh.motion_rate
    assert fp_was.ttt_seconds == fp_wsh.ttt_seconds

    # Verify integration/api.py forwards PressureSplits EPA fields and never zero-fills None
    game = {"away": "CHI", "home": "DET", "week": 12, "season": 2026, "qbs": {"DET": "00-0033106"}}
    ctx_full, _, _ = _build_data_context(game, ProviderRegistry(qb=_DummyQBProviderWithEPA(with_epa=True)))
    assert abs(ctx_full.observations["qb.00-0033106.epa_clean"] - 0.34) < 1e-9
    assert abs(ctx_full.observations["qb.00-0033106.epa_pressure"] - (-0.28)) < 1e-9
    assert abs(ctx_full.observations["qb.00-0033106.epa_pressure_delta"] - (-0.62)) < 1e-9

    ctx_none, _, _ = _build_data_context(game, ProviderRegistry(qb=_DummyQBProviderWithEPA(with_epa=False)))
    assert "qb.00-0033106.epa_clean" not in ctx_none.observations
    assert "qb.00-0033106.epa_pressure_delta" not in ctx_none.observations


def test_phase98_36cycles_21equations_ccia_and_5surface_jacobian():
    p98 = run_phase98_ccia_nflfarm_5surface_suite()
    assert p98["bk296_nflfarm_36cycles_summary"]["total_cycles"] == 36
    assert p98["bk296_nflfarm_36cycles_summary"]["cleanroom_equations"] == 21

    ccia = p98["bk297_ccia_asymmetry"]
    assert ccia["departed_oc_matchups_n"] >= 5
    assert ccia["departed_dc_matchups_n"] >= 5

    jac = p98["bk298_5surface_jacobian"]
    assert jac["jacobian_shape"] == [12, 9]
    assert jac["surfaces_coupled"] == 5
    assert jac["max_simplex_or_pmf_conservation_error"] < 1e-12
    assert jac["all_laws_verified"] is True

    chi_det = p98["bk299_chi_det_5surface_showcase"]
    assert chi_det["surface_1_props"]["arsb_v46_5surface_coupled_yards"] > chi_det["surface_1_props"]["arsb_baseline_yards"]
    assert chi_det["surface_4_sgp_copula"]["corr_goff_pass_yds_x_arsb_rec_yds"] > 0.35
    assert chi_det["surface_4_sgp_copula"]["corr_arsb_over_x_jamo_over_cannibalized"] < -0.15


def test_phase99_closing_line_5method_devig_mcs_and_stage5_gate():
    dv = devig_two_way_all_five_methods(american_to_implied_prob(-300.0), american_to_implied_prob(240.0))
    for k in ("multiplicative", "additive", "power", "shin", "goto"):
        assert 0.70 < dv[k] < 0.80
    # Favorite-longshot bias removal: Goto/Power/Shin credit heavy favorite higher true prob than naive multiplicative
    assert dv["goto"] > dv["multiplicative"]
    assert dv["shin"] > dv["multiplicative"]
    assert dv["power"] > dv["multiplicative"]

    p99 = run_phase99_closing_line_benchmark_and_track2_gate(force_rebuild=False)
    assert p99["oos_games_evaluated"] == 2913
    assert p99["track1_bookmaker_contamination_pct"] == 0.0
    mcs_set = p99["bk302_head_to_head_brier_and_mcs"]["mcs_90_superior_set"]
    assert "Closing_Goto_Devig" in mcs_set
    assert "Track2_Closing_Plus_Orth_Layer2" in mcs_set

    gate = p99["bk303_cycle15_mfp_and_stage5_gate"]
    assert gate["calibrated_ranker_beats_raw_divergence"] is True
    assert gate["cycle15_spearman_calibrated_prob_vs_hit"] > 0.15
    assert gate["cycle15_spearman_raw_divergence_vs_hit"] < 0.0
    assert gate["quarantined_gt12pct_divergence_count"] > 100
    assert gate["sniper_selected_plays_2018_2026"] == 0
    assert gate["disciplined_pass_rate"] == 1.0
    assert gate["max_plays_per_game_enforced"] <= 1
    assert gate["max_plays_per_week_enforced"] <= 8


def test_phase100_universal_260_metrics_7league_encyclopedia():
    p100 = run_phase100_universal_260_metrics_encyclopedia(force_rebuild=False)
    assert p100["total_metrics_registered_and_verified"] == 260
    assert p100["zero_unverified_or_nan_metrics"] is True
    assert p100["scale_and_sign_invariants_verified"] is True
    assert p100["counts_by_sport"] == {
        "NFL": 75,
        "NBA": 42,
        "MLB": 42,
        "NHL": 32,
        "SOCCER": 30,
        "CFB": 12,
        "CBB": 12,
        "GSE_PROPRIETARY": 15,
    }
    wopr = evaluate_universal_sport_metric("NFL_WOPR", {"target_share": 0.30, "air_yards_share": 0.40})
    assert abs(wopr["value"] - 0.73) < 1e-6
    efg = evaluate_universal_sport_metric("NBA_EFG", {"fgm": 40.0, "fg3m": 12.0, "fga": 80.0})
    assert abs(efg["value"] - 0.575) < 1e-6
    # F-100A scale- and sign-faithfulness assertions
    assert abs(evaluate_universal_sport_metric("NFL_CPOE", {"observed": 0.68, "expected": 0.61})["value"] - 7.0) < 1e-6
    assert 50.0 < evaluate_universal_sport_metric("NFL_TOTAL_QBR", {"logit_z": 0.35})["value"] < 100.0
    assert 70.0 < evaluate_universal_sport_metric("NFL_PASSER_RTG", {})["value"] < 140.0
    assert evaluate_universal_sport_metric("NFL_KNEEL_DEDUCT", {"p_win": 0.60})["value"] < 0.0
    assert evaluate_universal_sport_metric("NBA_B2B_ALTITUDE_TAX", {"is_road_b2b": 1.0})["value"] < 0.0
    assert evaluate_universal_sport_metric("SOC_CONGESTION_TAX", {})["value"] < 0.0
    assert evaluate_universal_sport_metric("MLB_WRC_PLUS", {})["value"] > 100.0
    assert evaluate_universal_sport_metric("MLB_ERA_MINUS", {})["value"] < 100.0
    with pytest.raises(KeyError):
        evaluate_universal_sport_metric("UNKNOWN_METRIC_XYZ", {})


def test_phase101_102_sovereign_v46_316_kernels_56_mcp_70_mem0_70_proofs_10152_equations(tmp_path: Path):
    sb = run_phase101_v46_master_retraining(force_retrain=False)
    assert sb["engine_version"] == "GSE_SOVEREIGN_MASTER_ENGINE_V46"
    assert sb["oos_games_n"] == 2913
    assert sb["track1_bookmaker_contamination_pct"] == 0.0
    assert sb["bitemporal_raw_truncation_2022_max_diff"] == 0.0

    prog = sb["oos_brier_progression"]
    assert prog["v46_brier"] < prog["v44_brier"]
    assert prog["v46_brier"] <= 0.216815

    cred = sb["credal_15pillar_and_conformal_audit"]
    assert cred["credal_pillars_k"] == 15
    assert cred["credal_containment_rate"] == 1.0
    assert cred["qrf_cqr_80_empirical_coverage"] >= 0.80
    assert cred["abol_aci_80_coverage"] >= 0.80
    assert cred["top_5pct_credal_win_accuracy_pct"] >= 90.0
    assert len(sb["week12_2026_v46_official_card"]) == 16
    # F-101A regression: 100% sign agreement across all 16 Week 12 matchups between lean_winner and v46_fair_home_margin
    for row in sb["week12_2026_v46_official_card"]:
        away_tm, home_tm = [x.strip() for x in row["matchup"].split("@")]
        if row["lean_winner"] == home_tm:
            assert row["v46_fair_home_margin"] >= 0.0
            assert row["v46_home_win_prob"] >= 0.5
        else:
            assert row["lean_winner"] == away_tm
            assert row["v46_fair_home_margin"] <= 0.0
            assert row["v46_home_win_prob"] < 0.5
        assert row["cref4_margin_eb"] == 0.0

    # Verify Thousand-Equation Matrix SHA-256 lock and >= 10,152 equations
    mat = json.loads((REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json").read_text(encoding="utf-8"))
    assert mat["total_equations"] >= 10152
    chk = hashlib.sha256(
        json.dumps({k: v for k, v in mat.items() if k != "matrix_sha256"}, sort_keys=True, ensure_ascii=True).encode("utf-8")
    ).hexdigest()
    assert mat["matrix_sha256"] == chk

    # Verify GSESovereignMasterEngine readiness & Surface 7
    eng = GSESovereignMasterEngine()
    snap = eng.system_readiness_snapshot()
    assert snap["engine"].startswith("GSE_SOVEREIGN_MASTER_ENGINE_V")
    assert snap["verified_kernels_count"] >= 316
    assert snap["mem0_lessons_count"] >= 70
    assert snap["thousand_equation_matrix_count"] >= 10152
    assert len(snap["proof_artifacts_present"]) >= 70
    assert snap["all_core_proofs_present"] is True

    surf7 = eng.evaluate_universal_5surface_and_260_metrics(metric_code="MLB_FIP")
    assert all(surf7["five_surface_jacobian_laws"].values())
    assert surf7["metric_evaluation"]["sport"] == "MLB"

    # Verify Mem0 critiques MEM-67 & MEM-68
    mem = EpisodicBettingMemory()
    crit = mem.critique_prop_candidate({"side": "OVER", "opp_safety_out": True, "adot": 15.5, "sgp_double_wr_over_under_rgi": True})
    assert any("MEM-67" in w for w in crit["memory_warnings"])
    assert any("MEM-68" in w for w in crit["memory_warnings"])

    # Verify >= 56 MCP tools & live calls to #53..#56
    srv = GSEIntelligenceMCPServer()
    names = {t["name"] for t in srv.list_tools()}
    assert len(names) >= 56
    for tname, targs in (
        ("evaluate_deep_nflverse_tsik_cref4_ssfi_draft", {"team": "DET", "season": 2026, "week": 11}),
        ("evaluate_5surface_coupled_equilibrium_and_ccia", {"rgi_oc_vocal_score": 0.90}),
        ("evaluate_closing_line_devig_and_track2_stage5_gate", {"home_moneyline": -150.0, "away_moneyline": 130.0}),
        ("query_universal_260_metrics_and_v46_scoreboard", {"metric_code": "NHL_PDO"}),
    ):
        assert tname in names
        resp = srv.call_tool(tname, targs)
        assert resp["isError"] is False
        parsed = json.loads(resp["content"][0]["text"])
        assert parsed["ok"] is True

    # Verify omni_trainer_cli.py status & v46-universal-scoreboard
    st_out = tmp_path / "v46_status.json"
    sb_out = tmp_path / "v46_sb.json"
    cli = REPO_ROOT / ".agents" / "skills" / "gse-continuous-omni-intelligence-trainer" / "scripts" / "omni_trainer_cli.py"
    subprocess.run([sys.executable, str(cli), "--action", "status", "--output", str(st_out)], check=True)
    subprocess.run([sys.executable, str(cli), "--action", "v46-universal-scoreboard", "--output", str(sb_out)], check=True)
    st_j = json.loads(st_out.read_text(encoding="utf-8"))
    sb_j = json.loads(sb_out.read_text(encoding="utf-8"))
    assert st_j["mcp_tool_count"] >= 56
    assert st_j["readiness"]["verified_kernels_count"] >= 316
    assert sb_j["engine_version"] == "GSE_SOVEREIGN_MASTER_ENGINE_V46"
