"""Diagnostics and structured event logger."""

import time
from dataclasses import dataclass
from typing import List


@dataclass
class DiagnosticEvent:
    timestamp: float
    level: str
    component: str
    message: str


class EventLogger:
    def __init__(self, max_events: int = 500):
        self.max_events = max_events
        self.events: List[DiagnosticEvent] = []

    def log(self, level: str, component: str, message: str):
        evt = DiagnosticEvent(timestamp=time.time(), level=level, component=component, message=message)
        self.events.append(evt)
        if len(self.events) > self.max_events:
            self.events.pop(0)

    def get_recent(self, count: int = 20) -> List[DiagnosticEvent]:
        return self.events[-count:]
