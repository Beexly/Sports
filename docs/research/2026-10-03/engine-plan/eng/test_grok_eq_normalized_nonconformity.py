import unittest
from grok_eq_normalized_nonconformity import normalized_nonconformity

class TestNormalizedNonconformity(unittest.TestCase):
    def test_valid(self):
        self.assertAlmostEqual(normalized_nonconformity(2.0, 0.5), 4.0)
    def test_zero_eta(self):
        self.assertIsNone(normalized_nonconformity(1.0, 0.0))
    def test_neg_eta(self):
        self.assertIsNone(normalized_nonconformity(1.0, -1.0))
    def test_nonfinite(self):
        self.assertIsNone(normalized_nonconformity(float('nan'), 1.0))
        self.assertIsNone(normalized_nonconformity(1.0, float('inf')))
    def test_empty_none(self):
        self.assertIsNone(normalized_nonconformity(None, 1.0))
        self.assertIsNone(normalized_nonconformity(1.0, None))

if __name__ == '__main__':
    unittest.main()
