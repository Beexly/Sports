import unittest
from grok_eq_mks_kernel_score import mks_kernel_score

class TestMKSKernelScore(unittest.TestCase):
    def test_zero(self):
        self.assertEqual(mks_kernel_score(0.0, 1.0, 0.1), 0.0)

    def test_positive(self):
        self.assertAlmostEqual(mks_kernel_score(2.0, 1.0, 1.0), 2.0)

    def test_fail_closed_non_numeric(self):
        self.assertIsNone(mks_kernel_score("bad", 1.0, 0.1))

    def test_fail_closed_neg_sigma(self):
        self.assertIsNone(mks_kernel_score(1.0, -1.0, 0.1))

    def test_fail_closed_zero_lam(self):
        self.assertIsNone(mks_kernel_score(1.0, 1.0, 0.0))

if __name__ == "__main__":
    unittest.main()
