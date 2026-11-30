"""Safety supervisor validating all preconditions before robot command dispatch."""

import time
from typing import Optional, Tuple
from imu_teleop.control.command_limiter import CartesianTwistCommand
from imu_teleop.control.teleop_state_machine import TeleopState, TeleopStateMachine
from imu_teleop.gateway.connection_manager import ConnectionManager
from imu_teleop.gateway.protocol import TeleopInputMessage
from imu_teleop.safety.fault_manager import FaultManager
from imu_teleop.safety.feedback_validator import FeedbackValidator
from imu_teleop.safety.watchdog import Watchdog


class SafetySupervisor:
    KEY_HOLD_TIMEOUT = 0.15  # 150 ms stale packet timeout

    def __init__(
        self,
        state_machine: TeleopStateMachine,
        conn_manager: ConnectionManager,
        feedback_validator: FeedbackValidator,
        fault_manager: FaultManager,
        enable_live_actuation: bool = False,
        input_watchdog_timeout: float = 0.15,
        feedback_watchdog_timeout: float = 0.50
    ):
        self.sm = state_machine
        self.conn_mgr = conn_manager
        self.validator = feedback_validator
        self.fault_mgr = fault_manager
        self.enable_live_actuation = enable_live_actuation
        self.key_hold_timeout = self.KEY_HOLD_TIMEOUT

        self.operator_enabled = False
        self.controller_ready = False

        self.input_watchdog = Watchdog(input_watchdog_timeout, name="InputWatchdog")
        self.feedback_watchdog = Watchdog(feedback_watchdog_timeout, name="FeedbackWatchdog")

    def set_operator_enable(self, enabled: bool):
        self.operator_enabled = enabled
        if enabled:
            if not self.fault_mgr.has_active_fault():
                self.sm.on_enable()
        else:
            self.sm.on_disable()

    def set_controller_ready(self, ready: bool):
        self.controller_ready = ready

    def feed_input_watchdog(self):
        self.input_watchdog.feed()

    def feed_feedback_watchdog(self):
        self.feedback_watchdog.feed()

    def can_dispatch_motion(self, latest_msg: Optional[TeleopInputMessage]) -> Tuple[bool, Optional[str]]:
        if self.fault_mgr.has_active_fault():
            return False, f"Latched Fault: {self.fault_mgr.get_active_fault().description}"

        if not self.operator_enabled:
            return False, "Operator motion toggle is Disabled"

        if latest_msg is None:
            return False, "No teleop input received"

        if not latest_msg.deadman:
            return False, "Deadman switch released by operator"

        if not latest_msg.calibrated:
            return False, "Device neutral pose not calibrated"

        # Check packet freshness against KEY_HOLD_TIMEOUT (150 ms)
        now = time.monotonic()
        msg_age = (now - latest_msg.received_time_sec) if latest_msg.received_time_sec > 0 else 0.0
        if msg_age > self.key_hold_timeout:
            return False, f"Input packet stale ({msg_age * 1000.0:.1f}ms > {self.key_hold_timeout * 1000.0:.0f}ms)"

        if self.enable_live_actuation:
            if not self.controller_ready:
                return False, "ROS 2 CartesianJoggingController not active"
            if not self.validator.is_fresh():
                self._trip_fault("FEEDBACK_STALE", "Robot joint state feedback is stale")
                return False, "Stale robot feedback"
            pos_ok, pos_err = self.validator.check_position_limits()
            if not pos_ok:
                self._trip_fault("LIMIT_EXCEEDED", pos_err)
                return False, pos_err
            trq_ok, trq_err = self.validator.check_torque_limits()
            if not trq_ok:
                self._trip_fault("TORQUE_EXCEEDED", trq_err)
                return False, trq_err

        return True, None

    def _trip_fault(self, code: str, reason: str):
        self.fault_mgr.set_fault(code, reason)
        self.sm.trigger_fault(reason)
