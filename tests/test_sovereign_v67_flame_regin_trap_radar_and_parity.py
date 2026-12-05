"""Tests for Sovereign V67 FLAME Cholesky, FLA Gated Delta-Rule, YARA Trap Radar, Regin TreeNav & TS Parity."""
from __future__ import annotations

import json
import shutil
import subprocess  # nosec B404
import tempfile
from pathlib import Path

import pytest

from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
from intelligence.kernels.sovereign_v67_flame_regin_yara_trap_radar_engine import (
    bk587_flame_incremental_cholesky_ridge_updater,
    bk588_fla_gated_delta_rule_regime_memory,
    bk589_yara_ast_bookmaker_trap_radar,
    bk590_regin_treenav_antiskip_and_rounds_to_done,
    bk591_cryptographic_stage_provenance_drift_chain,
    bk592_pro_retention_ltv_and_nondilutive_grant_scorer,
    run_v67_flame_regin_trap_radar_showcase,
)
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer
from scripts.ops.gse_connected_game_workflow import _collect_coach_safe_legacy_causal_and_kernel_priors

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_v67_flame_cholesky_fla_regime_and_yara_trap_radar() -> None:
    sc = run_v67_flame_regin_trap_radar_showcase()
    assert sc["bk587_flame_cholesky"]["invariant_verified"] is True
    assert sc["bk587_flame_cholesky"]["beta_max_abs_error_vs_batch"] < 1e-12
    assert sc["bk587_flame_cholesky"]["lowo_downdate_max_abs_error"] < 1e-12
    assert sc["bk588_fla_regime_memory"]["mse_reduction_pct"] > 90.0

    decoy = sc["bk589_gb_lar_trap_replay"]["questionable_decoy_over"]
    juice = sc["bk589_gb_lar_trap_replay"]["heavy_juice_minus_300_anchor"]
    assert decoy["action"] == "PASS_TRAP_VETO"
    assert "Snap-Cap Decoy Risk" in decoy["customer_badges"]
    assert juice["action"] == "PASS_TRAP_VETO"
    assert "Heavy-Juice Tax Warning" in juice["customer_badges"]


def test_v67_regin_treenav_provenance_chain_and_ltv_funding() -> None:
    gate_fail = bk590_regin_treenav_antiskip_and_rounds_to_done(
        session_id="s1",
        subsystem="stage0_roster",
        leaf="inactives_and_decoys",
        trace_read_spans=[],
    )
    assert gate_fail["anti_skip_gate_verdict"] == "FAIL"

    gate_inc = bk590_regin_treenav_antiskip_and_rounds_to_done(
        session_id="",
        subsystem="stage0_roster",
        leaf="inactives_and_decoys",
        trace_read_spans=[],
    )
    assert gate_inc["anti_skip_gate_verdict"] == "INCONCLUSIVE"

    prov = bk591_cryptographic_stage_provenance_drift_chain(
        {
            "stage0_roster": "espn_w12_live_2026_11_26",
            "stage1_context": "pbp_w1_w11_parquet",
            "stage2_priors": "coach_14stream_antisym_v67",
            "stage3_sim": "jev_score_conditioned_sinkhorn",
            "stage4_calibration": "v66_props_4block_fwl_cvap_beta",
            "stage5_card": "sniper5_yara_trap_radar_v67",
        }
    )
    assert prov["status"] == "CLEAN_LOCKSTEP"
    assert prov["chain_root_sha256"] == "fbcbc42f9f9ad2a8d63b2723588270a07dffcef8e6063fee229601a5bae86b58"

    ltv = bk592_pro_retention_ltv_and_nondilutive_grant_scorer()
    assert ltv["zero_equity_zero_debt_verified"] is True
    assert ltv["ltv_lift_pct"] > 30.0


