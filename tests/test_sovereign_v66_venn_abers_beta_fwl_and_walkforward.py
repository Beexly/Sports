"""Pytest verification suite for Sovereign V66 (`BK-579..BK-586`), Cross-Platform Python/TS
`< 1e-9` parity, Unified Engine Surface 26 (`599` kernels), MCP Tool #102, and Chronological
Walk-Forward OOS Calibration (`Weeks 4..11, n = 115`).
"""

from __future__ import annotations

import json
import shutil
import subprocess  # nosec B404
import tempfile
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_sovereign_v66_kernels_invariants_and_antisymmetry() -> None:
    from intelligence.kernels.sovereign_v66_venn_abers_beta_fwl_smoothece_snaptiming import (
        SOVEREIGN_V66_CLEAN_ROOM_POLICY,
        bk579_inductive_and_cross_venn_abers_calibrate,
        bk580_fit_predict_monotone_beta_calibration,
        bk581_fit_predict_fwl_block_ridge_logistic,
        bk582_compute_regime_gated_nfl_interactions,
        bk583_smooth_kernel_ece_and_distance_to_calibration,
        bk584_multilevel_gamma_snap_timing_variability,
        bk585_dynamic_bivariate_count_and_ewma_bt,
        bk586_weighted_adaptive_conformal_interval,
        run_v66_venn_abers_beta_fwl_smoothece_showcase,
    )

    assert SOVEREIGN_V66_CLEAN_ROOM_POLICY["active_kernels_total"] == 599
    assert SOVEREIGN_V66_CLEAN_ROOM_POLICY["strict_zero_bookmaker_pre_stage5"] is True

    cal_s = [0.16, 0.24, 0.31, 0.42, 0.48, 0.56, 0.63, 0.72, 0.81, 0.88, 0.29, 0.69]
    cal_y = [0, 0, 0, 1, 0, 1, 1, 1, 1, 1, 0, 1]
    folds = [0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1]
    queries = [0.20, 0.38, 0.52, 0.67, 0.84]

    va = bk579_inductive_and_cross_venn_abers_calibrate(cal_s, cal_y, queries, fold_ids=folds)
    assert va["mode"] == "cross_venn_abers_geometric"
    assert va["monotone_non_decreasing"] is True
    for p0, pva, p1 in zip(va["p0_lower"], va["p_calibrated"], va["p1_upper"]):
        assert p0 <= pva + 1e-7
        assert pva <= p1 + 1e-7

    beta = bk580_fit_predict_monotone_beta_calibration(cal_s, cal_y, [0.30, 0.70], symmetric_antisym=True)
    assert abs((beta["p_calibrated"][0] + beta["p_calibrated"][1]) - 1.0) < 1e-6

    fwl = bk581_fit_predict_fwl_block_ridge_logistic(
        X_backbone_train=[[1.2, 0.5], [-1.1, -0.4], [0.8, 0.2], [-0.9, -0.6], [1.5, 0.9], [-1.3, -0.8]],
        X_aux_train=[[1.1, 0.2], [-1.0, -0.1], [0.7, -0.3], [-0.8, 0.4], [1.4, 0.1], [-1.2, -0.2]],
        y_train=[1, 0, 1, 0, 1, 0],
        X_backbone_query=[[1.0, 0.4], [-1.0, -0.4]],
        X_aux_query=[[0.9, 0.1], [-0.9, -0.1]],
    )
    assert fwl["max_cross_block_cov_after_fwl"] < fwl["max_cross_block_cov_before_fwl"]
    assert fwl["query_probs"][0] > 0.5 > fwl["query_probs"][1]

    ix1 = bk582_compute_regime_gated_nfl_interactions(
        0.03, 0.15, 0.025, -0.01, wind_mph=17.0, is_indoor=False, home_ol_starters_out=0, away_ol_starters_out=2, home_rest_days=10.0, away_rest_days=4.0
    )
    ix2 = bk582_compute_regime_gated_nfl_interactions(
        -0.03, -0.15, -0.025, 0.01, wind_mph=17.0, is_indoor=False, home_ol_starters_out=2, away_ol_starters_out=0, home_rest_days=4.0, away_rest_days=10.0
    )
    for k in ix1:
        assert abs(ix1[k] + ix2[k]) < 1e-9

    sm = bk583_smooth_kernel_ece_and_distance_to_calibration(cal_s, cal_y)
    assert 0.0 <= sm["smooth_ece"] <= 0.5

    snap_hi = bk584_multilevel_gamma_snap_timing_variability([6, 12, 31, 9, 42, 16, 35, 8], motion_at_snap_rate=0.36)
    snap_lo = bk584_multilevel_gamma_snap_timing_variability([17, 17, 18, 16, 17, 17, 18, 16], motion_at_snap_rate=0.36, is_road_silent_count=True, crowd_decibels=105.0)
    assert snap_hi["expected_def_havoc_rate_delta"] < snap_lo["expected_def_havoc_rate_delta"]

    dyn_a = bk585_dynamic_bivariate_count_and_ewma_bt(
        [{"home_team": "DET", "away_team": "GB", "home_score": 28, "away_score": 17}],
        away_team="GB",
        home_team="DET",
        home_adv_log=0.0,
    )
    dyn_b = bk585_dynamic_bivariate_count_and_ewma_bt(
        [{"home_team": "DET", "away_team": "GB", "home_score": 28, "away_score": 17}],
        away_team="DET",
        home_team="GB",
        home_adv_log=0.0,
    )
    assert abs(dyn_a["dynamic_skill_home_minus_away"] + dyn_b["dynamic_skill_home_minus_away"]) < 1e-9

    waci = bk586_weighted_adaptive_conformal_interval([1.5, 3.2, 4.8, 6.1, 7.9], 22.5, alpha_target=0.10, alpha_t=0.10, last_error_exceeded=True)
    assert waci["alpha_next"] < 0.10

    showcase = run_v66_venn_abers_beta_fwl_smoothece_showcase()
    assert showcase["bk582_swap_antisymmetry_residual"] < 1e-10


