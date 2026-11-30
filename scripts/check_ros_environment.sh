#!/bin/bash
set -e

echo "=== Checking ROS 2 Environment ==="
echo "ROS_DISTRO: $ROS_DISTRO"
echo "Python Version: $(python3 --version)"

if [ -z "$ROS_DISTRO" ]; then
    echo "ERROR: ROS 2 Humble environment not sourced! Run 'source /opt/ros/humble/setup.bash'"
    exit 1
fi

echo "Checking Addverb workspace packages..."
source /opt/ros/humble/setup.bash
if [ -f /home/mbftlcobot/cobot_ros2ws/install/setup.bash ]; then
    source /home/mbftlcobot/cobot_ros2ws/install/setup.bash
fi

ros2 pkg list | grep addverb || echo "Warning: No addverb packages found in active overlay."
echo "Environment check PASSED."
