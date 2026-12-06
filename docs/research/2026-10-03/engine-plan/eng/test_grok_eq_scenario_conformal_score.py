import unittest
from grok_eq_scenario_conformal_score import scenario_conformal_score

class TestScenarioConformalScore(unittest.TestCase):
    def test_simple_max(self):
        self.assertAlmostEqual(scenario_conformal_score([1.0, 2.0], [1.0, 1.0]), 2.0)

    def test_normalized(self):
        self.assertAlmostEqual(scenario_conformal_score([0.5, 1.5], [0.5, 0.5]), 3.0)

    def test_fail_closed_empty(self):
        self.assertIsNone(scenario_conformal_score([], []))

    def test_fail_closed_mismatch(self):
        self.assertIsNone(scenario_conformal_score([1.0], [1.0, 2.0]))

    def test_fail_closed_nonfinite(self):
        self.assertIsNone(scenario_conformal_score([float('nan')], [1.0]))

    def test_fail_closed_zero_scale(self):
        self.assertIsNone(scenario_conformal_score([1.0], [0.0]))

    def test_fail_closed_negative_scale(self):
        self.assertIsNone(scenario_conformal_score([1.0], [-1.0]))

if __name__ == '__main__':
    unittest.main()