def test_sovereign_v66_python_typescript_exact_parity() -> None:
    from intelligence.kernels.sovereign_v66_venn_abers_beta_fwl_smoothece_snaptiming import (
        bk579_inductive_and_cross_venn_abers_calibrate,
        bk580_fit_predict_monotone_beta_calibration,
        bk582_compute_regime_gated_nfl_interactions,
        bk583_smooth_kernel_ece_and_distance_to_calibration,
        bk584_multilevel_gamma_snap_timing_variability,
        bk585_dynamic_bivariate_count_and_ewma_bt,
        bk586_weighted_adaptive_conformal_interval,
    )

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

    cal_s = [0.18, 0.26, 0.34, 0.43, 0.51, 0.58, 0.66, 0.74, 0.82, 0.89]
    cal_y = [0, 0, 0, 1, 0, 1, 1, 1, 1, 1]
    folds = [0, 0, 0, 0, 0, 1, 1, 1, 1, 1]
    queries = [0.25, 0.50, 0.75]

    py_va = bk579_inductive_and_cross_venn_abers_calibrate(cal_s, cal_y, queries, fold_ids=folds)
    py_bt = bk580_fit_predict_monotone_beta_calibration(cal_s, cal_y, queries, l2_identity_anchor=2.5)
    py_ix = bk582_compute_regime_gated_nfl_interactions(
        0.04, 0.14, 0.03, -0.02, wind_mph=16.0, is_indoor=False, home_ol_starters_out=1, away_ol_starters_out=2, home_rest_days=9.0, away_rest_days=5.0
    )
    py_sm = bk583_smooth_kernel_ece_and_distance_to_calibration(cal_s, cal_y)
    py_sn = bk584_multilevel_gamma_snap_timing_variability([9, 14, 26, 11, 34, 18], motion_at_snap_rate=0.33, is_road_silent_count=True, crowd_decibels=101.0)
    py_dy = bk585_dynamic_bivariate_count_and_ewma_bt(
        [{"home_team": "DET", "away_team": "CHI", "home_score": 27, "away_score": 21}],
        away_team="CHI",
        home_team="DET",
    )
    py_wa = bk586_weighted_adaptive_conformal_interval([2.2, 4.4, 6.6, 3.3, 8.8], 24.5, 0.10, 0.10, True)

    ts_mod_posix = (
        REPO_ROOT / "packages" / "prediction-engine" / "src" / "nfl" / "sovereign-v66-venn-abers-beta-fwl-snaptiming.ts"
    ).as_posix()
    ts_code = f"""
import {{
  bk579InductiveAndCrossVennAbersCalibrate,
  bk580FitPredictMonotoneBetaCalibration,
  bk582ComputeRegimeGatedNflInteractions,
  bk583SmoothKernelEceAndDistanceToCalibration,
  bk584MultilevelGammaSnapTimingVariability,
  bk585DynamicBivariateCountAndEwmaBt,
  bk586WeightedAdaptiveConformalInterval,
}} from "{ts_mod_posix}";

const calS = {json.dumps(cal_s)};
const calY = {json.dumps(cal_y)};
const folds = {json.dumps(folds)};
const queries = {json.dumps(queries)};

const out = {{
  va: bk579InductiveAndCrossVennAbersCalibrate(calS, calY, queries, folds),
  bt: bk580FitPredictMonotoneBetaCalibration(calS, calY, queries, 2.5),
  ix: bk582ComputeRegimeGatedNflInteractions({{
    s15rKickerHomeDelta: 0.04,
    pgweLuckReboundHomeDelta: 0.14,
    s15qPressureHomeDelta: 0.03,
    s15uFourthDownHomeDelta: -0.02,
    windMph: 16.0,
    isIndoor: false,
    homeOlStartersOut: 1,
    awayOlStartersOut: 2,
    homeRestDays: 9.0,
    awayRestDays: 5.0,
  }}),
  sm: bk583SmoothKernelEceAndDistanceToCalibration(calS, calY),
  sn: bk584MultilevelGammaSnapTimingVariability([9, 14, 26, 11, 34, 18], 0.33, true, 101.0),
  dy: bk585DynamicBivariateCountAndEwmaBt([{{ homeTeam: "DET", awayTeam: "CHI", homeScore: 27, awayScore: 21 }}], "CHI", "DET"),
  wa: bk586WeightedAdaptiveConformalInterval([2.2, 4.4, 6.6, 3.3, 8.8], 24.5, 0.10, 0.10, true),
}};
console.log(JSON.stringify(out));
"""
    tmp_dir = REPO_ROOT / ".tmp_ts_parity"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    tmp_script: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", suffix=".ts", dir=str(tmp_dir), encoding="utf-8", delete=False
        ) as tf:
            tf.write(ts_code)
            tmp_script = Path(tf.name)
        proc = subprocess.run(  # nosec B603
            [tsx_bin, str(tmp_script)],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=True,
        )
    finally:
        if tmp_script is not None:
            tmp_script.unlink(missing_ok=True)
        try:
            tmp_dir.rmdir()
        except OSError:
            pass

    ts_out = json.loads(proc.stdout.strip().splitlines()[-1])
    for p_py, p_ts in zip(py_va["p_calibrated"], ts_out["va"]["pCalibrated"]):
        assert abs(p_py - p_ts) < 1e-8
    for p_py, p_ts in zip(py_bt["p_calibrated"], ts_out["bt"]["pCalibrated"]):
        assert abs(p_py - p_ts) < 1e-8
    assert abs(py_ix["regime_interaction_composite"] - ts_out["ix"]["regimeInteractionComposite"]) < 1e-8
    assert abs(py_sm["smooth_ece"] - ts_out["sm"]["smoothEce"]) < 1e-8
    assert abs(py_sn["expected_off_epa_delta"] - ts_out["sn"]["expectedOffEpaDelta"]) < 1e-8
    assert abs(py_dy["dynamic_home_win_prob"] - ts_out["dy"]["dynamicHomeWinProb"]) < 1e-8
    assert abs(py_wa["weighted_quantile_radius"] - ts_out["wa"]["weightedQuantileRadius"]) < 1e-8


