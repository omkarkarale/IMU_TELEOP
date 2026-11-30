"""Teleoperation state machine governing motion readiness and transitions."""

from enum import Enum, auto
from typing import Optional


class TeleopState(Enum):
    DISCONNECTED = auto()
    CONNECTED = auto()
    CALIBRATING = auto()
    READY = auto()
    ENABLED = auto()
    FAULT = auto()
    RECOVERY_REQUIRED = auto()


class TeleopStateMachine:
    def __init__(self):
        self._state = TeleopState.DISCONNECTED
        self._last_fault: Optional[str] = None

    @property
    def state(self) -> TeleopState:
        return self._state

    @property
    def last_fault(self) -> Optional[str]:
        return self._last_fault

    def on_connect(self) -> bool:
        if self._state in (TeleopState.DISCONNECTED, TeleopState.FAULT, TeleopState.RECOVERY_REQUIRED):
            if self._state in (TeleopState.FAULT, TeleopState.RECOVERY_REQUIRED):
                return False
            self._state = TeleopState.CONNECTED
            return True
        return False

    def on_disconnect(self):
        if self._state not in (TeleopState.FAULT, TeleopState.RECOVERY_REQUIRED):
            self._state = TeleopState.DISCONNECTED

    def on_calibration_start(self) -> bool:
        if self._state == TeleopState.CONNECTED:
            self._state = TeleopState.CALIBRATING
            return True
        return False

    def on_calibration_complete(self) -> bool:
        if self._state in (TeleopState.CALIBRATING, TeleopState.CONNECTED):
            self._state = TeleopState.READY
            return True
        return False

    def on_enable(self) -> bool:
        if self._state == TeleopState.READY:
            self._state = TeleopState.ENABLED
            return True
        return False

    def on_disable(self):
        if self._state == TeleopState.ENABLED:
            self._state = TeleopState.READY

    def trigger_fault(self, reason: str):
        self._last_fault = reason
        self._state = TeleopState.FAULT

    def acknowledge_fault(self) -> bool:
        if self._state == TeleopState.FAULT:
            self._state = TeleopState.RECOVERY_REQUIRED
            return True
        return False

    def clear_recovery(self) -> bool:
        if self._state == TeleopState.RECOVERY_REQUIRED:
            self._state = TeleopState.CONNECTED
            self._last_fault = None
            return True
        return False
