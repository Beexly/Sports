import unittest
from grok_eq_cpr_p_score import cpr_p_score

class TestCprPScore(unittest.TestCase):
    def test_basic(self):
        self.assertAlmostEqual(cpr_p_score([1,2,3], 2.5), 2/4)

    def test_all_higher(self):
        self.assertAlmostEqual(cpr_p_score([3,4,5], 1), 4/4)

    def test_fail_closed_none(self):
        self.assertIsNone(cpr_p_score(None, 1))

    def test_fail_closed_empty(self):
        self.assertIsNone(cpr_p_score([], 1))

    def test_fail_closed_nan(self):
        self.assertIsNone(cpr_p_score([1, float('nan')], 1))

    def test_fail_closed_nonnum(self):
        self.assertIsNone(cpr_p_score([1, 'a'], 1))

if __name__ == '__main__':
    unittest.main()
