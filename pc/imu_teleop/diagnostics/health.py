"""System health monitor and metrics aggregation."""

import time
from dataclasses import dataclass


@dataclass
class SystemHealthSnapshot:
    state: str
    network_connected: bool
    last_seq: int
    input_latency_ms: float
    robot_feedback_fresh: bool
    live_actuation_enabled: bool
    active_fault: str
    command_rate_hz: float


class HealthMonitor:
    def __init__(self):
        self.msg_count = 0
        self.last_rate_time = time.monotonic()
        self.current_hz = 0.0

    def tick_input(self):
        self.msg_count += 1
        now = time.monotonic()
        dt = now - self.last_rate_time
        if dt >= 1.0:
            self.current_hz = self.msg_count / dt
            self.msg_count = 0
            self.last_rate_time = now
