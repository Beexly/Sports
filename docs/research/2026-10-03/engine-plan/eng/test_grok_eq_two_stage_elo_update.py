import unittest
from grok_eq_two_stage_elo_update import two_stage_elo_update

class TestTwoStageEloUpdate(unittest.TestCase):
    def test_basic_win(self):
        self.assertAlmostEqual(two_stage_elo_update(1500, 32, 1.0, 0.5), 1516.0)

    def test_basic_loss(self):
        self.assertAlmostEqual(two_stage_elo_update(1500, 32, 0.0, 0.5), 1484.0)

    def test_tie(self):
        self.assertAlmostEqual(two_stage_elo_update(1600, 20, 0.5, 0.6), 1598.0)

    def test_fail_closed_bad_k(self):
        self.assertIsNone(two_stage_elo_update(1500, -10, 1, 0.5))

    def test_fail_closed_bad_s(self):
        self.assertIsNone(two_stage_elo_update(1500, 32, 1.5, 0.5))

    def test_fail_closed_nan(self):
        self.assertIsNone(two_stage_elo_update(float('nan'), 32, 1, 0.5))

if __name__ == '__main__':
    unittest.main()
