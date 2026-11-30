import json
import unittest
from imu_teleop.gateway.protocol import Quaternion, TeleopProtocol, ProtocolValidationError, Vector3


class TestProtocol(unittest.TestCase):
    def test_valid_protocol_message(self):
        raw = {
            "protocol_version": 1,
            "type": "teleop_input",
            "session_id": "test-session-123",
            "sequence": 1,
            "timestamp_monotonic_ns": 1000000,
            "deadman": True,
            "calibrated": True,
            "profile": "tilt_joystick",
            "orientation": {"qx": 0.0, "qy": 0.0, "qz": 0.0, "qw": 1.0},
            "angular_velocity": {"x": 0.1, "y": 0.2, "z": -0.1},
            "normalized_linear": {"x": 0.5, "y": -0.3, "z": 0.0},
            "normalized_angular": {"x": 0.0, "y": 0.0, "z": 0.4}
        }
        msg = TeleopProtocol.parse_message(json.dumps(raw))
        self.assertEqual(msg.protocol_version, 1)
        self.assertEqual(msg.session_id, "test-session-123")
        self.assertTrue(msg.deadman)
        self.assertEqual(msg.normalized_linear.x, 0.5)
        self.assertEqual(msg.orientation.qw, 1.0)

    def test_invalid_protocol_version(self):
        raw = {"protocol_version": 999, "type": "teleop_input"}
        with self.assertRaises(ProtocolValidationError):
            TeleopProtocol.parse_message(json.dumps(raw))

    def test_quaternion_normalization_and_validation(self):
        q_invalid = Quaternion(qx=10.0, qy=10.0, qz=10.0, qw=10.0)
        self.assertFalse(q_invalid.is_valid())

        q_unit = Quaternion(qx=0.0, qy=0.0, qz=0.0, qw=1.0)
        self.assertTrue(q_unit.is_valid())


if __name__ == "__main__":
    unittest.main()
