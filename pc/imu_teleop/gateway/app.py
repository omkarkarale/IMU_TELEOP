"""PyQt5 Operator Desktop Interface for IMU-Teleop.

Displays connection status, motion intent, robot feedback, and provides safety controls.
"""

from collections import deque
import os
from pathlib import Path
import socket
import sys
import threading
import time
from typing import Optional

from PyQt5 import QtCore, QtGui, QtWidgets
from PyQt5.QtCore import QTimer, Qt
from PyQt5.QtWidgets import (
    QApplication, QCheckBox, QFrame, QGridLayout, QGroupBox,
    QHBoxLayout, QLabel, QMainWindow, QPushButton, QTextEdit,
    QVBoxLayout, QWidget
)

from imu_teleop.control.command_limiter import CartesianTwistCommand, CommandLimiter
from imu_teleop.control.motion_mapper import MotionMapper
from imu_teleop.control.teleop_state_machine import TeleopState, TeleopStateMachine
from imu_teleop.gateway.connection_manager import ConnectionManager
from imu_teleop.gateway.protocol import TeleopInputMessage, TeleopProtocol
from imu_teleop.gateway.websocket_server import WebSocketServer
from imu_teleop.ros2.controller_adapter import ControllerAdapter
from imu_teleop.ros2.mock_adapter import MockAdapter
from imu_teleop.safety.fault_manager import FaultManager
from imu_teleop.safety.feedback_validator import FeedbackValidator
from imu_teleop.safety.safety_supervisor import SafetySupervisor


