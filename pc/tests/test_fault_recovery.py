import unittest
from imu_teleop.control.teleop_state_machine import TeleopState, TeleopStateMachine
from imu_teleop.gateway.connection_manager import ConnectionManager
from imu_teleop.gateway.protocol import Quaternion, TeleopInputMessage, Vector3
from imu_teleop.ros2.mock_adapter import MockAdapter
from imu_teleop.safety.fault_manager import FaultManager
from imu_teleop.safety.feedback_validator import FeedbackValidator
from imu_teleop.safety.safety_supervisor import SafetySupervisor


def create_sample_message(deadman=True, calibrated=True):
    return TeleopInputMessage(
        protocol_version=1,
        msg_type="teleop_input",
        session_id="session-1",
        sequence=1,
        timestamp_monotonic_ns=1000000,
        deadman=deadman,
        calibrated=calibrated,
        profile="tilt_joystick",
        orientation=Quaternion(),
        angular_velocity=Vector3(),
        normalized_linear=Vector3(0.5, 0.0, 0.0),
        normalized_angular=Vector3()
    )


class TestFaultRecovery(unittest.TestCase):
    def test_safety_supervisor_requires_deadman(self):
        sm = TeleopStateMachine()
        conn = ConnectionManager()
        conn.register_client("127.0.0.1", "session-1")
        validator = FeedbackValidator(min_feedback_samples=0)
        fault_mgr = FaultManager()

        sup = SafetySupervisor(
            state_machine=sm,
            conn_manager=conn,
            feedback_validator=validator,
            fault_manager=fault_mgr,
            enable_live_actuation=False
        )
        sup.set_operator_enable(True)

        msg_no_deadman = create_sample_message(deadman=False)
        can_move, err = sup.can_dispatch_motion(msg_no_deadman)
        self.assertFalse(can_move)
        self.assertIn("Deadman", err)

        msg_deadman = create_sample_message(deadman=True)
        can_move, err = sup.can_dispatch_motion(msg_deadman)
        self.assertTrue(can_move)
        self.assertIsNone(err)

    def test_safety_supervisor_requires_operator_enable(self):
        sm = TeleopStateMachine()
        conn = ConnectionManager()
        conn.register_client("127.0.0.1", "session-1")
        validator = FeedbackValidator(min_feedback_samples=0)
        fault_mgr = FaultManager()

        sup = SafetySupervisor(
            state_machine=sm,
            conn_manager=conn,
            feedback_validator=validator,
            fault_manager=fault_mgr,
            enable_live_actuation=False
        )
        sup.set_operator_enable(False)

        msg = create_sample_message(deadman=True)
        can_move, err = sup.can_dispatch_motion(msg)
        self.assertFalse(can_move)
        self.assertIn("Operator", err)

    def test_safety_supervisor_key_hold_timeout(self):
        import time
        sm = TeleopStateMachine()
        conn = ConnectionManager()
        conn.register_client("127.0.0.1", "session-1")
        validator = FeedbackValidator(min_feedback_samples=0)
        fault_mgr = FaultManager()

        sup = SafetySupervisor(
            state_machine=sm,
            conn_manager=conn,
            feedback_validator=validator,
            fault_manager=fault_mgr,
            enable_live_actuation=False
        )
        sup.set_operator_enable(True)

        # Message received just 50ms ago (within 150ms KEY_HOLD_TIMEOUT)
        fresh_msg = create_sample_message(deadman=True)
        fresh_msg.received_time_sec = time.monotonic() - 0.05
        can_move, err = sup.can_dispatch_motion(fresh_msg)
        self.assertTrue(can_move)
        self.assertIsNone(err)

        # Message received 200ms ago (exceeds 150ms KEY_HOLD_TIMEOUT)
        stale_msg = create_sample_message(deadman=True)
        stale_msg.received_time_sec = time.monotonic() - 0.20
        can_move, err = sup.can_dispatch_motion(stale_msg)
        self.assertFalse(can_move)
        self.assertIn("stale", err)


if __name__ == "__main__":
    unittest.main()
