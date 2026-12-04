"""
Wave 5B-2 Tests: NBA Un-Orphan, Physics/Firewall/HMNN/DiSKO Wiring,
>=3-Venue Sheaf H^1, SGP/CVaR-Kelly, and Genuine AST Reachability.

Pure 7-bit ASCII only.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path
import sys
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.engine.master_module_accountability_registry import (  # noqa: E402
    NBA_WAVE0_3_MODULES,
    _trace_reachable_intel_files,
    build_master_module_accountability_ledger,
)
from intelligence.nba.nba_360_multi_venue_spine import (  # noqa: E402
    fetch_actionnetwork_nba_splits,
    fetch_kalshi_nba_markets,
)
from intelligence.nba.nba_hmnn_venn_abers_and_csp import (  # noqa: E402
    offset_logit_fuse,
)
from scripts.ops.nba_connected_game_workflow import (  # noqa: E402
    _deterministic_game_seed,
    _select_matching_prop_quote,
    evaluate_stage5_offer,
    select_slate_paper_plays,
)


def test_pure_7bit_ascii_wave5b_files() -> None:
    targets = (
        "scripts/ops/nba_connected_game_workflow.py",
        "intelligence/nba/nba_hmnn_venn_abers_and_csp.py",
        "scripts/calibration/run_nba_walkforward_calibration_suite.py",
        "intelligence/nba/nba_360_multi_venue_spine.py",
        "scripts/ops/gse_ev_pickem_scanner.py",
        "intelligence/engine/master_module_accountability_registry.py",
        "tests/test_nba_wave5b_unorphan_and_ast_reachability.py",
    )
    for rel in targets:
        txt = (REPO_ROOT / rel).read_text(encoding="utf-8")
        assert all(ord(ch) < 128 for ch in txt), f"Non-ASCII byte in {rel}"


def test_workflow_cleanup_no_rebalance_and_deterministic_seed() -> None:
    wf_src = (REPO_ROOT / "scripts/ops/nba_connected_game_workflow.py").read_text(encoding="ascii")
    assert "_rebalance_conserved_pace_fga" not in wf_src
    assert "fga_pace_conserved_adjustment" not in wf_src
    assert "seed=20261204" not in wf_src
    assert "to_nba_us_slate_date" in wf_src

    s1 = _deterministic_game_seed("2026-12-04", "401704901")
    s2 = _deterministic_game_seed("2026-12-04", "401704901")
    s3 = _deterministic_game_seed("2026-12-04", "401704902")
    assert s1 == s2
    assert s1 != s3

    # Prop quote selector matches game/team instead of blind quotes[0]
    quotes = [
        {"game_id": "g_other", "away_team": "MIA", "home_team": "ORL", "points_a": 19.5, "side_a": "over", "price_a": -110, "price_b": -110},
        {"game_id": "g_target", "away_team": "LAL", "home_team": "DEN", "points_a": 26.5, "side_a": "over", "price_a": -115, "price_b": -105},
    ]
    matched = _select_matching_prop_quote(quotes, away_team="LAL", home_team="DEN", game_id="g_target")
    assert matched is not None
    assert matched["game_id"] == "g_target"
    assert matched["points_a"] == 26.5


def test_offset_logit_fuse_enforces_max_weight_028() -> None:
    res = offset_logit_fuse(0.55, 0.90, weight=0.80, max_weight=0.90, lineup_confirmed=True)
    assert res["max_weight_cap"] <= 0.28 + 1e-9
    assert res["w_eff"] <= 0.28 + 1e-9
    assert res["market_weight"] >= 0.72 - 1e-9


def test_all_10_trap_gravity_firewalls_and_disko_wired_in_ast() -> None:
    expected_10 = {
        "audit_nba_prop_candidate_traps",
        "evaluate_nba_tan_ids_drift_firewall",
        "evaluate_nba_yara_ast_firewall",
        "evaluate_nba_b2b_spread_neutrality_and_bench_surge",
        "evaluate_nba_magnet_star_gravity_and_ts_tax",
        "evaluate_nba_kalkhoven_4q_rmst",
        "evaluate_nba_split_lrt_bimodal_returner_veto",
        "apply_nba_efron_tweedie_shrinkage",
        "generate_15day_embargoed_cpcv_splits",
        "evaluate_ks_distribution_shift_gate",
    }
    for rel in (
        "scripts/ops/nba_connected_game_workflow.py",
        "scripts/calibration/run_nba_walkforward_calibration_suite.py",
    ):
        tree = ast.parse((REPO_ROOT / rel).read_text(encoding="ascii"))
        called = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    called.add(node.func.id)
                elif isinstance(node.func, ast.Attribute):
                    called.add(node.func.attr)
        missing = expected_10 - called
        assert not missing, f"{rel} missing calls to: {sorted(missing)}"
        assert "evaluate_disko_shift_gate" in called


def test_stage5_disko_gate_and_portfolio_cvar_kelly() -> None:
    ev = evaluate_stage5_offer(
        game_id="g_disko",
        matchup="LAL@DEN",
        kickoff_utc="2026-12-04T02:00:00Z",
        market_group="GAME_LINE",
        market_name="FULL_SPREAD",
        period="FULL",
        line=-4.5,
        side_a_label="DEN -4.5",
        side_b_label="LAL +4.5",
        p_sim_a=0.585,
        p_sim_b=0.415,
        p_analytic_a=0.580,
        p_analytic_b=0.420,
        price_a=-110,
        price_b=-110,
        lineup_confirmed=False,
    )
    assert "disko_shift_gate" in ev
    assert ev["disko_shift_gate"]["status"] in {"CLEAR", "PASS_DISTRIBUTION_SHIFT"}

    slate = select_slate_paper_plays(
        [ev],
        slate_date="2026-12-04",
        frozen_at_utc="2026-12-04T01:55:00Z",
        historical_oos_passed=False,
        live_pinnacle_487_paper_n=0,
    )
    assert "portfolio_cvar_kelly" in slate
    assert slate["portfolio_cvar_kelly"]["kernel_id"] == "BK-164"


def test_live_http_fetchers_timeout_fallback() -> None:
    with patch("intelligence.nba.nba_360_multi_venue_spine._http_get_json", return_value=None):
        an_res = fetch_actionnetwork_nba_splits("2026-12-04", timeout=1)
        assert an_res["venue"] == "ActionNetwork"
        assert an_res["ok"] is False
        assert an_res["splits"] == []

        k_res = fetch_kalshi_nba_markets(timeout=1)
        assert k_res["venue"] == "Kalshi"
        assert k_res["ok"] is False
        assert k_res["markets"] == []


def test_zero_orphaned_wave0_3_modules_via_genuine_ast_traversal() -> None:
    reg_path = REPO_ROOT / "intelligence" / "engine" / "master_module_accountability_registry.py"
    reg_tree = ast.parse(reg_path.read_text(encoding="ascii"))

    # Confirm NBA_WAVE0_3_MODULES is NOT inside conn_entrypoints list
    for node in ast.walk(reg_tree):
        if isinstance(node, ast.Assign):
            for tgt in node.targets:
                if isinstance(tgt, ast.Name) and tgt.id == "conn_entrypoints":
                    src_seg = ast.get_source_segment(reg_path.read_text(encoding="ascii"), node.value) or ""
                    assert "NBA_WAVE0_3_MODULES" not in src_seg

    real_entrypoints = [
        REPO_ROOT / "scripts" / "ops" / "nba_connected_game_workflow.py",
        REPO_ROOT / "scripts" / "ops" / "gse_ev_pickem_scanner.py",
        REPO_ROOT / "intelligence" / "nba" / "dfs" / "nba_dk_classic_and_showdown_optimizer.py",
        REPO_ROOT / "scripts" / "ops" / "capture_nba_pinnacle_closing_and_settle.py",
    ]
    reached = _trace_reachable_intel_files(real_entrypoints, REPO_ROOT)
    for rel in NBA_WAVE0_3_MODULES:
        assert (REPO_ROOT / rel).resolve() in reached, f"Orphaned Wave 0-3 module: {rel}"

    ledger = build_master_module_accountability_ledger(REPO_ROOT, write_path=None)
    assert ledger["unclassified_modules"] == 0
    assert ledger["syntax_errors_count"] == 0
    assert ledger["nba_wave0_3_all_ok"] is True


def test_walkforward_calibration_report_regenerated_tier_b() -> None:
    rep_path = REPO_ROOT / "data" / "calibration" / "nba_walkforward_calibration_report.json"
    assert rep_path.is_file()
    rep = json.loads(rep_path.read_text(encoding="utf-8"))
    assert rep["tier"] == "TIER_B_ENVIRONMENT_INTEL_AND_PAPER_LEARNING"
    assert rep["publish_official_picks_allowed"] is False
    w2g = rep["game_calibration"]["wave2_cal"] if "wave2_cal" in rep["game_calibration"] else rep["game_calibration"]
    assert w2g is not None
