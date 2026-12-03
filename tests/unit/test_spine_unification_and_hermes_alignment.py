"""Integration & regression tests for Spine Unification, 271-AST Ablation, 21,902-Leg Hurdle OOS & Hermes PR #1310 Alignment."""
from __future__ import annotations

import inspect
import json
from pathlib import Path

import pytest

from intelligence.engine import build_master_cross_stack_alignment_manifest
from intelligence.equations.orthogonal_equation_pruner import (
    audit_equation_registry_deduplication,
    compute_promoted_orthogonal_residual,
    get_orthogonal_spine_summary,
)
from intelligence.markets.cross_venue_ladder_join import (
    canonicalize_fixture_key,
    estimate_integer_push_mass,
    interpolate_integer_rung_from_half_points,
    match_cross_venue_ladder_pairs,
    normalize_venue_rung_to_home_spread,
)
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer
from intelligence.storage.neon_intel_schema_contract import (
    HERMES_LIVE_NEON_INTEL_TABLES,
    HERMES_PLUS_PR1310_HYGIENE_BLOCKERS,
    NJ_DGE107_REVENUE_BENCHMARK,
    PINNACLE_GUEST_BENCHMARK,
    UNDERDOG_PICKEM_RESEARCH_FEED,
)
from scripts.ops.build_week12_sunday_sniper_card import build_week12_sunday_sniper_card
from scripts.ops.run_pregame_consistency_gate import (
    inv_11_live_spine_callgraph_reachability,
    inv_12_equation_dedup_and_oos_truth_audit,
    run_pregame_consistency_gate,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_real_oos_artifacts_and_271_ast_dedup() -> None:
    dedup = audit_equation_registry_deduplication(REPO_ROOT)
    assert dedup["registry_jsonl_rows"] == 21419
    assert dedup["registry_unique_ast_shapes"] == 271
    assert dedup["catalog_12304_unique_ast_shapes"] == 180

    ortho_summary = get_orthogonal_spine_summary(REPO_ROOT)
    assert ortho_summary["ablation_present"] is True
    assert ortho_summary["promoted_count"] + ortho_summary["quarantined_count"] == ortho_summary["total_mechanisms_tested"]
    # Zero static mechanisms clear HLZ t>=3.0 against closing spreads -> weight must stay 0.0
    res = compute_promoted_orthogonal_residual({"spread_line": -3.0, "total_line_norm": 0.2}, repo_root=REPO_ROOT)
    assert res["promoted_count"] == ortho_summary["promoted_count"]
    if res["promoted_count"] == 0:
        assert res["delta_logit"] == 0.0

    hurdle_p = REPO_ROOT / "data" / "calibration" / "hurdle_props_oos_backtest_2022_2026.json"
    assert hurdle_p.is_file()
    hdoc = json.loads(hurdle_p.read_text(encoding="utf-8"))
    assert hdoc["oos_legs_evaluated"] >= 20000
    assert hdoc["hurdle_beats_gaussian_overall_brier"] is True
    assert hdoc["overall"]["ece_4bin_hurdle"] < 0.02
    # Verified empirical split: pass_yds favors Gaussian CLT over Hurdle
    assert hdoc["by_market"]["pass_yds"]["brier_delta"] > 0.0
    assert hdoc["by_market"]["rec_yds"]["brier_delta"] < 0.0
    assert hdoc["by_market"]["rush_yds"]["brier_delta"] < 0.0


def test_cross_venue_ladder_join_closes_leadlag_gap() -> None:
    # Team aliases normalize cleanly to identical YYYY-MM-DD|AWAY@HOME join key
    assert canonicalize_fixture_key("WSH", "LA", "2026-11-29T18:00:00Z") == "2026-11-29|WAS@LAR"

    # Key number 3 empirical push mass
    assert estimate_integer_push_mass(-3.0) == pytest.approx(0.092, abs=1e-6)

    # Away-quoted Polymarket -2.5 & -3.5 maps to Home +2.5 & +3.5 with exact p_home_cover
    p_lo = normalize_venue_rung_to_home_spread("polymarket", "DEN", -3.5, "PIT", "DEN", 0.45)
    p_hi = normalize_venue_rung_to_home_spread("polymarket", "DEN", -2.5, "PIT", "DEN", 0.55)
    assert p_lo["home_spread"] == 3.5 and p_lo["p_home_cover"] == pytest.approx(0.55)
    assert p_hi["home_spread"] == 2.5 and p_hi["p_home_cover"] == pytest.approx(0.45)

    interp = interpolate_integer_rung_from_half_points({2.5: 0.45, 3.5: 0.55}, 3.0, strictly_greater=True)
    assert interp["available"] is True
    assert interp["mode"] == "BRACKETED_EXACT_PUSH_INTERPOLATION"
    assert interp["estimated_push_mass"] == pytest.approx(0.10, abs=1e-5)

    # Full Kalshi + Polymarket +/-0.5 join produces non-zero matched pair (previously 0)
    kalshi_q = [
        {
            "away_team": "DEN",
            "home_team": "PIT",
            "game_date_utc": "2026-11-27",
            "quoted_team": "DEN",
            "quoted_line": -3.0,
            "p_yes": 0.48,
            "ts": 1000.0,
            "market_convention": "team_integer_strict",
        }
    ]
    poly_q = [
        {
            "away_team": "DEN",
            "home_team": "PIT",
            "game_date_utc": "2026-11-27",
            "quoted_team": "DEN",
            "quoted_line": -2.5,
            "p_yes": 0.54,
            "ts": 1005.0,
            "market_convention": "favorite_half_point",
        },
        {
            "away_team": "DEN",
            "home_team": "PIT",
            "game_date_utc": "2026-11-27",
            "quoted_team": "DEN",
            "quoted_line": -3.5,
            "p_yes": 0.44,
            "ts": 1006.0,
            "market_convention": "favorite_half_point",
        },
    ]
    joined = match_cross_venue_ladder_pairs(kalshi_q, poly_q, max_rung_tol=0.5, max_time_diff_s=30.0)
    assert joined["matched_pairs_count"] == 1
    pair = joined["pairs"][0]
    assert pair["fixture_key"] == "2026-11-27|DEN@PIT"
    assert pair["kalshi_home_spread"] == 3.0
    assert pair["kalshi_fee_bps"] > 150.0


def test_live_sniper_card_builder_smoke_isolated_to_tmp(tmp_path: Path) -> None:
    injuries_pq = REPO_ROOT / "data" / "nflverse" / "pbp" / "w11_w12_live" / "injuries_2026.parquet"
    if not injuries_pq.exists():
        pytest.skip("local w11_w12_live parquet not present in CI")
    doc = build_week12_sunday_sniper_card(
        card_out_path=tmp_path / "card.json",
        pack_out_path=tmp_path / "pack.json",
        merkle_out_path=tmp_path / "merkle.json",
        latest_merkle_out_path=tmp_path / "latest_merkle.json",
        active_card_path=tmp_path / "active.json",
        manifest_out_path=tmp_path / "manifest.json",
        fetch_live=False,
    )
    assert doc["orthogonal_spine_audit"]["dedup_audit"]["registry_unique_ast_shapes"] == 271
    assert doc["spine_alignment_receipt"]["hurdle_gamma_applied_markets"] == ["rec_yds", "rush_yds"]
    assert doc["spine_alignment_receipt"]["normal_clt_markets"] == ["pass_yds"]
    assert len(doc["games"]) >= 5
    assert "fixture_key" in doc["games"][0]
    assert "orthogonal_residual" in doc["games"][0]

    props = doc["player_prop_projections"]
    if props:
        rec_or_rush = [p for p in props if p["market"] in ("rec_yds", "rush_yds")]
        pass_p = [p for p in props if p["market"] == "pass_yds"]
        if rec_or_rush:
            assert rec_or_rush[0]["hurdle_distribution_family"] == "hurdle_gamma"
        if pass_p:
            assert pass_p[0]["hurdle_distribution_family"] == "normal_clt"


def test_12_invariant_gate_hermes_contract_and_138_mcp_tools(tmp_path: Path) -> None:
    r11 = inv_11_live_spine_callgraph_reachability(REPO_ROOT)
    assert r11["passed"] is True, r11
    r12 = inv_12_equation_dedup_and_oos_truth_audit(REPO_ROOT)
    assert r12["passed"] is True, r12

    gate = run_pregame_consistency_gate(
        REPO_ROOT, season=2026, week=12, phase="pre_slate", offline=True, output_path=tmp_path / "gate.json"
    )
    assert gate["invariants_total"] >= 17
    assert gate["invariants"]["inv_11_live_spine_callgraph_reachability"]["passed"] is True
    assert gate["invariants"]["inv_12_equation_dedup_and_oos_truth_audit"]["passed"] is True
    assert gate["invariants"]["inv_13_full_21419_equation_accountability"]["passed"] is True
    assert gate["invariants"]["inv_14_full_1102_module_accountability_and_zero_syntax_errors"]["passed"] is True

    # Hermes PR #1310 governance & security blockers registered cleanly
    assert HERMES_LIVE_NEON_INTEL_TABLES["intel.splits"]["live_rows"] == 111954
    blocker_paths = {b["path"] for b in HERMES_PLUS_PR1310_HYGIENE_BLOCKERS}
    assert "intel/2026-11-27-plus/engines/ud_cookies.txt" in blocker_paths
    assert "intel/2026-11-27-plus/engines/tape.db-journal" in blocker_paths
    assert UNDERDOG_PICKEM_RESEARCH_FEED["priced_lines_observed"] == 11935
    assert PINNACLE_GUEST_BENCHMARK["moneyline_hold_pct"] == 5.0
    assert NJ_DGE107_REVENUE_BENCHMARK["draftkings_ytd_millions_usd"] == 225.6

    # 140 MCP tools + new call handlers
    srv = GSEIntelligenceMCPServer()
    sig = inspect.signature(srv.list_tools)
    kw = {k: True for k in sig.parameters if k.startswith("include_")}
    tools = srv.list_tools(**kw)
    assert len(tools) >= 140
    names = {t["name"] for t in tools}
    assert "gse_match_cross_venue_ladder_rungs" in names
    assert "gse_get_orthogonal_equation_spine_audit" in names

    audit_res = json.loads(srv.call_tool("gse_get_orthogonal_equation_spine_audit", {})["content"][0]["text"])
    assert audit_res["dedup_audit"]["registry_unique_ast_shapes"] == 271

    join_res = json.loads(
        srv.call_tool(
            "gse_match_cross_venue_ladder_rungs",
            {
                "kalshi_quotes": [
                    {
                        "away_team": "DEN",
                        "home_team": "PIT",
                        "game_date_utc": "2026-11-27",
                        "quoted_team": "PIT",
                        "quoted_line": 3.0,
                        "p_yes": 0.50,
                        "ts": 100.0,
                    }
                ],
                "poly_quotes": [
                    {
                        "away_team": "DEN",
                        "home_team": "PIT",
                        "game_date_utc": "2026-11-27",
                        "quoted_team": "DEN",
                        "quoted_line": -2.5,
                        "p_yes": 0.54,
                        "ts": 105.0,
                    }
                ],
            },
        )["content"][0]["text"]
    )
    assert join_res["matched_pairs_count"] == 1

    # Manifest writes pure 7-bit ASCII and reflects updated truth
    m_path = tmp_path / "manifest.json"
    manifest = build_master_cross_stack_alignment_manifest(REPO_ROOT, write_path=m_path)
    raw_txt = m_path.read_text(encoding="ascii")
    assert "C:\\Users" not in raw_txt and "/Users/" not in raw_txt
    assert manifest["equations_and_books_alignment"]["deduplicated_ast_shapes_registry_jsonl"] == 271
    assert manifest["equations_and_books_alignment"]["live_selling_entrypoint_spine_wired"] is True
    assert manifest["hermes_intel_plus_pr1310_alignment"]["pr_number"] == 1310
