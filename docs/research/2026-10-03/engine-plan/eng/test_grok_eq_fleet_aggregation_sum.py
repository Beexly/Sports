import unittest
from grok_eq_fleet_aggregation_sum import fleet_aggregation_sum

class TestFleetAggregationSum(unittest.TestCase):
    def test_simple_sum(self):
        self.assertEqual(fleet_aggregation_sum([1.0, 2.0, 3.0]), 6.0)

    def test_single(self):
        self.assertEqual(fleet_aggregation_sum([5.5]), 5.5)

    def test_fail_closed_empty(self):
        self.assertIsNone(fleet_aggregation_sum([]))

    def test_fail_closed_non_numeric(self):
        self.assertIsNone(fleet_aggregation_sum([1.0, "bad"]))

    def test_fail_closed_inf(self):
        self.assertIsNone(fleet_aggregation_sum([1.0, float("inf")]))

if __name__ == "__main__":
    unittest.main()
