"""Deadband and low-pass filtering."""

class DeadbandFilter:
    def __init__(self, deadband: float):
        self.deadband = max(0.0, deadband)

    def apply(self, value: float) -> float:
        if abs(value) <= self.deadband:
            return 0.0
        sign = 1.0 if value > 0 else -1.0
        remaining = abs(value) - self.deadband
        scale = 1.0 / (1.0 - self.deadband) if self.deadband < 1.0 else 1.0
        return sign * min(1.0, remaining * scale)


class LowPassFilter:
    def __init__(self, alpha: float, initial_value: float = 0.0):
        self.alpha = min(1.0, max(0.0, alpha))
        self.state = initial_value

    def update(self, new_value: float) -> float:
        self.state = self.alpha * new_value + (1.0 - self.alpha) * self.state
        return self.state

    def reset(self, value: float = 0.0):
        self.state = value
