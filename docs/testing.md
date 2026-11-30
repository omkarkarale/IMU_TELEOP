# Automated Testing & Safety Acceptance Criteria

## 1. Test Suite Coverage
All unit and safety tests are implemented using Python's standard `unittest` framework and run headless without requiring ROS 2 or connected hardware.

Run tests via:
```bash
PYTHONPATH=pc python3 -m unittest discover -s pc/tests
```

## 2. Test Modules
* `test_protocol.py`: Verifies JSON schema validation, protocol version checks, and unit quaternion normalization.
* `test_filters.py`: Validates deadband thresholds, linear rescaling, and low-pass smoothing.
* `test_command_limiter.py`: Confirms velocity saturation clamps and acceleration slew-rate limiting ($0.4\text{ m/s}^2$).
* `test_motion_mapper.py`: Validates tilt joystick mappings, sign conventions, and noise suppression.
* `test_state_machine.py`: Confirms lifecycle transitions (`DISCONNECTED` $\to$ `CONNECTED` $\to$ `READY` $\to$ `ENABLED`) and fault latching.
* `test_watchdog.py`: Validates monotonic timeout expiration and heartbeat feeding.
* `test_feedback_validator.py`: Confirms joint-state freshness checks, 6-DOF name parsing, and soft joint limit violations.
* `test_controller_adapter.py`: Validates `MockAdapter` command recording and halt semantics.
* `test_fault_recovery.py`: Validates operator enable gating and deadman switch release halts.
