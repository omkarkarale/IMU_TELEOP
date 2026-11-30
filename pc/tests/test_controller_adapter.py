import unittest
from imu_teleop.control.command_limiter import CartesianTwistCommand
from imu_teleop.ros2.mock_adapter import MockAdapter


class TestControllerAdapter(unittest.TestCase):
    def test_mock_adapter_lifecycle_and_commands(self):
        adapter = MockAdapter()
        self.assertFalse(adapter.is_ready())

        self.assertTrue(adapter.start())
        self.assertTrue(adapter.is_ready())

        cmd = CartesianTwistCommand(vx=0.1, vy=-0.1, vz=0.0)
        self.assertTrue(adapter.send_cartesian_command(cmd))
        self.assertEqual(adapter.last_command.vx, 0.1)

        self.assertTrue(adapter.stop_motion())
        self.assertEqual(adapter.stop_called_count, 1)
        self.assertTrue(adapter.last_command.is_zero())

        adapter.stop()
        self.assertFalse(adapter.is_ready())


if __name__ == "__main__":
    unittest.main()
