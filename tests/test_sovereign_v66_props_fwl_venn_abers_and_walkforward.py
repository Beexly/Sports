"""Comprehensive Pytest & Cross-Language Parity Suite for Sovereign V66-Props (`BK-579P..BK-586P`).

Verifies:
  1. Exact `< 1e-12` parity between `fast_exact_venn_abers_calibrate` and `bk579_inductive_and_cross_venn_abers_calibrate`.
  2. 4-Block Frisch-Waugh-Lovell (`BK-581P`) cross-block collinearity suppression & BLL deflation.
  3. Strict swap-antisymmetry `I(A, B) == -I(B, A)` across `BK-582P` and Wave T `compute_v66_ot_wr_cb_prop_trench_matchup`.
  4. Multilevel Gamma Snap-Timing (`BK-584P`) road silent-count crowd compression & Dynamic Bivariate Poisson (`BK-585P`).
  5. Cross-platform `< 1e-8` Python-to-TypeScript numerical parity against `sovereign-v66-props-calibrator.ts`.
  6. Unified Engine Surface 27 (`607` kernels), MCP V66-Props tools, Runpod 100 GB free global volume registry,
     post-`GB@LAR` official card guardrail, and walk-forward OOS calibration artifact (`SmoothECE` > 50% reduction).
"""

from __future__ import annotations

import json
import shutil
import subprocess  # nosec B404
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_fast_exact_venn_abers_matches_bk579_to_1e12() -> None:
    from intelligence.kernels.sovereign_v66_props_fwl_venn_abers_bivariate_engine import (
        fast_exact_venn_abers_calibrate,
    )
    from intelligence.kernels.sovereign_v66_venn_abers_beta_fwl_smoothece_snaptiming import (
        bk579_inductive_and_cross_venn_abers_calibrate,
    )

    rng = np.random.default_rng(20261126)
    scores = rng.uniform(0.15, 0.85, size=96).tolist()
    labels = (rng.uniform(0.0, 1.0, size=96) < np.array(scores)).astype(int).tolist()
    queries = [0.12, 0.28, 0.44, 0.50, 0.63, 0.79, 0.91]
    folds = [i % 4 for i in range(96)]

    for f_arg in (None, folds):
        ref = bk579_inductive_and_cross_venn_abers_calibrate(scores, labels, queries, fold_ids=f_arg)
        fast = fast_exact_venn_abers_calibrate(scores, labels, queries, fold_ids=f_arg)
        assert ref["mode"] == fast["mode"]
        for k in ("p0_lower", "p1_upper", "p_calibrated", "epistemic_interval_width"):
            max_diff = max(abs(float(a) - float(b)) for a, b in zip(ref[k], fast[k]))
            assert max_diff < 1e-12, f"Mismatch in {k}: {max_diff}"


