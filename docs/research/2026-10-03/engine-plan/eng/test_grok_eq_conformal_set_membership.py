import unittest
from grok_eq_conformal_set_membership import conformal_set_membership

class TestConformalSetMembership(unittest.TestCase):
    def test_inside(self):
        self.assertTrue(conformal_set_membership(1.0, 2.0))

    def test_outside(self):
        self.assertFalse(conformal_set_membership(3.0, 2.0))

    def test_boundary(self):
        self.assertTrue(conformal_set_membership(2.0, 2.0))

    def test_non_finite(self):
        self.assertIsNone(conformal_set_membership(float('nan'), 1.0))
        self.assertIsNone(conformal_set_membership(1.0, float('inf')))

    def test_negative_lambda(self):
        self.assertIsNone(conformal_set_membership(1.0, -0.1))

    def test_bad_type(self):
        self.assertIsNone(conformal_set_membership("a", 1.0))
        self.assertIsNone(conformal_set_membership(1.0, None))

if __name__ == "__main__":
    unittest.main()
