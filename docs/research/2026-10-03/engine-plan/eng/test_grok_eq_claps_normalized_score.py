import unittest
from grok_eq_claps_normalized_score import claps_normalized_score

class TestClapsNormalizedScore(unittest.TestCase):
    def test_zero_error(self):
        self.assertEqual(claps_normalized_score(5.0, 5.0, 1.0), 0.0)

    def test_positive(self):
        self.assertAlmostEqual(claps_normalized_score(10.0, 7.0, 4.0), 1.5)

    def test_fail_closed_non_numeric(self):
        self.assertIsNone(claps_normalized_score("bad", 1.0, 1.0))

    def test_fail_closed_inf(self):
        self.assertIsNone(claps_normalized_score(float("inf"), 1.0, 1.0))

    def test_fail_closed_non_positive_v(self):
        self.assertIsNone(claps_normalized_score(1.0, 1.0, 0.0))
        self.assertIsNone(claps_normalized_score(1.0, 1.0, -1.0))

if __name__ == "__main__":
    unittest.main()
