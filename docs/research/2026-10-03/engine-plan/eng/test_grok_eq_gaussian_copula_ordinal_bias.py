import unittest
import math
from grok_eq_gaussian_copula_ordinal_bias import gaussian_copula_ordinal_bias_first_order

class TestGaussianCopulaOrdinalBias(unittest.TestCase):
    def test_zero_correlation(self):
        self.assertAlmostEqual(gaussian_copula_ordinal_bias_first_order(0.0, 1.0), 0.0)

    def test_positive(self):
        expected = 0.5 * 2.0 / (2 * math.pi)
        self.assertAlmostEqual(gaussian_copula_ordinal_bias_first_order(0.5, 2.0), expected)

    def test_negative_lam(self):
        expected = 0.3 * 1.0 / (2 * math.pi)
        self.assertAlmostEqual(gaussian_copula_ordinal_bias_first_order(-0.3, 1.0), expected)

    def test_fail_closed_non_numeric(self):
        self.assertIsNone(gaussian_copula_ordinal_bias_first_order("bad", 1.0))

    def test_fail_closed_rho_negative(self):
        self.assertIsNone(gaussian_copula_ordinal_bias_first_order(0.5, -1.0))

    def test_fail_closed_lam_abs_ge_1(self):
        self.assertIsNone(gaussian_copula_ordinal_bias_first_order(1.0, 1.0))
        self.assertIsNone(gaussian_copula_ordinal_bias_first_order(-1.0, 1.0))

    def test_fail_closed_inf(self):
        self.assertIsNone(gaussian_copula_ordinal_bias_first_order(float("inf"), 1.0))

if __name__ == "__main__":
    unittest.main()
