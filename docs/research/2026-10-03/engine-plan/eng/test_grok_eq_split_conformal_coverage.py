import unittest
from grok_eq_split_conformal_coverage import split_conformal_coverage

class TestSplitConformalCoverage(unittest.TestCase):
    def test_perfect_coverage(self):
        self.assertEqual(split_conformal_coverage([1,2,3], [True, True, True]), 1.0)

    def test_partial(self):
        self.assertEqual(split_conformal_coverage([1,2,3], [True, False, True]), 2/3)

    def test_fail_closed_none_input(self):
        self.assertIsNone(split_conformal_coverage(None, None))

    def test_fail_closed_mismatch_len(self):
        self.assertIsNone(split_conformal_coverage([1], [True, False]))

    def test_fail_closed_non_bool(self):
        self.assertIsNone(split_conformal_coverage([1], [1]))

    def test_fail_closed_nonfinite(self):
        self.assertIsNone(split_conformal_coverage([float('nan')], [True]))

if __name__ == '__main__':
    unittest.main()
