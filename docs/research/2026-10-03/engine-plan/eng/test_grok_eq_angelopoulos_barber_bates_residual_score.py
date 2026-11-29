import unittest
from grok_eq_angelopoulos_barber_bates_residual_score import angelopoulos_barber_bates_residual_score

class TestAngelopoulosBarberBatesResidualScore(unittest.TestCase):
    def test_zero_error(self):
        self.assertEqual(angelopoulos_barber_bates_residual_score(5.0, 5.0), 0.0)

    def test_positive_error(self):
        self.assertAlmostEqual(angelopoulos_barber_bates_residual_score(10.0, 7.5), 2.5)

    def test_fail_closed_non_numeric(self):
        self.assertIsNone(angelopoulos_barber_bates_residual_score("bad", 1.0))

    def test_fail_closed_inf(self):
        self.assertIsNone(angelopoulos_barber_bates_residual_score(float("inf"), 1.0))

if __name__ == "__main__":
    unittest.main()