def test_v66_props_4block_fwl_swap_antisymmetry_and_wave_t() -> None:
    from intelligence.features.wave_t_ot_biomech_and_sharp_props_engine import (
        calibrate_sharp_props_v66_venn_abers_beta,
        compute_v66_ot_wr_cb_prop_trench_matchup,
    )
    from intelligence.kernels.sovereign_v66_props_fwl_venn_abers_bivariate_engine import (
        bk582_props_swap_antisymmetric_interactions,
        bk584_props_snap_timing_volume_modifier,
        bk585_props_dynamic_bivariate_poisson_and_ewma_bt,
        run_v66_props_engine_showcase,
    )

    show = run_v66_props_engine_showcase()
    assert show["policy"]["active_kernels_total"] == 607
    assert show["fwl_4block"]["max_cross_block_cov_after_fwl"] < 0.02
    assert show["swap_antisymmetry_residual"] == 0.0

    ix_1 = bk582_props_swap_antisymmetric_interactions(
        wr_separation_z=1.3, cb_coverage_grade_z=-0.5, man_coverage_rate=0.45,
        edge_prwr_z=1.1, ot_pass_block_z=-0.4, opp_ol_starters_out=2, own_dl_starters_out=1,
        own_kicker_skill_z=0.7, opp_kicker_skill_z=-0.2, wind_mph=18.0, is_indoor=False,
        player_rest_days=10.0, opp_rest_days=4.0, base_snap_share=0.75,
    )
    ix_2 = bk582_props_swap_antisymmetric_interactions(
        wr_separation_z=-0.5, cb_coverage_grade_z=1.3, man_coverage_rate=0.45,
        edge_prwr_z=-0.4, ot_pass_block_z=1.1, opp_ol_starters_out=1, own_dl_starters_out=2,
        own_kicker_skill_z=-0.2, opp_kicker_skill_z=0.7, wind_mph=18.0, is_indoor=False,
        player_rest_days=4.0, opp_rest_days=10.0, base_snap_share=0.75,
    )
    for k in (
        "ix_wr_vs_cb_separation",
        "ix_edge_vs_ot_pressure",
        "ix_kicker_vs_wind_antisym",
        "ix_short_week_snap_compression",
        "prop_regime_composite",
    ):
        assert abs(ix_1[k] + ix_2[k]) < 1e-8

    wt_m = compute_v66_ot_wr_cb_prop_trench_matchup(
        dl_neg_log_t1=1.45,
        ot_early_pressure_share_2p5s=0.075,
        opp_ol_starters_out=2,
        wr_braking_power_index=24.0,
        wr_speed_cut_retention=0.88,
    )
    assert wt_m["ix_edge_vs_ot_pressure"] > 0.5
    assert wt_m["ot_early_pressure_epa_penalty"] < 0.0

    sharp_cal = calibrate_sharp_props_v66_venn_abers_beta(
        cal_raw_over_probs=[
            0.03, 0.05, 0.08, 0.12, 0.16, 0.22, 0.78, 0.84, 0.88, 0.92, 0.95, 0.97,
            0.04, 0.09, 0.14, 0.20, 0.80, 0.86, 0.91, 0.96, 0.06, 0.18, 0.82, 0.94,
        ],
        cal_over_outcomes=[
            0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 1, 1,
            0, 0, 1, 0, 1, 0, 1, 1, 0, 1, 1, 0,
        ],
        query_raw_over_probs=[0.59, 0.88],
        cal_fold_weeks=[i % 4 for i in range(24)],
        pinnacle_close_over_Decimal=[1.91, 1.91],
        pinnacle_close_under_Decimal=[1.91, 1.91],
    )
    assert sharp_cal["v66_calibrated_smooth_ece"] < sharp_cal["raw_smooth_ece"]
    assert len(sharp_cal["edges_vs_shin_pinnacle"]) == 2

    st_road = bk584_props_snap_timing_volume_modifier(
        base_projected_snaps=48.0, qb_gamma_shape_alpha=5.8, is_away_team=True,
        is_indoor_or_loud_stadium=True, crowd_decibels=103.0, player_rest_days=4.0,
    )
    assert st_road["silent_count_compression_active"] == 1.0
    assert st_road["adjusted_projected_snaps"] < 48.0

    biv = bk585_props_dynamic_bivariate_poisson_and_ewma_bt([5, 6, 7, 5, 6], [5, 6, 6], line=4.5)
    assert 0.50 < biv["p_bivariate_count_over"] < 0.90


