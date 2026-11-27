"""Comprehensive tests for 100% 21,419-Equation Accountability, 1,102+ Module Ledger, Dynamic Stranded Bridge & 3-Engine Unification."""
from __future__ import annotations

import json
from pathlib import Path

from intelligence.engine.canonical_unified_engine import (
    evaluate_game_on_canonical_unified_spine,
    get_canonical_unified_spine_status,
    reconcile_three_engine_verdicts,
)
from intelligence.engine.master_module_accountability_registry import (
    DEFAULT_LEDGER_OUT_PATH,
)
from intelligence.engine.stranded_modules_dynamic_bridge import (
    discover_and_verify_rescued_modules,
    evaluate_rescued_signal_modules,
)
from intelligence.equations.full_21419_equation_accountability_engine import (
    CANONICAL_MAP_OUT_PATH,
    FTN_NGS_OOS_EVAL_OUT_PATH,
    evaluate_canonical_271_shape_features,
    get_full_21419_accountability_summary,
)
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer
from scripts.ops.build_week12_sunday_sniper_card import build_week12_sunday_sniper_card
from scripts.ops.run_pregame_consistency_gate import (
    inv_11_live_spine_callgraph_reachability,
    inv_13_full_21419_equation_accountability,
    inv_14_full_1102_module_accountability_and_zero_syntax_errors,
    run_pregame_consistency_gate,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_full_21419_equation_accountability_and_ftn_ngs_eval() -> None:
    assert CANONICAL_MAP_OUT_PATH.is_file()
    assert FTN_NGS_OOS_EVAL_OUT_PATH.is_file()
    cmap = json.loads(CANONICAL_MAP_OUT_PATH.read_text(encoding="utf-8"))
    assert cmap["total_registry_rows"] == 21419
    assert cmap["accounted_registry_rows"] == 21419
    assert cmap["unique_canonical_shapes"] == 271
    assert cmap["unclassified_shapes"] == 0

    summary = get_full_21419_accountability_summary(REPO_ROOT)
    assert summary["available"] is True
    assert summary["total_registry_equations_accounted"] == 21419
    assert summary["domain_a_shapes_evaluated"] >= 200
    assert summary["oos_games_evaluated"] >= 900
    assert summary["promoted_count"] == 0

    rt = evaluate_canonical_271_shape_features({"spread_home": -3.0, "total_line": 44.5}, REPO_ROOT)
    assert rt["total_registry_equations_represented"] == 21419
    assert rt["canonical_shapes_count"] == 271
    assert rt["gated_delta_logit"] == 0.0


def test_full_1102_module_ledger_and_stranded_dynamic_bridge() -> None:
    bridge = discover_and_verify_rescued_modules(REPO_ROOT)
    assert bridge["rescued_modules_importable"] >= 18
    assert bridge["rescued_modules_errors"] == 0

    sig = evaluate_rescued_signal_modules({"injury_report_age_hours": 12.0, "qb_layoff_weeks": 10, "qb_projected_attempts": 18}, REPO_ROOT)
    assert sig["trust_signals"]["available"] is True
    assert sig["newregime_rusty_backup"]["is_layoff_return"] is True
    assert sig["newregime_rusty_backup"]["gate_cleared"] is False
    assert sig["ratings_gelo"]["available"] is True

    assert DEFAULT_LEDGER_OUT_PATH.is_file()
    led = json.loads(DEFAULT_LEDGER_OUT_PATH.read_text(encoding="utf-8"))
    assert led["total_intelligence_modules"] >= 1100
    assert led["accounted_modules"] == led["total_intelligence_modules"]
    assert led["unclassified_modules"] == 0
    assert led["syntax_errors_count"] == 0


def test_canonical_3engine_arbiter_and_dual_entrypoint_wiring(tmp_path: Path) -> None:
    coherent = reconcile_three_engine_verdicts(0.58, 0.56, 0.55)
    assert coherent["cross_engine_conflict"] is False
    assert coherent["arbiter_verdict"] == "MULTI_ENGINE_COHERENT"
    assert coherent["engines_reporting"] == 3

    conflict = reconcile_three_engine_verdicts(0.59, 0.42, 0.54, disagreement_veto_pp=0.06)
    assert conflict["cross_engine_conflict"] is True
    assert conflict["arbiter_verdict"] == "CROSS_ENGINE_DISAGREEMENT_PASS"
    assert conflict["consensus_prob"] == 0.5

    unified = evaluate_game_on_canonical_unified_spine(
        {
            "away_team": "DEN",
            "home_team": "PIT",
            "gameday": "2026-11-27",
            "week": 12,
            "engine1_sniper_prob": 0.54,
        },
        repo_root=REPO_ROOT,
    )
    assert unified["fixture_key"] == "2026-11-27|DEN@PIT"
    assert unified["equation_21419_audit"]["total_registry_equations_represented"] == 21419
    assert unified["connected_dossier_crosscheck"]["found"] is True

    st = get_canonical_unified_spine_status(REPO_ROOT)
    assert st["equation_accountability"]["total_registry_equations_accounted"] == 21419

    # Offline sniper card builder writes strictly to tmp_path & embeds unified spine
    doc = build_week12_sunday_sniper_card(
        card_out_path=tmp_path / "card.json",
        pack_out_path=tmp_path / "pack.json",
        merkle_out_path=tmp_path / "merkle.json",
        latest_merkle_out_path=tmp_path / "latest_merkle.json",
        active_card_path=tmp_path / "active.json",
        manifest_out_path=tmp_path / "manifest.json",
        fetch_live=False,
    )
    assert "canonical_3engine_summary" in doc
    assert "canonical_unified_spine" in doc["games"][0]


def test_14_invariant_gate_and_140_mcp_tools(tmp_path: Path) -> None:
    assert inv_11_live_spine_callgraph_reachability(REPO_ROOT)["passed"] is True
    assert inv_13_full_21419_equation_accountability(REPO_ROOT)["passed"] is True
    assert inv_14_full_1102_module_accountability_and_zero_syntax_errors(REPO_ROOT)["passed"] is True

    gate = run_pregame_consistency_gate(
        REPO_ROOT, season=2026, week=12, phase="pre_slate", offline=True, output_path=tmp_path / "gate14.json"
    )
    assert gate["invariants_total"] == 14
    assert gate["invariants"]["inv_13_full_21419_equation_accountability"]["passed"] is True
    assert gate["invariants"]["inv_14_full_1102_module_accountability_and_zero_syntax_errors"]["passed"] is True

    srv = GSEIntelligenceMCPServer()
    res_acc = json.loads(srv.call_tool("gse_get_full_21419_equation_and_1102_module_accountability", {})["content"][0]["text"])
    assert res_acc["equations_21419"]["total_registry_equations_accounted"] == 21419
    assert res_acc["modules_1102_ledger"]["unclassified_modules"] == 0

    res_3e = json.loads(
        srv.call_tool(
            "gse_evaluate_canonical_unified_3engine_spine",
            {"away_team": "DEN", "home_team": "PIT", "gameday": "2026-11-27", "week": 12, "engine1_sniper_prob": 0.56},
        )["content"][0]["text"]
    )
    assert res_3e["fixture_key"] == "2026-11-27|DEN@PIT"
