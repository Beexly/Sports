import unittest
from grok_eq_scaled_residual_score import scaled_residual_score

class TestScaledResidualScore(unittest.TestCase):
    def test_zero_error(self):
        self.assertEqual(scaled_residual_score(5.0, 5.0, 1.0), 0.0)

    def test_positive(self):
        self.assertAlmostEqual(scaled_residual_score(10.0, 7.0, 2.0), 1.5)

    def test_fail_closed_non_numeric(self):
        self.assertIsNone(scaled_residual_score("bad", 1.0, 1.0))

    def test_fail_closed_zero_sigma(self):
        self.assertIsNone(scaled_residual_score(5.0, 3.0, 0.0))

    def test_fail_closed_inf(self):
        self.assertIsNone(scaled_residual_score(float("inf"), 1.0, 1.0))

if __name__ == "__main__":
    unittest.main()
