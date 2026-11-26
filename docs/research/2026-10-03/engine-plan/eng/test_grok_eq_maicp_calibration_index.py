import unittest
from grok_eq_maicp_calibration_index import maicp_calibration_index

class TestMaicpCalibrationIndex(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(maicp_calibration_index(10, 0.1, 0.05), 9)

    def test_small_n(self):
        self.assertEqual(maicp_calibration_index(1, 0.1, 0.05), 1)

    def test_fail_closed_bad_alpha(self):
        self.assertIsNone(maicp_calibration_index(10, 1.5, 0.05))

    def test_fail_closed_non_numeric(self):
        self.assertIsNone(maicp_calibration_index("bad", 0.1, 0.05))

    def test_fail_closed_zero_n(self):
        self.assertIsNone(maicp_calibration_index(0, 0.1, 0.05))

if __name__ == "__main__":
    unittest.main()
