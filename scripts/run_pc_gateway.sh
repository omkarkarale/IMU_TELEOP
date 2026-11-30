#!/bin/bash
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source /opt/ros/humble/setup.bash
if [ -f /home/mbftlcobot/cobot_ros2ws/install/setup.bash ]; then
    source /home/mbftlcobot/cobot_ros2ws/install/setup.bash
fi

export PYTHONPATH="$DIR/pc:$PYTHONPATH"

echo "Starting IMU-Teleop PC Gateway & Operator Console..."
python3 "$DIR/pc/imu_teleop/main.py" "$@"
