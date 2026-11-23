import unittest
from grok_eq_split_conformal_set import split_conformal_set

def dummy_score(x, y):
    return abs(x - y)

class TestSplitConformalSet(unittest.TestCase):
    def test_basic_inclusion(self):
        result = split_conformal_set(dummy_score, 0.0, [-1.0, 0.0, 1.0], 0.5)
        self.assertEqual(result, {0.0})

    def test_fail_closed_on_none_qhat(self):
        result = split_conformal_set(dummy_score, 0.0, [-1.0, 0.0], None)
        self.assertEqual(result, set())

    def test_fail_closed_on_bad_score(self):
        def bad_score(x, y):
            raise ValueError("bad")
        result = split_conformal_set(bad_score, 0.0, [0.0], 1.0)
        self.assertEqual(result, set())

    def test_empty_candidates(self):
        result = split_conformal_set(dummy_score, 0.0, [], 1.0)
        self.assertEqual(result, set())

if __name__ == "__main__":
    unittest.main()
