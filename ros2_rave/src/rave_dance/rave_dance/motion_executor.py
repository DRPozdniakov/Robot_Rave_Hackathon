#!/usr/bin/env python3
"""
Motion Executor Node for AgileX Piper Robot.

Converts YAML waypoint files to JointTrajectory commands and executes them
via the FollowJointTrajectory action interface.
"""

import yaml
import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.duration import Duration

from std_msgs.msg import String
from sensor_msgs.msg import JointState
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint
from control_msgs.action import FollowJointTrajectory

from rave_dance.safety_limits import SafetyChecker, PIPER_HOME_POSITION


class MotionExecutor(Node):
    """Executes dance motions by converting YAML to joint trajectories."""

    # Piper 6-DOF joint names
    PIPER_JOINT_NAMES = ['joint1', 'joint2', 'joint3', 'joint4', 'joint5', 'joint6']

    def __init__(self):
        super().__init__('motion_executor')

        # Parameters
        self.declare_parameter('controller_name', '/joint_trajectory_controller')
        self.declare_parameter('joint_names', self.PIPER_JOINT_NAMES)
        self.declare_parameter('velocity_scaling', 1.0)
        self.declare_parameter('enable_safety_checks', True)
        self.declare_parameter('clamp_to_limits', True)
        self.declare_parameter('joint_states_topic', '/joint_states')

        self.controller_name = self.get_parameter('controller_name').get_parameter_value().string_value
        self.joint_names = list(self.get_parameter('joint_names').get_parameter_value().string_array_value)
        self.velocity_scaling = self.get_parameter('velocity_scaling').get_parameter_value().double_value
        self.enable_safety_checks = self.get_parameter('enable_safety_checks').get_parameter_value().bool_value
        self.clamp_to_limits = self.get_parameter('clamp_to_limits').get_parameter_value().bool_value
        joint_states_topic = self.get_parameter('joint_states_topic').get_parameter_value().string_value

        # Safety checker
        self.safety_checker = SafetyChecker()

        self.callback_group = ReentrantCallbackGroup()

        # State
        self.current_joint_state = None
        self.is_executing = False
        self.cancel_requested = False
        self.current_goal_handle = None

        # Action client for trajectory execution
        action_name = f'{self.controller_name}/follow_joint_trajectory'
        self.trajectory_client = ActionClient(
            self,
            FollowJointTrajectory,
            action_name,
            callback_group=self.callback_group
        )

        # Subscribers
        self.motion_request_sub = self.create_subscription(
            String,
            '/motion_request',
            self.motion_request_callback,
            10,
            callback_group=self.callback_group
        )

        self.joint_state_sub = self.create_subscription(
            JointState,
            joint_states_topic,
            self.joint_state_callback,
            10
        )

        # Publishers
        self.status_pub = self.create_publisher(String, '/motion_status', 10)

        self.get_logger().info(f'Motion Executor initialized')
        self.get_logger().info(f'Action server: {action_name}')
        self.get_logger().info(f'Joint names: {self.joint_names}')
        self.get_logger().info(f'Joint states topic: {joint_states_topic}')

        self._publish_status('ready')

    def joint_state_callback(self, msg: JointState):
        """Store current joint state for safety checks."""
        self.current_joint_state = msg

    def motion_request_callback(self, msg: String):
        """Handle incoming motion requests."""
        request = msg.data.strip()

        if request == 'STOP':
            self._cancel_execution()
            return

        # Treat request as YAML file path
        self.get_logger().info(f'Received motion request: {request}')
        self._execute_motion_file(request)

    def _execute_motion_file(self, yaml_path: str):
        """Load and execute a motion YAML file."""
        if self.is_executing:
            self.get_logger().warn('Already executing a motion, cancelling current')
            self._cancel_execution()

        # Load YAML file
        try:
            motion_data = self._load_yaml(yaml_path)
        except Exception as e:
            self.get_logger().error(f'Failed to load motion file: {e}')
            self._publish_status(f'error: failed to load motion file')
            return

        # Validate motion data
        if not self._validate_motion_data(motion_data):
            self._publish_status('error: invalid motion data')
            return

        # Convert to trajectory and execute
        trajectory = self._create_trajectory(motion_data)
        if trajectory is None:
            self._publish_status('error: failed to create trajectory')
            return

        self._execute_trajectory(trajectory)

    def _load_yaml(self, yaml_path: str) -> dict:
        """Load motion data from YAML file."""
        with open(yaml_path, 'r') as f:
            return yaml.safe_load(f)

    def _validate_motion_data(self, data: dict) -> bool:
        """Validate motion data structure and safety limits."""
        if not isinstance(data, dict):
            self.get_logger().error('Motion data must be a dictionary')
            return False

        if 'waypoints' not in data:
            self.get_logger().error('Motion data must contain "waypoints"')
            return False

        waypoints = data['waypoints']
        if not isinstance(waypoints, list) or len(waypoints) == 0:
            self.get_logger().error('Waypoints must be a non-empty list')
            return False

        joint_names = data.get('joint_names', self.joint_names)
        num_joints = len(joint_names)

        for i, wp in enumerate(waypoints):
            if 'positions' not in wp:
                self.get_logger().error(f'Waypoint {i} missing "positions"')
                return False
            if len(wp['positions']) != num_joints:
                self.get_logger().error(
                    f'Waypoint {i} has {len(wp["positions"])} positions, '
                    f'expected {num_joints}'
                )
                return False

            # Safety position limit check
            if self.enable_safety_checks:
                is_valid, error_msg = self.safety_checker.check_position_limits(
                    joint_names, wp['positions']
                )
                if not is_valid:
                    if self.clamp_to_limits:
                        self.get_logger().warn(f'Waypoint {i}: {error_msg} - will be clamped')
                    else:
                        self.get_logger().error(f'Waypoint {i}: {error_msg}')
                        return False

        # Check trajectory timing for velocity limits
        if self.enable_safety_checks:
            is_valid, warnings = self.safety_checker.validate_trajectory_timing(
                joint_names, waypoints
            )
            for warning in warnings:
                self.get_logger().warn(f'Velocity warning: {warning}')

        return True

    def _create_trajectory(self, motion_data: dict) -> JointTrajectory:
        """Create JointTrajectory message from motion data."""
        trajectory = JointTrajectory()

        # Use joint names from YAML or default
        trajectory.joint_names = motion_data.get('joint_names', self.joint_names)

        waypoints = motion_data['waypoints']

        for i, wp in enumerate(waypoints):
            point = JointTrajectoryPoint()
            positions = [float(p) for p in wp['positions']]

            # Clamp positions to safety limits if enabled
            if self.clamp_to_limits:
                positions = self.safety_checker.clamp_positions(
                    trajectory.joint_names, positions
                )

            point.positions = positions

            # Optional velocities
            if 'velocities' in wp:
                point.velocities = [float(v) for v in wp['velocities']]
            else:
                point.velocities = [0.0] * len(positions)

            # Optional accelerations
            if 'accelerations' in wp:
                point.accelerations = [float(a) for a in wp['accelerations']]

            # Time from start (using 'time' field from template format)
            if 'time' in wp:
                time_sec = wp['time'] / self.velocity_scaling
            elif 'time_from_start' in wp:
                time_sec = wp['time_from_start'] / self.velocity_scaling
            else:
                # Default: estimate based on index
                time_sec = float(i + 1) / self.velocity_scaling

            point.time_from_start = Duration(seconds=time_sec).to_msg()
            trajectory.points.append(point)

        total_duration = trajectory.points[-1].time_from_start.sec + \
                        trajectory.points[-1].time_from_start.nanosec / 1e9

        self.get_logger().info(
            f'Created trajectory with {len(trajectory.points)} points, '
            f'total duration: {total_duration:.2f}s'
        )

        return trajectory

    def _execute_trajectory(self, trajectory: JointTrajectory):
        """Send trajectory to action server for execution."""
        if not self.trajectory_client.wait_for_server(timeout_sec=5.0):
            self.get_logger().error('Trajectory action server not available')
            self._publish_status('error: action server unavailable')
            return

        self.is_executing = True
        self.cancel_requested = False
        self._publish_status('executing')

        goal_msg = FollowJointTrajectory.Goal()
        goal_msg.trajectory = trajectory

        self.get_logger().info('Sending trajectory goal...')

        send_goal_future = self.trajectory_client.send_goal_async(
            goal_msg,
            feedback_callback=self._trajectory_feedback_callback
        )
        send_goal_future.add_done_callback(self._goal_response_callback)

    def _goal_response_callback(self, future):
        """Handle goal acceptance/rejection."""
        goal_handle = future.result()

        if not goal_handle.accepted:
            self.get_logger().error('Trajectory goal rejected')
            self.is_executing = False
            self._publish_status('error: goal rejected')
            return

        self.current_goal_handle = goal_handle
        self.get_logger().info('Trajectory goal accepted')

        # Get result
        result_future = goal_handle.get_result_async()
        result_future.add_done_callback(self._trajectory_result_callback)

    def _trajectory_feedback_callback(self, feedback_msg):
        """Handle trajectory execution feedback."""
        feedback = feedback_msg.feedback
        if hasattr(feedback, 'actual') and feedback.actual.positions:
            # Could publish progress here
            pass

    def _trajectory_result_callback(self, future):
        """Handle trajectory execution result."""
        result = future.result()
        self.current_goal_handle = None

        if result.status == 4:  # SUCCEEDED
            self.get_logger().info('Trajectory execution completed')
            self.is_executing = False
            self._publish_status('completed')

        elif result.status == 5:  # CANCELED
            self.get_logger().info('Trajectory execution canceled')
            self.is_executing = False
            self._publish_status('canceled')

        else:
            error_code = result.result.error_code if hasattr(result, 'result') else 'unknown'
            self.get_logger().error(f'Trajectory execution failed: {error_code}')
            self.is_executing = False
            self._publish_status(f'error: execution failed ({error_code})')

    def _cancel_execution(self):
        """Cancel current trajectory execution."""
        self.cancel_requested = True

        if self.current_goal_handle is not None:
            self.get_logger().info('Canceling current trajectory...')
            cancel_future = self.current_goal_handle.cancel_goal_async()
            cancel_future.add_done_callback(self._cancel_response_callback)
        else:
            self.is_executing = False
            self._publish_status('stopped')

    def _cancel_response_callback(self, future):
        """Handle cancel response."""
        cancel_response = future.result()
        if len(cancel_response.goals_canceling) > 0:
            self.get_logger().info('Cancel request accepted')
        else:
            self.get_logger().warn('Cancel request rejected')
            self.is_executing = False
            self._publish_status('stopped')

    def _publish_status(self, status: str):
        """Publish execution status."""
        msg = String()
        msg.data = status
        self.status_pub.publish(msg)


def main(args=None):
    rclpy.init(args=args)
    node = MotionExecutor()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
