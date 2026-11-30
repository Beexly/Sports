"""Tests for the corpus-derived prop gates.

Every assertion pins the math to the cited primitive, so a future edit that
silently changes a threshold breaks a test rather than the ledger.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from scripts.calibration.corpus_derived_prop_gates import (  # noqa: E402
    CITATIONS,
    FOUNDRY_DB,
    PropCandidate,
    evaluate,
    gate_config,
    hoeffding_sample_floor,
    implied_prob,
    multinomial_ci_low,
    selection_deflate,
    shrink_to_prior,
    verify_citations,
)


def test_implied_prob_roundtrip():
    assert implied_prob(-110) == pytest.approx(0.5238, abs=1e-4)
    assert implied_prob(100) == pytest.approx(0.5, abs=1e-9)
    assert implied_prob(-200) == pytest.approx(0.6667, abs=1e-4)


def test_selection_deflation_only_bites_when_ranking():
    # No ranking -> nothing to deflate.
    assert selection_deflate(0.60, n=348, n_candidates=1) == pytest.approx(0.60)
    # Ranking 67 candidates must lower the winner's probability.
    d = selection_deflate(0.60, n=348, n_candidates=67)
    assert d < 0.60
    # More candidates -> more deflation (monotone in the winner's curse).
    assert selection_deflate(0.60, n=348, n_candidates=2000) < d
    # Small n -> wider se -> more deflation.
    assert selection_deflate(0.60, n=20, n_candidates=67) < d


def test_hoeffding_floor_matches_the_formula():
    # n >= ln(2|F|/delta) / (2 eps^2)
    expected = math.ceil(math.log(2 * 32 / 0.05) / (2 * 0.05 ** 2))
    assert hoeffding_sample_floor(0.05, 32, 0.05) == expected
    # A bigger hypothesis class needs more data.
    assert hoeffding_sample_floor(0.05, 1000, 0.05) > expected
    # A looser tolerance needs less.
    assert hoeffding_sample_floor(0.10, 32, 0.05) < expected


def test_multinomial_ci_includes_covariance():
    # Identical probabilities -> zero difference with a negative lower bound.
    assert multinomial_ci_low(0.55, 0.55, 300) < 0
    # The covariance term makes the CI wide: a 10pp gap on n=400 still includes zero.
    assert multinomial_ci_low(0.62, 0.52, 400) < 0
    # It clears zero only when the sample is an order of magnitude larger.
    assert multinomial_ci_low(0.62, 0.52, 4000) > 0
    # The same gap on a tiny sample does not.
    assert multinomial_ci_low(0.62, 0.52, 10) < 0


def test_shrinkage_pulls_toward_prior():
    assert shrink_to_prior(100.0, 50.0, n=0) == 50.0
    # n == k -> half weight on the observation.
    assert shrink_to_prior(100.0, 50.0, n=5, k=5.0) == pytest.approx(75.0)
    # Huge n -> the observation dominates.
    assert shrink_to_prior(100.0, 50.0, n=5000) > 99.0
    # Shrinkage always lands between prior and observation.
    v = shrink_to_prior(80.0, 40.0, n=3)
    assert 40.0 < v < 80.0


def test_evaluate_rejects_and_accepts_for_the_right_reason():
    strong = PropCandidate(
        label="Watson carries UNDER 6.5", p=0.603, line=6.5, odds_american=-110,
        family="carries", n_observations=348, projected_mean=4.05, prior_mean=6.56,
    )
    res = evaluate(strong, n_candidates=67)
    assert res.adjusted_p < strong.p
    # carries has n=348, which MISSES the 10% floor (358) by ten samples and the
    # 5% floor (1431) by a mile. The corpus is telling us the data is thin.
    floor = res.checks["hoeffding_sample_floor"]
    assert floor["required_n"] == 358
    assert floor["required_n_at_5pct"] == 1431
    assert floor["passed"] is False
    # A family with n above the floor does pass.
    wide = PropCandidate(label="tackles", p=0.58, line=4.5, odds_american=-110,
                         family="tackles_plus_assists", n_observations=4099,
                         projected_mean=4.4, prior_mean=4.2)
    assert evaluate(wide, n_candidates=67).checks["hoeffding_sample_floor"]["passed"] is True
    assert res.checks["shrinkage_applied"]["passed"] is True

    weak = PropCandidate(
        label="thin sample", p=0.56, line=3.5, odds_american=-110,
        family="receiving_yards", n_observations=12, projected_mean=2.0, prior_mean=2.4,
    )
    wres = evaluate(weak, n_candidates=67)
    assert wres.checks["hoeffding_sample_floor"]["passed"] is False
    assert wres.passed is False


def test_every_cited_primitive_exists_in_the_corpus():
    if not FOUNDRY_DB.is_file():
        pytest.skip("foundry.db not present on this machine")
    verified = verify_citations()
    missing = [k for k, ok in verified.items() if not ok]
    assert not missing, f"cited primitives missing from corpus: {missing}"


def test_gate_config_carries_provenance():
    cfg = gate_config()
    assert cfg["gates"]["selection_bias_deflation"] == CITATIONS["selection_bias"]
    assert cfg["defaults"]["lambda_risk"] == 0.35
    assert cfg["corpus"]["primitives"] >= 2700
