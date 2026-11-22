import unittest
from grok_eq_gaussian_copula_cdf import gaussian_copula_cdf

class TestGaussianCopulaCDF(unittest.TestCase):
    def test_independence_rho_zero(self):
        # When rho=0, C = u * v
        self.assertAlmostEqual(gaussian_copula_cdf(0.5, 0.5, 0.0), 0.25, places=5)

    def test_upper_bounds(self):
        self.assertAlmostEqual(gaussian_copula_cdf(0.9, 0.8, 0.0), 0.72, places=5)

    def test_fail_closed_none(self):
        self.assertIsNone(gaussian_copula_cdf(None, 0.5, 0.0))

    def test_fail_closed_out_of_range(self):
        self.assertIsNone(gaussian_copula_cdf(1.1, 0.5, 0.0))

    def test_fail_closed_bad_rho(self):
        self.assertIsNone(gaussian_copula_cdf(0.5, 0.5, 1.0))

    def test_fail_closed_non_numeric(self):
        self.assertIsNone(gaussian_copula_cdf("bad", 0.5, 0.0))

if __name__ == "__main__":
    unittest.main()
