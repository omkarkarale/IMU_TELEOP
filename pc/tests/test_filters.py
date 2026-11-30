import unittest
from imu_teleop.control.filters import DeadbandFilter, LowPassFilter


class TestFilters(unittest.TestCase):
    def test_deadband_within_threshold(self):
        db = DeadbandFilter(0.1)
        self.assertEqual(db.apply(0.0), 0.0)
        self.assertEqual(db.apply(0.05), 0.0)
        self.assertEqual(db.apply(-0.08), 0.0)

    def test_deadband_outside_threshold(self):
        db = DeadbandFilter(0.1)
        val = db.apply(0.2)
        self.assertGreater(val, 0.0)
        self.assertEqual(db.apply(1.0), 1.0)
        self.assertEqual(db.apply(-1.0), -1.0)

    def test_low_pass_filter(self):
        lpf = LowPassFilter(alpha=0.5, initial_value=0.0)
        res = lpf.update(10.0)
        self.assertEqual(res, 5.0)
        res2 = lpf.update(10.0)
        self.assertEqual(res2, 7.5)


if __name__ == "__main__":
    unittest.main()
