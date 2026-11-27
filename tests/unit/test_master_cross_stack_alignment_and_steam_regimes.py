"""Unit tests for Master Cross-Stack Alignment, Venue-Regime Steam, Kalshi Fees, Splits, Neon Intel Isolation & V70 MCP Tools."""
from __future__ import annotations

import inspect
from pathlib import Path

import pytest

from intelligence.engine import (
    build_master_cross_stack_alignment_manifest,
    evaluate_unified_stack_play,
)
from intelligence.markets import (
    STEAM_EXECUTION_ROLE,
    VENUE_REGIME_DEFAULTS,
    SqliteSteamDetector,
    cashout_reversal_breakeven_premium,
    evaluate_action_network_split_signal,
    kalshi_fee_drag_bps,
    kalshi_taker_fee,
)
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer
from intelligence.storage import (
    NEON_INTEL_ROLLUP_TABLES,
    SURFACE_ACCESS_POLICY,
    assert_safe_intel_schema,
    build_neon_intel_ddl,
    estimate_rollup_compression,
    validate_neon_dsn_shape,
)


def test_kalshi_quadratic_fee_and_venue_regimes() -> None:
    assert kalshi_taker_fee(0.50) == pytest.approx(0.02, abs=1e-6)
    assert kalshi_taker_fee(0.05) == pytest.approx(0.01, abs=1e-6)
    assert kalshi_fee_drag_bps(0.50) == pytest.approx(200.0, abs=1e-6)
    assert cashout_reversal_breakeven_premium(0.05) == pytest.approx(0.052632, abs=1e-5)
    assert set(VENUE_REGIME_DEFAULTS) == {
        "retail_two_way",
        "sharp_reference_spreadless",
        "exchange_thin_ladder",
    }

    # Pinnacle spreadless 0.001-step move: default retail 0.0040 swallows it, sharp_reference_spreadless catches it cleanly
    det_retail = SqliteSteamDetector(":memory:", venue_regime="retail_two_way")
    det_pin = SqliteSteamDetector(":memory:", venue_regime="sharp_reference_spreadless")
    for t in range(140):
        det_retail.record_tick(float(t), "PIN_SPREAD", "HOME", 0.500, size=1.0)
        det_pin.record_tick(float(t), "PIN_SPREAD", "HOME", 0.500, size=1.0)

    fired_retail, fired_pin = [], []
    for step in range(1, 11):
        p = 0.500 + 0.0005 * step  # +50 bps over 10s = +5 bps/s (>2 bps/s Pinnacle threshold, >4*0.0008 sigma)
        a_r = det_retail.record_tick(140.0 + step, "PIN_SPREAD", "HOME", p, size=5.0)
        a_p = det_pin.record_tick(140.0 + step, "PIN_SPREAD", "HOME", p, size=5.0)
        if a_r is not None:
            fired_retail.append(a_r)
        if a_p is not None:
            fired_pin.append(a_p)
    det_retail.close()
    det_pin.close()
    assert len(fired_retail) == 0
    assert len(fired_pin) >= 1
    assert fired_pin[0].venue_regime == "sharp_reference_spreadless"
    assert fired_pin[0].vel_logit_per_s > 0.0

    # Exchange thin ladder regime populates quadratic fee drag, logit velocity & SHAPE_ONLY calibration tag
    det_kal = SqliteSteamDetector(":memory:", venue_regime="exchange_thin_ladder")
    for t in range(140):
        det_kal.record_tick(float(t), "KAL_NFL", "YES", 0.500, size=1.0, median_spread=0.010)
    kal_alerts = []
    for step in range(1, 11):
        a_k = det_kal.record_tick(140.0 + step, "KAL_NFL", "YES", 0.500 + 0.0020 * step, size=5.0, median_spread=0.010)
        if a_k is not None:
            kal_alerts.append(a_k)
    det_kal.close()
    assert kal_alerts
    k0 = kal_alerts[0]
    assert k0.calibration_tag == "CALIBRATION_SHAPE_ONLY_RECALIBRATE_AT_1M_MIXED_TAPE"
    assert k0.execution_role == STEAM_EXECUTION_ROLE == "WATCH_SIGNAL_ONLY_NOT_ENTRY"
    assert k0.estimated_fee_bps >= 170.0
    assert k0.tradable_after_fees is False  # +180-200 bps displacement - ~200 bps fee < 25 bps net!

    # Rule 91 warning fires inside evaluate_unified_stack_play when steam is untradable after venue fees
    uni = evaluate_unified_stack_play(
        game_id="2026_12_A_B",
        matchup="A@B",
        market="SPREAD",
        selection="A -2.5",
        candidate_side="AWAY",
        steam_alert=k0,
    )
    assert "RULE_091_STEAM_UNTRADABLE_AFTER_VENUE_FEES" in uni["layer4_lessons_firewall"]["warnings"]


