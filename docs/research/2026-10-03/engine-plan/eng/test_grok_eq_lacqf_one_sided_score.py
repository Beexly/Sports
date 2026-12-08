import unittest
from grok_eq_lacqf_one_sided_score import lacqf_one_sided_score

class TestLacqfOneSidedScore(unittest.TestCase):
    def test_zero(self):
        self.assertEqual(lacqf_one_sided_score(5.0, 5.0), 0.0)

    def test_positive(self):
        self.assertAlmostEqual(lacqf_one_sided_score(10.0, 7.5), 2.5)

    def test_fail_closed_none(self):
        self.assertIsNone(lacqf_one_sided_score(None, 1.0))

    def test_fail_closed_non_numeric(self):
        self.assertIsNone(lacqf_one_sided_score("bad", 1.0))

    def test_fail_closed_inf(self):
        self.assertIsNone(lacqf_one_sided_score(float("inf"), 1.0))

if __name__ == "__main__":
    unittest.main()
