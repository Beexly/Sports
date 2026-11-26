import unittest
from grok_eq_watts_rank_pseudo_observation import watts_rank_pseudo_observation

class TestWattsRankPseudoObservation(unittest.TestCase):
    def test_typical(self):
        self.assertAlmostEqual(watts_rank_pseudo_observation(5, 10), 5.0 / 11.0)

    def test_first(self):
        self.assertAlmostEqual(watts_rank_pseudo_observation(1, 20), 1.0 / 21.0)

    def test_fail_closed_non_numeric(self):
        self.assertIsNone(watts_rank_pseudo_observation("bad", 10))

    def test_fail_closed_invalid_rank(self):
        self.assertIsNone(watts_rank_pseudo_observation(11, 10))

    def test_fail_closed_inf(self):
        self.assertIsNone(watts_rank_pseudo_observation(float("inf"), 10))

if __name__ == "__main__":
    unittest.main()
