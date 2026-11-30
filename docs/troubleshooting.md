# Troubleshooting Guide

## 1. Controller Switch Failed
* **Symptom:** PC Gateway reports `Failed to activate CartesianJoggingController`.
* **Fix:** Verify `/controller_manager/switch_controller` is available by running `./scripts/inspect_robot_interfaces.sh`. Ensure conflicting controllers (`joint_jogging_controller`, `ptp_joint_controller`) are deactivated.

## 2. Robot Tripped with Torque Relative Error
* **Cause:** Sudden acceleration jerk.
* **Fix:** `CommandLimiter` is pre-configured with a smooth acceleration limit ($0.40\text{ m/s}^2$). Ensure live sensitivity limits in `config/teleop.yaml` are not increased beyond safe ratings.
