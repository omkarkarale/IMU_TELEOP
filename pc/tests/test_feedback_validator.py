import unittest
from imu_teleop.safety.feedback_validator import FeedbackValidator


class TestFeedbackValidator(unittest.TestCase):
    def test_feedback_validator_joint_names_and_limits(self):
        validator = FeedbackValidator(
            joint_limits=[(-2.5, 2.5)] * 6,
            min_feedback_samples=1
        )

        names = ["joint1", "joint2", "joint3", "joint4", "joint5", "joint6"]
        positions = [0.0, 0.5, -0.5, 1.0, -1.0, 0.0]
        velocities = [0.0] * 6
        efforts = [1.0, 2.0, -3.0, 0.5, 0.1, -0.2]

        self.assertTrue(validator.process_joint_state(names, positions, velocities, efforts))
        self.assertTrue(validator.is_fresh())

        ok, err = validator.check_position_limits()
        self.assertTrue(ok)
        self.assertIsNone(err)

    def test_feedback_validator_limit_exceeded(self):
        validator = FeedbackValidator(
            joint_limits=[(-2.5, 2.5)] * 6,
            min_feedback_samples=1
        )

        names = ["joint1", "joint2", "joint3", "joint4", "joint5", "joint6"]
        positions = [2.8, 0.5, -0.5, 1.0, -1.0, 0.0]
        velocities = [0.0] * 6
        efforts = [0.0] * 6

        validator.process_joint_state(names, positions, velocities, efforts)
        ok, err = validator.check_position_limits()
        self.assertFalse(ok)
        self.assertIn("Joint 1", err)


if __name__ == "__main__":
    unittest.main()
