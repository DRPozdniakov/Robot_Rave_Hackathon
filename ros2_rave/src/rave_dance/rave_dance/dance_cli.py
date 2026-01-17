#!/usr/bin/env python3
"""
Dance CLI - Command line interface for controlling Agile Piper dances.

Usage:
    ros2 run rave_dance dance_cli <command>

Commands:
    list          - List available dances
    play <name>   - Play a specific dance
    random        - Play a random dance
    stop          - Stop current dance
    status        - Get current status
"""

import sys
import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class DanceCLI(Node):
    """Simple CLI node for sending dance commands."""

    def __init__(self):
        super().__init__('dance_cli')

        self.command_pub = self.create_publisher(String, '/dance_command', 10)
        self.status_received = False
        self.last_status = None

        self.status_sub = self.create_subscription(
            String,
            '/dance_status',
            self.status_callback,
            10
        )

    def status_callback(self, msg: String):
        """Handle status messages."""
        self.last_status = msg.data
        self.status_received = True
        print(f'Status: {msg.data}')

    def send_command(self, command: str):
        """Send a dance command."""
        msg = String()
        msg.data = command
        self.command_pub.publish(msg)
        self.get_logger().info(f'Sent command: {command}')

    def wait_for_status(self, timeout: float = 2.0):
        """Wait for a status response."""
        import time
        start = time.time()
        while not self.status_received and (time.time() - start) < timeout:
            rclpy.spin_once(self, timeout_sec=0.1)
        return self.last_status


def print_usage():
    """Print usage information."""
    print(__doc__)


def main(args=None):
    if len(sys.argv) < 2:
        print_usage()
        return

    command = sys.argv[1].lower()

    rclpy.init(args=args)
    node = DanceCLI()

    # Give time for connections
    import time
    time.sleep(0.5)

    if command == 'list':
        node.send_command('list')
    elif command == 'stop':
        node.send_command('stop')
    elif command == 'random':
        node.send_command('random')
    elif command == 'status':
        # Just wait for status
        pass
    elif command == 'play':
        if len(sys.argv) < 3:
            print('Error: play command requires a dance name')
            print('Usage: dance_cli play <dance_name>')
            node.destroy_node()
            rclpy.shutdown()
            return
        dance_name = sys.argv[2]
        node.send_command(f'play {dance_name}')
    elif command in ['wave', 'pump', 'sway', 'circle', 'nod',
                     'disco', 'robot', 'shake', 'dab', 'home']:
        # Direct dance name
        node.send_command(command)
    else:
        print(f'Unknown command: {command}')
        print_usage()
        node.destroy_node()
        rclpy.shutdown()
        return

    # Wait for response
    node.wait_for_status(timeout=2.0)

    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
