"""Session state and sequence continuity tracking."""

import time
from typing import Optional
from imu_teleop.gateway.protocol import TeleopInputMessage


class ConnectionManager:
    def __init__(self, max_input_age_sec: float = 0.20):
        self.max_input_age_sec = max_input_age_sec
        self.active_session_id: Optional[str] = None
        self.last_sequence: int = -1
        self.last_message_monotonic_time: float = 0.0
        self.client_address: Optional[str] = None
        self.is_connected: bool = False
        self.dropped_sequence_count: int = 0
        self.out_of_order_count: int = 0

    def register_client(self, client_addr: str, session_id: str):
        self.client_address = client_addr
        self.active_session_id = session_id
        self.last_sequence = -1
        self.last_message_monotonic_time = time.monotonic()
        self.is_connected = True

    def disconnect_client(self):
        self.is_connected = False
        self.active_session_id = None
        self.last_sequence = -1
        self.client_address = None

    def validate_message(self, msg: TeleopInputMessage) -> bool:
        if not self.is_connected:
            return False
        if msg.session_id != self.active_session_id:
            return False
        now = time.monotonic()
        if msg.received_time_sec > 0 and (now - msg.received_time_sec) > self.max_input_age_sec:
            return False
        if self.last_sequence >= 0:
            if msg.sequence <= self.last_sequence:
                self.out_of_order_count += 1
                return False
            elif msg.sequence > self.last_sequence + 1:
                self.dropped_sequence_count += (msg.sequence - self.last_sequence - 1)
        self.last_sequence = msg.sequence
        self.last_message_monotonic_time = now
        return True

    def is_stale(self) -> bool:
        if not self.is_connected:
            return True
        return (time.monotonic() - self.last_message_monotonic_time) > self.max_input_age_sec
