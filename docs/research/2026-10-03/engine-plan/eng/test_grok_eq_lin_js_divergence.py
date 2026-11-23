import unittest
from grok_eq_lin_js_divergence import lin_js_divergence

class TestLinJsDivergence(unittest.TestCase):
    def test_identical_distributions(self):
        result = lin_js_divergence([0.5, 0.5], [0.5, 0.5])
        self.assertAlmostEqual(result, 0.0)

    def test_known_value(self):
        # Simple case: JS of [1,0] and [0,1] is 1 bit
        result = lin_js_divergence([1.0, 0.0], [0.0, 1.0])
        self.assertAlmostEqual(result, 1.0)

    def test_fail_closed_on_negative(self):
        result = lin_js_divergence([-0.1, 1.1], [0.5, 0.5])
        self.assertIsNone(result)

    def test_fail_closed_on_unnormalized(self):
        result = lin_js_divergence([0.4, 0.4], [0.5, 0.5])
        self.assertIsNone(result)

    def test_fail_closed_on_bad_type(self):
        result = lin_js_divergence("bad", [0.5, 0.5])
        self.assertIsNone(result)

if __name__ == "__main__":
    unittest.main()
