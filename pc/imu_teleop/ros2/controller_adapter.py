"""Abstract base interface for robot controller adapters."""

from abc import ABC, abstractmethod
from typing import List
from imu_teleop.control.command_limiter import CartesianTwistCommand


class ControllerAdapter(ABC):
    @abstractmethod
    def start(self) -> bool:
        """Initializes the adapter and prepares controller state."""
        pass

    @abstractmethod
    def stop(self):
        """Stops motion and tears down resources."""
        pass

    @abstractmethod
    def is_ready(self) -> bool:
        """Returns True if the controller is ready to receive commands."""
        pass

    @abstractmethod
    def send_cartesian_command(self, cmd: CartesianTwistCommand) -> bool:
        """Publishes or sinks Cartesian twist velocity command."""
        pass

    @abstractmethod
    def stop_motion(self) -> bool:
        """Issues an immediate zero-velocity halt command."""
        pass

    @abstractmethod
    def get_joint_positions(self) -> List[float]:
        """Returns the latest 6-DOF joint positions in radians."""
        pass

    @abstractmethod
    def get_joint_efforts(self) -> List[float]:
        """Returns the latest 6-DOF joint torques in Nm."""
        pass
