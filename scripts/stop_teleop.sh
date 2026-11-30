#!/bin/bash
echo "Stopping IMU-Teleop PC processes gracefully..."
pkill -f "imu_teleop/main.py" || true
echo "IMU-Teleop processes stopped."
