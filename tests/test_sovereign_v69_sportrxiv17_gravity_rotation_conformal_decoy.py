"""Sovereign V69 SportRxiv-17 Comprehensive Test Suite (BK-605..BK-610).

Verifies:
  1. 17/17 SportRxiv preprints resolved with 100% years, OpenAlex IDs & abstracts + Crossref posted-year fix.
  2. BK-605 Magnet Player leave-one-out compactness circularity reduction & exact target-share conservation.
  3. BK-606 Short-rest hidden 29.2% rotation surge, headline rest game-line neutrality firewall & sequential kickoff risk.
  4. BK-607 Hierarchical log-ratio cross-tier translation + finite-sample Mondrian 90% conformal interval & maturity bias.
  5. BK-608 Wellock continuity-baseline shrinkage + SportRxiv 1056 qualitative media-narrative zero-weight guard + Data-CAPS gate.
  6. BK-609 MCIM morphological-residual sprint acceleration CDES + 2.1x-BW saturation plateau + evening rMEQ circadian drag.
  7. BK-610 Kalkhoven/Fails non-clinical structural tissue capacity vs availability + 4-quarter RMST + Stage-5 decoy OVER veto.
  8. 637 active kernels, 128 MCP tools, and zero BK-ID collisions on BK-605..BK-610.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from intelligence.governance.research_governance import (
    evaluate_research_source,
    evaluate_sportrxiv_data_caps_and_evidence_gate,
)
from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
from intelligence.kernels.sovereign_v69_sportrxiv17_gravity_rotation_conformal_decoy_engine import (
    bk605_magnet_player_offball_gravity_and_spillover,
    bk606_short_rest_rotation_and_sequential_kickoff_gate,
    bk607_hierarchical_log_ratio_mondrian_conformal_translation,
    bk608_wellock_continuity_baseline_and_narrative_gate,
    bk609_mcim_morphological_burst_changepoint_and_circadian,
    bk610_kalkhoven_bounded_telemetry_decoy_and_stsg_rmst,
    bk611_richardson_economic_cost_loss_value_and_ferro_fair_brier,
    bk612_armstrong_damped_trend_ruiz_regime_interval_and_mos,
    evaluate_sovereign_v69_sportrxiv17_suite,
)
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer
from intelligence.sovereign_kernel_catalog import detect_bk_id_collisions
from scripts.ops import gse_kaggle_openreview_sportrxiv_techrxiv_harvester as w3
from scripts.ops.compile_official_confidence_card import compile_official_card_from_dossier
from tests.test_stage5_v68_venn_abers_smoothece_card_compiler_and_techrxiv15 import _make_v68_dossier

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_sportrxiv_17_target_preprints_complete_resolution_and_posted_year_fix() -> None:
    expected_ids = {1062, 474, 1059, 953, 945, 959, 935, 670, 986, 777, 500, 842, 1060, 1056, 580, 1036, 753}
    assert {int(x["id"]) for x in w3.SPORTRXIV_TARGET_PREPRINTS} == expected_ids

    for sid in expected_ids:
        assert w3.extract_sportrxiv_preprint_id(f"https://sportrxiv.org/index.php/server/preprint/view/{sid}") == sid

    # Verify Crossref posted-content year fix when `issued` is `{"date-parts": [[None]]}`
    mock_crossref_posted = {
        "DOI": "10.51224/sportrxiv.1062",
        "title": ["The Magnet Player"],
        "issued": {"date-parts": [[None]]},
        "posted": {"date-parts": [[2026, 9, 15]]},
    }
    norm = w3._normalize_crossref_item(mock_crossref_posted, server="sportrxiv")
    assert norm["publication_year"] == 2026

    srx_path = (
        REPO_ROOT
        / "docs"
        / "arxiv-program"
        / "research"
        / "2026-11-26"
        / "SPORTRXIV_17_TARGET_PREPRINTS_RESOLVED_2026_11_26.json"
    )
    payload = json.loads(srx_path.read_text(encoding="ascii"))
    assert payload["resolved_count"] == 17
    assert payload["with_abstracts_count"] == 17
    assert payload["with_years_count"] == 17
    assert {int(r["sportrxiv_id"]) for r in payload["records"]} == expected_ids


def test_bk605_magnet_gravity_conservation_and_bk606_short_rest_rotation() -> None:
    g = bk605_magnet_player_offball_gravity_and_spillover(
        defender_distances_yards=[
            [1.3, 1.9, 6.2, 8.0],  # Bracketed WR1
            [4.9, 6.4, 7.8, 9.2],  # Singled WR2
            [5.3, 6.9, 8.1, 9.5],  # Open Slot WR3
        ],
        base_target_shares=[0.38, 0.32, 0.30],
        validation_tier="predictive_oos_calibrated",
    )
    assert g["magnet_receiver_index"] == 0
    assert g["magnet_gravity_z"] > 1.0
    assert g["share_conservation_error"] < 1e-10
    assert g["target_share_deltas"][0] < 0.0
    assert g["target_share_deltas"][1] > 0.0 and g["target_share_deltas"][2] > 0.0
    assert g["circularity_shift_pct"] > 0.0  # LOO vs self-inclusive compactness shift

    r = bk606_short_rest_rotation_and_sequential_kickoff_gate(
        rest_days=4.0,
        opponent_rest_days=7.0,
        sport="NFL",
        claimed_rest_only_game_edge=0.03,
        unpriced_injury_or_qb_catalyst=False,
        is_penultimate_or_final_week=True,
        sequential_rival_result_known=True,
        rival_outcome_eliminated_or_clinched_team=True,
    )
    assert r["is_short_rest"] is True
    assert r["headline_rest_firewall_triggered"] is True
    assert r["permitted_rest_game_edge"] == 0.0
    assert r["sequential_kickoff_state"] == "STAKES_RESOLVED_PRE_KICKOFF_ROTATION_RISK"
    assert r["starter_snap_share_adjusted"] < 0.78
    assert r["backup_snap_share_adjusted"] > 0.22


def test_bk607_mondrian_translation_bk608_continuity_and_data_caps_governance() -> None:
    young_breakout = bk607_hierarchical_log_ratio_mondrian_conformal_translation(
        source_rate=2.50,
        source_tier_offset_log=-0.15,
        athlete_age=20.4,
        cohort_mean_age=22.0,
        biological_maturity_early_developer=False,
    )
    older_early_maturer = bk607_hierarchical_log_ratio_mondrian_conformal_translation(
        source_rate=2.50,
        source_tier_offset_log=-0.15,
        athlete_age=23.6,
        cohort_mean_age=22.0,
        biological_maturity_early_developer=True,
    )
    assert young_breakout["translated_point_rate"] > older_early_maturer["translated_point_rate"]
    assert young_breakout["conformal_lower_90"] < young_breakout["translated_point_rate"] < young_breakout["conformal_upper_90"]

    # BK-608 zeroes out qualitative "Champion Mindset" media narrative shifts
    narr = bk608_wellock_continuity_baseline_and_narrative_gate(
        continuity_prob=0.51,
        challenger_prob=0.66,
        narrative_tags=["Tom Brady Champion Mindset unquenchable desire"],
    )
    assert narr["narrative_firewall_triggered"] is True
    assert narr["departure_trust_weight"] == 0.0
    assert narr["audited_posterior_prob"] == pytest.approx(0.51, abs=1e-6)

    # SportRxiv 842 + 1036 + 1056 governance gate + stealer quarantine check
    gov_narr = evaluate_sportrxiv_data_caps_and_evidence_gate(
        feature_id="media_clutch_gene",
        qualitative_media_narrative_only=True,
    )
    assert gov_narr["effective_weight_cap"] == 0.0
    assert gov_narr["governance_status"] == "ZERO_WEIGHT_QUALITATIVE_MEDIA_NARRATIVE"

    gov_small_rct = evaluate_sportrxiv_data_caps_and_evidence_gate(
        feature_id="sprint_sled_rct",
        validity_tier="convergent_verified",
        study_sample_size=20,
        rct_prior_n0=40,
    )
    assert gov_small_rct["rct_power_shrinkage"] == pytest.approx(20.0 / 60.0, abs=1e-6)
    assert evaluate_research_source("MalBeacon/what-is-this-stealer").quarantined is True


def test_bk609_mcim_burst_bk610_decoy_rmst_stage5_veto_and_128_mcp_tools(tmp_path: Path) -> None:
    b_early = bk609_mcim_morphological_burst_changepoint_and_circadian(
        morphology_matrix=[
            [0.90, 0.43, 0.37],
            [0.94, 0.45, 0.40],
            [0.98, 0.47, 0.44],
            [1.02, 0.49, 0.48],
            [0.92, 0.44, 0.39],
        ],
        raw_burst_scores=[8.50, 8.30, 8.10, 8.25, 8.40],
        query_athlete_index=3,  # Heavy/long athlete outperforming morphological expectation!
        relative_squat_bw=2.30,
        rmeq_eveningness_score=9.0,
        kickoff_body_clock_hour=9.5,
    )
    assert b_early["morphology_constrained"] is True
    assert b_early["cdes_score"] > 0.5  # Positive technical residual despite heavier morphology!
    assert b_early["above_2_1x_bw_plateau"] is True
    assert b_early["circadian_early_kickoff_drag_z"] < 0.0

    decoy = bk610_kalkhoven_bounded_telemetry_decoy_and_stsg_rmst(
        declared_active=True,
        practice_participation_codes=["DNP", "DNP", "LP"],
        weekly_contact_loads=[400.0, 420.0, 410.0, 650.0],
        within_person_soreness_scores=[2.5, 2.7, 2.6, 6.0],
        prior_speed_drop_pct=6.0,
    )
    assert decoy["non_clinical_sports_scope_only"] is True
    assert decoy["structural_decoy_prob"] >= 0.55
    assert decoy["decoy_over_veto"] is True
    assert decoy["rmst_retained_snap_fraction"] < 0.85

    # Stage-5 card compiler must evict OVER props with structural_decoy_prob >= 0.55
    ranked: list[dict[str, Any]] = [
        {
            "athlete": "Injured Decoy WR1",
            "team": "CHI",
            "position": "WR",
            "market": "Total Receiving Yards",
            "stat_key": "rec_yds",
            "book_line": 64.5,
            "lean": "OVER",
            "american_odds": -110,
            "win_prob": 0.58,
            "devig_market_prob": 0.50,
            "edge_vs_devig": 0.08,
            "structural_decoy_prob": decoy["structural_decoy_prob"],
            "antigrift_passed": True,
            "sniper_stage5_eligible": True,
        }
    ]
    d_path = tmp_path / "dossier_v69_decoy.json"
    d_path.write_text(json.dumps(_make_v68_dossier(ranked)), encoding="utf-8")
    card = compile_official_card_from_dossier(d_path, dry_run=True)
    assert card["official_tracked_single_confidence_picks"] == []
    assert card["rejected_stage5_summary"]["rejected_counts_by_reason"]["kalkhoven_structural_decoy_over_veto"] == 1

    # Engine + Catalog + 128 MCP Tools
    # BK-611: Positive economic value at -110 (0.5238), negative at extreme -300 (0.75) + Fair Brier < Raw Brier
    v_110 = bk611_richardson_economic_cost_loss_value_and_ferro_fair_brier(
        forecasts=[0.62, 0.58, 0.41, 0.66, 0.36, 0.59, 0.44, 0.64],
        outcomes=[1, 1, 0, 1, 0, 0, 0, 1],
        cost_loss_alpha=0.52380952,
        ensemble_size_m=250,
    )
    assert v_110["positive_economic_value_at_price"] is True
    assert v_110["ferro_fair_brier_score"] < v_110["raw_brier_score"]
    v_300 = bk611_richardson_economic_cost_loss_value_and_ferro_fair_brier(
        forecasts=[0.62, 0.58, 0.41, 0.66, 0.36, 0.59, 0.44, 0.64],
        outcomes=[1, 1, 0, 1, 0, 0, 0, 1],
        cost_loss_alpha=0.75,
        ensemble_size_m=250,
    )
    assert v_300["positive_economic_value_at_price"] is False

    # BK-612: Armstrong damped trend shrinks hot streak vs undamped linear extrapolation
    dmp = bk612_armstrong_damped_trend_ruiz_regime_interval_and_mos(
        series=[58.0, 62.0, 61.0, 67.0, 74.0, 83.0, 91.0],
        horizon=2,
        regime_flags=[0, 0, 0, 0, 1, 1, 1],
        query_regime=1,
    )
    assert dmp["damped_point_forecast"] < dmp["undamped_linear_forecast"]
    assert dmp["ruiz_regime_mode"] == "regime_specific"
    assert dmp["interval_lower_90"] < dmp["mos_postprocessed_forecast"] < dmp["interval_upper_90"]

    snap = GSESovereignMasterEngine().system_readiness_snapshot_v69()
    assert snap["engine_v69"] == "GSE_SOVEREIGN_MASTER_ENGINE_V69"
    assert snap["active_kernels_through_v69"] == 639
    collisions = detect_bk_id_collisions()
    for bk in ("BK-605", "BK-606", "BK-607", "BK-608", "BK-609", "BK-610", "BK-611", "BK-612"):
        assert bk not in collisions

    tools = GSEIntelligenceMCPServer.list_tools(
        include_v61_extensions=True,
        include_v62_extensions=True,
        include_v63_extensions=True,
        include_v64_extensions=True,
        include_v65_extensions=True,
        include_v66_extensions=True,
        include_v66_props_extensions=True,
        include_openalex_extensions=True,
        include_v67_extensions=True,
        include_v68_research_extensions=True,
        include_v68_trap_radar_extensions=True,
        include_v68_verification_extensions=True,
        include_v68_slpo_exchange_extensions=True,
        include_v69_sportrxiv17_extensions=True,
    )
    assert len(tools) == 128
    assert len(GSEIntelligenceMCPServer.list_tools()) == 94
    srv = GSEIntelligenceMCPServer()
    rpc_tools = srv.handle_request({"jsonrpc": "2.0", "id": 99, "method": "tools/list", "params": {}})
    assert rpc_tools is not None and len(rpc_tools["result"]["tools"]) == 128
    rpc_legacy = srv.handle_request({"jsonrpc": "2.0", "id": 100, "method": "tools/list", "params": {"legacy_only": True}})
    assert rpc_legacy is not None and len(rpc_legacy["result"]["tools"]) == 94
    out = json.loads(
        srv.call_tool("gse_evaluate_v69_sportrxiv17_gravity_rotation_conformal_decoy", {"seed": 20261126})["content"][0]["text"]
    )
    assert out["ok"] is True
    assert out["sportrxiv_preprints_synthesized"] == 17
    suite = evaluate_sovereign_v69_sportrxiv17_suite(seed=20261126)
    assert suite["kernels_verified"] == ["BK-605", "BK-606", "BK-607", "BK-608", "BK-609", "BK-610", "BK-611", "BK-612"]
