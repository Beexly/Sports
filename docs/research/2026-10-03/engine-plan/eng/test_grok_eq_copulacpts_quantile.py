import unittest
from grok_eq_copulacpts_quantile import copulacpts_quantile

class TestCopulaCPTSQuantile(unittest.TestCase):
    def test_simple_sorted(self):
        # scores [1,2,3,4,5], alpha=0.2 -> 1-0.2=0.8, 4/5=0.8 -> 4
        self.assertEqual(copulacpts_quantile([1, 2, 3, 4, 5], 0.2), 4)

    def test_unsorted(self):
        self.assertEqual(copulacpts_quantile([5, 1, 3, 2, 4], 0.2), 4)

    def test_alpha_small(self):
        # alpha=0.05, n=20, target 0.95, index ceil(0.95*20)-1 = 19-1=18? wait 19/20=0.95
        scores = list(range(1, 21))
        self.assertEqual(copulacpts_quantile(scores, 0.05), 19)

    def test_fail_closed_empty(self):
        self.assertIsNone(copulacpts_quantile([], 0.1))

    def test_fail_closed_bad_alpha(self):
        self.assertIsNone(copulacpts_quantile([1, 2], 0.0))
        self.assertIsNone(copulacpts_quantile([1, 2], 1.0))
        self.assertIsNone(copulacpts_quantile([1, 2], -0.1))

    def test_fail_closed_non_finite(self):
        self.assertIsNone(copulacpts_quantile([1, float('nan')], 0.1))
        self.assertIsNone(copulacpts_quantile([1, float('inf')], 0.1))

    def test_fail_closed_non_numeric(self):
        self.assertIsNone(copulacpts_quantile([1, 'bad'], 0.1))
        self.assertIsNone(copulacpts_quantile('bad', 0.1))

if __name__ == '__main__':
    unittest.main()