class TeleopOperatorWindow(QMainWindow):
    def __init__(self, adapter: ControllerAdapter, config_obj, feedback_validator: FeedbackValidator):
        super().__init__()
        self.adapter = adapter
        self.config = config_obj
        self.feedback_validator = feedback_validator

        self.state_machine = TeleopStateMachine()
        self.conn_mgr = ConnectionManager(max_input_age_sec=self.config.teleop.get("teleop", {}).get("max_input_age_sec", 0.20))
        self.fault_mgr = FaultManager()
        self.supervisor = SafetySupervisor(
            state_machine=self.state_machine,
            conn_manager=self.conn_mgr,
            feedback_validator=self.feedback_validator,
            fault_manager=self.fault_mgr,
            enable_live_actuation=self.config.enable_live_actuation
        )
        self.supervisor.set_controller_ready(self.adapter.is_ready())

        t_cfg = self.config.teleop.get("teleop", {})
        deadband_cfg = t_cfg.get("deadband", {})
        filter_cfg = t_cfg.get("filter", {})
        slew_lin = float(filter_cfg.get("slew_rate_linear_m_s2", 0.40))
        slew_ang = float(filter_cfg.get("slew_rate_angular_rad_s2", 0.80))

        self.motion_mapper = MotionMapper(
            linear_max_m_s=self.config.linear_max,
            angular_max_rad_s=self.config.angular_max,
            deadband_linear=float(deadband_cfg.get("linear_norm", 0.05)),
            deadband_angular=float(deadband_cfg.get("rotation_rad", 0.08)),
        )
        self.command_limiter = CommandLimiter(
            max_linear_vel=self.config.linear_max,
            max_angular_vel=self.config.angular_max,
            max_linear_accel=slew_lin,
            max_angular_accel=slew_ang,
            ramp_per_sec=max(0.60, slew_lin),
        )

        self.KEY_HOLD_TIMEOUT = 0.15  # 150 ms stale packet timeout
        self.RAMP_PER_SEC = max(0.60, slew_lin)

        self.latest_input_msg: Optional[TeleopInputMessage] = None
        self.latched_twist = CartesianTwistCommand()
        self.last_msg_received_time: float = 0.0
        self._msg_queue = deque(maxlen=128)
        self._queue_lock = threading.Lock()

        net_cfg = self.config.network.get("network", {})
        req_auth = net_cfg.get("require_auth", False)
        auth_tok = self.config.auth_token if req_auth else ""
        self.inactivity_timeout_sec = float(net_cfg.get("client_inactivity_sec", 2.0))

        repo_root = Path(self.config.config_dir).resolve().parent
        cert_path = repo_root / "certs" / "cert.pem"
        key_path = repo_root / "certs" / "key.pem"
        web_root = repo_root / "web_client"
        disable_ssl = os.environ.get("TELEOP_DISABLE_SSL", "").lower() in ("1", "true", "yes")
        ssl_cert = str(cert_path) if (not disable_ssl and cert_path.is_file() and key_path.is_file()) else ""
        ssl_key = str(key_path) if ssl_cert else ""

        self.ws_server = WebSocketServer(
            host=self.config.bind_address,
            port=self.config.port,
            on_message_callback=self._on_ws_message,
            auth_token=auth_tok,
            ssl_cert=ssl_cert,
            ssl_key=ssl_key,
            web_root=str(web_root) if web_root.is_dir() else "",
        )

        self._init_ui()

        self.loop_timer = QTimer(self)
        self.loop_timer.timeout.connect(self._control_loop)
        self.loop_timer.start(20)

        self.ws_server.start()
        scheme = "https" if self.ws_server.is_tls_enabled else "http"
        for ip in self._get_local_ips():
            self._log(f"Phone Web UI: {scheme}://{ip}:{self.config.port}")

    def _init_ui(self):
        self.setWindowTitle("Addverb Syncro 5 — IMU-Teleop Operator Console")
        self.resize(1000, 700)
        self.setStyleSheet("""
            QMainWindow { background-color: #1e1e24; color: #ffffff; }
            QLabel { color: #e0e0e0; font-size: 13px; }
            QGroupBox { border: 1px solid #444; border-radius: 6px; margin-top: 10px; font-weight: bold; color: #64b5f6; }
            QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px; }
            QPushButton { background-color: #2b2b36; border: 1px solid #555; border-radius: 4px; padding: 6px 12px; color: #fff; font-weight: bold; }
            QPushButton:hover { background-color: #3d3d4d; }
            QPushButton:pressed { background-color: #1a1a24; }
        """)

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)

        header = QHBoxLayout()
        self.lbl_state = QLabel("STATE: DISCONNECTED")
        self.lbl_state.setStyleSheet("font-size: 16px; font-weight: bold; color: #ffb74d;")
        self.lbl_mode = QLabel(f"MODE: {'LIVE ACTUATION' if self.config.enable_live_actuation else 'MOCK SIMULATION'}")
        self.lbl_mode.setStyleSheet("font-size: 14px; font-weight: bold; color: #81c784;" if not self.config.enable_live_actuation else "color: #e57373;")
        header.addWidget(self.lbl_state)
        header.addStretch()
        header.addWidget(self.lbl_mode)
        main_layout.addLayout(header)

        grid = QGridLayout()

        box_conn = QGroupBox("Network & Connection")
        v_conn = QVBoxLayout(box_conn)
        self.lbl_client = QLabel("Client: None")
        self.lbl_seq = QLabel("Sequence: 0")
        self.lbl_latency = QLabel("Input Age: 0.0 ms")
        self.lbl_deadman = QLabel("Deadman Switch: RELEASED")
        self.lbl_deadman.setStyleSheet("color: #e57373; font-weight: bold;")
        v_conn.addWidget(self.lbl_client)
        v_conn.addWidget(self.lbl_seq)
        v_conn.addWidget(self.lbl_latency)
        v_conn.addWidget(self.lbl_deadman)
        grid.addWidget(box_conn, 0, 0)

        box_teleop = QGroupBox("Teleoperation Intent")
        v_teleop = QVBoxLayout(box_teleop)
        self.lbl_profile = QLabel("Profile: Tilt Joystick")
        self.lbl_cmd_linear = QLabel("Comm. Linear: [vx=0.00, vy=0.00, vz=0.00] m/s")
        self.lbl_cmd_angular = QLabel("Comm. Angular: [wx=0.00, wy=0.00, wz=0.00] rad/s")
        v_teleop.addWidget(self.lbl_profile)
        v_teleop.addWidget(self.lbl_cmd_linear)
        v_teleop.addWidget(self.lbl_cmd_angular)
        grid.addWidget(box_teleop, 0, 1)

        box_robot = QGroupBox("Syncro 5 Robot State")
        v_robot = QVBoxLayout(box_robot)
        self.lbl_joints = QLabel("Joint Positions: [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]")
        self.lbl_efforts = QLabel("Joint Torques: [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]")
        self.lbl_feedback_fresh = QLabel("Feedback Freshness: STALE")
        v_robot.addWidget(self.lbl_joints)
        v_robot.addWidget(self.lbl_efforts)
        v_robot.addWidget(self.lbl_feedback_fresh)
        grid.addWidget(box_robot, 1, 0)

        box_ctrl = QGroupBox("Operator Controls")
        v_ctrl = QVBoxLayout(box_ctrl)
        self.btn_enable = QPushButton("ENABLE MOTION")
        self.btn_enable.setCheckable(True)
        self.btn_enable.clicked.connect(self._toggle_enable)
        self.btn_stop = QPushButton("SOFTWARE STOP (ZERO VELOCITY)")
        self.btn_stop.setStyleSheet("background-color: #c62828; color: #fff;")
        self.btn_stop.clicked.connect(self._software_stop)
        self.btn_ack = QPushButton("ACKNOWLEDGE FAULT")
        self.btn_ack.clicked.connect(self._ack_fault)
        v_ctrl.addWidget(self.btn_enable)
        v_ctrl.addWidget(self.btn_stop)
        v_ctrl.addWidget(self.btn_ack)
        grid.addWidget(box_ctrl, 1, 1)

        main_layout.addLayout(grid)

        self.txt_log = QTextEdit()
        self.txt_log.setReadOnly(True)
        self.txt_log.setMaximumHeight(150)
        self.txt_log.setStyleSheet("background-color: #121217; color: #aaa; font-family: monospace;")
        main_layout.addWidget(QLabel("Event & Diagnostics Log:"))
        main_layout.addWidget(self.txt_log)

    @staticmethod
    def _get_local_ips():
        ips = []
        try:
            import subprocess
            out = subprocess.check_output(["hostname", "-I"], text=True, timeout=1.0)
            for tok in out.split():
                if "." in tok and not tok.startswith("127.") and not tok.startswith("172.17."):
                    ips.append(tok)
        except Exception:
            pass
        if not ips:
            try:
                with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                    s.connect(("8.8.8.8", 80))
                    ips.append(s.getsockname()[0])
            except Exception:
                ips.append("127.0.0.1")
        return ips

    def _on_ws_message(self, text: str):
        try:
            msg = TeleopProtocol.parse_message(text)
            with self._queue_lock:
                self._msg_queue.append((msg, None))
        except Exception as e:
            with self._queue_lock:
                self._msg_queue.append((None, str(e)))

    def _drain_ws_queue(self):
        with self._queue_lock:
            items = list(self._msg_queue)
            self._msg_queue.clear()

        for msg, err in items:
            if err is not None:
                self._log(f"Protocol rejection: {err}")
                continue

            if not self.conn_mgr.is_connected or self.conn_mgr.active_session_id != msg.session_id:
                self.conn_mgr.register_client("PhoneClient", msg.session_id)
                self.state_machine.on_connect()
                self.lbl_client.setText(f"Client: {msg.session_id}")
                self._log(f"Phone client connected: {msg.session_id[:12]}...")

            if self.conn_mgr.validate_message(msg):
                self.latest_input_msg = msg
                self.last_msg_received_time = time.monotonic()
                if msg.calibrated and self.state_machine.state == TeleopState.CONNECTED:
                    self.state_machine.on_calibration_complete()
                    if self.supervisor.operator_enabled:
                        self.state_machine.on_enable()
                    self._log("Phone calibration confirmed (READY).")
                self.supervisor.feed_input_watchdog()

                if msg.deadman and msg.calibrated:
                    self.latched_twist = self.motion_mapper.map_input(msg)
                else:
                    self.latched_twist = CartesianTwistCommand()

    def _control_loop(self):
        self._drain_ws_queue()

        if (
            self.conn_mgr.is_connected
            and (time.monotonic() - self.conn_mgr.last_message_monotonic_time) > self.inactivity_timeout_sec
        ):
            self.latched_twist = CartesianTwistCommand()
            self.latest_input_msg = None
            self.conn_mgr.disconnect_client()
            self.state_machine.on_disconnect()
            self.lbl_client.setText("Client: None")
            self.lbl_deadman.setText("Deadman Switch: RELEASED")
            self.lbl_deadman.setStyleSheet("color: #e57373; font-weight: bold;")
            self._log("Phone client timed out / disconnected.")

        joints = self.adapter.get_joint_positions()
        efforts = self.adapter.get_joint_efforts()
        self.lbl_joints.setText(f"Joints (rad): [{', '.join(f'{x:.2f}' for x in joints)}]")
        self.lbl_efforts.setText(f"Torques (Nm): [{', '.join(f'{x:.2f}' for x in efforts)}]")

        is_fresh = self.feedback_validator.is_fresh()
        self.lbl_feedback_fresh.setText(f"Feedback Freshness: {'FRESH' if is_fresh else 'STALE'}")
        self.lbl_feedback_fresh.setStyleSheet("color: #81c784;" if is_fresh else "color: #e57373;")

        self.supervisor.set_controller_ready(self.adapter.is_ready())

        can_move, reason = self.supervisor.can_dispatch_motion(self.latest_input_msg)

        if can_move and self.latest_input_msg:
            # Valid motion command dispatch using latching velocity buffer (bridges tiny 15-20ms frame gaps)
            safe_twist = self.command_limiter.apply_slew_rate(self.latched_twist)
            self.adapter.send_cartesian_command(safe_twist)
            self.lbl_cmd_linear.setText(f"Comm. Linear: [vx={safe_twist.vx:.2f}, vy={safe_twist.vy:.2f}, vz={safe_twist.vz:.2f}] m/s")
            self.lbl_cmd_angular.setText(f"Comm. Angular: [wx={safe_twist.wx:.2f}, wy={safe_twist.wy:.2f}, wz={safe_twist.wz:.2f}] rad/s")
        else:
            # Smooth velocity decay down to zero at RAMP_PER_SEC = 0.6 m/s^2 instead of step-clearing
            safe_twist = self.command_limiter.slew_to_zero()
            if safe_twist.is_zero():
                self.adapter.stop_motion()
                self.lbl_cmd_linear.setText("Comm. Linear: [vx=0.00, vy=0.00, vz=0.00] m/s (STOPPED)")
                self.lbl_cmd_angular.setText("Comm. Angular: [wx=0.00, wy=0.00, wz=0.00] rad/s (STOPPED)")
            else:
                self.adapter.send_cartesian_command(safe_twist)
                self.lbl_cmd_linear.setText(f"Comm. Linear: [vx={safe_twist.vx:.2f}, vy={safe_twist.vy:.2f}, vz={safe_twist.vz:.2f}] m/s (DECAYING)")
                self.lbl_cmd_angular.setText(f"Comm. Angular: [wx={safe_twist.wx:.2f}, wy={safe_twist.wy:.2f}, wz={safe_twist.wz:.2f}] rad/s (DECAYING)")

        self.lbl_state.setText(f"STATE: {self.state_machine.state.name}")
        if self.latest_input_msg:
            age_ms = (time.monotonic() - self.latest_input_msg.received_time_sec) * 1000.0
            self.lbl_latency.setText(f"Input Age: {age_ms:.1f} ms")
            self.lbl_seq.setText(f"Sequence: {self.latest_input_msg.sequence}")
            if self.latest_input_msg.deadman:
                self.lbl_deadman.setText("Deadman Switch: ACTIVE (HELD)")
                self.lbl_deadman.setStyleSheet("color: #81c784; font-weight: bold;")
            else:
                self.lbl_deadman.setText("Deadman Switch: RELEASED")
                self.lbl_deadman.setStyleSheet("color: #e57373; font-weight: bold;")

        if self.fault_mgr.has_active_fault():
            self.lbl_state.setStyleSheet("font-size: 16px; font-weight: bold; color: #f44336;")
            self.lbl_state.setText(f"FAULT: {self.fault_mgr.get_active_fault().fault_code}")
        else:
            state_color = "#81c784" if self.state_machine.state == TeleopState.ENABLED else "#ffb74d"
            self.lbl_state.setStyleSheet(f"font-size: 16px; font-weight: bold; color: {state_color};")

    def _toggle_enable(self):
        enabled = self.btn_enable.isChecked()
        self.btn_enable.setText("DISABLE MOTION" if enabled else "ENABLE MOTION")
        self.btn_enable.setStyleSheet("background-color: #2e7d32;" if enabled else "background-color: #2b2b36;")
        self.supervisor.set_operator_enable(enabled)
        self._log(f"Operator motion enable set to: {enabled}")

    def _software_stop(self):
        self.btn_enable.setChecked(False)
        self._toggle_enable()
        self.adapter.stop_motion()
        self._log("Software STOP triggered by operator.")

    def _ack_fault(self):
        if self.fault_mgr.acknowledge_and_clear():
            self.state_machine.acknowledge_fault()
            self.state_machine.clear_recovery()
            self._log("Fault acknowledged and cleared.")

    def _log(self, text: str):
        t_str = time.strftime("%H:%M:%S")
        self.txt_log.append(f"[{t_str}] {text}")

    def closeEvent(self, event):
        self.loop_timer.stop()
        self.ws_server.stop()
        self.adapter.stop()
        event.accept()
