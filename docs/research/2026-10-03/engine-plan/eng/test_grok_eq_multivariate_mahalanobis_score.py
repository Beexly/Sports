import unittest
from grok_eq_multivariate_mahalanobis_score import multivariate_mahalanobis_score

class TestMultivariateMahalanobisScore(unittest.TestCase):
    def test_univariate_reduction(self):
        # sigma=1, residual=2 -> score=2
        self.assertAlmostEqual(multivariate_mahalanobis_score([2.0], [[1.0]]), 2.0)

    def test_identity_2d(self):
        self.assertAlmostEqual(multivariate_mahalanobis_score([3.0, 4.0], [[1.0, 0.0], [0.0, 1.0]]), 5.0)

    def test_fail_closed_non_numeric(self):
        self.assertIsNone(multivariate_mahalanobis_score(["bad"], [[1.0]]))

    def test_fail_closed_negative_quad(self):
        # non-PD inverse
        self.assertIsNone(multivariate_mahalanobis_score([1.0], [[-1.0]]))

    def test_fail_closed_dim_mismatch(self):
        self.assertIsNone(multivariate_mahalanobis_score([1.0, 2.0], [[1.0]]))

if __name__ == "__main__":
    unittest.main()
