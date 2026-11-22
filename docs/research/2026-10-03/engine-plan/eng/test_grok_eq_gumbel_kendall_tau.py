import unittest
from grok_eq_gumbel_kendall_tau import gumbel_kendall_tau

class TestGumbelKendallTau(unittest.TestCase):
    def test_independence(self):
        self.assertAlmostEqual(gumbel_kendall_tau(1.0), 0.0)

    def test_positive(self):
        self.assertAlmostEqual(gumbel_kendall_tau(2.0), 0.5)

    def test_fail_closed_below_one(self):
        self.assertIsNone(gumbel_kendall_tau(0.5))

    def test_fail_closed_non_numeric(self):
        self.assertIsNone(gumbel_kendall_tau("bad"))

    def test_fail_closed_inf(self):
        self.assertIsNone(gumbel_kendall_tau(float("inf")))

if __name__ == "__main__":
    unittest.main()
