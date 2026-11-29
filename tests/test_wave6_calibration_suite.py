"""Unit & integration tests for Wave 6 Recovery & Calibration Steps 1-10."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from intelligence.calibration.wave6_calibration_suite import (
    FROZEN_ECE_PROTOCOL,
    barocas_per_slice_calibration,
    calibration_intercept_slope,
    compute_cscv_pbo,
    compute_frozen_ece,
    deflated_sharpe_ratio,
    evaluate_and_log_recalibration,
    murphy_brier_decomposition,
    pit_diagnostics,
    planted_leak_self_test,
    season_walk_forward_splits,
)
from intelligence.trust.calibration import cohort_e_baseline


def test_esl_planted_leak_self_test_exposes_leak():
    res = planted_leak_self_test()
    assert res["self_test_passed"] is True
    assert res["leaky_pre_split_accuracy"] > 0.65
    assert abs(res["fold_wrapped_accuracy"] - 0.5) < 0.12


def test_cohort_e_murphy_decomposition_and_bin_residual():
    coh = cohort_e_baseline()
    assert abs(coh["brier"] - 0.2106) < 0.005
    assert abs(coh["adaptive_ece"] - 0.0126) < 0.005
    assert coh["murphy_calibrated"]["identity_holds"] is True
    assert abs(coh["murphy_raw"]["brier"] - coh["raw_brier"]) < 1e-4


def test_pit_christoffersen_barocas_pbo_dsr_and_walkforward():
    import numpy as np
    rng = np.random.default_rng(7)
    u = rng.uniform(0.0, 1.0, size=400)
    pit = pit_diagnostics(u, nominal_interval_alpha=0.10)
    assert pit["uniform_passes_95"] is True
    assert pit["christoffersen_cc"]["passes_cc_95"] is True

    p = rng.beta(2.5, 2.5, size=240)
    y = (rng.random(240) < p).astype(float)
    sl = np.where(rng.random(240) < 0.5, "home_fav", "home_dog")
    bar = barocas_per_slice_calibration(p, y, sl)
    assert "home_fav" in bar["slices"] and "home_dog" in bar["slices"]

    splits = season_walk_forward_splits(
        seasons=[2021]*40 + [2022]*40 + [2023]*40 + [2024]*40,
        weeks=list(range(1, 21)) * 8,
        min_train_seasons=2,
        purge_weeks=1,
        embargo_weeks=1,
    )
    assert len(splits) == 2
    assert all(sp.test_season > max(sp.train_seasons) for sp in splits)

    mat = rng.normal(0.0, 0.1, size=(120, 6))
    pbo = compute_cscv_pbo(mat, n_subsets=8)
    assert pbo["n_combinations"] == 70
    dsr = deflated_sharpe_ratio(0.15, 0.05, n_trials=6, n_obs=120)
    assert 0.0 <= dsr["dsr"] <= 1.0
