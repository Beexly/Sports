"""Fail-closed tests for grok_eq_split_conformal_quantile."""
from __future__ import annotations

import math
import unittest

from grok_eq_split_conformal_quantile import split_conformal_quantile_level


class TestSplitConformalQuantile(unittest.TestCase):
    def test_basic_level(self) -> None:
        # n=10, alpha=0.1 -> ceil(11*0.9)/10 = ceil(9.9)/10 = 10/10 =1.0
        level = split_conformal_quantile_level([1.0]*10, 0.1)
        self.assertAlmostEqual(level, 1.0)

    def test_smaller_alpha(self) -> None:
        # n=5, alpha=0.2 -> ceil(6*0.8)/5 = ceil(4.8)/5 =5/5=1.0
        level = split_conformal_quantile_level([0.0,1,2,3,4], 0.2)
        self.assertAlmostEqual(level, 1.0)

    def test_fail_closed_empty(self) -> None:
        self.assertIsNone(split_conformal_quantile_level([], 0.1))
        self.assertIsNone(split_conformal_quantile_level(None, 0.1))

    def test_fail_closed_bad_alpha(self) -> None:
        self.assertIsNone(split_conformal_quantile_level([1.0], 0.0))
        self.assertIsNone(split_conformal_quantile_level([1.0], 1.0))
        self.assertIsNone(split_conformal_quantile_level([1.0], -0.1))

    def test_fail_closed_nonfinite(self) -> None:
        self.assertIsNone(split_conformal_quantile_level([1.0, math.nan], 0.1))
        self.assertIsNone(split_conformal_quantile_level([1.0], math.inf))


if __name__ == "__main__":
    unittest.main()
