"""Tests for Wave 5 purged walk-forward referee, rest, and weather/roof experiments."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.calibration.run_referee_and_rest_walkforward_experiments import (  # noqa: E402
    _load_clean_schedules,
    compute_strict_causal_referee_priors,
    run_experiments,
)


def test_wave5_experiments_deterministic_and_positive_spread_corr() -> None:
    r1 = run_experiments()
    r2 = run_experiments()
    assert json.dumps(r1, sort_keys=True) == json.dumps(r2, sort_keys=True)
    assert r1["spread_line_vs_result_corr"] > 0.35
    assert r1["n_total_reg_games"] >= 1800

    for key in (
        "E1_referee_crew_totals",
        "E2a_rest_linear",
        "E2b_rest_nonlinear",
        "E3_outdoor_wind_cold_totals",
    ):
        exp = r1["experiments"][key]
        metrics = exp["all_oos"] if "all_oos" in exp else exp
        assert metrics["n_test"] >= 500
        assert metrics["verdict"] in ("PROMOTED_CANDIDATE", "TESTED_NULL_HOLD")
        expected_promoted = (
            metrics["delta_mae"] < 0.0
            and metrics["rademacher_p"] <= 0.05
            and metrics["paired_brier_eb_lcb"] > 0.0
        )
        assert exp["verdict"] == ("PROMOTED_CANDIDATE" if expected_promoted else "TESTED_NULL_HOLD")


def test_referee_priors_are_strictly_causal_no_future_leak() -> None:
    df_orig = _load_clean_schedules()
    df_perturbed = df_orig.copy()
    mask_2025 = df_perturbed["season"] == 2025
    df_perturbed.loc[mask_2025, "total"] = df_perturbed.loc[mask_2025, "total"] + 50.0
    df_perturbed["total_residual"] = (
        df_perturbed["total"].astype(float) - df_perturbed["total_line"].astype(float)
    )

    p_orig, c_orig = compute_strict_causal_referee_priors(df_orig)
    p_pert, c_pert = compute_strict_causal_referee_priors(df_perturbed)

    mask_pre_2025 = (df_orig["season"] <= 2024).to_numpy()
    np.testing.assert_allclose(p_orig[mask_pre_2025], p_pert[mask_pre_2025], atol=1e-12)
    np.testing.assert_array_equal(c_orig[mask_pre_2025], c_pert[mask_pre_2025])
