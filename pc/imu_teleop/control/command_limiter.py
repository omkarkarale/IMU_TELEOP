"""Velocity saturation and slew-rate (acceleration) limiter."""

import math
import time
from dataclasses import dataclass
from typing import List


@dataclass
class CartesianTwistCommand:
    vx: float = 0.0
    vy: float = 0.0
    vz: float = 0.0
    wx: float = 0.0
    wy: float = 0.0
    wz: float = 0.0

    def __post_init__(self):
        self.vx = float(self.vx)
        self.vy = float(self.vy)
        self.vz = float(self.vz)
        self.wx = float(self.wx)
        self.wy = float(self.wy)
        self.wz = float(self.wz)

    def as_list(self) -> List[float]:
        return [float(self.vx), float(self.vy), float(self.vz), float(self.wx), float(self.wy), float(self.wz)]

    def is_zero(self, eps: float = 1e-4) -> bool:
        return (abs(self.vx) < eps and abs(self.vy) < eps and abs(self.vz) < eps and
                abs(self.wx) < eps and abs(self.wy) < eps and abs(self.wz) < eps)


class CommandLimiter:
    RAMP_PER_SEC = 0.60  # Smooth velocity ramp per second (0.6 m/s^2)

    def __init__(
        self,
        max_linear_vel: float = 0.20,
        max_angular_vel: float = 0.40,
        max_linear_accel: float = 0.40,
        max_angular_accel: float = 0.80,
        ramp_per_sec: float = 0.60
    ):
        self.max_linear_vel = float(max_linear_vel)
        self.max_angular_vel = float(max_angular_vel)
        self.max_linear_accel = float(max_linear_accel)
        self.max_angular_accel = float(max_angular_accel)
        self.ramp_per_sec = float(ramp_per_sec)

        self.last_cmd = CartesianTwistCommand()
        self.last_update_time = time.monotonic()

    def clamp(self, cmd: CartesianTwistCommand) -> CartesianTwistCommand:
        vx = max(-self.max_linear_vel, min(self.max_linear_vel, float(cmd.vx)))
        vy = max(-self.max_linear_vel, min(self.max_linear_vel, float(cmd.vy)))
        vz = max(-self.max_linear_vel, min(self.max_linear_vel, float(cmd.vz)))
        wx = max(-self.max_angular_vel, min(self.max_angular_vel, float(cmd.wx)))
        wy = max(-self.max_angular_vel, min(self.max_angular_vel, float(cmd.wy)))
        wz = max(-self.max_angular_vel, min(self.max_angular_vel, float(cmd.wz)))
        return CartesianTwistCommand(vx, vy, vz, wx, wy, wz)

    def apply_slew_rate(self, target: CartesianTwistCommand, dt: float = 0.0) -> CartesianTwistCommand:
        now = time.monotonic()
        if dt <= 0.0:
            dt = now - self.last_update_time
        dt = max(0.001, min(0.2, dt))
        self.last_update_time = now

        clamped = self.clamp(target)

        max_d_lin = self.max_linear_accel * dt
        max_d_ang = self.max_angular_accel * dt

        def ramp(current: float, desired: float, max_delta: float) -> float:
            diff = desired - current
            if abs(diff) <= max_delta:
                return float(desired)
            return float(current + (max_delta if diff > 0 else -max_delta))

        limited = CartesianTwistCommand(
            vx=ramp(self.last_cmd.vx, clamped.vx, max_d_lin),
            vy=ramp(self.last_cmd.vy, clamped.vy, max_d_lin),
            vz=ramp(self.last_cmd.vz, clamped.vz, max_d_lin),
            wx=ramp(self.last_cmd.wx, clamped.wx, max_d_ang),
            wy=ramp(self.last_cmd.wy, clamped.wy, max_d_ang),
            wz=ramp(self.last_cmd.wz, clamped.wz, max_d_ang),
        )
        self.last_cmd = limited
        return limited

    def slew_to_zero(self, dt: float = 0.0) -> CartesianTwistCommand:
        """Smoothly decays commanded velocity towards zero at RAMP_PER_SEC = 0.6 m/s^2."""
        now = time.monotonic()
        if dt <= 0.0:
            dt = now - self.last_update_time
        dt = max(0.001, min(0.2, dt))
        self.last_update_time = now

        max_d_lin = self.ramp_per_sec * dt
        max_d_ang = (self.ramp_per_sec * 2.0) * dt

        def ramp_down(current: float, max_delta: float) -> float:
            if abs(current) <= max_delta:
                return 0.0
            return float(current - max_delta if current > 0 else current + max_delta)

        limited = CartesianTwistCommand(
            vx=ramp_down(self.last_cmd.vx, max_d_lin),
            vy=ramp_down(self.last_cmd.vy, max_d_lin),
            vz=ramp_down(self.last_cmd.vz, max_d_lin),
            wx=ramp_down(self.last_cmd.wx, max_d_ang),
            wy=ramp_down(self.last_cmd.wy, max_d_ang),
            wz=ramp_down(self.last_cmd.wz, max_d_ang),
        )
        self.last_cmd = limited
        return limited

    def reset(self):
        self.last_cmd = CartesianTwistCommand()
        self.last_update_time = time.monotonic()