def test_action_network_double_confirmation_rlm_21d_gate() -> None:
    rd_split = evaluate_action_network_split_signal(
        ticket_pct=24.0,
        money_pct=63.0,
        line_move_pts_toward_side=1.0,
        handle_volume_tier="main_nfl",
        sample_days_verified=2,
    )
    assert rd_split["double_confirmation_rlm"] is True
    assert rd_split["handle_ticket_divergence_pp"] == pytest.approx(39.0)
    assert rd_split["epistemic_status"] == "RD_UNTIL_21D_OOS_VERIFIED"
    assert rd_split["gate_weight_active"] is False

    verified_split = evaluate_action_network_split_signal(
        ticket_pct=24.0,
        money_pct=63.0,
        line_move_pts_toward_side=1.0,
        handle_volume_tier="main_nfl",
        sample_days_verified=21,
    )
    assert verified_split["epistemic_status"] == "OOS_21D_VERIFIED"
    assert verified_split["gate_weight_active"] is True


def test_neon_intel_schema_isolation_compression_and_rate_policy() -> None:
    with pytest.raises(RuntimeError, match="RULE_092_SCHEMA_ISOLATION_VIOLATION"):
        assert_safe_intel_schema("public")
    with pytest.raises(RuntimeError, match="RULE_092_SCHEMA_ISOLATION_VIOLATION"):
        assert_safe_intel_schema("prisma")
    assert assert_safe_intel_schema("intel") == "intel"
    assert assert_safe_intel_schema("intel_staging") == "intel_staging"

    ddl = build_neon_intel_ddl("intel")
    for tbl in NEON_INTEL_ROLLUP_TABLES:
        assert f"intel.{tbl}" in ddl
    assert "autovacuum_vacuum_scale_factor = 0.05" in ddl

    dsn_ok = validate_neon_dsn_shape("postgresql://user:secret@ep-demo-pooler.us-east-2.aws.neon.tech/neondb?sslmode=require")
    assert dsn_ok["valid"] is True and dsn_ok["is_pooled"] is True and dsn_ok["sslmode_required"] is True
    assert "secret" not in str(dsn_ok) and "user" not in str(dsn_ok)

    comp = estimate_rollup_compression(10_000_000, bucket_seconds=60, poll_interval_s=2.5)
    assert comp["compression_ratio"] >= 24.0
    assert comp["heap_saved_pct"] >= 95.0
    assert SURFACE_ACCESS_POLICY["audit_sample"]["total_surfaces"] == 232
    assert "espn_injury_endpoint_rule" in SURFACE_ACCESS_POLICY


def test_master_alignment_manifest_and_v70_mcp_tools(tmp_path: Path) -> None:
    out_p = tmp_path / "master_align.json"
    manifest = build_master_cross_stack_alignment_manifest(write_path=out_p)
    assert out_p.is_file()
    assert len(manifest["manifest_sha256"]) == 64
    assert len(manifest["systems_clouds_and_platforms_12"]) == 12
    assert manifest["rules_firewall_alignment"]["max_rule_number"] >= 92
    assert manifest["equations_and_books_alignment"]["registered_total_matrix_equations"] >= 10414
    assert manifest["skills_and_mcp_alignment"]["mcp_tools_count"] >= 136

    srv = GSEIntelligenceMCPServer()
    sig = inspect.signature(srv.list_tools)
    kw = {k: True for k in sig.parameters if k.startswith("include_")}
    names = {t["name"] for t in srv.list_tools(**kw)}
    for v70_name in (
        "gse_run_pregame_consistency_gate_v70",
        "gse_price_hurdle_yardage_and_sgp_copula_v70",
        "gse_evaluate_venue_regime_steam_and_splits_v70",
        "gse_get_master_cross_stack_alignment_v70",
    ):
        assert v70_name in names

    import json

    r_fee = json.loads(srv.call_tool("gse_evaluate_venue_regime_steam_and_splits_v70", {"contract_price": 0.50})["content"][0]["text"])
    assert r_fee["kalshi_fee_drag_bps"] == 200.0
    r_hurdle = json.loads(srv.call_tool("gse_price_hurdle_yardage_and_sgp_copula_v70", {"mode": "hurdle_yardage", "line": 11.5, "lean": "UNDER"})["content"][0]["text"])
    assert "RULE_087_LOW_FLOOR_RIGHT_TAIL_UNDER_TRAP" in r_hurdle["vetoes"]
    r_align = json.loads(srv.call_tool("gse_get_master_cross_stack_alignment_v70", {})["content"][0]["text"])
    assert len(r_align["systems_clouds_and_platforms_12"]) == 12
