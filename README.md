# IMU-Teleop — Android Motion-Based Teleoperation for Addverb Syncro 5 Cobot

## 1. Overview
`IMU-Teleop` provides an intuitive 6-DOF teleoperation interface for the **Addverb Syncro 5 collaborative robot** using an Android smartphone. The smartphone streams orientation and tilt intent over a secure local WebSocket connection to a PC-side gateway, which verifies safety bounds, smooths acceleration, supervises joint limits, and commands the robot via ROS 2 Humble.

---

## 2. Monorepo Architecture

```
imu_teleop/
├── config/                 # YAML configuration (teleop, network, safety, controller mapping)
├── android/                # Native Kotlin + Jetpack Compose Android Application
│   ├── app/src/main/java/com/addverb/teleop/
│   │   ├── MainActivity.kt
│   │   ├── sensors/        # SensorManagerWrapper, SensorCalibration, SensorSample
│   │   ├── control/        # MotionMapper, DeadbandFilter, TeleopStateMachine
│   │   ├── networking/     # TeleopWebSocketClient, TeleopProtocol
│   │   └── ui/             # TeleopScreen, TeleopViewModel
├── pc/                     # Python 3 / ROS 2 Humble PC Gateway & Operator Console
│   ├── imu_teleop/
│   │   ├── config.py
│   │   ├── gateway/        # WebSocketServer (stdlib RFC 6455), ConnectionManager, App GUI
│   │   ├── control/        # CommandLimiter, Filters, MotionMapper, StateMachine
│   │   ├── safety/         # SafetySupervisor, Watchdog, FeedbackValidator, FaultManager
│   │   ├── ros2/           # ControllerAdapter, AddverbCartesianAdapter, MockAdapter
│   │   └── diagnostics/    # EventLogger, HealthMonitor
│   └── tests/              # Comprehensive automated unit & safety tests
├── scripts/                # Launch, inspection, and verification scripts
└── docs/                   # Full system, safety, interface audit, and testing documentation
```

---

## 3. Quick Start

### A. Run in Mock Simulation Mode (No Physical Robot Actuation)
```bash
./scripts/run_mock_mode.sh
```
This launches the PyQt5 Operator Desktop Console with a full simulated robot loop and opens the WebSocket server on `0.0.0.0:8765`.

### B. Run Automated Safety & Unit Tests
```bash
PYTHONPATH=pc python3 -m unittest discover -s pc/tests
```

### C. Live Robot Actuation Mode
1. Ensure the Addverb Syncro 5 base runtime and ROS 2 control nodes are running.
2. Verify controller status:
   ```bash
   ./scripts/inspect_robot_interfaces.sh
   ```
3. Run the PC Gateway:
   ```bash
   ./scripts/run_pc_gateway.sh
   ```

---

## 4. Android Setup & Teleoperation Procedure
1. Open the Android project in Android Studio and deploy to your smartphone.
2. Connect your phone to the same local Wi-Fi / subnet as the PC.
3. Launch the app and tap **Connection** to specify the PC's IP address.
4. Hold the phone in a comfortable neutral pose and press **Calibrate Neutral**.
5. Press and hold the green **Deadman Switch** on screen to stream motion intent.
6. Releasing the deadman switch immediately clamps commanded velocity to zero.

---

## 5. Verified Addverb Controller Interfaces
* **Controller:** `cartesian_jogging_controller` (`addverb_cobot_controllers/CartesianJoggingController`)
* **Topic:** `/cartesian_jogging_controller/cartesian_jogging/command`
* **Message:** `geometry_msgs/msg/Twist`
* **Limits:** Linear velocity $\le 0.20\text{ m/s}$, Angular velocity $\le 0.40\text{ rad/s}$, Acceleration slew-rate capped at $0.40\text{ m/s}^2$.
