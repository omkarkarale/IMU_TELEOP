"""Mock controller adapter for safe testing, CI, and non-actuating simulation."""

import logging
from typing import List
from imu_teleop.control.command_limiter import CartesianTwistCommand
from imu_teleop.ros2.controller_adapter import ControllerAdapter

logger = logging.getLogger("MockAdapter")


class MockAdapter(ControllerAdapter):
    def __init__(self):
        self._is_ready = False
        self.command_history: List[CartesianTwistCommand] = []
        self.last_command = CartesianTwistCommand()
        self.simulated_positions = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
        self.simulated_efforts = [0.5, -1.2, 0.8, -0.2, 0.1, -0.05]
        self.stop_called_count = 0

    def start(self) -> bool:
        self._is_ready = True
        logger.info("MockAdapter started in simulation mode (Physical robot actuation DISABLED).")
        return True

    def stop(self):
        self.stop_motion()
        self._is_ready = False
        logger.info("MockAdapter stopped.")

    def is_ready(self) -> bool:
        return self._is_ready

    def send_cartesian_command(self, cmd: CartesianTwistCommand) -> bool:
        if not self._is_ready:
            return False
        self.last_command = cmd
        self.command_history.append(cmd)
        if len(self.command_history) > 100:
            self.command_history.pop(0)
        return True

    def stop_motion(self) -> bool:
        self.last_command = CartesianTwistCommand()
        self.stop_called_count += 1
        return True

    def get_joint_positions(self) -> List[float]:
        return list(self.simulated_positions)

    def get_joint_efforts(self) -> List[float]:
        return list(self.simulated_efforts)
