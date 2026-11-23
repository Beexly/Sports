import unittest
from grok_eq_colorful_pinball_residual import colorful_pinball_residual

class TestColorfulPinballResidual(unittest.TestCase):
    def test_zero(self):
        self.assertEqual(colorful_pinball_residual(5.0, 5.0), 0.0)

    def test_positive(self):
        self.assertAlmostEqual(colorful_pinball_residual(10.0, 7.5), 2.5)

    def test_negative(self):
        self.assertAlmostEqual(colorful_pinball_residual(3.0, 5.0), -2.0)

    def test_fail_closed_non_numeric(self):
        self.assertIsNone(colorful_pinball_residual("bad", 1.0))

    def test_fail_closed_inf(self):
        self.assertIsNone(colorful_pinball_residual(float("inf"), 1.0))

if __name__ == "__main__":
    unittest.main()
