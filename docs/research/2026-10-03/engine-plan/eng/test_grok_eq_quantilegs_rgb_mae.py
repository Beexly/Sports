import unittest
from grok_eq_quantilegs_rgb_mae import quantilegs_rgb_mae

class TestQuantilegsRgbMae(unittest.TestCase):
    def test_zero(self):
        self.assertEqual(quantilegs_rgb_mae([0.5, 0.5, 0.5], [0.5, 0.5, 0.5]), 0.0)

    def test_basic(self):
        # |1-0| + |0-0| + |0-1| = 2 / 3 ≈ 0.666...
        self.assertAlmostEqual(quantilegs_rgb_mae([0, 0, 1], [1, 0, 0]), 2/3)

    def test_non_finite(self):
        self.assertIsNone(quantilegs_rgb_mae([0, float('nan'), 0], [0, 0, 0]))
        self.assertIsNone(quantilegs_rgb_mae([0, 0, 0], [0, float('inf'), 0]))

    def test_wrong_length(self):
        self.assertIsNone(quantilegs_rgb_mae([0, 0], [0, 0, 0]))
        self.assertIsNone(quantilegs_rgb_mae([0, 0, 0], [0, 0]))

    def test_non_numeric(self):
        self.assertIsNone(quantilegs_rgb_mae(['a', 0, 0], [0, 0, 0]))
        self.assertIsNone(quantilegs_rgb_mae(None, [0, 0, 0]))

    def test_scalar_reject(self):
        self.assertIsNone(quantilegs_rgb_mae(0.5, 0.5))

if __name__ == '__main__':
    unittest.main()
