import unittest
from grok_eq_holy_score_driven_rating_update import holy_score_driven_rating_update

class TestHolyScoreDrivenRatingUpdate(unittest.TestCase):
    def test_basic_update(self):
        self.assertAlmostEqual(holy_score_driven_rating_update(1200.0, 16.0, 0.25), 1204.0)

    def test_negative_score(self):
        self.assertAlmostEqual(holy_score_driven_rating_update(1500.0, 32.0, -0.5), 1484.0)

    def test_fail_closed_non_numeric(self):
        self.assertIsNone(holy_score_driven_rating_update("bad", 16.0, 0.1))

    def test_fail_closed_non_finite(self):
        self.assertIsNone(holy_score_driven_rating_update(1200.0, float("inf"), 0.1))

    def test_fail_closed_non_positive_k(self):
        self.assertIsNone(holy_score_driven_rating_update(1200.0, 0.0, 0.1))
        self.assertIsNone(holy_score_driven_rating_update(1200.0, -1.0, 0.1))

if __name__ == "__main__":
    unittest.main()
