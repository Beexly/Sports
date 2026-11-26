"""Comprehensive TDD-Green & Sovereign V68 Test Suite:
- Stage-5 Card Compiler V66 Cross-Venn-Abers [p0, p1] epistemic gate & SmoothECE sizing (WP-C / REV-03)
- Falsy-zero 0.0 pick'em line & 0.0 edge regression + >12% divergence quarantine + V67 Trap Radar gate
- V67 Hardening: non-PSD empirical correlation survival in BK-591 (REV-04) & repeated-edge averaging in BK-587 (REV-08)
- Wave-3.5: 15/15 IEEE TechRxiv DOIs, 8/8 OpenReview repos (AGPL-3.0 firewall), Boolean/Wildcard/DOI query builder & KGAT/JWT leak guards
- Sovereign V68 BK-599..BK-604 mathematical invariants, UC v1.1 governed KPI parity & 123-tool MCP dispatch.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
from intelligence.kernels.sovereign_v67_hodgerank_blacklitterman_shin_tweedie_copula_frechet import (
    bk587_hodgerank_pairwise_intransitivity,
    bk591_frechet_hoeffding_clayton_sgp_bounds,
)
from intelligence.kernels.sovereign_v68_techrxiv15_slpo_marl_synergy_exchange_engine import (
    bk599_no_free_money_pinsker_vig_friction_gate,
    bk600_slpo_ternary_reference_abstain_calibrator,
    bk601_coma_marl_off_def_shell_counterfactual_advantage,
    bk602_nmf_kinematic_muscular_synergy_asymmetry,
    bk603_purged_walkforward_oof_fold_simplex_and_entropy_search,
    bk604_cftc_exchange_best_execution_and_uc_governed_kpis,
    evaluate_sovereign_v68_smoke_suite,
)
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer
from scripts.ops import gse_ecosystem_connectors_and_credits_auditor as eco_auditor
from scripts.ops import gse_kaggle_openreview_sportrxiv_techrxiv_harvester as w3
from scripts.ops.compile_official_confidence_card import compile_official_card_from_dossier

REPO_ROOT = Path(__file__).resolve().parents[1]


def _make_v68_dossier(ranked_comparisons: list[dict[str, Any]], *, questionable: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    from scripts.ops.gse_v50_5gate_continuous_verifier import CANONICAL_9_STAGE_DAG

    s0_h = "1" * 64
    s1a_h = "2" * 64
    s1b_h = "3" * 64
    s2_h = "4" * 64
    s34_h = "5" * 64
    s5_h = "6" * 64
    return {
        "schema": "gse_connected_workflow_dossier_v2",
        "season": 2026,
        "week": 12,
        "matchup": "CHI @ DET",
        "kickoff_utc": "2026-11-26T17:30:00Z",
        "master_bundle_sha256": "a" * 64,
        "execution_receipt": {
            "schema": "gse_sovereign_execution_receipt_v1",
            "gates_1_to_5_pass": True,
            "dag_stages_count": len(CANONICAL_9_STAGE_DAG),
            "kernels_invoked_count": 625,
            "zero_bookmaker_pre_stage5_verified": True,
            "execution_receipt_sha256": "b" * 64,
        },
        "stage0_roster_and_board_allowlist": {
            "season": 2026,
            "week": 12,
            "confirmed_qb1": {"CHI": "Caleb Williams", "DET": "Jared Goff"},
            "excluded_players_union": [],
            "questionable_players": questionable or [],
            "stage0_receipt_sha256": s0_h,
        },
        "stage1a_coaching_mind_and_schemes": {
            "parent_stage0_receipt_sha256": s0_h,
            "coaching_modules_imported_and_verified": 40,
            "python_31_intelligence_subpackages_and_31_datasets": {
                "intelligence_31_subpackages": {"subpackages_connected_count": 31}
            },
            "stage1a_receipt_sha256": s1a_h,
        },
        "stage1b_5367_equations_pre_sim_review": {
            "parent_stage1a_receipt_sha256": s1a_h,
            "master_situational_reasoning_aggregator": {"streams_executed_count": 22},
            "x_situational_80_rules": {"evaluated_count": 80},
            "stage1b_receipt_sha256": s1b_h,
        },
        "stage2_jev_spine_and_10k_simulation": {
            "parent_stage1b_receipt_sha256": s1b_h,
            "stage2_receipt_sha256": s2_h,
        },
        "stage3_4_conserved_post_sim_projections": {
            "parent_stage2_receipt_sha256": s2_h,
            "derivatives_and_exotics_360": {"quarters": True},
            "injury_decoy_audit": {},
            "stage3_4_receipt_sha256": s34_h,
        },
        "stage5_360_conjunction_gate": {
            "parent_stage3_4_receipt_sha256": s34_h,
            "stage5_receipt_sha256": s5_h,
            "top_15_antigrift_enforced": True,
            "dual_panel_ledger_summary": {
                "panel_a": "15,947 replay",
                "panel_b_official_new_engine_ledger": {"record": "16-5"},
            },
            "game_line_evaluations": [],
            "core_prop_evaluations": [],
            "top_15_ranked_prop_plays": [],
            "coach_first_books_last_and_anchor_parlays": {
                "ranked_prop_comparisons": ranked_comparisons,
                "ranked_two_leg_anchor_parlays": [],
            },
        },
    }


def test_stage5_compiler_v66_venn_abers_smoothece_falsy_zero_and_trap_radar_green(tmp_path: Path) -> None:
    ranked = [
        # 1. Valid V66 + V67 clean candidate on 0.0 exact pick'em spread/line (tests falsy-zero line=0.0 preservation!)
        {
            "athlete": "DJ Moore",
            "team": "CHI",
            "position": "WR",
            "market": "Receiving Matchup Spread",
            "stat_key": "rec_matchup",
            "book_line": 0.0,
            "line": 9.5,  # must NOT overwrite explicit book_line=0.0!
            "lean": "OVER",
            "american_odds": -110,
            "win_prob": 0.59,
            "devig_market_prob": 0.50,
            "edge_vs_devig": 0.09,
            "p0_lower": 0.56,
            "p1_upper": 0.62,  # width 0.06 <= 0.10, p0 > 0.50
            "smooth_ece": 0.025,  # <= 0.080 ceiling
            "customer_badges": ["Red-Zone Target Surge", "Romano CQR internal jargon leak"],
            "antigrift_passed": True,
            "sniper_stage5_eligible": True,
        },
        # 2. Rejected: Venn-Abers epistemic width > 0.10 (0.66 - 0.53 = 0.13)
        {
            "athlete": "Cole Kmet",
            "team": "CHI",
            "position": "TE",
            "market": "Total Receiving Yards",
            "stat_key": "rec_yds",
            "book_line": 36.5,
            "lean": "OVER",
            "american_odds": -110,
            "win_prob": 0.59,
            "devig_market_prob": 0.50,
            "edge_vs_devig": 0.09,
            "p0_lower": 0.53,
            "p1_upper": 0.66,
            "smooth_ece": 0.02,
            "antigrift_passed": True,
            "sniper_stage5_eligible": True,
        },
        # 3. Rejected: Venn-Abers p0_lower <= devig_market_prob (0.49 <= 0.50)
        {
            "athlete": "Rome Odunze",
            "team": "CHI",
            "position": "WR",
            "market": "Total Receiving Yards",
            "stat_key": "rec_yds",
            "book_line": 48.5,
            "lean": "OVER",
            "american_odds": -110,
            "win_prob": 0.56,
            "devig_market_prob": 0.50,
            "edge_vs_devig": 0.06,
            "p0_lower": 0.49,
            "p1_upper": 0.57,
            "smooth_ece": 0.02,
            "antigrift_passed": True,
            "sniper_stage5_eligible": True,
        },
        # 4. Rejected: SmoothECE > 0.080 ceiling (0.095)
        {
            "athlete": "D'Andre Swift",
            "team": "CHI",
            "position": "RB",
            "market": "Total Rushing Yards",
            "stat_key": "rush_yds",
            "book_line": 54.5,
            "lean": "OVER",
            "american_odds": -110,
            "win_prob": 0.58,
            "devig_market_prob": 0.50,
            "edge_vs_devig": 0.08,
            "p0_lower": 0.55,
            "p1_upper": 0.61,
            "smooth_ece": 0.095,
            "antigrift_passed": True,
            "sniper_stage5_eligible": True,
        },
        # 5. Rejected: Falsy-zero edge_vs_devig=0.0 must NOT fall back to wp - devig_p (0.60 - 0.50 = 0.10)!
        {
            "athlete": "Sam LaPorta",
            "team": "DET",
            "position": "TE",
            "market": "Total Receiving Yards",
            "stat_key": "rec_yds",
            "book_line": 42.5,
            "lean": "OVER",
            "american_odds": -110,
            "win_prob": 0.60,
            "devig_market_prob": 0.50,
            "edge_vs_devig": 0.0,
            "antigrift_passed": True,
            "sniper_stage5_eligible": True,
        },
        # 6. Rejected: >12% Edge Divergence Quarantine (0.145)
        {
            "athlete": "David Montgomery",
            "team": "DET",
            "position": "RB",
            "market": "Total Rushing Yards",
            "stat_key": "rush_yds",
            "book_line": 51.5,
            "lean": "OVER",
            "american_odds": -110,
            "win_prob": 0.645,
            "devig_market_prob": 0.50,
            "edge_vs_devig": 0.145,
            "antigrift_passed": True,
            "sniper_stage5_eligible": True,
        },
        # 7. Rejected: V67 Trap Radar HARD_VETO
        {
            "athlete": "Keenan Allen",
            "team": "CHI",
            "position": "WR",
            "market": "Total Receptions",
            "stat_key": "receptions",
            "book_line": 4.5,
            "lean": "OVER",
            "american_odds": -115,
            "win_prob": 0.58,
            "devig_market_prob": 0.50,
            "edge_vs_devig": 0.08,
            "trap_radar_action": "HARD_VETO",
            "antigrift_passed": True,
            "sniper_stage5_eligible": True,
        },
    ]
    d_path = tmp_path / "connected_workflow_dossier_chi_det_week12.json"
    d_path.write_text(json.dumps(_make_v68_dossier(ranked)), encoding="utf-8")

    card = compile_official_card_from_dossier(d_path, dry_run=True)
    singles = card["official_tracked_single_confidence_picks"]
    assert len(singles) == 1
    winner = singles[0]
    assert winner["athlete"] == "DJ Moore"
    assert winner["line"] == 0.0  # book_line=0.0 preserved!
    assert winner["venn_abers_p0"] == 0.56
    assert winner["venn_abers_width"] == 0.06
    assert winner["smooth_ece"] == 0.025
    assert winner["customer_badges"] == ["Red-Zone Target Surge"]  # banned "Romano CQR" stripped!

    rej = card["rejected_stage5_summary"]["rejected_counts_by_reason"]
    assert rej["venn_abers_epistemic_width_exceeded"] == 1
    assert rej["venn_abers_p0_below_devig_market"] == 1
    assert rej["smooth_ece_above_stage5_ceiling"] == 1
    assert rej["below_stage5_min_edge_floor"] == 1
    assert rej["PASS_MODEL_DIVERGENCE_AUDIT"] == 1
    assert rej["trap_radar_hard_veto"] == 1


def test_v67_non_psd_cholesky_survival_and_hodgerank_repeated_edge_averaging() -> None:
    # Indefinite empirical correlation matrix (eigenvalue ~ -0.80) previously crashed np.linalg.cholesky
    indefinite_corr = [
        [1.0, 0.90, 0.90],
        [0.90, 1.0, -0.90],
        [0.90, -0.90, 1.0],
    ]
    sgp = bk591_frechet_hoeffding_clayton_sgp_bounds(
        leg_probs=[0.60, 0.55, 0.52],
        corr_matrix=indefinite_corr,
        lower_tail_dep=0.20,
        n_mc=2000,
    )
    assert sgp["frechet_hoeffding_lower"] <= sgp["joint_sgp_prob"] <= sgp["frechet_hoeffding_upper"]

    # Repeated (0, 1) matchup with opposite margins (+6.0 weight 1, -6.0 weight 1 -> weighted average 0.0)
    hr = bk587_hodgerank_pairwise_intransitivity(
        pairwise_edges=[
            (0, 1, 6.0, 1.0),
            (0, 1, -6.0, 1.0),
            (1, 2, 0.0, 1.0),
            (2, 0, 0.0, 1.0),
        ],
        n_teams=3,
    )
    assert hr["triangle_count"] == 1
    assert hr["max_abs_triangle_curl"] == pytest.approx(0.0, abs=1e-7)


def test_wave35_15_techrxiv_dois_8_openreview_repos_boolean_builder_and_secret_guards() -> None:
    assert len(w3.TECHRXIV_TARGET_DOIS) == 15
    assert len(w3.OPENREVIEW_GITHUB_REPOS) == 8
    assert "openreview/openreview-js" in w3.OPENREVIEW_GITHUB_REPOS
    assert "openreview/openreview-web" in w3.OPENREVIEW_GITHUB_REPOS
    assert w3.OPENREVIEW_KNOWN_SPDX_MAP["openreview/openreview-web"] == ("AGPL-3.0", "COPYLEFT_QUARANTINE_LEARN_ONLY")

    idx_path = REPO_ROOT / "docs" / "arxiv-program" / "research" / "2026-11-26" / "WAVE3_MULTI_PLATFORM_CORPUS_INDEX_2026_11_26.json"
    idx = json.loads(idx_path.read_text(encoding="ascii"))
    assert idx["techrxiv"]["target_dois_resolved"] == 15
    assert idx["openreview"]["github_repos_inspected_count"] == 8

    # IEEE/TechRxiv Boolean/Phrase/Wildcard/DOI query builder
    q_built = w3.build_techrxiv_boolean_query(
        exact_phrases=['conformal* prediction?'],
        any_terms=["NFL", "American football"],
        wildcard_tokens=["*calibrat*", "kinemat?c"],
        authors=["Yaoshiang Ho"],
        bare_doi="https://www.techrxiv.org/doi/full/10.36227/techrxiv.173949145.56481429/v1",
    )
    assert q_built["bare_doi"] == "10.36227/techrxiv.173949145.56481429/v1"
    assert q_built["sanitized_exact_phrases"] == ['"conformal prediction"']
    assert q_built["validated_wildcards"] == ["calibrat*", "kinemat?c"]
    assert q_built["pda_nfl_mems_collision_guard_applied"] is True
    assert 'NOT ("PDA-NFL" OR piezoresistive OR MEMS OR "bipolar-junction")' in q_built["query"]

    with pytest.raises(ValueError, match=">=3 literal prefix chars"):
        w3.validate_and_sanitize_wildcard_token("ab*")

    # Secret leak guard catches both KGAT_ and JWT tokens (constructed dynamically so static scans stay clean)
    fake_kgat = "KGAT_" + ("a1b2" * 5)
    fake_jwt = "eyJ0eXAiOiJKV1Qi" + ("LCJhbGciOiJIUzI1NiJ9.abcdef123456")
    with pytest.raises(ValueError, match="kaggle_token"):
        eco_auditor.assert_zero_secrets_in_text(f"leaked {fake_kgat}")
    with pytest.raises(ValueError, match="jwt_bearer_literal"):
        eco_auditor.assert_zero_secrets_in_text(f"leaked {fake_jwt}")


def test_sovereign_v68_kernels_uc_kpis_and_mcp_123_tools() -> None:
    eng = GSESovereignMasterEngine()
    snap = eng.system_readiness_snapshot_v68()
    assert snap["engine_v68"] == "GSE_SOVEREIGN_MASTER_ENGINE_V68"
    assert snap["active_kernels_through_v68"] == 625

    suite = evaluate_sovereign_v68_smoke_suite(seed=20261126)
    assert suite["kernels_verified"] == ["BK-599", "BK-600", "BK-601", "BK-602", "BK-603", "BK-604"]

    # BK-599: uncorroborated large shift triggers automation-bias quarantine
    q599 = bk599_no_free_money_pinsker_vig_friction_gate(0.68, 0.50, corroborating_streams_count=0)
    assert q599["verdict"] == "QUARANTINE_AUTOMATION_BIAS"

    # BK-600: wide epistemic uncertainty shifts action to PASS
    s600 = bk600_slpo_ternary_reference_abstain_calibrator(0.535, 0.50, epistemic_width=0.11)
    assert s600["recommended_action"] == "PASS"
    assert s600["prob_mass_sum"] == pytest.approx(1.0, abs=1e-9)

    # BK-601: COMA equilibrium probabilities sum to 1 and duality gap stays small
    c601 = bk601_coma_marl_off_def_shell_counterfactual_advantage([[0.2, -0.1], [-0.05, 0.15]])
    assert sum(c601["off_equilibrium_policy"]) == pytest.approx(1.0, abs=1e-6)
    assert c601["duality_gap"] < 0.08

    # BK-602: sudden drop in final-week speed/decel triggers compensatory_decel_flag
    n602 = bk602_nmf_kinematic_muscular_synergy_asymmetry(
        [[5.0, 8.0, 9.0], [5.0, 8.1, 9.0], [5.0, 7.9, 9.1], [2.1, 3.2, 3.8]],
        n_synergies=2,
    )
    assert n602["compensatory_decel_flag"] is True

    # BK-603: purged OOF simplex improves or matches equal-weight Brier
    o603 = suite["bk603_oof_simplex"]
    assert o603["weights_sum"] == pytest.approx(1.0, abs=1e-8)
    assert o603["purged_simplex_brier"] <= o603["equal_weight_brier"] + 1e-9

    # BK-604: Novig $0 pregame beats -110 sportsbook & voided Nov 5 batch is excluded from UC KPIs
    e604 = suite["bk604_exchange_and_uc"]
    assert e604["venue_net_ev_per_unit"]["novig"] > e604["venue_net_ev_per_unit"]["sportsbook"]
    assert e604["uc_governed_kpis"]["settled_picks"] == 2  # 3rd row had batch_voided=True!

    # MCP 125 tools verification (120 prior + 2 V68 verification + 3 V68 SLPO/Exchange)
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
    )
    assert len(tools) == 125
    srv = GSEIntelligenceMCPServer()
    r1 = json.loads(srv.call_tool("gse_evaluate_v68_techrxiv15_slpo_marl_synergy_exchange", {"seed": 20261126})["content"][0]["text"])
    assert r1["ok"] is True
    r2 = json.loads(srv.call_tool("gse_route_best_execution_venue_v68", {"fair_win_prob": 0.56, "sportsbook_american_odds": -110, "novig_american_odds": -102})["content"][0]["text"])
    assert r2["ok"] is True and r2["execution_alpha_bps_vs_sportsbook"] > 0

    # Regression hardening: NaN probabilities fail closed; Kalshi 0c excluded; string bools parsed accurately
    with pytest.raises(ValueError, match="finite"):
        bk600_slpo_ternary_reference_abstain_calibrator(float("nan"), 0.50)
    k0 = bk604_cftc_exchange_best_execution_and_uc_governed_kpis(
        fair_win_prob=0.55,
        sportsbook_american_odds=-110,
        kalshi_yes_price_cents=0.0,
        settled_ledger_rows=[
            {"settlement_status": "SETTLED", "eligible_for_learning": "false", "batch_voided": "false", "outcome_code": "WIN", "staked_units": 1.0, "net_profit_units": 1.0},
            {"settlement_status": "SETTLED", "eligible_for_learning": "true", "batch_voided": "true", "outcome_code": "WIN", "staked_units": 1.0, "net_profit_units": 1.0},
            {"settlement_status": "SETTLED", "eligible_for_learning": "true", "batch_voided": "false", "outcome_code": "LOSS", "staked_units": 0.5, "net_profit_units": -0.5},
        ],
    )
    assert "kalshi_taker" not in k0["venue_net_ev_per_unit"]
    assert k0["uc_governed_kpis"]["settled_picks"] == 1
    assert k0["uc_governed_kpis"]["losses"] == 1
