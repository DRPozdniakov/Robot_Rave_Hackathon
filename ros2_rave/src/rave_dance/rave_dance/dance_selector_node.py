#!/usr/bin/env python3
"""
Dance Selector Node for AgileX Piper Robot.

Listens to /dance_command topic (Int32, 0-19) and triggers corresponding dance motions.
"""

import os
import glob
import rclpy
from rclpy.node import Node
from std_msgs.msg import Int32, String
from ament_index_python.packages import get_package_share_directory


class DanceSelectorNode(Node):
    """Node that selects and triggers dance motions based on incoming commands."""

    # Number of dance programs (0-19)
    NUM_PROGRAMS = 20

    def __init__(self):
        super().__init__('dance_selector_node')

        # Parameters
        self.declare_parameter('motions_dir', '')

        # Get motions directory
        motions_dir = self.get_parameter('motions_dir').get_parameter_value().string_value
        if not motions_dir:
            try:
                pkg_share = get_package_share_directory('rave_dance')
                motions_dir = os.path.join(pkg_share, 'motions')
            except Exception:
                motions_dir = os.path.join(os.path.dirname(__file__), '..', 'motions')

        self.motions_dir = motions_dir

        # Discover available dances (indexed by program ID)
        self.programs = self._discover_programs()
        self.get_logger().info(f'Loaded {len(self.programs)} dance programs')
        for prog_id, path in sorted(self.programs.items()):
            self.get_logger().info(f'  Program {prog_id}: {os.path.basename(path)}')

        # Current state
        self.current_program = None
        self.is_executing = False

        # Subscribers
        self.command_sub = self.create_subscription(
            Int32,
            '/dance_command',
            self.dance_command_callback,
            10
        )

        # Publishers
        self.motion_pub = self.create_publisher(String, '/motion_request', 10)
        self.status_pub = self.create_publisher(String, '/dance_status', 10)

        # Subscriber for motion executor feedback
        self.motion_status_sub = self.create_subscription(
            String,
            '/motion_status',
            self.motion_status_callback,
            10
        )

        self.get_logger().info('Dance Selector Node initialized')
        self.get_logger().info('Listening on /dance_command (Int32, 0-19)')
        self._publish_status('idle')

    def _discover_programs(self) -> dict:
        """Discover available dance programs from YAML files."""
        programs = {}

        if not os.path.isdir(self.motions_dir):
            self.get_logger().warn(f'Motions directory not found: {self.motions_dir}')
            return programs

        yaml_files = glob.glob(os.path.join(self.motions_dir, '*.yaml'))
        yaml_files += glob.glob(os.path.join(self.motions_dir, '*.yml'))

        for yaml_file in yaml_files:
            filename = os.path.basename(yaml_file)

            # Try to extract program ID from filename (e.g., program_00_wave.yaml)
            if filename.startswith('program_'):
                try:
                    prog_id = int(filename.split('_')[1])
                    if 0 <= prog_id < self.NUM_PROGRAMS:
                        programs[prog_id] = yaml_file
                        continue
                except (IndexError, ValueError):
                    pass

            # Fallback: try to load and get ID from YAML content
            try:
                import yaml
                with open(yaml_file, 'r') as f:
                    data = yaml.safe_load(f)
                    if isinstance(data, dict) and 'id' in data:
                        prog_id = int(data['id'])
                        if 0 <= prog_id < self.NUM_PROGRAMS:
                            programs[prog_id] = yaml_file
            except Exception as e:
                self.get_logger().debug(f'Could not parse {filename}: {e}')

        return programs

    def dance_command_callback(self, msg: Int32):
        """Handle incoming dance commands (0-19)."""
        program_id = msg.data
        self.get_logger().info(f'Received dance command: {program_id}')

        # Validate program ID
        if program_id < 0 or program_id >= self.NUM_PROGRAMS:
            self.get_logger().error(f'Invalid program ID: {program_id} (must be 0-{self.NUM_PROGRAMS-1})')
            self._publish_status('error: invalid program ID')
            return

        # Check if program exists
        if program_id not in self.programs:
            self.get_logger().warn(f'Program {program_id} not loaded')
            self._publish_status(f'error: program {program_id} not found')
            return

        # Check if already executing
        if self.is_executing:
            self.get_logger().warn(f'Already executing program {self.current_program}, stopping first')
            self._stop_execution()

        # Execute the program
        self._execute_program(program_id)

    def _execute_program(self, program_id: int):
        """Trigger a specific dance program."""
        self.current_program = program_id
        self.is_executing = True

        # Send motion request to executor
        motion_msg = String()
        motion_msg.data = self.programs[program_id]
        self.motion_pub.publish(motion_msg)

        self.get_logger().info(f'Started program {program_id}')
        self._publish_status(f'executing: {program_id}')

    def _stop_execution(self):
        """Stop the current execution."""
        if self.is_executing:
            # Send stop command to motion executor
            stop_msg = String()
            stop_msg.data = 'STOP'
            self.motion_pub.publish(stop_msg)

            self.is_executing = False
            self.current_program = None
            self.get_logger().info('Execution stopped')
            self._publish_status('stopped')

    def _publish_status(self, status: str):
        """Publish dance status."""
        status_msg = String()
        status_msg.data = status
        self.status_pub.publish(status_msg)

    def motion_status_callback(self, msg: String):
        """Handle feedback from motion executor."""
        status = msg.data
        self.get_logger().debug(f'Motion status: {status}')

        if status == 'completed':
            self.is_executing = False
            prog = self.current_program
            self.current_program = None
            self._publish_status(f'completed: {prog}')
        elif status == 'canceled':
            self.is_executing = False
            self.current_program = None
            self._publish_status('idle')
        elif status.startswith('error'):
            self.is_executing = False
            self.current_program = None
            self._publish_status(status)


def main(args=None):
    rclpy.init(args=args)
    node = DanceSelectorNode()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
