#!/usr/bin/env python3
"""
WebSocket Bridge for Piper Dance Robot
Receives commands from external apps, publishes to ROS 2
"""

import asyncio
import json
import websockets
import rclpy
from rclpy.node import Node
from std_msgs.msg import Int32, String
from threading import Thread

# Global references
ros_node = None
dance_status = "idle"

class WebSocketBridge(Node):
    def __init__(self):
        super().__init__('ws_bridge')

        # Publisher: Send dance commands to dance_selector
        self.dance_pub = self.create_publisher(Int32, '/dance_command', 10)

        # Subscriber: Receive status updates from dance_selector
        self.status_sub = self.create_subscription(
            String, '/dance_status', self.status_callback, 10)

        self.get_logger().info('WebSocket Bridge Node initialized')

    def status_callback(self, msg):
        global dance_status
        dance_status = msg.data
        self.get_logger().info(f'Status updated: {dance_status}')

    def send_dance_command(self, program_id: int):
        msg = Int32()
        msg.data = program_id
        self.dance_pub.publish(msg)
        self.get_logger().info(f'Published dance command: {program_id}')


async def handle_client(websocket, path):
    """Handle incoming WebSocket connections"""
    global ros_node, dance_status

    client_ip = websocket.remote_address[0]
    print(f"[WS] Client connected: {client_ip}")

    try:
        async for message in websocket:
            try:
                data = json.loads(message)
                action = data.get('action', '')

                print(f"[WS] Received: {data}")

                # Handle different actions
                if action == 'dance':
                    program_id = data.get('program_id', 0)

                    # Validate range
                    if not (0 <= program_id <= 19):
                        response = {
                            "event": "error",
                            "data": {
                                "code": "INVALID_PROGRAM",
                                "message": f"program_id must be 0-19, got {program_id}"
                            }
                        }
                    elif dance_status == "executing":
                        response = {
                            "event": "error",
                            "data": {
                                "code": "ROBOT_BUSY",
                                "message": "Robot is currently executing a dance"
                            }
                        }
                    else:
                        # Send command to ROS
                        ros_node.send_dance_command(program_id)
                        response = {
                            "event": "dance_triggered",
                            "data": {
                                "program_id": program_id,
                                "status": "triggered"
                            }
                        }

                elif action == 'get_status':
                    response = {
                        "event": "status_update",
                        "data": {
                            "status": dance_status
                        }
                    }

                elif action == 'get_programs':
                    response = {
                        "event": "programs_list",
                        "data": {
                            "programs": [
                                {"id": 0, "name": "Wave", "description": "Friendly wave gesture"},
                                {"id": 1, "name": "Nod", "description": "Nodding motion"},
                                {"id": 2, "name": "Circle", "description": "Circular arm movement"},
                                {"id": 4, "name": "Shake", "description": "Side-to-side shake"},
                                {"id": 5, "name": "Bow", "description": "Polite bow gesture"},
                                {"id": 8, "name": "Pulse", "description": "Rhythmic pulsing motion"},
                                {"id": 9, "name": "Sweep", "description": "Sweeping arm motion"},
                                {"id": 10, "name": "Twist", "description": "Twisting motion"},
                                {"id": 12, "name": "Robot", "description": "Classic robot dance"},
                                {"id": 19, "name": "Finale", "description": "Grand finale combination"}
                            ]
                        }
                    }

                elif action == 'stop':
                    # TODO: Implement emergency stop
                    response = {
                        "event": "stopped",
                        "data": {"status": "stop_requested"}
                    }

                else:
                    response = {
                        "event": "error",
                        "data": {
                            "code": "UNKNOWN_ACTION",
                            "message": f"Unknown action: {action}"
                        }
                    }

                # Send response
                await websocket.send(json.dumps(response))
                print(f"[WS] Sent: {response}")

            except json.JSONDecodeError:
                error_response = {
                    "event": "error",
                    "data": {"code": "INVALID_JSON", "message": "Invalid JSON format"}
                }
                await websocket.send(json.dumps(error_response))

    except websockets.exceptions.ConnectionClosed:
        print(f"[WS] Client disconnected: {client_ip}")


def run_ros_spin():
    """Run ROS 2 spin in a separate thread"""
    global ros_node
    rclpy.spin(ros_node)


async def main_async():
    global ros_node

    # Initialize ROS 2
    rclpy.init()
    ros_node = WebSocketBridge()

    # Start ROS spin in background thread
    ros_thread = Thread(target=run_ros_spin, daemon=True)
    ros_thread.start()

    # Start WebSocket server
    server = await websockets.serve(
        handle_client,
        "0.0.0.0",  # Listen on all interfaces
        8765        # Port
    )

    print("=" * 50)
    print("WebSocket Bridge Started")
    print("=" * 50)
    print(f"Listening on: ws://0.0.0.0:8765")
    print(f"ROS 2 Topic:  /dance_command")
    print("=" * 50)

    await server.wait_closed()


def main():
    asyncio.run(main_async())


if __name__ == '__main__':
    main()
