from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.calibration.proper_scoring_corpus import (
    empirical_crps,
    manokhin_csp_adaptive_quantile,
    merkle_flores_paired_score_ci,
    ranked_probability_score,
    shuffled_time_placebo_test,
    siegert_brier_decomposition,
    spiegelhalter_z_test,
)


def test_spiegelhalter_and_siegert_identities() -> None:
    rng = np.random.default_rng(7)
    p = rng.uniform(0.15, 0.85, size=500)
    y = rng.binomial(1, p).astype(np.float64)

    sp = spiegelhalter_z_test(p, y)
    assert sp["n"] == 500
    assert sp["calibrated_05"] is True

    sg = siegert_brier_decomposition(p, y, n_bins=10)
    assert sg["uncertainty"] > 0.0
    assert sg["reliability_unbiased"] <= sg["reliability"] + 1e-9


def test_merkle_flores_and_placebo_distinguish_signal_from_noise() -> None:
    rng = np.random.default_rng(11)
    true_p = rng.uniform(0.25, 0.75, size=400)
    y = rng.binomial(1, true_p).astype(np.float64)
    p_base = np.full(400, 0.5)

    mf = merkle_flores_paired_score_ci(true_p, p_base, y)
    assert mf["statistically_better_brier"] is True
    assert mf["delta_brier_improvement"]["ci_low"] > 0.0

    pl = shuffled_time_placebo_test(true_p, p_base, y, n_perm=200, seed=42)
    assert pl["beats_placebo_05"] is True
    assert pl["placebo_p_value"] <= 0.05


def test_empirical_crps_rps_and_manokhin_csp_adaptive() -> None:
    # Exact analytical CRPS for Dirac ensemble == |x - y|
    samples = np.full((3, 10), 4.0)
    obs = np.array([1.0, 4.0, 6.0])
    crps = empirical_crps(samples, obs)
    assert abs(crps["crps_mean"] - ((3.0 + 0.0 + 2.0) / 3.0)) < 1e-6

    rps = ranked_probability_score(
        np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]]),
        np.array([0, 1]),
    )
    assert rps["rps_mean"] == 0.0

    # Recent residuals much larger than older residuals should pull adaptive quantile up
    old = np.full(40, 1.0)
    recent = np.full(20, 10.0)
    csp_fast = manokhin_csp_adaptive_quantile(np.concatenate([old, recent]), alpha=0.10, decay=0.85)
    csp_slow = manokhin_csp_adaptive_quantile(np.concatenate([old, recent]), alpha=0.10, decay=0.999)
    assert csp_fast["quantile"] >= csp_slow["quantile"]
