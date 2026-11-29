import unittest
from grok_eq_pac_markov_conditional_coverage import pac_markov_conditional_coverage

class TestPacMarkovConditionalCoverage(unittest.TestCase):
    def test_basic(self):
        self.assertAlmostEqual(pac_markov_conditional_coverage(0.1, 0.2), 0.5)

    def test_fail_closed_invalid_alpha(self):
        self.assertIsNone(pac_markov_conditional_coverage(1.5, 0.2))

    def test_fail_closed_zero_delta(self):
        self.assertIsNone(pac_markov_conditional_coverage(0.1, 0.0))

    def test_fail_closed_non_numeric(self):
        self.assertIsNone(pac_markov_conditional_coverage("bad", 0.2))

    def test_fail_closed_inf(self):
        self.assertIsNone(pac_markov_conditional_coverage(float("inf"), 0.2))

if __name__ == "__main__":
    unittest.main()
