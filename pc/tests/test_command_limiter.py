import unittest
from imu_teleop.control.command_limiter import CartesianTwistCommand, CommandLimiter


class TestCommandLimiter(unittest.TestCase):
    def test_command_saturation(self):
        limiter = CommandLimiter(max_linear_vel=0.20, max_angular_vel=0.40)
        cmd = CartesianTwistCommand(vx=1.5, vy=-2.0, vz=0.1, wx=0.8, wy=-0.5, wz=0.2)
        clamped = limiter.clamp(cmd)

        self.assertEqual(clamped.vx, 0.20)
        self.assertEqual(clamped.vy, -0.20)
        self.assertEqual(clamped.vz, 0.1)
        self.assertEqual(clamped.wx, 0.40)
        self.assertEqual(clamped.wy, -0.40)
        self.assertEqual(clamped.wz, 0.2)

    def test_command_slew_rate(self):
        limiter = CommandLimiter(max_linear_vel=0.5, max_linear_accel=0.4)
        target = CartesianTwistCommand(vx=0.5)

        res = limiter.apply_slew_rate(target, dt=0.1)
        self.assertAlmostEqual(res.vx, 0.04, places=3)

        res2 = limiter.apply_slew_rate(target, dt=0.1)
        self.assertAlmostEqual(res2.vx, 0.08, places=3)

    def test_smooth_decay_slew_to_zero(self):
        limiter = CommandLimiter(max_linear_vel=0.5, ramp_per_sec=0.6)
        limiter.last_cmd = CartesianTwistCommand(vx=0.30)

        # Ramping down at 0.6 m/s^2 over dt=0.1s -> delta = 0.06 m/s
        res = limiter.slew_to_zero(dt=0.1)
        self.assertAlmostEqual(res.vx, 0.24, places=3)

        # Next step down
        res2 = limiter.slew_to_zero(dt=0.1)
        self.assertAlmostEqual(res2.vx, 0.18, places=3)


if __name__ == "__main__":
    unittest.main()
