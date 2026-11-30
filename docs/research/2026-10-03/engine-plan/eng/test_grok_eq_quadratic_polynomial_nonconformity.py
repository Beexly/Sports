import unittest
from grok_eq_quadratic_polynomial_nonconformity import quadratic_polynomial_nonconformity

class TestQuadraticPolynomialNonconformity(unittest.TestCase):
    def test_linear_case_zero_quad(self):
        # beta2=0, beta1=1, y=5, lin=2 -> 5+2=7
        self.assertEqual(quadratic_polynomial_nonconformity(5.0, 0.0, 1.0, 2.0), 7.0)

    def test_quadratic_positive(self):
        # beta2=1, beta1=0, y=3, lin=0 -> 9
        self.assertEqual(quadratic_polynomial_nonconformity(3.0, 1.0, 0.0, 0.0), 9.0)

    def test_fail_closed_non_numeric(self):
        self.assertIsNone(quadratic_polynomial_nonconformity("bad", 1.0, 0.0, 0.0))

    def test_fail_closed_inf(self):
        self.assertIsNone(quadratic_polynomial_nonconformity(float("inf"), 1.0, 0.0, 0.0))

    def test_fail_closed_nan(self):
        self.assertIsNone(quadratic_polynomial_nonconformity(float("nan"), 0.0, 1.0, 1.0))

if __name__ == "__main__":
    unittest.main()
