"""
Unit & Integration Tests for Phases 23-26:
  - Phase 23: Master 235-col 11-Season DuckDB Causal Lakehouse v3 (491k PBP + 130k PFR
              + 210k FTN + 478k Participation YPRR/TPRR + 1.71M Depth Charts + Kickers)
  - Phase 24: Deep Kernels v6 (BK-28 Beta Calibration, BK-29 Turnover/3rd-Down/RZ Luck
              Decomposition, BK-30 Skewed Gamma Survival, BK-31 Coach/RZ Kicker Physics)
  - Phase 25: Prop Alpha v6 4-Architecture Master Ensemble artifact integrity
  - Phase 26: Game Alpha v4 Deep PBP Multi-Architecture Stack artifact integrity
"""

from __future__ import annotations

import pytest
import json
from pathlib import Path

import numpy as np

from intelligence.kernels.deep_calibration_and_game_kernels_v6 import (
    bk28_apply_beta_calibration,
    bk28_fit_beta_calibration,
    bk29_turnover_rz_luck_regression,
    bk30_skewed_gamma_over_prob,
    bk31_coach_rz_kicker_fg_expected,
)
from intelligence.warehouse.duckdb_master_pbp_pfr_ftn_lakehouse_v3 import (
    build_master_v3_lakehouse,
    build_target_week_v3_inference_features,
    get_kicker_causal_priors,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_bk28_beta_calibration_improves_miscalibrated_probs():
    rng = np.random.default_rng(42)
    p_true = rng.uniform(0.15, 0.85, size=500)
    y = (rng.uniform(0.0, 1.0, size=500) < p_true).astype(float)
    # Overconfident miscalibrated model pushing toward 0/1
    p_bad = np.clip(0.5 + 1.4 * (p_true - 0.5), 0.02, 0.98)
    params = bk28_fit_beta_calibration(p_bad, y, l2_reg=0.05)
    assert params["oof_brier_after"] <= params["oof_brier_before"]
    cal = bk28_apply_beta_calibration(p_bad, params)
    assert np.all((cal >= 0.005) & (cal <= 0.995))


def test_bk29_turnover_rz_luck_regression_signs():
    # Unlucky team (lost 1.8 of 2.0 fumbles, low 35% RZ TD%, poor 3rd down vs strong early down) -> positive rebound!
    unlucky = bk29_turnover_rz_luck_regression(
        fumbles_total_per_game=2.0, fumbles_lost_per_game=1.8,
        rz_td_rate=0.35, rz_trips_per_game=3.5,
        early_down_success_rate=0.50, third_down_success_rate=0.30,
    )
    # Lucky team (lost 0.1 of 2.0 fumbles, 80% RZ TD%, 55% 3rd down vs 40% early down) -> negative regression!
    lucky = bk29_turnover_rz_luck_regression(
        fumbles_total_per_game=2.0, fumbles_lost_per_game=0.1,
        rz_td_rate=0.80, rz_trips_per_game=3.5,
        early_down_success_rate=0.40, third_down_success_rate=0.55,
    )
    assert unlucky["net_luck_rebound_pts"] > 2.0
    assert lucky["net_luck_rebound_pts"] < -2.0


def test_bk30_skewed_gamma_over_prob_monotone():
    p_low = bk30_skewed_gamma_over_prob(line=30.5, mu=55.0, sigma=28.0, zero_mass=0.05)
    p_mid = bk30_skewed_gamma_over_prob(line=55.5, mu=55.0, sigma=28.0, zero_mass=0.05)
    p_hi = bk30_skewed_gamma_over_prob(line=85.5, mu=55.0, sigma=28.0, zero_mass=0.05)
    assert 0.01 <= p_hi < p_mid < p_low <= 0.99


def test_bk31_coach_rz_kicker_physics():
    # Aggressive 4th-down coach + high RZ TD rate suppresses FG made vs conservative coach + RZ stalls
    agg = bk31_coach_rz_kicker_fg_expected(24.0, kicker_fg_oe_prior=0.0, coach_4th_go_rate=0.48, off_rz_td_rate=0.72, def_rz_td_rate_allowed=0.68, is_dome=True)
    cons = bk31_coach_rz_kicker_fg_expected(24.0, kicker_fg_oe_prior=0.1, coach_4th_go_rate=0.12, off_rz_td_rate=0.42, def_rz_td_rate_allowed=0.45, is_dome=True)
    assert cons["exp_fg_made"] > agg["exp_fg_made"] + 0.4


# Motif Group A (2026-12-03): reads untracked multi-season cache_v6_full_deep parquet
@pytest.mark.host_data
def test_phase23_master_lakehouse_v3_columns_and_causality():
    con, panel_v3, _ = build_master_v3_lakehouse(min_season=2016, max_season=2026, max_week_2026=10)
    assert len(panel_v3) >= 60000
    assert len(panel_v3.columns) >= 230
    assert int(panel_v3[panel_v3["season"] == 2026]["week"].max()) <= 10
    for c in ("rz_tgt_sh_l6", "yprr_l8", "tm_proe_l6", "opp_pass_funnel_l6", "depth_rank_curr", "ftn_off_twp_l6"):
        assert c in panel_v3.columns
    snap11 = build_target_week_v3_inference_features(con, 2026, 11)
    assert len(snap11.columns) >= 195
    kp = get_kicker_causal_priors(con, 2026, 11)
    assert len(kp) >= 50


def test_phase25_26_persisted_artifacts_integrity():
    v6p = REPO_ROOT / "data" / "engine" / "prop_alpha_v6_master_ensemble_validation_2026_11_23.json"
    if v6p.exists():
        v6 = json.loads(v6p.read_text(encoding="utf-8"))
        assert v6["lakehouse_v3_stats"]["total_cols"] >= 230
        assert v6["stage_c_2026_w11_pinnacle_real_props"]["brier_delta_vs_c17"] < 0.0

    g4p = REPO_ROOT / "data" / "engine" / "game_alpha_v4_master_pbp_validation_2026_11_23.json"
    if g4p.exists():
        g4 = json.loads(g4p.read_text(encoding="utf-8"))
        assert g4["matrix_stats"]["total_games_2016_2026"] >= 2500
