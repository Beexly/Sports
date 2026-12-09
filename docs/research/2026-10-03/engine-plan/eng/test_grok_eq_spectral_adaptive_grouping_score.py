import unittest
from grok_eq_spectral_adaptive_grouping_score import spectral_adaptive_grouping_score

class TestSpectralAdaptiveGroupingScore(unittest.TestCase):
    def test_zero(self):
        self.assertEqual(spectral_adaptive_grouping_score(0.0, 0.0), 0.0)

    def test_product(self):
        self.assertAlmostEqual(spectral_adaptive_grouping_score(2.0, 3.5), 7.0)

    def test_fail_closed_none(self):
        self.assertIsNone(spectral_adaptive_grouping_score(None, 1.0))

    def test_fail_closed_non_numeric(self):
        self.assertIsNone(spectral_adaptive_grouping_score("bad", 1.0))

    def test_fail_closed_negative(self):
        self.assertIsNone(spectral_adaptive_grouping_score(-1.0, 1.0))

    def test_fail_closed_inf(self):
        self.assertIsNone(spectral_adaptive_grouping_score(float("inf"), 1.0))

if __name__ == "__main__":
    unittest.main()
