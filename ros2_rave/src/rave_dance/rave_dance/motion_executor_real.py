#!/usr/bin/env python3
"""
Motion Executor for Real Piper Robot.
Sends joint positions directly via JointState messages.
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState
from std_msgs.msg import String
import yaml
import time


class MotionExecutorReal(Node):
    def __init__(self):
        super().__init__('motion_executor_real')

        # Parameters
        self.declare_parameter('velocity_scaling', 1.0)
        self.velocity_scaling = self.get_parameter('velocity_scaling').value

        # Publisher to real robot
        self.joint_pub = self.create_publisher(JointState, '/joint_ctrl_single', 10)

        # Subscriber for motion requests
        self.motion_sub = self.create_subscription(
            String, '/motion_request', self.motion_callback, 10)

        # Status publisher
        self.status_pub = self.create_publisher(String, '/motion_status', 10)

        # Joint names (6 DOF arm + gripper)
        self.joint_names = ['joint1', 'joint2', 'joint3', 'joint4', 'joint5', 'joint6', 'gripper']

        self.executing = False

        self.get_logger().info('Motion Executor (Real Robot) initialized')
        self.get_logger().info('Publishing to: /joint_ctrl_single')

    def motion_callback(self, msg):
        """Handle incoming motion request."""
        if self.executing:
            self.get_logger().warn('Already executing motion, ignoring request')
            return

        yaml_path = msg.data
        self.get_logger().info(f'Received motion request: {yaml_path}')

        try:
            self.execute_motion(yaml_path)
        except Exception as e:
            self.get_logger().error(f'Motion execution failed: {e}')
            self.publish_status('error')

    def execute_motion(self, yaml_path: str):
        """Execute motion from YAML file."""
        self.executing = True
        self.publish_status('executing')

        # Load YAML
        with open(yaml_path, 'r') as f:
            motion_data = yaml.safe_load(f)

        waypoints = motion_data.get('waypoints', [])
        if not waypoints:
            self.get_logger().error('No waypoints in motion file')
            self.executing = False
            self.publish_status('error')
            return

        self.get_logger().info(f'Executing {len(waypoints)} waypoints')

        prev_time = 0.0

        for i, wp in enumerate(waypoints):
            positions = wp.get('positions', [])
            wp_time = wp.get('time', 0.0)

            # Ensure 6 joint positions (add gripper position if needed)
            if len(positions) == 6:
                positions = positions + [0.0]  # Add gripper position

            # Create JointState message
            joint_msg = JointState()
            joint_msg.header.stamp = self.get_clock().now().to_msg()
            joint_msg.name = self.joint_names
            joint_msg.position = positions
            joint_msg.velocity = [50.0] * 7  # Speed percentage (last one is velocity factor)
            joint_msg.effort = [1.0] * 7  # Gripper effort

            # Publish command
            self.joint_pub.publish(joint_msg)
            self.get_logger().info(f'Waypoint {i+1}/{len(waypoints)}: {positions[:6]}')

            # Wait for time delta (scaled)
            wait_time = (wp_time - prev_time) / self.velocity_scaling
            if wait_time > 0:
                time.sleep(wait_time)
            prev_time = wp_time

        self.get_logger().info('Motion completed')
        self.executing = False
        self.publish_status('completed')

    def publish_status(self, status: str):
        """Publish motion status."""
        msg = String()
        msg.data = status
        self.status_pub.publish(msg)


def main(args=None):
    rclpy.init(args=args)
    node = MotionExecutorReal()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
