#!/bin/bash
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# Source ROS 2 Humble and Addverb workspace
source /opt/ros/humble/setup.bash
if [ -f /home/mbftlcobot/cobot_ros2ws/install/setup.bash ]; then
    source /home/mbftlcobot/cobot_ros2ws/install/setup.bash
fi

export PYTHONPATH="$DIR/pc:$PYTHONPATH"
export TELEOP_ENABLE_LIVE_ACTUATION=true

echo "======================================================="
echo "   STARTING LIVE ROBOT TELEOPERATION (Syncro 5)"
echo "======================================================="
echo "WARNING: Physical actuation is ENABLED."
echo "- Ensure the robot workspace is clear."
echo "- Keep hands ready on physical emergency stop."
echo "- Motion only executes when Operator clicks ENABLE in GUI"
echo "  AND holds the phone Deadman button simultaneously."
echo "======================================================="

python3 "$DIR/pc/imu_teleop/main.py"