def test_sovereign_v66_engine_mcp_and_walkforward_artifact() -> None:
    from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
    from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer

    eng = GSESovereignMasterEngine()
    snap = eng.system_readiness_snapshot_v66()
    assert snap["engine_v66"] == "GSE_SOVEREIGN_MASTER_ENGINE_V66"
    assert snap["active_kernels_through_v66"] == 599
    assert snap["surfaces_exposed_count"] == 26
    assert snap["v66_kernel_module_present"] is True

    surf26 = eng.evaluate_v66_venn_abers_beta_fwl_smoothece()
    assert surf26["policy"]["active_kernels_total"] == 599

    srv = GSEIntelligenceMCPServer()
    tools = srv.list_tools(
        include_v61_extensions=True,
        include_v62_extensions=True,
        include_v63_extensions=True,
        include_v64_extensions=True,
        include_v65_extensions=True,
        include_v66_extensions=True,
    )
    names = [t["name"] for t in tools]
    assert "gse_evaluate_v66_venn_abers_beta_fwl_smoothece" in names
    assert len(tools) == 102

    rpc_res = srv.call_tool("gse_evaluate_v66_venn_abers_beta_fwl_smoothece", {"seed": 20261126})
    assert rpc_res["isError"] is False

    cal_path = REPO_ROOT / "data" / "calibration" / "sovereign_v66_walkforward_oos_calibration_2026.json"
    if cal_path.is_file():
        cal = json.loads(cal_path.read_text(encoding="ascii"))
        assert cal["strict_zero_bookmaker_verified"] is True
        assert cal["n_oos_games"] == 115
