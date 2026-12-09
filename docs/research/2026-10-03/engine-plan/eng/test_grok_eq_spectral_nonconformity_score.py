import unittest
from grok_eq_spectral_nonconformity_score import spectral_nonconformity_score

class TestSpectralNonconformityScore(unittest.TestCase):
    def test_zero(self):
        self.assertAlmostEqual(spectral_nonconformity_score(1.0), 0.0)

    def test_one(self):
        self.assertAlmostEqual(spectral_nonconformity_score(0.0), 1.0)

    def test_mid(self):
        self.assertAlmostEqual(spectral_nonconformity_score(0.3), 0.7)

    def test_fail_closed_none(self):
        self.assertIsNone(spectral_nonconformity_score(None))

    def test_fail_closed_non_numeric(self):
        self.assertIsNone(spectral_nonconformity_score("bad"))

    def test_fail_closed_out_of_range(self):
        self.assertIsNone(spectral_nonconformity_score(1.5))
        self.assertIsNone(spectral_nonconformity_score(-0.1))

    def test_fail_closed_inf(self):
        self.assertIsNone(spectral_nonconformity_score(float("inf")))

if __name__ == "__main__":
    unittest.main()
