"""Fail-closed tests for boman_mean_nonconformity. Returns None on invalid input."""
import math
import unittest
from grok_eq_boman_mean_nonconformity import boman_mean_nonconformity


class TestBomanMeanNonconformity(unittest.TestCase):
    def test_zero_distance(self):
        res = boman_mean_nonconformity([1.0, 2.0], [1.0, 2.0])
        self.assertIsNotNone(res)
        self.assertAlmostEqual(res, 0.0)

    def test_unit_distance(self):
        res = boman_mean_nonconformity([1.0, 0.0], [0.0, 0.0])
        self.assertIsNotNone(res)
        self.assertAlmostEqual(res, 1.0)

    def test_pythagorean(self):
        res = boman_mean_nonconformity([3.0, 4.0], [0.0, 0.0])
        self.assertIsNotNone(res)
        self.assertAlmostEqual(res, 5.0)

    def test_none_on_missing(self):
        self.assertIsNone(boman_mean_nonconformity(None, [1.0]))
        self.assertIsNone(boman_mean_nonconformity([1.0], None))
        self.assertIsNone(boman_mean_nonconformity([None], [1.0]))

    def test_none_on_mismatch_or_empty(self):
        self.assertIsNone(boman_mean_nonconformity([1.0], [1.0, 2.0]))
        self.assertIsNone(boman_mean_nonconformity([], []))

    def test_none_on_nonfinite(self):
        self.assertIsNone(boman_mean_nonconformity([float("inf")], [0.0]))
        self.assertIsNone(boman_mean_nonconformity([1.0], [float("nan")]))


if __name__ == "__main__":
    unittest.main()