def test_python_to_typescript_exact_parity_across_all_6_v67_kernels(tmp_path: Path) -> None:
    x_base = [[1.0, 0.3, -0.2], [0.4, -0.5, 0.8], [-0.6, 0.7, 0.1], [0.2, 0.1, -0.7]]
    y_base = [0.5, -0.1, 0.3, -0.2]
    x_new = [[0.8, -0.2, 0.4], [-0.3, 0.6, -0.5]]
    y_new = [0.4, -0.15]
    ridge = [1.2, 2.0, 2.5]

    py587 = bk587_flame_incremental_cholesky_ridge_updater(
        x_base, y_base, x_new, y_new, ridge, X_downdate_fold=x_base[:2], y_downdate_fold=y_base[:2]
    )
    py588 = bk588_fla_gated_delta_rule_regime_memory(
        keys=[[1.0, 0.0], [0.0, 1.0], [1.0, 0.0]],
        values=[[0.8, 0.4], [0.4, 0.4], [-0.7, 0.4]],
        queries=[[1.0, 0.0], [0.0, 1.0], [1.0, 0.0]],
        shock_flags=[False, False, True],
    )
    py589 = bk589_yara_ast_bookmaker_trap_radar(
        {"side": "OVER", "american_odds": -115, "public_ticket_pct": 0.76, "line_move_toward_side": -1.0}
    )
    py591 = bk591_cryptographic_stage_provenance_drift_chain(
        {
            "stage0_roster": "r0",
            "stage1_context": "c1",
            "stage2_priors": "p2",
            "stage3_sim": "s3",
            "stage4_calibration": "cal4",
            "stage5_card": "card5",
        }
    )
    py592 = bk592_pro_retention_ltv_and_nondilutive_grant_scorer()

    ts_mod_uri = (
        REPO_ROOT / "packages" / "prediction-engine" / "src" / "nfl" / "sovereign-v67-flame-regin-trap-radar.ts"
    ).as_uri()
    ts_script = """
import {
  bk587FlameIncrementalCholeskyRidgeUpdater,
  bk588FlaGatedDeltaRuleRegimeMemory,
  bk589YaraAstBookmakerTrapRadar,
  bk591CryptographicStageProvenanceDriftChain,
  bk592ProRetentionLtvAndNondilutiveGrantScorer,
} from "__TS_MOD_URI__";

const r587 = bk587FlameIncrementalCholeskyRidgeUpdater({
  xBase: [[1.0, 0.3, -0.2], [0.4, -0.5, 0.8], [-0.6, 0.7, 0.1], [0.2, 0.1, -0.7]],
  yBase: [0.5, -0.1, 0.3, -0.2],
  xNewWeek: [[0.8, -0.2, 0.4], [-0.3, 0.6, -0.5]],
  yNewWeek: [0.4, -0.15],
  ridgeDiag: [1.2, 2.0, 2.5],
  xDowndateFold: [[1.0, 0.3, -0.2], [0.4, -0.5, 0.8]],
  yDowndateFold: [0.5, -0.1],
});
const r588 = bk588FlaGatedDeltaRuleRegimeMemory({
  keys: [[1.0, 0.0], [0.0, 1.0], [1.0, 0.0]],
  values: [[0.8, 0.4], [0.4, 0.4], [-0.7, 0.4]],
  queries: [[1.0, 0.0], [0.0, 1.0], [1.0, 0.0]],
  shockFlags: [false, false, true],
});
const r589 = bk589YaraAstBookmakerTrapRadar({
  side: "OVER",
  americanOdds: -115,
  publicTicketPct: 0.76,
  lineMoveTowardSide: -1.0,
});
const r591 = bk591CryptographicStageProvenanceDriftChain({
  stage0_roster: "r0",
  stage1_context: "c1",
  stage2_priors: "p2",
  stage3_sim: "s3",
  stage4_calibration: "cal4",
  stage5_card: "card5",
});
const r592 = bk592ProRetentionLtvAndNondilutiveGrantScorer();
console.log(JSON.stringify({ r587, r588, r589, r591, r592 }));
"""
    tsx_bin = next(
        (
            str(Path(cand).resolve())
            for cand in (
                shutil.which("tsx"),
                shutil.which("tsx.cmd"),
                str(REPO_ROOT / "node_modules" / ".bin" / "tsx"),
                str(REPO_ROOT / "node_modules" / ".bin" / "tsx.cmd"),
                str(REPO_ROOT / "apps" / "web" / "node_modules" / ".bin" / "tsx"),
                str(REPO_ROOT / "apps" / "web" / "node_modules" / ".bin" / "tsx.cmd"),
                "/tmp/tsx-bin/node_modules/.bin/tsx",
            )
            if cand and Path(cand).is_file()
        ),
        None,
    )
    if tsx_bin is None:
        pytest.skip("tsx binary not installed in current test environment")

    _ = tmp_path
    tmp_dir = REPO_ROOT / ".tmp_ts_parity"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    ts_file: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", suffix=".ts", dir=str(tmp_dir), delete=False, encoding="utf-8"
        ) as tf:
            tf.write(ts_script.replace("__TS_MOD_URI__", ts_mod_uri))
            ts_file = Path(tf.name)
        proc = subprocess.run(  # nosec B603
            [tsx_bin, str(ts_file)],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            timeout=30,
            check=True,
        )
    finally:
        if ts_file is not None:
            ts_file.unlink(missing_ok=True)
        try:
            tmp_dir.rmdir()
        except OSError:
            pass
    ts_out = json.loads(proc.stdout.strip())

    for a, b in zip(py587["beta_incremental"], ts_out["r587"]["betaIncremental"]):
        assert abs(a - b) < 1e-10
    for a, b in zip(py587["lowo_downdate_beta"], ts_out["r587"]["lowoDowndateBeta"]):
        assert abs(a - b) < 1e-10
    for row_py, row_ts in zip(py588["final_memory_state"], ts_out["r588"]["finalMemoryState"]):
        for a, b in zip(row_py, row_ts):
            assert abs(a - b) < 1e-10
    assert py589["action"] == ts_out["r589"]["action"] == "PASS_SHARP_RESISTANCE"
    assert py591["chain_root_sha256"] == ts_out["r591"]["chainRootSha256"]
    assert abs(py592["trap_radar_subscriber_ltv_usd"] - ts_out["r592"]["trapRadarSubscriberLtvUsd"]) < 1e-6


