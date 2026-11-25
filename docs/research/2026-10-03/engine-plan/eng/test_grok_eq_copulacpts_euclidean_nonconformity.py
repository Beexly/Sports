import unittest
from grok_eq_copulacpts_euclidean_nonconformity import copulacpts_euclidean_nonconformity

class TestCopulaCPTSEuclideanNonconformity(unittest.TestCase):
    def test_zero(self):
        self.assertEqual(copulacpts_euclidean_nonconformity(5.0, 5.0), 0.0)

    def test_positive(self):
        self.assertAlmostEqual(copulacpts_euclidean_nonconformity(10.0, 7.5), 2.5)

    def test_negative(self):
        self.assertAlmostEqual(copulacpts_euclidean_nonconformity(3.0, 5.0), 2.0)

    def test_fail_closed_non_numeric(self):
        self.assertIsNone(copulacpts_euclidean_nonconformity("bad", 1.0))

    def test_fail_closed_inf(self):
        self.assertIsNone(copulacpts_euclidean_nonconformity(float("inf"), 1.0))

if __name__ == "__main__":
    unittest.main()
