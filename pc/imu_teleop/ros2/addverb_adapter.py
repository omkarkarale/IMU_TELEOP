"""Verified Addverb Cartesian Jogging Controller Adapter for ROS 2 Humble."""

import logging
import os
import threading
import time
from typing import List, Optional

logger = logging.getLogger("AddverbCartesianAdapter")

try:
    import rclpy
    from rclpy.node import Node
    from rclpy.qos import QoSProfile, ReliabilityPolicy, HistoryPolicy
    from geometry_msgs.msg import Twist
    from sensor_msgs.msg import JointState
    from controller_manager_msgs.srv import SwitchController
    ROS2_AVAILABLE = True
except ImportError:
    ROS2_AVAILABLE = False


from imu_teleop.control.command_limiter import CartesianTwistCommand
from imu_teleop.ros2.controller_adapter import ControllerAdapter
from imu_teleop.safety.feedback_validator import FeedbackValidator


class AddverbCartesianAdapter(ControllerAdapter):
    TOPIC_COMMAND = "/cartesian_jogging_controller/cartesian_jogging/command"
    CONTROLLER_NAME = "cartesian_jogging_controller"

    def __init__(self, feedback_validator: FeedbackValidator):
        self.validator = feedback_validator
        self._is_ready = False
        self._node: Optional[Node] = None
        self._publisher = None
        self._spin_thread: Optional[threading.Thread] = None
        self._is_running = False

    def start(self) -> bool:
        ros_distro = os.environ.get("ROS_DISTRO", "humble")
        domain_id = os.environ.get("ROS_DOMAIN_ID", "0")
        logger.info(f"Checking ROS 2 Environment: ROS_DISTRO={ros_distro}, ROS_DOMAIN_ID={domain_id}")

        if not ROS2_AVAILABLE:
            logger.error("ROS 2 libraries not found in Python path! Please source /opt/ros/humble/setup.bash")
            return False

        # Explicitly verify rclpy initialization
        if not rclpy.ok():
            logger.info("Initializing rclpy...")
            rclpy.init()

        if not rclpy.ok():
            logger.error("Explicit check failed: rclpy initialization was unsuccessful")
            return False
        logger.info("rclpy initialized and verified successfully.")

        self._node = rclpy.create_node("imu_teleop_cartesian_adapter")

        # Attach to command topic using geometry_msgs/msg/Twist with standard QoSProfile(depth=10)
        qos = QoSProfile(depth=10)
        self._publisher = self._node.create_publisher(Twist, self.TOPIC_COMMAND, qos)

        # Terminal logging confirming publisher match count
        sub_count = self._publisher.get_subscription_count()
        logger.info(f"Publisher attached to '{self.TOPIC_COMMAND}'. Current matched subscribers: {sub_count}")
        if sub_count > 0:
            logger.info(f"Verified: ros2_control active subscriber detected on '{self.TOPIC_COMMAND}' (count={sub_count})")
        else:
            logger.warning(f"Subscriber count is {sub_count} on '{self.TOPIC_COMMAND}'. Controller may still be activating...")

        self._node.create_subscription(
            JointState,
            "/joint_states",
            self._joint_state_cb,
            10
        )

        self._is_running = True
        self._spin_thread = threading.Thread(target=self._spin_worker, daemon=True)
        self._spin_thread.start()

        self._is_ready = self._verify_and_switch_controller()

        # Re-verify publisher match count after controller activation
        post_sub_count = self._publisher.get_subscription_count()
        logger.info(f"Post-activation subscriber match count on '{self.TOPIC_COMMAND}': {post_sub_count} (pub.get_subscription_count() > 0: {post_sub_count > 0})")

        return self._is_ready

    def _spin_worker(self):
        while self._is_running and rclpy.ok() and self._node:
            try:
                rclpy.spin_once(self._node, timeout_sec=0.02)
            except Exception as e:
                logger.error(f"Error in ROS spin loop: {e}")
                break

    def _joint_state_cb(self, msg: JointState):
        self.validator.process_joint_state(
            names=list(msg.name),
            positions=list(msg.position),
            velocities=list(msg.velocity),
            efforts=list(msg.effort)
        )

    def _verify_and_switch_controller(self) -> bool:
        if not self._node:
            return False

        client = self._node.create_client(SwitchController, "/controller_manager/switch_controller")
        if not client.wait_for_service(timeout_sec=2.0):
            logger.warning("/controller_manager/switch_controller not available")
            return False

        req = SwitchController.Request()
        req.activate_controllers = [self.CONTROLLER_NAME]
        req.deactivate_controllers = [
            "joint_jogging_controller",
            "ptp_joint_controller",
            "ptp_tcp_controller"
        ]
        req.strictness = SwitchController.Request.BEST_EFFORT

        future = client.call_async(req)
        start_t = time.monotonic()
        while time.monotonic() - start_t < 2.0:
            if future.done():
                res = future.result()
                if res and res.ok:
                    logger.info("Successfully activated CartesianJoggingController")
                    return True
                else:
                    logger.error("Failed to activate CartesianJoggingController")
                    return False
            time.sleep(0.05)
        return False

    def stop(self):
        self.stop_motion()
        self._is_running = False
        if self._node:
            self._node.destroy_node()
            self._node = None
        self._is_ready = False

    def is_ready(self) -> bool:
        return self._is_ready and self._is_running

    def get_subscription_count(self) -> int:
        if self._publisher:
            return self._publisher.get_subscription_count()
        return 0

    def send_cartesian_command(self, cmd: CartesianTwistCommand) -> bool:
        if not self.is_ready() or not self._publisher:
            return False

        twist = Twist()
        twist.linear.x = float(cmd.vx)
        twist.linear.y = float(cmd.vy)
        twist.linear.z = float(cmd.vz)
        twist.angular.x = float(cmd.wx)
        twist.angular.y = float(cmd.wy)
        twist.angular.z = float(cmd.wz)

        self._publisher.publish(twist)
        return True

    def stop_motion(self) -> bool:
        if self._publisher:
            twist = Twist()
            twist.linear.x = float(0.0)
            twist.linear.y = float(0.0)
            twist.linear.z = float(0.0)
            twist.angular.x = float(0.0)
            twist.angular.y = float(0.0)
            twist.angular.z = float(0.0)
            self._publisher.publish(twist)
            return True
        return False

    def get_joint_positions(self) -> List[float]:
        return list(self.validator.last_positions)

    def get_joint_efforts(self) -> List[float]:
        return list(self.validator.last_efforts)