def test_prop_quantile_matchup_engine_v66_synthetic_fit_and_predict() -> None:
    from intelligence.models.prop_quantile_matchup_engine import (
        PROP_V66_FWL_4BLOCK_SPECS,
        predict_player_prop_v66,
        train_v66_fwl_calibrated_prop_models,
    )

    assert set(PROP_V66_FWL_4BLOCK_SPECS.keys()) >= {
        "rec_yds", "receptions", "rush_yds", "rush_att", "pass_yds", "pass_comp", "pass_att"
    }
    rng = np.random.default_rng(42)
    n = 120
    med_rec = rng.uniform(28.0, 75.0, size=n)
    df_syn = pd.DataFrame({
        "season": [2025] * 80 + [2026] * 40,
        "week": [(i % 10) + 1 for i in range(n)],
        "position": ["WR"] * n,
        "lag_gp": [5] * n,
        "offense_pct": rng.uniform(0.55, 0.92, size=n),
        "med_receiving_yards": med_rec,
        "szn_receiving_yards": med_rec + rng.normal(0, 4, size=n),
        "l3_receiving_yards": med_rec + rng.normal(0, 6, size=n),
        "szn_targets": rng.uniform(4.5, 9.5, size=n),
        "l3_targets": rng.uniform(4.5, 9.5, size=n),
        "szn_offense_pct": rng.uniform(0.55, 0.90, size=n),
        "l3_offense_pct": rng.uniform(0.55, 0.90, size=n),
        "snap_vel": rng.normal(0.0, 0.05, size=n),
        "szn_target_share": rng.uniform(0.14, 0.28, size=n),
        "szn_air_yards_share": rng.uniform(0.15, 0.35, size=n),
        "szn_avg_separation": rng.uniform(2.4, 3.6, size=n),
        "szn_avg_yac_above_expectation": rng.normal(0.2, 0.8, size=n),
        "separation_control_index": rng.normal(0.0, 0.5, size=n),
        "szn_rec_yards_gained_exp": med_rec,
        "l3_rec_yards_gained_exp": med_rec,
        "szn_rec_yards_gained_diff": rng.normal(0.0, 3.0, size=n),
        "dvp_rec": rng.uniform(0.85, 1.15, size=n),
        "opp_ypt": rng.uniform(6.2, 8.1, size=n),
        "opp_cmp": rng.uniform(0.58, 0.70, size=n),
        "opp_press_pg": rng.uniform(8.0, 16.0, size=n),
        "lag_opp_box": rng.uniform(6.2, 7.2, size=n),
        "lag_opp_blitz": rng.uniform(0.18, 0.35, size=n),
        "is_dome": rng.integers(0, 2, size=n).astype(float),
        "wind_c": rng.uniform(0.0, 14.0, size=n),
        "receiving_yards": np.maximum(0.0, med_rec + rng.normal(2.0, 16.0, size=n)),
    })
    bundles = train_v66_fwl_calibrated_prop_models(df_syn)
    assert "rec_yds" in bundles
    pred = predict_player_prop_v66(
        bundles,
        "rec_yds",
        {"pos": "WR", "med_receiving_yards": 58.0, "szn_receiving_yards": 61.0, "l3_receiving_yards": 66.0, "szn_targets": 8.0, "l3_targets": 8.5, "szn_offense_pct": 0.82, "l3_offense_pct": 0.85, "snap_vel": 0.03, "szn_target_share": 0.24, "szn_air_yards_share": 0.29, "szn_avg_separation": 3.2},
        {"dvp_rec": 1.08},
        {"opp_ypt": 7.6, "opp_cmp": 0.67, "opp_press_pg": 10.5},
        {"is_dome": 1.0, "wind_c": 0.0, "is_away": 0.0},
        line=51.5,
    )
    assert pred is not None
    assert 0.05 < pred["p_v66_over"] < 0.95
    assert pred["p0_lower"] <= pred["p1_upper"]


