import unittest
from imu_teleop.control.command_limiter import CartesianTwistCommand
from imu_teleop.control.motion_mapper import MotionMapper
from imu_teleop.gateway.protocol import Quaternion, TeleopInputMessage, Vector3


class TestMotionMapper(unittest.TestCase):
    def setUp(self):
        self.mapper = MotionMapper(
            linear_max_m_s=0.20,
            angular_max_rad_s=0.40,
            deadband_linear=0.05,
            deadband_angular=0.08
        )

    def test_tilt_joystick_mapping(self):
        msg = TeleopInputMessage(
            protocol_version=1,
            msg_type="teleop_input",
            session_id="s1",
            sequence=1,
            timestamp_monotonic_ns=1000,
            deadman=True,
            calibrated=True,
            profile="tilt_joystick",
            orientation=Quaternion(),
            angular_velocity=Vector3(),
            normalized_linear=Vector3(x=0.5, y=-0.8, z=0.2),
            normalized_angular=Vector3(x=0.0, y=0.0, z=0.5)
        )
        cmd = self.mapper.map_input(msg)
        self.assertGreater(cmd.vx, 0.0)
        self.assertLess(cmd.vy, 0.0)
        self.assertGreater(cmd.vz, 0.0)
        self.assertGreater(cmd.wz, 0.0)
        self.assertLessEqual(cmd.vx, 0.20)
        self.assertLessEqual(cmd.wz, 0.40)

    def test_deadband_suppresses_small_tilt(self):
        msg = TeleopInputMessage(
            protocol_version=1,
            msg_type="teleop_input",
            session_id="s1",
            sequence=1,
            timestamp_monotonic_ns=1000,
            deadman=True,
            calibrated=True,
            profile="tilt_joystick",
            orientation=Quaternion(),
            angular_velocity=Vector3(),
            normalized_linear=Vector3(x=0.02, y=-0.03, z=0.0),
            normalized_angular=Vector3(x=0.01, y=0.0, z=0.02)
        )
        cmd = self.mapper.map_input(msg)
        self.assertEqual(cmd.vx, 0.0)
        self.assertEqual(cmd.vy, 0.0)
        self.assertEqual(cmd.wz, 0.0)


if __name__ == "__main__":
    unittest.main()
