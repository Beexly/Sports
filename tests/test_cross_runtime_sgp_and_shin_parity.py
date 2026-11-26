"""Cross-runtime golden parity and Wave 3 kernel hardening tests (Python side)."""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pytest

from intelligence.kernels.sovereign_v67_hodgerank_blacklitterman_shin_tweedie_copula_frechet import (
    _fast_erf_vec,
    bk587_hodgerank_pairwise_intransitivity,
    bk589_shin_insider_devig,
    bk591_frechet_hoeffding_clayton_sgp_bounds,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURE_PATH = REPO_ROOT / "data" / "fixtures" / "sgp_and_shin_parity_vectors_v1.json"


def test_shin_parity_vectors_including_high_overround() -> None:
    vectors = json.loads(FIXTURE_PATH.read_text(encoding="ascii"))
    for case in vectors["shin_cases"]:
        res = bk589_shin_insider_devig(case["decimal_odds"])
        assert len(res["fair_probs"]) == len(case["expected_fair_probs"])
        assert sum(res["fair_probs"]) == pytest.approx(1.0, abs=1e-7)
        for got, exp in zip(res["fair_probs"], case["expected_fair_probs"]):
            assert got == pytest.approx(exp, abs=1e-6), f"{case['id']} prob mismatch"
        assert res["shin_z"] == pytest.approx(case["expected_shin_z"], abs=1e-6)
        if case["id"] == "high_overround_z_gt_half":
            assert res["shin_z"] > 0.5


def test_frechet_bounds_and_non_psd_projection() -> None:
    vectors = json.loads(FIXTURE_PATH.read_text(encoding="ascii"))
    for case in vectors["frechet_cases"]:
        res = bk591_frechet_hoeffding_clayton_sgp_bounds(case["leg_probs"])
        assert res["frechet_hoeffding_lower"] == pytest.approx(case["expected_lower"], abs=1e-7)
        assert res["frechet_hoeffding_upper"] == pytest.approx(case["expected_upper"], abs=1e-7)
        assert res["independence_prob"] == pytest.approx(case["expected_indep"], abs=1e-7)
        assert res["psd_projection_applied"] is False

    non_psd = vectors["non_psd_corr_case"]
    res_psd = bk591_frechet_hoeffding_clayton_sgp_bounds(
        non_psd["leg_probs"],
        corr_matrix=non_psd["corr_matrix"],
        lower_tail_dep=0.20,
        seed=20261126,
    )
    assert res_psd["psd_projection_applied"] is True
    assert res_psd["frechet_hoeffding_lower"] <= res_psd["joint_sgp_prob"] <= res_psd["frechet_hoeffding_upper"]


def test_fast_erf_vec_matches_math_erf_across_domain() -> None:
    xs = np.linspace(-5.0, 5.0, 401, dtype=np.float64)
    got = _fast_erf_vec(xs)
    ref = np.array([math.erf(float(x)) for x in xs], dtype=np.float64)
    max_err = float(np.max(np.abs(got - ref)))
    assert max_err < 2e-7


def test_bk587_weight_averages_repeated_edges() -> None:
    # Pair (0, 1) appears twice: (0, 1, 2.0, w=1.0) and (0, 1, 8.0, w=3.0) -> weighted avg = 6.5
    # With (1, 2, 1.5, w=1.0) and (2, 0, -3.0, w=1.0), curl = 6.5 + 1.5 - 3.0 = 5.0
    res = bk587_hodgerank_pairwise_intransitivity(
        [
            (0, 1, 2.0, 1.0),
            (0, 1, 8.0, 3.0),
            (1, 2, 1.5, 1.0),
            (2, 0, -3.0, 1.0),
        ],
        n_teams=3,
    )
    assert res["triangle_count"] == 1
    assert res["triangles"][0]["curl"] == pytest.approx(5.0, abs=1e-7)
