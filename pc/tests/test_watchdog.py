import time
import unittest
from imu_teleop.safety.watchdog import Watchdog


class TestWatchdog(unittest.TestCase):
    def test_watchdog_timeout(self):
        tripped = False

        def on_timeout():
            nonlocal tripped
            tripped = True

        wd = Watchdog(timeout_sec=0.05, on_timeout=on_timeout)
        wd.enable()

        self.assertFalse(wd.check())
        self.assertFalse(tripped)

        time.sleep(0.06)
        self.assertTrue(wd.check())
        self.assertTrue(tripped)

    def test_watchdog_feed(self):
        wd = Watchdog(timeout_sec=0.05)
        wd.enable()

        time.sleep(0.03)
        wd.feed()
        time.sleep(0.03)

        self.assertFalse(wd.check())


if __name__ == "__main__":
    unittest.main()
