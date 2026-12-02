import unittest
from grok_eq_source_mondrian_inclusion import source_mondrian_inclusion

class TestSourceMondrianInclusion(unittest.TestCase):
    def test_include_when_score_leq_threshold(self):
        self.assertTrue(source_mondrian_inclusion(0.3, 0.5))

    def test_exclude_when_score_gt_threshold(self):
        self.assertFalse(source_mondrian_inclusion(0.7, 0.5))

    def test_fail_closed_none(self):
        self.assertIsNone(source_mondrian_inclusion(None, 0.5))
        self.assertIsNone(source_mondrian_inclusion(0.3, None))

    def test_fail_closed_non_finite(self):
        self.assertIsNone(source_mondrian_inclusion(float('nan'), 0.5))
        self.assertIsNone(source_mondrian_inclusion(0.3, float('inf')))

    def test_fail_closed_threshold_out_of_bound(self):
        self.assertIsNone(source_mondrian_inclusion(0.3, -0.1))
        self.assertIsNone(source_mondrian_inclusion(0.3, 1.1))

if __name__ == '__main__':
    unittest.main()
