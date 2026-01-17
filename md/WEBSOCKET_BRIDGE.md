# WebSocket Bridge - ROS 2 Integration Guide

## Overview

WebSocket server that bridges external apps (mobile/web) to ROS 2 dance commands.

```
┌─────────────┐     WebSocket      ┌──────────────┐     ROS 2 Topic     ┌─────────────┐
│  Mobile App │ ◄───────────────► │   ws_bridge  │ ◄─────────────────► │ Dance Node  │
│  Web App    │     Port 8765      │   (Python)   │   /dance_command    │             │
└─────────────┘                    └──────────────┘                     └─────────────┘
```

---

## Step 1: Install Dependencies

```bash
# In WSL
pip3 install websockets asyncio

# ROS 2 should already be installed
source /opt/ros/humble/setup.bash
```

---

## Step 2: Create WebSocket Bridge Script

Save as: `/home/latoff/ros2_rave/src/rave_dance/rave_dance/ws_bridge.py`

```python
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


async def main():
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


if __name__ == '__main__':
    asyncio.run(main())
```

---

## Step 3: Add Entry Point to setup.py

Edit `/home/latoff/ros2_rave/src/rave_dance/setup.py`:

```python
entry_points={
    'console_scripts': [
        'dance_selector_node = rave_dance.dance_selector_node:main',
        'ws_bridge = rave_dance.ws_bridge:main',  # Add this line
    ],
},
```

---

## Step 4: Rebuild Package

```bash
cd ~/ros2_rave
colcon build --packages-select rave_dance
source install/setup.bash
```

---

## Step 5: Launch Everything

### Terminal 1: Gazebo Simulation
```bash
source /opt/ros/humble/setup.bash
source ~/ros2_rave/install/setup.bash
ros2 launch piper_gazebo piper_no_gripper_gazebo.launch.py
```

### Terminal 2: Dance System
```bash
source /opt/ros/humble/setup.bash
source ~/ros2_rave/install/setup.bash
ros2 launch rave_dance dance.launch.py controller_name:=/arm_controller
```

### Terminal 3: WebSocket Bridge
```bash
source /opt/ros/humble/setup.bash
source ~/ros2_rave/install/setup.bash
ros2 run rave_dance ws_bridge
```

---

## Step 6: Test WebSocket

### Option A: Python Test Client

```python
#!/usr/bin/env python3
# test_ws_client.py

import asyncio
import websockets
import json

async def test():
    uri = "ws://localhost:8765"

    async with websockets.connect(uri) as ws:
        # Get available programs
        await ws.send(json.dumps({"action": "get_programs"}))
        response = await ws.recv()
        print(f"Programs: {response}")

        # Get status
        await ws.send(json.dumps({"action": "get_status"}))
        response = await ws.recv()
        print(f"Status: {response}")

        # Trigger dance 0 (Wave)
        await ws.send(json.dumps({"action": "dance", "program_id": 0}))
        response = await ws.recv()
        print(f"Dance triggered: {response}")

asyncio.run(test())
```

### Option B: websocat (CLI tool)

```bash
# Install
sudo apt install websocat

# Connect and send commands
echo '{"action": "get_status"}' | websocat ws://localhost:8765

echo '{"action": "dance", "program_id": 5}' | websocat ws://localhost:8765
```

### Option C: Browser Console (JavaScript)

```javascript
// Open browser console (F12) and paste:
const ws = new WebSocket('ws://localhost:8765');

ws.onmessage = (event) => console.log('Received:', JSON.parse(event.data));
ws.onopen = () => {
    // Get status
    ws.send(JSON.stringify({action: 'get_status'}));

    // Trigger dance
    ws.send(JSON.stringify({action: 'dance', program_id: 0}));
};
```

---

## API Reference

### Client → Server (Commands)

| Action | Payload | Description |
|--------|---------|-------------|
| `dance` | `{"action": "dance", "program_id": 5}` | Trigger dance program |
| `get_status` | `{"action": "get_status"}` | Get robot status |
| `get_programs` | `{"action": "get_programs"}` | List available dances |
| `stop` | `{"action": "stop"}` | Emergency stop |

### Server → Client (Events)

| Event | Payload | Description |
|-------|---------|-------------|
| `dance_triggered` | `{"event": "dance_triggered", "data": {"program_id": 5}}` | Dance started |
| `status_update` | `{"event": "status_update", "data": {"status": "executing"}}` | Status changed |
| `programs_list` | `{"event": "programs_list", "data": {"programs": [...]}}` | List of dances |
| `error` | `{"event": "error", "data": {"code": "...", "message": "..."}}` | Error occurred |

### Error Codes

| Code | Description |
|------|-------------|
| `INVALID_PROGRAM` | program_id not in range 0-19 |
| `ROBOT_BUSY` | Robot already executing dance |
| `UNKNOWN_ACTION` | Unrecognized action |
| `INVALID_JSON` | Malformed JSON message |

---

## Network Access

To connect from external devices (phone/other computer):

1. Find WSL IP:
```bash
hostname -I
# Example output: 172.20.123.45
```

2. Connect from external device:
```javascript
const ws = new WebSocket('ws://172.20.123.45:8765');
```

3. If firewall blocks, open port:
```bash
# Windows PowerShell (as admin)
netsh interface portproxy add v4tov4 listenport=8765 listenaddress=0.0.0.0 connectport=8765 connectaddress=<WSL_IP>
```

---

## Full System Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                        EXTERNAL APPS                            │
│   ┌──────────┐   ┌──────────┐   ┌──────────┐                   │
│   │  Phone   │   │   Web    │   │  Custom  │                   │
│   │   App    │   │   App    │   │   App    │                   │
│   └────┬─────┘   └────┬─────┘   └────┬─────┘                   │
│        └──────────────┼──────────────┘                         │
│                       │ WebSocket (JSON)                       │
│                       ▼                                        │
└───────────────────────┼────────────────────────────────────────┘
                        │ ws://robot-ip:8765
                        ▼
┌───────────────────────────────────────────────────────────────┐
│                      WSL2 / UBUNTU                            │
│  ┌─────────────────────────────────────────────────────────┐  │
│  │  ws_bridge.py                                           │  │
│  │  - WebSocket server on port 8765                        │  │
│  │  - Validates commands                                   │  │
│  │  - Publishes to /dance_command                          │  │
│  │  - Subscribes to /dance_status                          │  │
│  └─────────────────────────┬───────────────────────────────┘  │
│                            │ ROS 2 Topics                     │
│                            ▼                                  │
│  ┌─────────────────────────────────────────────────────────┐  │
│  │  dance_selector_node.py                                 │  │
│  │  - Receives /dance_command (Int32)                      │  │
│  │  - Loads motion YAML                                    │  │
│  │  - Publishes /dance_status (String)                     │  │
│  └─────────────────────────┬───────────────────────────────┘  │
│                            │                                  │
│                            ▼                                  │
│  ┌─────────────────────────────────────────────────────────┐  │
│  │  motion_executor.py                                     │  │
│  │  - Builds JointTrajectory                               │  │
│  │  - Sends to /arm_controller/follow_joint_trajectory     │  │
│  └─────────────────────────┬───────────────────────────────┘  │
│                            │                                  │
│                            ▼                                  │
│  ┌─────────────────────────────────────────────────────────┐  │
│  │  Gazebo Simulation / Real Robot                         │  │
│  │  - Receives trajectory                                  │  │
│  │  - Moves joints                                         │  │
│  └─────────────────────────────────────────────────────────┘  │
└───────────────────────────────────────────────────────────────┘
```
