"""Configuration loader and schema validator for IMU-Teleop."""

import os
from pathlib import Path
from typing import Any, Dict, List, Tuple
import yaml


class ConfigError(Exception):
    """Raised when configuration file is missing or invalid."""
    pass


class TeleopConfig:
    def __init__(self, config_dir: str = None):
        if config_dir is None:
            base_path = Path(__file__).resolve().parent.parent.parent
            config_dir = str(base_path / "config")
        self.config_dir = Path(config_dir)

        self.teleop = self._load_yaml("teleop.yaml")
        self.network = self._load_yaml("network.yaml")
        self.safety = self._load_yaml("safety.yaml")
        self.controller = self._load_yaml("controller_mapping.yaml")

        self._validate()

    def _load_yaml(self, filename: str) -> Dict[str, Any]:
        file_path = self.config_dir / filename
        if not file_path.exists():
            raise ConfigError(f"Missing required configuration file: {file_path}")
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f)
                return data or {}
        except Exception as e:
            raise ConfigError(f"Failed to parse {file_path}: {e}")

    def _validate(self):
        t = self.teleop.get("teleop", {})
        if "active_profile" not in t:
            raise ConfigError("teleop.active_profile missing")
        if t["active_profile"] not in ["tilt_joystick", "relative_orientation"]:
            raise ConfigError(f"Unsupported teleop profile: {t['active_profile']}")

        net = self.network.get("network", {})
        if "port" not in net or not (1024 <= net["port"] <= 65535):
            raise ConfigError("Invalid network port")

        s = self.safety.get("safety", {})
        j_limits = s.get("limits", {}).get("joint_limits_rad", [])
        if len(j_limits) != 6:
            raise ConfigError("Expected 6 joint limit pairs in safety.limits.joint_limits_rad")
        for low, high in j_limits:
            if low >= high:
                raise ConfigError(f"Invalid joint range: lower {low} >= upper {high}")

    @property
    def bind_address(self) -> str:
        return os.environ.get("TELEOP_BIND_ADDRESS", self.network.get("network", {}).get("bind_address", "0.0.0.0"))

    @property
    def port(self) -> int:
        return int(os.environ.get("TELEOP_PORT", self.network.get("network", {}).get("port", 8765)))

    @property
    def auth_token(self) -> str:
        return os.environ.get("TELEOP_AUTH_TOKEN", self.network.get("network", {}).get("auth_token", "addverb_teleop_secure_key"))

    @property
    def enable_live_actuation(self) -> bool:
        env_val = os.environ.get("TELEOP_ENABLE_LIVE_ACTUATION")
        if env_val is not None:
            return env_val.lower() in ("true", "1", "yes")
        return bool(self.safety.get("safety", {}).get("enable_live_actuation", False))

    @property
    def linear_max(self) -> float:
        return float(self.teleop.get("teleop", {}).get("sensitivity", {}).get("linear_max_m_s", 0.20))

    @property
    def angular_max(self) -> float:
        return float(self.teleop.get("teleop", {}).get("sensitivity", {}).get("angular_max_rad_s", 0.40))
