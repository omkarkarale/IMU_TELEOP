"""Protocol definition, schema validator, and serialization for Android-to-PC teleop."""

import json
import math
import time
from dataclasses import dataclass
from typing import Optional


@dataclass
class Quaternion:
    qx: float = 0.0
    qy: float = 0.0
    qz: float = 0.0
    qw: float = 1.0

    def is_valid(self) -> bool:
        norm_sq = self.qx * self.qx + self.qy * self.qy + self.qz * self.qz + self.qw * self.qw
        return not (math.isnan(norm_sq) or math.isinf(norm_sq)) and 0.5 < norm_sq < 1.5

    def normalized(self) -> "Quaternion":
        norm = math.sqrt(self.qx * self.qx + self.qy * self.qy + self.qz * self.qz + self.qw * self.qw)
        if norm < 1e-9:
            return Quaternion(0.0, 0.0, 0.0, 1.0)
        return Quaternion(self.qx / norm, self.qy / norm, self.qz / norm, self.qw / norm)


@dataclass
class Vector3:
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0

    def is_finite(self) -> bool:
        return not (math.isnan(self.x) or math.isnan(self.y) or math.isnan(self.z) or
                    math.isinf(self.x) or math.isinf(self.y) or math.isinf(self.z))


@dataclass
class TeleopInputMessage:
    protocol_version: int
    msg_type: str
    session_id: str
    sequence: int
    timestamp_monotonic_ns: int
    deadman: bool
    calibrated: bool
    profile: str
    orientation: Quaternion
    angular_velocity: Vector3
    normalized_linear: Vector3
    normalized_angular: Vector3
    received_time_sec: float = 0.0


class ProtocolValidationError(Exception):
    pass


class TeleopProtocol:
    CURRENT_VERSION = 1

    @classmethod
    def parse_message(cls, raw_data: str) -> TeleopInputMessage:
        try:
            data = json.loads(raw_data)
        except json.JSONDecodeError as e:
            raise ProtocolValidationError(f"Invalid JSON payload: {e}")

        if not isinstance(data, dict):
            raise ProtocolValidationError("Payload must be a JSON object")

        version = data.get("protocol_version")
        if version != cls.CURRENT_VERSION:
            raise ProtocolValidationError(f"Unsupported protocol version: {version}")

        msg_type = data.get("type")
        if msg_type != "teleop_input":
            raise ProtocolValidationError(f"Unknown message type: {msg_type}")

        session_id = data.get("session_id")
        if not session_id or not isinstance(session_id, str):
            raise ProtocolValidationError("Missing or invalid session_id")

        sequence = data.get("sequence")
        if not isinstance(sequence, int) or sequence < 0:
            raise ProtocolValidationError("Missing or invalid sequence number")

        ts_ns = data.get("timestamp_monotonic_ns")
        if not isinstance(ts_ns, int) or ts_ns <= 0:
            raise ProtocolValidationError("Invalid timestamp_monotonic_ns")

        deadman = bool(data.get("deadman", False))
        calibrated = bool(data.get("calibrated", False))
        profile = data.get("profile", "tilt_joystick")

        ori_raw = data.get("orientation", {})
        ori = Quaternion(
            qx=float(ori_raw.get("qx", 0.0)),
            qy=float(ori_raw.get("qy", 0.0)),
            qz=float(ori_raw.get("qz", 0.0)),
            qw=float(ori_raw.get("qw", 1.0))
        )
        if not ori.is_valid():
            raise ProtocolValidationError("Orientation quaternion invalid or non-normalized")

        ang_raw = data.get("angular_velocity", {})
        ang_vel = Vector3(
            x=float(ang_raw.get("x", 0.0)),
            y=float(ang_raw.get("y", 0.0)),
            z=float(ang_raw.get("z", 0.0))
        )
        if not ang_vel.is_finite():
            raise ProtocolValidationError("Angular velocity contains NaN or Inf")

        norm_lin_raw = data.get("normalized_linear", {})
        norm_lin = Vector3(
            x=max(-1.0, min(1.0, float(norm_lin_raw.get("x", 0.0)))),
            y=max(-1.0, min(1.0, float(norm_lin_raw.get("y", 0.0)))),
            z=max(-1.0, min(1.0, float(norm_lin_raw.get("z", 0.0))))
        )

        norm_ang_raw = data.get("normalized_angular", {})
        norm_ang = Vector3(
            x=max(-1.0, min(1.0, float(norm_ang_raw.get("x", 0.0)))),
            y=max(-1.0, min(1.0, float(norm_ang_raw.get("y", 0.0)))),
            z=max(-1.0, min(1.0, float(norm_ang_raw.get("z", 0.0))))
        )

        return TeleopInputMessage(
            protocol_version=version,
            msg_type=msg_type,
            session_id=session_id,
            sequence=sequence,
            timestamp_monotonic_ns=ts_ns,
            deadman=deadman,
            calibrated=calibrated,
            profile=profile,
            orientation=ori.normalized(),
            angular_velocity=ang_vel,
            normalized_linear=norm_lin,
            normalized_angular=norm_ang,
            received_time_sec=time.monotonic()
        )
