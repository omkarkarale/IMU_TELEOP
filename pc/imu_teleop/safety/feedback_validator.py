"""Validates joint feedback freshness, names, and position/torque limits."""

import time
from typing import List, Optional, Tuple


class FeedbackValidator:
    EXPECTED_JOINTS = ["joint1", "joint2", "joint3", "joint4", "joint5", "joint6"]

    def __init__(
        self,
        joint_limits: Optional[List[Tuple[float, float]]] = None,
        max_feedback_age_sec: float = 0.50,
        min_feedback_samples: int = 5,
        max_torque_nm: float = 65.0  # Increased from 25.0 to 65.0 Nm (Syncro 5 baseline gravity payload on J2/J3 is ~25-35 Nm)
    ):
        self.joint_limits = joint_limits or [(-2.5, 2.5)] * 6
        self.max_feedback_age_sec = max_feedback_age_sec
        self.min_feedback_samples = min_feedback_samples
        self.max_torque_nm = max_torque_nm

        self.last_positions: List[float] = [0.0] * 6
        self.last_velocities: List[float] = [0.0] * 6
        self.last_efforts: List[float] = [0.0] * 6
        self.last_feedback_time: float = 0.0
        self.sample_count: int = 0

    def process_joint_state(self, names: List[str], positions: List[float],
                            velocities: List[float], efforts: List[float]) -> bool:
        name_to_idx = {name: i for i, name in enumerate(names)}
        new_pos, new_vel, new_eff = [], [], []

        for expected in self.EXPECTED_JOINTS:
            if expected not in name_to_idx:
                return False
            idx = name_to_idx[expected]
            new_pos.append(positions[idx] if idx < len(positions) else 0.0)
            new_vel.append(velocities[idx] if idx < len(velocities) else 0.0)
            new_eff.append(efforts[idx] if idx < len(efforts) else 0.0)

        self.last_positions = new_pos
        self.last_velocities = new_vel
        self.last_efforts = new_eff
        self.last_feedback_time = time.monotonic()
        self.sample_count += 1
        return True

    def is_fresh(self) -> bool:
        if self.sample_count < self.min_feedback_samples:
            return False
        return (time.monotonic() - self.last_feedback_time) <= self.max_feedback_age_sec

    def check_position_limits(self) -> Tuple[bool, Optional[str]]:
        if not self.is_fresh():
            return False, "Joint state feedback is stale or insufficient samples"
        for i, pos in enumerate(self.last_positions):
            low, high = self.joint_limits[i]
            if pos < low or pos > high:
                return False, f"Joint {i+1} position {pos:.3f} rad exceeded soft limit [{low}, {high}]"
        return True, None

    def check_torque_limits(self) -> Tuple[bool, Optional[str]]:
        for i, eff in enumerate(self.last_efforts):
            if abs(eff) > self.max_torque_nm:
                return False, f"Joint {i+1} torque {eff:.2f} Nm exceeded safe threshold {self.max_torque_nm} Nm"
        return True, None
