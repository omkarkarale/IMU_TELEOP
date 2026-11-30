"""Monotonic watchdogs for network input and robot feedback."""

import time
from typing import Callable, Optional


class Watchdog:
    def __init__(self, timeout_sec: float, on_timeout: Optional[Callable[[], None]] = None, name: str = "Watchdog"):
        self.timeout_sec = timeout_sec
        self.on_timeout = on_timeout
        self.name = name
        self.last_feed_time = time.monotonic()
        self.has_timed_out = False
        self.is_enabled = False

    def enable(self):
        self.is_enabled = True
        self.has_timed_out = False
        self.last_feed_time = time.monotonic()

    def disable(self):
        self.is_enabled = False
        self.has_timed_out = False

    def feed(self):
        self.last_feed_time = time.monotonic()
        self.has_timed_out = False

    def check(self) -> bool:
        if not self.is_enabled:
            return False
        elapsed = time.monotonic() - self.last_feed_time
        if elapsed > self.timeout_sec:
            if not self.has_timed_out:
                self.has_timed_out = True
                if self.on_timeout:
                    self.on_timeout()
            return True
        return False
