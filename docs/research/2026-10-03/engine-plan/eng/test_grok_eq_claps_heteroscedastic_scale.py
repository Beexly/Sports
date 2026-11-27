import unittest
import math
from grok_eq_claps_heteroscedastic_scale import claps_heteroscedastic_scale

class TestClapsHeteroscedasticScale(unittest.TestCase):
    def test_zero(self):
        # softplus(0) = ln(2) ≈ 0.693147
        result = claps_heteroscedastic_scale(0.0, 1e-6)
        self.assertAlmostEqual(result, math.log(2.0) + 1e-6, places=6)

    def test_positive(self):
        # softplus(2) ≈ 2.126928
        result = claps_heteroscedastic_scale(2.0, 0.0)
        self.assertAlmostEqual(result, math.log1p(math.exp(2.0)), places=6)

    def test_large(self):
        # for large z, softplus(z) ≈ z
        result = claps_heteroscedastic_scale(30.0, 1e-6)
        self.assertAlmostEqual(result, 30.0 + 1e-6, places=5)

    def test_fail_closed_non_numeric(self):
        self.assertIsNone(claps_heteroscedastic_scale("bad"))
        self.assertIsNone(claps_heteroscedastic_scale(1.0, "bad"))

    def test_fail_closed_inf(self):
        self.assertIsNone(claps_heteroscedastic_scale(float("inf")))
        self.assertIsNone(claps_heteroscedastic_scale(float("nan")))

    def test_fail_closed_neg_eps(self):
        self.assertIsNone(claps_heteroscedastic_scale(1.0, -1e-6))

if __name__ == "__main__":
    unittest.main()
