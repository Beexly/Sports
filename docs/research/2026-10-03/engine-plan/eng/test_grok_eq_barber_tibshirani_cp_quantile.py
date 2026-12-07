import unittest
from grok_eq_barber_tibshirani_cp_quantile import barber_tibshirani_cp_quantile

class TestBarberTibshiraniCPQuantile(unittest.TestCase):
    def test_basic_quantile(self):
        scores = [1.0, 2.0, 3.0, 4.0]
        # alpha=0.25, tau=0.75, n=4, ceil(0.75*4)-1 = ceil(3)-1=3-1=2 -> sorted[2]=3.0
        self.assertAlmostEqual(barber_tibshirani_cp_quantile(scores, 0.25), 3.0)

    def test_alpha_half(self):
        scores = [1.0, 2.0, 3.0]
        # alpha=0.5, tau=0.5, n=3, ceil(1.5)-1=2-1=1 -> 2.0
        self.assertAlmostEqual(barber_tibshirani_cp_quantile(scores, 0.5), 2.0)

    def test_fail_closed_empty(self):
        self.assertIsNone(barber_tibshirani_cp_quantile([], 0.1))

    def test_fail_closed_non_finite(self):
        self.assertIsNone(barber_tibshirani_cp_quantile([1.0, float("inf")], 0.1))

    def test_fail_closed_alpha_bounds(self):
        self.assertIsNone(barber_tibshirani_cp_quantile([1.0, 2.0], 0.0))
        self.assertIsNone(barber_tibshirani_cp_quantile([1.0, 2.0], 1.0))
        self.assertIsNone(barber_tibshirani_cp_quantile([1.0, 2.0], -0.1))

    def test_fail_closed_non_numeric(self):
        self.assertIsNone(barber_tibshirani_cp_quantile(["bad"], 0.1))

if __name__ == "__main__":
    unittest.main()
