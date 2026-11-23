import unittest
from grok_eq_angelopoulos_residual_score import angelopoulos_residual_score

class TestAngelopoulosResidualScore(unittest.TestCase):
    def test_zero(self):
        self.assertEqual(angelopoulos_residual_score(5.0, 5.0), 0.0)

    def test_positive(self):
        self.assertAlmostEqual(angelopoulos_residual_score(10.0, 7.5), 2.5)

    def test_negative(self):
        self.assertAlmostEqual(angelopoulos_residual_score(3.0, 5.0), 2.0)

    def test_fail_closed_non_numeric(self):
        self.assertIsNone(angelopoulos_residual_score("bad", 1.0))

    def test_fail_closed_inf(self):
        self.assertIsNone(angelopoulos_residual_score(float("inf"), 1.0))

if __name__ == "__main__":
    unittest.main()
