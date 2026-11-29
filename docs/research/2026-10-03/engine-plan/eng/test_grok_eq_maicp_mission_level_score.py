import unittest
from grok_eq_maicp_mission_level_score import maicp_mission_level_score

class TestMaicpMissionLevelScore(unittest.TestCase):
    def test_basic_kth(self):
        self.assertEqual(maicp_mission_level_score([3.0, 1.0, 4.0, 2.0], 2), 2.0)

    def test_k_one(self):
        self.assertEqual(maicp_mission_level_score([5.0, 1.0, 3.0], 1), 1.0)

    def test_k_n(self):
        self.assertEqual(maicp_mission_level_score([1.0, 2.0, 3.0], 3), 3.0)

    def test_fail_closed_invalid_k(self):
        self.assertIsNone(maicp_mission_level_score([1.0, 2.0], 0))
        self.assertIsNone(maicp_mission_level_score([1.0, 2.0], 3))

    def test_fail_closed_bad_input(self):
        self.assertIsNone(maicp_mission_level_score([], 1))
        self.assertIsNone(maicp_mission_level_score([1.0, float('nan')], 1))
        self.assertIsNone(maicp_mission_level_score([1.0, -1.0], 1))
        self.assertIsNone(maicp_mission_level_score("not a list", 1))

if __name__ == "__main__":
    unittest.main()
