#!/bin/bash
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="$DIR/pc:$PYTHONPATH"
export TELEOP_ENABLE_LIVE_ACTUATION=false

echo "Starting IMU-Teleop in MOCK SIMULATION mode..."
python3 "$DIR/pc/imu_teleop/main.py" --mock
