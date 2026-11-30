import unittest
from grok_eq_muennix_copula_cdf import muennix_schafer_copula_cdf

class TestMuennixCopulaCDF(unittest.TestCase):
    def test_independence_product(self):
        def fa_inv(u):
            return u
        def fb_inv(v):
            return v
        def joint_f(x, y):
            return x * y
        self.assertAlmostEqual(muennix_schafer_copula_cdf(0.3, 0.4, fa_inv, fb_inv, joint_f), 0.12)

    def test_fail_closed_out_of_range(self):
        def dummy(x):
            return x
        def joint(x, y):
            return 0.5
        self.assertIsNone(muennix_schafer_copula_cdf(1.1, 0.5, dummy, dummy, joint))

    def test_fail_closed_non_numeric(self):
        def dummy(x):
            return x
        def joint(x, y):
            return 0.5
        self.assertIsNone(muennix_schafer_copula_cdf("bad", 0.5, dummy, dummy, joint))

    def test_fail_closed_inf(self):
        def dummy(x):
            return x
        def joint(x, y):
            return 0.5
        self.assertIsNone(muennix_schafer_copula_cdf(float("inf"), 0.5, dummy, dummy, joint))

if __name__ == "__main__":
    unittest.main()
