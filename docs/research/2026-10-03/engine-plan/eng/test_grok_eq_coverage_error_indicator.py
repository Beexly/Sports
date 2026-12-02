import unittest
from grok_eq_coverage_error_indicator import coverage_error_indicator

class TestCoverageErrorIndicator(unittest.TestCase):
    def test_covered(self):
        self.assertEqual(coverage_error_indicator(1, {1, 2, 3}), 0)

    def test_not_covered(self):
        self.assertEqual(coverage_error_indicator(4, {1, 2, 3}), 1)

    def test_fail_closed_none_set(self):
        self.assertIsNone(coverage_error_indicator(1, None))

    def test_fail_closed_str_set(self):
        self.assertIsNone(coverage_error_indicator(1, "abc"))

    def test_fail_closed_unhashable(self):
        self.assertIsNone(coverage_error_indicator([1], {(1,), }))

if __name__ == "__main__":
    unittest.main()
