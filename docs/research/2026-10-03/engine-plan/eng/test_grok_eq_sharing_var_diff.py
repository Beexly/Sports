import unittest
from grok_eq_sharing_var_diff import sharing_var_diff

class TestSharingVarDiff(unittest.TestCase):
    def test_simple_positive(self):
        self.assertAlmostEqual(sharing_var_diff([1.0, 0.5], [0.2, 0.1]), 0.25)

    def test_zero(self):
        self.assertEqual(sharing_var_diff([1.0], [0.0]), 0.0)

    def test_fail_closed_empty(self):
        self.assertIsNone(sharing_var_diff([], []))

    def test_fail_closed_mismatch(self):
        self.assertIsNone(sharing_var_diff([1.0], [0.1, 0.2]))

    def test_fail_closed_inf(self):
        self.assertIsNone(sharing_var_diff([1.0], [float("inf")]))

if __name__ == "__main__":
    unittest.main()
