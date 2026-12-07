import unittest
from grok_eq_soft_elo_calibrated_target import soft_elo_calibrated_target

class TestSoftEloCalibratedTarget(unittest.TestCase):
    def test_zero_score(self):
        self.assertAlmostEqual(soft_elo_calibrated_target(1.0, 0.0), 0.5)

    def test_positive(self):
        self.assertGreater(soft_elo_calibrated_target(1.0, 1.0), 0.5)
        self.assertLess(soft_elo_calibrated_target(1.0, 1.0), 1.0)

    def test_negative(self):
        self.assertLess(soft_elo_calibrated_target(2.0, -1.0), 0.5)
        self.assertGreater(soft_elo_calibrated_target(2.0, -1.0), 0.0)

    def test_fail_closed_beta_nonpositive(self):
        self.assertIsNone(soft_elo_calibrated_target(0.0, 1.0))
        self.assertIsNone(soft_elo_calibrated_target(-1.0, 1.0))

    def test_fail_closed_nonfinite(self):
        self.assertIsNone(soft_elo_calibrated_target(float('nan'), 1.0))
        self.assertIsNone(soft_elo_calibrated_target(1.0, float('inf')))

    def test_fail_closed_bad_type(self):
        self.assertIsNone(soft_elo_calibrated_target("bad", 1.0))
        self.assertIsNone(soft_elo_calibrated_target(1.0, None))

if __name__ == '__main__':
    unittest.main()
