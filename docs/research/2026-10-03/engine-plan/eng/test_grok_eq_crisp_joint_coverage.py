import unittest
from grok_eq_crisp_joint_coverage import crisp_joint_coverage

class TestCrispJointCoverage(unittest.TestCase):
    def test_perfect(self):
        self.assertEqual(crisp_joint_coverage([True, True, True]), 1.0)

    def test_partial(self):
        self.assertAlmostEqual(crisp_joint_coverage([True, False, True]), 2/3)

    def test_fail_closed_none(self):
        self.assertIsNone(crisp_joint_coverage(None))

    def test_fail_closed_empty(self):
        self.assertIsNone(crisp_joint_coverage([]))

    def test_fail_closed_non_bool(self):
        self.assertIsNone(crisp_joint_coverage([True, 1]))

    def test_fail_closed_string(self):
        self.assertIsNone(crisp_joint_coverage("true"))

if __name__ == '__main__':
    unittest.main()
