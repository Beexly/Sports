import unittest
from grok_eq_weather_spatiotemporal_abs_residual import weather_spatiotemporal_abs_residual


class TestWeatherSpatiotemporalAbsResidual(unittest.TestCase):
    def test_zero(self):
        self.assertEqual(weather_spatiotemporal_abs_residual(10.0, 10.0), 0.0)

    def test_positive(self):
        self.assertAlmostEqual(weather_spatiotemporal_abs_residual(15.5, 12.0), 3.5)

    def test_negative_diff(self):
        self.assertAlmostEqual(weather_spatiotemporal_abs_residual(8.0, 11.25), 3.25)

    def test_fail_closed_non_numeric(self):
        self.assertIsNone(weather_spatiotemporal_abs_residual("bad", 1.0))

    def test_fail_closed_inf(self):
        self.assertIsNone(weather_spatiotemporal_abs_residual(float("inf"), 1.0))

    def test_fail_closed_none(self):
        self.assertIsNone(weather_spatiotemporal_abs_residual(None, 1.0))


if __name__ == "__main__":
    unittest.main()
