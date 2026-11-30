#!/usr/bin/env python3
"""Main entry point for the IMU-Teleop PC Gateway application."""

import argparse
import logging
import sys
from PyQt5.QtWidgets import QApplication

from imu_teleop.config import TeleopConfig
from imu_teleop.gateway.app import TeleopOperatorWindow
from imu_teleop.ros2.mock_adapter import MockAdapter
from imu_teleop.safety.feedback_validator import FeedbackValidator

logging.basicConfig(level=logging.INFO, format="[%(asctime)s] [%(levelname)s] [%(name)s]: %(message)s")
logger = logging.getLogger("IMU-Teleop-Main")


def main():
    parser = argparse.ArgumentParser(description="IMU-Teleop PC Gateway and Operator Console")
    parser.add_argument("--mock", action="store_true", help="Force mock mode without ROS 2 robot actuation")
    parser.add_argument("--config-dir", type=str, default=None, help="Path to config directory")
    args = parser.parse_args()

    config = TeleopConfig(args.config_dir)

    max_torque = float(config.safety.get("safety", {}).get("limits", {}).get("max_torque_nm", 100.0))
    validator = FeedbackValidator(
        joint_limits=config.safety.get("safety", {}).get("limits", {}).get("joint_limits_rad", None),
        max_torque_nm=max_torque
    )

    if args.mock or not config.enable_live_actuation:
        logger.info("Initializing in MOCK SIMULATION mode (Physical robot actuation DISABLED)")
        adapter = MockAdapter()
    else:
        logger.info("Initializing in LIVE ACTUATION mode with Addverb Cartesian Controller")
        from imu_teleop.ros2.addverb_adapter import AddverbCartesianAdapter
        adapter = AddverbCartesianAdapter(validator)

    adapter.start()

    app = QApplication(sys.argv)
    window = TeleopOperatorWindow(adapter, config, validator)
    window.show()

    exit_code = app.exec_()
    adapter.stop()
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
