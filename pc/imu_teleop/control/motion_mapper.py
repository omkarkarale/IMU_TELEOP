"""Translates normalized phone input and orientations into Cartesian twist commands."""

import math
from typing import Tuple
from imu_teleop.control.command_limiter import CartesianTwistCommand
from imu_teleop.control.filters import DeadbandFilter
from imu_teleop.gateway.protocol import Quaternion, TeleopInputMessage


class MotionMapper:
    def __init__(
        self,
        linear_max_m_s: float = 0.20,
        angular_max_rad_s: float = 0.40,
        deadband_linear: float = 0.05,
        deadband_angular: float = 0.08
    ):
        self.linear_max = linear_max_m_s
        self.angular_max = angular_max_rad_s
        self.deadband_lin = DeadbandFilter(deadband_linear)
        self.deadband_ang = DeadbandFilter(deadband_angular)

    def map_input(self, msg: TeleopInputMessage) -> CartesianTwistCommand:
        """Dispatches mapping based on profile."""
        if msg.profile == "relative_orientation":
            return self._map_relative_orientation(msg)
        else:
            return self._map_tilt_joystick(msg)

    def _map_tilt_joystick(self, msg: TeleopInputMessage) -> CartesianTwistCommand:
        """Profile A: Normalized linear intent mapped directly to robot base Cartesian velocity."""
        raw_vx = self.deadband_lin.apply(float(msg.normalized_linear.x))
        raw_vy = self.deadband_lin.apply(float(msg.normalized_linear.y))
        raw_vz = self.deadband_lin.apply(float(msg.normalized_linear.z))

        raw_wx = self.deadband_ang.apply(float(msg.normalized_angular.x))
        raw_wy = self.deadband_ang.apply(float(msg.normalized_angular.y))
        raw_wz = self.deadband_ang.apply(float(msg.normalized_angular.z))

        return CartesianTwistCommand(
            vx=float(raw_vx * self.linear_max),
            vy=float(raw_vy * self.linear_max),
            vz=float(raw_vz * self.linear_max),
            wx=float(raw_wx * self.angular_max),
            wy=float(raw_wy * self.angular_max),
            wz=float(raw_wz * self.angular_max)
        )

    def _map_relative_orientation(self, msg: TeleopInputMessage) -> CartesianTwistCommand:
        """Profile B: Relative orientation error mapped to bounded Cartesian rotational command."""
        q = msg.orientation
        angle = 2.0 * math.acos(max(-1.0, min(1.0, float(q.qw))))
        sin_half = math.sqrt(max(0.0, 1.0 - float(q.qw) * float(q.qw)))

        if sin_half < 1e-6 or angle < 0.05:
            return CartesianTwistCommand()

        scale = min(self.angular_max, angle * 0.5)
        wx = (float(q.qx) / sin_half) * scale
        wy = (float(q.qy) / sin_half) * scale
        wz = (float(q.qz) / sin_half) * scale

        vx = self.deadband_lin.apply(float(msg.normalized_linear.x)) * self.linear_max
        vy = self.deadband_lin.apply(float(msg.normalized_linear.y)) * self.linear_max
        vz = self.deadband_lin.apply(float(msg.normalized_linear.z)) * self.linear_max

        return CartesianTwistCommand(
            vx=float(vx),
            vy=float(vy),
            vz=float(vz),
            wx=float(wx),
            wy=float(wy),
            wz=float(wz)
        )
