"""Fault manager with latching logic and explicit acknowledgement requirements."""

import time
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class FaultRecord:
    fault_code: str
    description: str
    timestamp: float
    cleared: bool = False


class FaultManager:
    def __init__(self, auto_clear_on_reconnect: bool = False):
        self.auto_clear_on_reconnect = auto_clear_on_reconnect
        self.active_fault: Optional[FaultRecord] = None
        self.fault_history: List[FaultRecord] = []

    def set_fault(self, fault_code: str, description: str):
        record = FaultRecord(fault_code=fault_code, description=description, timestamp=time.monotonic())
        self.active_fault = record
        self.fault_history.append(record)

    def has_active_fault(self) -> bool:
        return self.active_fault is not None

    def get_active_fault(self) -> Optional[FaultRecord]:
        return self.active_fault

    def acknowledge_and_clear(self) -> bool:
        if self.active_fault is not None:
            self.active_fault.cleared = True
            self.active_fault = None
            return True
        return False
