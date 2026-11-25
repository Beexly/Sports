"""Contract tests for the Model Confidence Set implementation."""
from __future__ import annotations

import numpy as np
import pytest

from intelligence.models.model_confidence_set import (
    ModelConfidenceSet,
    brier_loss_vector,
    losses_from_forecast_mapping,
)


def _synthetic(n: int = 1500, seed: int = 7) -> tuple[list[str], np.ndarray]:
    rng = np.random.default_rng(seed)
    y = rng.integers(0, 2, size=n)
    truth = 0.56 * y + 0.22  # informative base
    fc = {
        "good_a": np.clip(truth + rng.normal(0, 0.02, n), 0.01, 0.99),
        "good_b": np.clip(truth + rng.normal(0, 0.02, n), 0.01, 0.99),
        "bad_a": np.clip(0.5 + rng.normal(0, 0.08, n), 0.01, 0.99),
        "bad_b": np.clip(0.35 + rng.normal(0, 0.10, n), 0.01, 0.99),
    }
    names, losses = losses_from_forecast_mapping(y, fc, loss="brier")
    return names, losses


def test_brier_vector_matches_closed_form() -> None:
    y = np.array([1.0, 0.0, 1.0])
    p = np.array([0.9, 0.2, 0.5])
    np.testing.assert_allclose(brier_loss_vector(y, p), [0.01, 0.04, 0.25])


def test_good_models_survive_bad_models_are_eliminated() -> None:
    names, losses = _synthetic()
    res = ModelConfidenceSet(losses, names, alpha=0.10, n_bootstrap=400, seed=11).run()
    assert set(res.included) <= {"good_a", "good_b"}
    assert "bad_b" in res.eliminated


def test_results_are_deterministic_for_a_fixed_seed() -> None:
    names, losses = _synthetic()
    a = ModelConfidenceSet(losses, names, n_bootstrap=200, seed=5).run().as_dict()
    b = ModelConfidenceSet(losses, names, n_bootstrap=200, seed=5).run().as_dict()
    assert a == b


def test_identical_models_are_all_retained() -> None:
    names, losses = _synthetic()
    dup = np.column_stack([losses[:, 0], losses[:, 0]])
    res = ModelConfidenceSet(dup, ["m1", "m2"], n_bootstrap=300, seed=3).run()
    assert sorted(res.included) == ["m1", "m2"]


def test_p_values_are_monotone_nondecreasing_along_the_elimination_order() -> None:
    names, losses = _synthetic()
    res = ModelConfidenceSet(losses, names, n_bootstrap=300, seed=9).run()
    ordered = list(reversed(res.elimination_order)) + res.included
    pv = [res.model_p_values[n] for n in ordered]
    assert all(b >= a - 1e-12 for a, b in zip(pv, pv[1:]))


def test_single_model_is_trivially_included() -> None:
    losses = np.random.default_rng(0).random((100, 1))
    res = ModelConfidenceSet(losses, ["only"], n_bootstrap=50).run()
    assert res.included == ["only"]


def test_validates_inputs() -> None:
    with pytest.raises(ValueError):
        ModelConfidenceSet(np.zeros((10, 2)), ["a"], n_bootstrap=10)
    with pytest.raises(ValueError):
        ModelConfidenceSet(np.array([[0.0, np.nan]]), ["a", "b"], n_bootstrap=10)
    with pytest.raises(ValueError):
        ModelConfidenceSet(np.zeros((10, 1)), ["a"], alpha=1.5)


def test_lone_champion_survives_against_duplicate_bad_clones() -> None:
    rng = np.random.default_rng(20261124)
    y = rng.integers(0, 2, size=800)
    fc = {
        "champion_good": np.clip(0.82 * y + 0.09, 0.01, 0.99),
        "bad_clone_1": np.clip(0.50 + rng.normal(0.0, 0.02, 800), 0.01, 0.99),
        "bad_clone_2": np.clip(0.50 + rng.normal(0.0, 0.02, 800), 0.01, 0.99),
    }
    names, losses = losses_from_forecast_mapping(y, fc, loss="brier")
    res = ModelConfidenceSet(losses, names, alpha=0.10, n_bootstrap=400, seed=42).run()
    assert res.included == ["champion_good"]
    assert set(res.eliminated) == {"bad_clone_1", "bad_clone_2"}

