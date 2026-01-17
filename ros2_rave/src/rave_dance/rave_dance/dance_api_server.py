#!/usr/bin/env python3
"""
Dance API Server - HTTP REST API for controlling Agile Piper dances.

Provides a simple HTTP interface for external applications to trigger dances.

Endpoints:
    GET  /dances        - List available dances
    GET  /status        - Get current dance status
    POST /play/<name>   - Play a specific dance
    POST /stop          - Stop current dance
    POST /random        - Play a random dance

Usage:
    ros2 run rave_dance dance_api_server --ros-args -p port:=8080
"""

import json
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse

import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class DanceAPINode(Node):
    """ROS2 node for dance API server."""

    def __init__(self):
        super().__init__('dance_api_server')

        self.declare_parameter('port', 8080)
        self.port = self.get_parameter('port').get_parameter_value().integer_value

        self.command_pub = self.create_publisher(String, '/dance_command', 10)

        self.current_status = 'unknown'
        self.available_dances = []

        self.status_sub = self.create_subscription(
            String,
            '/dance_status',
            self.status_callback,
            10
        )

        self.get_logger().info(f'Dance API Server initialized on port {self.port}')

    def status_callback(self, msg: String):
        """Handle status updates."""
        self.current_status = msg.data

        # Parse available dances from list response
        if msg.data.startswith('available:'):
            dances_str = msg.data.replace('available:', '').strip()
            self.available_dances = [d.strip() for d in dances_str.split(',')]

    def send_command(self, command: str):
        """Send dance command."""
        msg = String()
        msg.data = command
        self.command_pub.publish(msg)
        self.get_logger().info(f'Sent command: {command}')


# Global reference to node for HTTP handler
_api_node = None


class DanceAPIHandler(BaseHTTPRequestHandler):
    """HTTP request handler for dance API."""

    def log_message(self, format, *args):
        """Override to use ROS logging."""
        if _api_node:
            _api_node.get_logger().debug(f'HTTP: {format % args}')

    def _send_json_response(self, data: dict, status: int = 200):
        """Send JSON response."""
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def _send_error_response(self, message: str, status: int = 400):
        """Send error response."""
        self._send_json_response({'error': message}, status)

    def do_OPTIONS(self):
        """Handle CORS preflight."""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def do_GET(self):
        """Handle GET requests."""
        parsed = urlparse(self.path)
        path = parsed.path.rstrip('/')

        if path == '/dances' or path == '/list':
            # Request dance list
            _api_node.send_command('list')
            # Wait briefly for response
            import time
            time.sleep(0.3)
            self._send_json_response({
                'dances': _api_node.available_dances,
                'status': 'ok'
            })

        elif path == '/status':
            self._send_json_response({
                'status': _api_node.current_status
            })

        elif path == '' or path == '/':
            # API info
            self._send_json_response({
                'name': 'Agile Piper Dance API',
                'version': '1.0.0',
                'endpoints': {
                    'GET /dances': 'List available dances',
                    'GET /status': 'Get current status',
                    'POST /play/<name>': 'Play a dance',
                    'POST /stop': 'Stop dancing',
                    'POST /random': 'Play random dance'
                }
            })

        else:
            self._send_error_response('Not found', 404)

    def do_POST(self):
        """Handle POST requests."""
        parsed = urlparse(self.path)
        path = parsed.path.rstrip('/')

        if path.startswith('/play/'):
            dance_name = path[6:]  # Remove '/play/'
            if dance_name:
                _api_node.send_command(f'play {dance_name}')
                self._send_json_response({
                    'status': 'ok',
                    'message': f'Playing dance: {dance_name}'
                })
            else:
                self._send_error_response('Dance name required')

        elif path == '/stop':
            _api_node.send_command('stop')
            self._send_json_response({
                'status': 'ok',
                'message': 'Dance stopped'
            })

        elif path == '/random':
            _api_node.send_command('random')
            self._send_json_response({
                'status': 'ok',
                'message': 'Playing random dance'
            })

        else:
            self._send_error_response('Not found', 404)


def main(args=None):
    global _api_node

    rclpy.init(args=args)
    _api_node = DanceAPINode()

    # Start HTTP server in separate thread
    server_address = ('', _api_node.port)
    httpd = HTTPServer(server_address, DanceAPIHandler)

    server_thread = threading.Thread(target=httpd.serve_forever)
    server_thread.daemon = True
    server_thread.start()

    _api_node.get_logger().info(f'HTTP API server running on http://0.0.0.0:{_api_node.port}')

    try:
        rclpy.spin(_api_node)
    except KeyboardInterrupt:
        pass
    finally:
        httpd.shutdown()
        _api_node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
