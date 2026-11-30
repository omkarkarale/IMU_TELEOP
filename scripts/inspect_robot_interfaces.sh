#!/bin/bash
set -e

echo "======================================================="
echo "   Addverb Syncro 5 Controller Interface Inspection"
echo "======================================================="

source /opt/ros/humble/setup.bash
if [ -f /home/mbftlcobot/cobot_ros2ws/install/setup.bash ]; then
    source /home/mbftlcobot/cobot_ros2ws/install/setup.bash
fi

echo -e "\n[1] Active Nodes:"
ros2 node list 2>&1 || true

echo -e "\n[2] Active Topics with Types:"
ros2 topic list -t 2>&1 || true

echo -e "\n[3] Controller Manager States:"
ros2 control list_controllers 2>&1 || true

echo -e "\n[4] Available Hardware Interfaces:"
ros2 control list_hardware_interfaces 2>&1 || true

echo -e "\n======================================================="
