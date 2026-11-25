"""
Phase 42 Unit & Integration Tests (BK-55 .. BK-60, MEM-17 .. MEM-18, 18 MCP Tools,
60 Verified Kernels):
  - BK-55: OSF h8r7z + b5d3q Availability-Confounding Diagnostic & Soft-Tissue Hazard
  - BK-56: OSF f6mkr Fujisaki Confidence-Filtered Abstaining Ensemble Voter
  - BK-57: Drive engine_reverse.py Alt-Ladder CDF Kernel Inversion + Ed Miller Synthetic Hold
  - BK-58: Diebold (2024) Part IV Diebold-Mariano HAC, Bates-Granger Weights & PIT KS
  - BK-59: Severini (3e) Ch. 10 DFS Mean-Variance-Skewness GPP vs Cash Contest Utility
  - BK-60: Eager & Erickson Ch. 2/6 Stability-Shrunk Poisson Passing TD Model
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from scipy import stats

from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
from intelligence.kernels.osf10_and_drive_books_alpha_kernels_v13 import (
    bk55_availability_confound_diagnostic,
    bk55_week_ahead_soft_tissue_hazard,
    bk56_confidence_filtered_ensemble_vote,
    bk57_ed_miller_synthetic_hold,
    bk57_reverse_engineer_alt_ladder_kernel,
    bk58_bates_granger_optimal_weights,
    bk58_diebold_mariano_test,
    bk58_pit_density_calibration_test,
    bk59_severini_dfs_contest_utility,
    bk60_eager_poisson_td_and_stability,
)
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_bk55_availability_confound_and_soft_tissue_hazard():
    rng = np.random.default_rng(42)
    n = 400
    prior_lim = np.zeros(n, dtype=int)
    prior_lim[:80] = 1
    # Availability-dominated signal: high risk when prior_lim==1, near noise when healthy
    y = np.zeros(n, dtype=int)
    y[:80] = (rng.random(80) < 0.45).astype(int)
    y[80:] = (rng.random(320) < 0.08).astype(int)
    p = np.where(prior_lim == 1, 0.45 + 0.05 * rng.random(n), 0.08 + 0.04 * rng.random(n))

    diag = bk55_availability_confound_diagnostic(y, p, prior_lim)
    assert diag["auc_full"] > diag["auc_restricted_healthy"] + 0.08
    assert diag["availability_relative_risk"] > 2.5
    assert diag["confounding_verdict"] == "AVAILABILITY_DOMINATED"

    h_lim = bk55_week_ahead_soft_tissue_hazard(29.0, 2.0, 0.55, 0.85, 1.30, short_rest_flag=1, turf_flag=1, practice_limited_or_dnp=1)
    h_ok = bk55_week_ahead_soft_tissue_hazard(23.0, 0.0, 0.78, 0.78, 1.00, short_rest_flag=0, turf_flag=0, practice_limited_or_dnp=0)
    assert h_lim["p_week_ahead_time_loss_hazard"] > h_ok["p_week_ahead_time_loss_hazard"] * 3.0
    assert h_lim["snap_ceiling_multiplier"] < h_ok["snap_ceiling_multiplier"]


def test_bk56_fujisaki_confidence_filtered_abstention():
    # Low-margin coin-flip architectures MUST abstain -> PASS
    v_pass = bk56_confidence_filtered_ensemble_vote([0.52, 0.54, 0.48, 0.51], abstain_margin=0.08, min_active_voters=3)
    assert v_pass["decision"] == "PASS"
    assert v_pass["n_active_voters"] == 0

    # 3 confident OVER architectures + 1 weak noise architecture -> OVER unanimous active
    v_over = bk56_confidence_filtered_ensemble_vote(
        [0.64, 0.68, 0.62, 0.51], abstain_margin=0.08, min_active_voters=3, predicted_crowd_over_share=0.50
    )
    assert v_over["decision"] == "OVER"
    assert v_over["n_active_voters"] == 3
    assert v_over["unanimous_active"] is True
    assert v_over["sp_side"] == "OVER"


def test_bk57_alt_ladder_kernel_inversion_and_ed_miller_synthetic_hold():
    # Synthetic Pinnacle Gaussian spread ladder with exact fair=-3.5, sigma=13.5
    xs = np.linspace(-10.5, 3.5, 15)
    ys = stats.norm.cdf((xs - (-3.5)) / 13.5)
    fit = bk57_reverse_engineer_alt_ladder_kernel(list(zip(xs, ys)), model_sigma=16.2)
    assert fit["valid"] is True
    assert abs(fit["fair_line_probit"] - (-3.5)) < 0.05
    assert abs(fit["sigma_book_probit"] - 13.5) < 0.05
    assert fit["gaussian_cdf_rmse"] < 0.005
    assert fit["kernel_identified"] is True
    assert fit["tail_mispricing_signal"] == "BOOK_UNDERPRICES_TAIL_VARIANCE_ALT_OVER_EDGE"

    syn = bk57_ed_miller_synthetic_hold([
        ("BookA", -105.0, -115.0),
        ("BookB", -115.0, -102.0),
    ])
    assert syn["synthetic_hold_pct"] < syn["avg_single_book_hold_pct"]
    assert syn["best_side_a_book"] == "BookA"
    assert syn["best_side_b_book"] == "BookB"


def test_bk58_bk59_bk60_diebold_severini_and_eager_poisson():
    rng = np.random.default_rng(7)
    y = rng.normal(50.0, 20.0, size=300)
    pa = y + rng.normal(0.0, 10.0, size=300)
    pb = y + rng.normal(0.0, 16.0, size=300)
    dm = bk58_diebold_mariano_test(y, pa, pb, loss="squared")
    assert dm["model_a_significantly_better_p05"] is True
    assert dm["dm_stat"] < -3.0

    bg = bk58_bates_granger_optimal_weights(y, np.column_stack([pa, pb]), ridge_shrink_to_equal=0.15)
    assert bg["weights"][0] > bg["weights"][1]
    assert abs(sum(bg["weights"]) - 1.0) < 1e-3

    pit = bk58_pit_density_calibration_test(y, pa, np.full(300, 10.0))
    assert pit["dispersion_diagnosis"] == "WELL_CALIBRATED_DENSITY"

    # BK-59 Severini Ch. 10: GPP (target > mean) rewards variance (dP/dsigma > 0); Cash (target < mean) penalizes it!
    gpp = bk59_severini_dfs_contest_utility(lineup_mean=150.0, lineup_std=32.0, contest_threshold=200.0, n_entries=20)
    cash = bk59_severini_dfs_contest_utility(lineup_mean=150.0, lineup_std=22.0, contest_threshold=135.0, n_entries=1)
    assert gpp["dp_dsigma_l"] > 0.0
    assert gpp["optimal_variance_regime"] == "MAXIMIZE_VARIANCE_GPP_STACK"
    assert cash["dp_dsigma_l"] < 0.0
    assert cash["optimal_variance_regime"] == "MINIMIZE_VARIANCE_CASH_FLOOR"
    assert gpp["p_portfolio_clear_threshold"] > gpp["p_single_clear_threshold"]

    # BK-60 Eager & Erickson stability-shrunk Poisson Pass TD
    td_hi = bk60_eager_poisson_td_and_stability(0.065, 350.0, expected_pass_attempts=36.0, game_total_line=51.5, prop_line=1.5)
    td_lo = bk60_eager_poisson_td_and_stability(0.032, 350.0, expected_pass_attempts=28.0, game_total_line=39.5, prop_line=1.5)
    assert td_hi["p_over_poisson"] > 0.55
    assert td_lo["p_under_poisson"] > 0.55


def test_phase42_60_kernels_18_mcp_tools_and_sovereign_readiness():
    eng = GSESovereignMasterEngine()
    snap = eng.system_readiness_snapshot()
    assert snap["verified_kernels_count"] >= 60
    assert snap["mem0_lessons_count"] >= 18
    assert snap["all_core_proofs_present"] is True

    srv = GSEIntelligenceMCPServer()
    names = {t["name"] for t in srv.list_tools()}
    assert len(names) >= 18
    assert "evaluate_bk55_bk57_confound_and_alt_ladder" in names
    assert "evaluate_bk59_bk60_severini_and_poisson" in names

    r = srv.call_tool("evaluate_bk59_bk60_severini_and_poisson", {"lineup_mean": 152.0, "lineup_std": 32.0, "contest_threshold": 200.0})
    assert r["isError"] is False
    payload = json.loads(r["content"][0]["text"])
    assert payload["bk59_severini_dfs_utility"]["optimal_variance_regime"] == "MAXIMIZE_VARIANCE_GPP_STACK"
