import unittest
from grok_eq_watts_gaussian_copula_cdf import watts_gaussian_copula_cdf

class TestWattsGaussianCopulaCDF(unittest.TestCase):
    def test_independence_rho_zero(self):
        self.assertAlmostEqual(watts_gaussian_copula_cdf(0.5, 0.5, 0.0), 0.25)

    def test_fail_closed_u_out_of_range(self):
        self.assertIsNone(watts_gaussian_copula_cdf(1.1, 0.5, 0.0))

    def test_fail_closed_rho_invalid(self):
        self.assertIsNone(watts_gaussian_copula_cdf(0.5, 0.5, 1.5))

    def test_fail_closed_non_numeric(self):
        self.assertIsNone(watts_gaussian_copula_cdf("bad", 0.5, 0.0))

    def test_fail_closed_nonzero_rho_no_mvn(self):
        self.assertIsNone(watts_gaussian_copula_cdf(0.5, 0.5, 0.3))

if __name__ == "__main__":
    unittest.main()