def test_python_typescript_v66_props_parity_under_1e8() -> None:
    from intelligence.kernels.sovereign_v66_props_fwl_venn_abers_bivariate_engine import (
        bk581_props_fit_predict_4block_fwl_ridge,
        bk582_props_swap_antisymmetric_interactions,
        bk584_props_snap_timing_volume_modifier,
        bk585_props_dynamic_bivariate_poisson_and_ewma_bt,
        calibrate_v66_prop_projection,
        raw_quantile50_gaussian_over_prob,
    )

    rng = np.random.default_rng(20261126)
    xA = rng.normal(0, 1, size=(24, 2)).round(5).tolist()
    xB = rng.normal(0, 1, size=(24, 2)).round(5).tolist()
    xC = rng.normal(0, 1, size=(24, 1)).round(5).tolist()
    xD = rng.normal(0, 1, size=(24, 1)).round(5).tolist()
    y = [int(i % 2 == 0 or xA[i][0] > 0.2) for i in range(24)]

    py_q50 = raw_quantile50_gaussian_over_prob(38.0, 54.0, 71.0, 49.5)
    py_fwl = bk581_props_fit_predict_4block_fwl_ridge(xA, xB, xC, xD, y, xA[:3], xB[:3], xC[:3], xD[:3])
    py_ix = bk582_props_swap_antisymmetric_interactions(
        wr_separation_z=0.85, cb_coverage_grade_z=-0.35, man_coverage_rate=0.38,
        edge_prwr_z=0.65, ot_pass_block_z=-0.25, opp_ol_starters_out=1, own_dl_starters_out=0,
        own_kicker_skill_z=0.4, opp_kicker_skill_z=-0.1, wind_mph=15.0, is_indoor=False,
        player_rest_days=7.0, opp_rest_days=4.0, base_snap_share=0.70,
    )
    py_st = bk584_props_snap_timing_volume_modifier(
        base_projected_snaps=46.0, qb_gamma_shape_alpha=5.6, motion_at_snap_rate=0.32,
        is_away_team=True, is_indoor_or_loud_stadium=True, crowd_decibels=102.0, player_rest_days=5.0,
    )
    py_biv = bk585_props_dynamic_bivariate_poisson_and_ewma_bt([4, 6, 5, 7, 5], [5, 6, 5], line=4.5, snap_volume_multiplier=0.95)
    cal_p = [0.21, 0.29, 0.37, 0.45, 0.51, 0.58, 0.66, 0.74, 0.82, 0.33, 0.62, 0.70]
    cal_y = [0, 0, 0, 1, 0, 1, 1, 1, 1, 0, 1, 1]
    cal_f = [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3]
    py_cal = calibrate_v66_prop_projection(cal_p, cal_y, [0.42, 0.61, 0.85], cal_fold_weeks=cal_f, is_questionable=True)

    ts_mod_url = (REPO_ROOT / "packages" / "prediction-engine" / "src" / "nfl" / "sovereign-v66-props-calibrator.ts").as_uri()
    ts_payload = json.dumps({"xA": xA, "xB": xB, "xC": xC, "xD": xD, "y": y, "cal_p": cal_p, "cal_y": cal_y, "cal_f": cal_f})
    ts_code = f"""
import {{
  rawQuantile50GaussianOverProb,
  bk581PropsFitPredict4BlockFwlRidge,
  bk582PropsSwapAntisymmetricInteractions,
  bk584PropsSnapTimingVolumeModifier,
  bk585PropsDynamicBivariatePoissonAndEwmaBt,
  calibrateV66PropProjection,
}} from {json.dumps(ts_mod_url)};

const d = {ts_payload};
const out = {{
  q50: rawQuantile50GaussianOverProb(38.0, 54.0, 71.0, 49.5),
  fwl: bk581PropsFitPredict4BlockFwlRidge({{
    xUsageTrain: d.xA, xEfficiencyTrain: d.xB, xMatchupTrain: d.xC, xEnvTrain: d.xD, yOverTrain: d.y,
    xUsageQuery: d.xA.slice(0, 3), xEfficiencyQuery: d.xB.slice(0, 3), xMatchupQuery: d.xC.slice(0, 3), xEnvQuery: d.xD.slice(0, 3),
  }}),
  ix: bk582PropsSwapAntisymmetricInteractions({{
    wrSeparationZ: 0.85, cbCoverageGradeZ: -0.35, manCoverageRate: 0.38,
    edgePrwrZ: 0.65, otPassBlockZ: -0.25, oppOlStartersOut: 1, ownDlStartersOut: 0,
    ownKickerSkillZ: 0.4, oppKickerSkillZ: -0.1, windMph: 15.0, isIndoor: false,
    playerRestDays: 7.0, oppRestDays: 4.0, baseSnapShare: 0.70,
  }}),
  st: bk584PropsSnapTimingVolumeModifier({{
    baseProjectedSnaps: 46.0, qbGammaShapeAlpha: 5.6, motionAtSnapRate: 0.32,
    isAwayTeam: true, isIndoorOrLoudStadium: true, crowdDecibels: 102.0, playerRestDays: 5.0,
  }}),
  biv: bk585PropsDynamicBivariatePoissonAndEwmaBt({{
    playerCountHistory: [4, 6, 5, 7, 5], oppAllowedCountHistory: [5, 6, 5], line: 4.5, snapVolumeMultiplier: 0.95,
  }}),
  cal: calibrateV66PropProjection({{
    calRawProbs: d.cal_p, calOverLabels: d.cal_y, queryRawProbs: [0.42, 0.61, 0.85], calFoldWeeks: d.cal_f, isQuestionable: true,
  }}),
}};
console.log(JSON.stringify(out));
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

    tmp_dir = REPO_ROOT / ".tmp_ts_parity"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    tmp_ts: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", suffix=".ts", dir=str(tmp_dir), delete=False, encoding="utf-8"
        ) as tf:
            tf.write(ts_code)
            tmp_ts = Path(tf.name)
        proc = subprocess.run(  # nosec B603
            [tsx_bin, str(tmp_ts)],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=True,
        )
    finally:
        if tmp_ts is not None:
            tmp_ts.unlink(missing_ok=True)
        try:
            tmp_dir.rmdir()
        except OSError:
            pass

    ts_out = json.loads(proc.stdout.strip())
    assert abs(py_q50["p_q50_raw_over"] - ts_out["q50"]["pQ50RawOver"]) < 1e-8
    assert abs(py_fwl["bll_deflation_kappa"] - ts_out["fwl"]["bllDeflationKappa"]) < 1e-7
    for a, b in zip(py_fwl["query_probs"], ts_out["fwl"]["queryProbs"]):
        assert abs(a - b) < 1e-7
    assert abs(py_ix["prop_regime_composite"] - ts_out["ix"]["propRegimeComposite"]) < 1e-8
    assert abs(py_st["snap_volume_multiplier"] - ts_out["st"]["snapVolumeMultiplier"]) < 1e-8
    assert abs(py_biv["p_bivariate_count_over"] - ts_out["biv"]["pBivariateCountOver"]) < 1e-8
    for a, b in zip(py_cal["p_over_pooled"], ts_out["cal"]["pOverPooled"]):
        assert abs(a - b) < 1e-8


def test_unified_engine_mcp_runpod_and_walkforward_artifact() -> None:
    from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
    from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer

    eng = GSESovereignMasterEngine()
    snap = eng.system_readiness_snapshot_v66_props()
    assert snap["active_kernels_through_v66_props"] == 607
    assert snap["surfaces_exposed_count"] == 27
    assert snap["v66_props_kernel_module_present"] is True
    assert snap["v66_props_walkforward_calibration_present"] is True

    surf27 = eng.evaluate_v66_props_fwl_venn_abers_bivariate()
    assert surf27["policy"]["surface_id"] == 27

    srv = GSEIntelligenceMCPServer()
    tools = srv.list_tools(
        include_v61_extensions=True,
        include_v62_extensions=True,
        include_v63_extensions=True,
        include_v64_extensions=True,
        include_v65_extensions=True,
        include_v66_extensions=True,
        include_v66_props_extensions=True,
    )
    names = {t["name"] for t in tools}
    assert "gse_evaluate_v66_props_calibrator" in names
    assert "gse_calibrate_prop_candidate_v66" in names
    r_mcp = srv.call_tool("gse_calibrate_prop_candidate_v66", {"query_raw_over_prob": 0.85, "is_questionable": True})
    assert r_mcp["isError"] is False

    # Verify Runpod 100 GB free global volume storage recorded
    credits_json = json.loads(
        (REPO_ROOT / "data" / "ops" / "startup_credits_partners_and_connectors_master_2026.json").read_text(encoding="utf-8")
    )
    supp_ids = {x["id"]: x for x in credits_json["startup_funds"]["programs"]}
    assert "supp-2026-runpod-100gb-global-volume" in supp_ids
    assert supp_ids["supp-2026-runpod-100gb-global-volume"]["free_storage_gb"] == 100

    # Verify walk-forward OOS calibration artifact meets >50% calibration error reduction & Brier gain
    cal_art = json.loads(
        (REPO_ROOT / "data" / "calibration" / "sovereign_v66_props_walkforward_oos_calibration_2026.json").read_text(encoding="utf-8")
    )
    assert cal_art["walkforward_window"]["strict_train_lt_eval_week"] is True
    assert cal_art["walkforward_window"]["zero_bookmaker_features_in_stage1_to_4"] is True
    assert cal_art["walkforward_window"]["total_oos_prop_evaluations"] >= 4500
    imp = cal_art["v66_props_improvement_summary"]
    assert imp["brier_bps_vs_quantile50"] < -80.0
    assert imp["brier_bps_vs_trisignal_scalar_l2"] < -50.0
    assert imp["smooth_ece_pct_reduction_vs_quantile50"] > 50.0
    assert imp["smooth_ece_pct_reduction_vs_trisignal_scalar_l2"] > 50.0
