"""Fail-closed tests for entropy-group conformal nonconformity score.

Jarboui & Picone arXiv:2612.06068v1: s(x,k) = 1 - π̂_k(x); in set iff score <= quantile.
"""
from __future__ import annotations

import math
import unittest

from grok_eq_entropy_group_conformal_score import (
    entropy_group_nonconformity_score,
    in_entropy_group_prediction_set,
)


class TestEntropyGroupConformalScore(unittest.TestCase):
    def test_valid_score(self) -> None:
        self.assertAlmostEqual(entropy_group_nonconformity_score(0.8), 0.2)
        self.assertAlmostEqual(entropy_group_nonconformity_score(0.0), 1.0)
        self.assertAlmostEqual(entropy_group_nonconformity_score(1.0), 0.0)

    def test_score_fail_closed(self) -> None:
        self.assertIsNone(entropy_group_nonconformity_score(None))
        self.assertIsNone(entropy_group_nonconformity_score(-0.1))
        self.assertIsNone(entropy_group_nonconformity_score(1.1))
        self.assertIsNone(entropy_group_nonconformity_score(float("nan")))
        self.assertIsNone(entropy_group_nonconformity_score(float("inf")))
        self.assertIsNone(entropy_group_nonconformity_score("bad"))

    def test_in_set_true(self) -> None:
        self.assertTrue(in_entropy_group_prediction_set(0.7, 0.4))  # score=0.3 <= 0.4
        self.assertTrue(in_entropy_group_prediction_set(0.5, 0.5))

    def test_in_set_false(self) -> None:
        self.assertFalse(in_entropy_group_prediction_set(0.3, 0.6))  # score=0.7 > 0.6

    def test_in_set_fail_closed(self) -> None:
        self.assertIsNone(in_entropy_group_prediction_set(None, 0.5))
        self.assertIsNone(in_entropy_group_prediction_set(0.5, None))
        self.assertIsNone(in_entropy_group_prediction_set(0.5, -0.1))
        self.assertIsNone(in_entropy_group_prediction_set(0.5, 1.1))
        self.assertIsNone(in_entropy_group_prediction_set(0.5, float("nan")))


if __name__ == "__main__":
    unittest.main()
