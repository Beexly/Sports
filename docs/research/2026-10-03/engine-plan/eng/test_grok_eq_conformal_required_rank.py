import unittest
from grok_eq_conformal_required_rank import conformal_required_rank

class TestConformalRequiredRank(unittest.TestCase):
    def test_n20_alpha010(self):
        # n=20, alpha=0.10 -> (21)*0.9 = 18.9 -> ceil 19
        self.assertEqual(conformal_required_rank(20, 0.10), 19)

    def test_n20_alpha005(self):
        # n=20, alpha=0.05 -> 21*0.95 = 19.95 -> ceil 20
        self.assertEqual(conformal_required_rank(20, 0.05), 20)

    def test_small_n(self):
        # n=2, alpha=0.10 -> 3*0.9 = 2.7 -> ceil 3
        self.assertEqual(conformal_required_rank(2, 0.10), 3)

    def test_fail_closed_bad_n(self):
        self.assertIsNone(conformal_required_rank(0, 0.1))
        self.assertIsNone(conformal_required_rank(-1, 0.1))

    def test_fail_closed_bad_alpha(self):
        self.assertIsNone(conformal_required_rank(10, 0.0))
        self.assertIsNone(conformal_required_rank(10, 1.0))
        self.assertIsNone(conformal_required_rank(10, 1.5))

    def test_fail_closed_non_numeric(self):
        self.assertIsNone(conformal_required_rank("bad", 0.1))
        self.assertIsNone(conformal_required_rank(10, "bad"))

if __name__ == "__main__":
    unittest.main()
