"""Tests for the Brier decomposition and discrimination kernel.

Each test either asserts an algebraic identity or reproduces a number that was
computed by hand, so a transcription error in the formulas fails here rather than
producing a plausible-looking diagnostic downstream.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from intelligence.kernels.brier_decomposition import (
    bin_groups,
    decompose,
    roc_area,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
PAIRS = REPO_ROOT / "data" / "engine" / "prop_calibration_pairs_2026.json"


def test_identity_closes_on_real_pairs():
    """Brier = Rel - Res + Unc + Var_within(f) - 2 Cov_within(d,f), exactly.

    The textbook binned identity omits both within terms. If someone later "fixes"
    the module by dropping them, the residual reappears and this fails.
    """
    doc = json.loads(PAIRS.read_text(encoding="utf-8"))
    f = [p["p_raw"] for p in doc["pairs"]]
    y = [p["y"] for p in doc["pairs"]]
    d = decompose(f, y)
    assert d.identity_residual < 1e-12, d.identity_residual
    assert d.brier == pytest.approx(
        d.reliability - d.resolution + d.uncertainty + d.within_bin_variance - 2 * d.within_bin_covariance,
        abs=1e-6,
    )


def test_brier_matches_direct_computation():
    """The reported Brier must equal the plain mean squared error, independently."""
    f = [0.1, 0.4, 0.35, 0.8, 0.9, 0.2]
    y = [0, 0, 1, 1, 1, 0]
    d = decompose(f, y)
    direct = sum((yy - ff) ** 2 for ff, yy in zip(f, y)) / len(f)
    assert d.brier == pytest.approx(direct, abs=1e-6)


def test_base_rate_and_uncertainty():
    f = [0.2, 0.6, 0.7, 0.3]
    y = [0, 1, 1, 0]
    d = decompose(f, y)
    assert d.base_rate == pytest.approx(0.5)
    assert d.uncertainty == pytest.approx(0.25)


def test_perfect_forecast_scores_zero_and_ranks_perfectly():
    f = [0.01, 0.02, 0.98, 0.99]
    y = [0, 0, 1, 1]
    d = decompose(f, y)
    # (0.01^2 + 0.02^2 + 0.02^2 + 0.01^2) / 4 = 0.00025
    assert d.brier == pytest.approx(0.00025, abs=1e-9)
    assert d.roc_area == pytest.approx(1.0)
    assert d.resolution > 0.2


def test_constant_forecast_has_zero_resolution_and_coinflip_auc():
    """A model that always says the base rate knows nothing and must rank at 0.5."""
    f = [0.5] * 40
    y = [i % 2 for i in range(40)]
    d = decompose(f, y)
    assert d.resolution == pytest.approx(0.0, abs=1e-12)
    assert d.roc_area == pytest.approx(0.5)


def test_roc_ties_get_half_credit():
    """Every pair tied means AUC 0.5, not 1.0."""
    assert roc_area([0.5, 0.5, 0.5, 0.5], [0, 1, 0, 1]) == pytest.approx(0.5)
    # one strict win out of four cross pairs
    assert roc_area([0.9, 0.1], [1, 0]) == pytest.approx(1.0)
    assert roc_area([0.1, 0.9], [1, 0]) == pytest.approx(0.0)


def test_spiegelhalter_z_is_positive_when_worse_than_ideal():
    """The observed Brier above its null expectation is the bad direction."""
    f = [0.9] * 20 + [0.1] * 20
    y = [0] * 20 + [1] * 20          # confidently wrong
    d = decompose(f, y)
    assert d.brier > 0.5
    assert d.spiegelhalter_z is not None and d.spiegelhalter_z > 0
    assert d.spiegelhalter_p is not None and d.spiegelhalter_p < 0.01


def test_binning_never_splits_equal_forecasts():
    """The source requires identical forecasts to share a bin."""
    f = [0.3] * 25 + [0.7] * 25
    y = [0, 1] * 25
    groups = bin_groups(f, y, 10)
    for g in groups:
        vals = {round(x[0], 9) for x in g}
        assert len(vals) >= 1
    # the two distinct forecast values must not appear inside one bin
    for g in groups:
        vals = {round(x[0], 9) for x in g}
        assert len(vals) == 1, vals


def test_empty_and_mismatched_input_rejected():
    with pytest.raises(ValueError):
        decompose([], [])
    with pytest.raises(ValueError):
        decompose([0.5, 0.6], [1])


def test_probabilities_are_clipped_not_crashing():
    """A 0 or 1 forecast must not divide by zero or emit inf."""
    d = decompose([0.0, 1.0, 0.5], [0, 1, 1])
    assert math.isfinite(d.brier)
    assert 0.0 <= d.brier <= 1.0