def test_unified_engine_mcp_workflow_and_26url_quarantine_wiring() -> None:
    eng = GSESovereignMasterEngine()
    snap = eng.system_readiness_snapshot_v67()
    assert snap["engine_v67"] == "GSE_SOVEREIGN_MASTER_ENGINE_V67"
    assert snap["active_kernels_through_v67"] == 619
    assert snap["surfaces_exposed_count"] == 28
    assert snap["v67_kernel_module_present"] is True
    assert snap["v67_26url_quarantine_present"] is True

    surf28 = eng.evaluate_v67_flame_regin_trap_radar()
    assert surf28["engine"] == "GSE_SOVEREIGN_MASTER_ENGINE_V67"

    srv = GSEIntelligenceMCPServer()
    tools = srv.list_tools(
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
    )
    assert len(tools) == 120
    resp = srv.call_tool(
        "gse_scan_candidate_trap_radar_v67",
        {"side": "OVER", "american_odds": -300, "is_moneyline": False},
    )
    assert resp["isError"] is False
    assert "Heavy-Juice Tax Warning" in json.loads(resp["content"][0]["text"])["customer_badges"]

    env = {"is_indoor": True, "temp_f": 70.0, "wind_mph": 0.0}
    turb = {"away": {"off_epa_delta": -0.02, "headlines": []}, "home": {"off_epa_delta": 0.01, "headlines": []}}
    b = _collect_coach_safe_legacy_causal_and_kernel_priors("GB", "LA", 12, env, turb)
    assert "sovereign_v67_fla_gated_delta_regime_memory" in b["modules_invoked"]
    assert "v67_stage2" in b

    q_path = (
        REPO_ROOT
        / "docs"
        / "data-sources"
        / "research"
        / "2026-11-26"
        / "sovereign_v67_26url_disambiguation_and_quarantine_2026_11_26.json"
    )
    q_data = json.loads(q_path.read_text(encoding="ascii"))
    assert q_data["total_urls_submitted"] == 26
    assert len(q_data["tier_3_hard_quarantined_offensive_or_dead_urls"]) == 16
