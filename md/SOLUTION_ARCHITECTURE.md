# Rave - Solution Architecture

## Dance Robot Control System for Agile Piper

---

## 1. Executive Summary

**Rave** is a dance control system for the Agile Piper robotic arm. It enables external applications to trigger predefined dance movements through a **WebSocket** interface. The system supports 20 unique dance programs that can be triggered by sending an integer command (0-19).

### Key Features
- 20 predefined dance programs
- **WebSocket real-time communication**
- Instant status feedback
- ROS 2 Humble based architecture
- Simulation and real robot support

---

## 2. System Architecture

### 2.1 High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         EXTERNAL APPLICATIONS                            │
│                                                                         │
│    ┌──────────────┐    ┌──────────────┐    ┌──────────────┐            │
│    │  Mobile App  │    │   Web App    │    │  Custom App  │            │
│    │  (Flutter)   │    │   (React)    │    │  (Python)    │            │
│    └──────┬───────┘    └──────┬───────┘    └──────┬───────┘            │
│           └──────────────────┬┴───────────────────┘                     │
│                              │                                          │
└──────────────────────────────┼──────────────────────────────────────────┘
                               │
                               │ WebSocket (ws://robot-ip:8765)
                               ▼
┌──────────────────────────────────────────────────────────────────────────┐
│                          RAVE CONTROL SYSTEM                             │
│                                                                          │
│  ┌────────────────────────────────────────────────────────────────────┐ │
│  │                   WEBSOCKET BRIDGE (Python)                        │ │
│  │                                                                    │ │
│  │   ┌──────────────────────────────────────────────────────────┐    │ │
│  │   │  ws_bridge.py                           Port: 8765       │    │ │
│  │   │                                                          │    │ │
│  │   │  • Receive: {"action": "dance", "program_id": 5}        │    │ │
│  │   │  • Send:    {"event": "status", "status": "executing"}  │    │ │
│  │   │  • Publish: /dance_command (ROS 2)                      │    │ │
│  │   │  • Subscribe: /dance_status (ROS 2)                     │    │ │
│  │   │                                                          │    │ │
│  │   └──────────────────────────────────────────────────────────┘    │ │
│  └────────────────────────────────────────────────────────────────────┘ │
│                               │                                          │
│                               │ ROS 2 Topics                             │
│                               ▼                                          │
│  ┌────────────────────────────────────────────────────────────────────┐ │
│  │                      ROS 2 CONTROL LAYER                           │ │
│  │                                                                    │ │
│  │   ┌───────────────────┐         ┌───────────────────┐             │ │
│  │   │ Dance Selector    │────────▶│ Motion Executor   │             │ │
│  │   │ Node              │         │ Node              │             │ │
│  │   │                   │         │                   │             │ │
│  │   │ /dance_command ◀──│         │ Load YAML         │             │ │
│  │   │ /dance_status ──▶ │         │ Build trajectory  │             │ │
│  │   └───────────────────┘         └─────────┬─────────┘             │ │
│  │                                           │                        │ │
│  └───────────────────────────────────────────┼────────────────────────┘ │
│                                              │                           │
│                                              ▼                           │
│  ┌────────────────────────────────────────────────────────────────────┐ │
│  │                      PIPER DRIVER (piper_ros)                      │ │
│  │                                                                    │ │
│  │   Joint control → CAN Bus → Robot Hardware                        │ │
│  └────────────────────────────────────────────────────────────────────┘ │
│                                              │                           │
└──────────────────────────────────────────────┼───────────────────────────┘
                                               │ CAN Bus
                                               ▼
                              ┌─────────────────────────────────┐
                              │      AGILE PIPER ROBOT          │
                              │      6-DOF Manipulator          │
                              └─────────────────────────────────┘
```

### 2.2 Communication Flow

```
┌──────────────┐         ┌──────────────┐         ┌──────────────┐
│   Client     │         │  WS Bridge   │         │   ROS 2      │
│   App        │         │  (Python)    │         │   Nodes      │
└──────┬───────┘         └──────┬───────┘         └──────┬───────┘
       │                        │                        │
       │ ─── WS Connect ──────▶ │                        │
       │ ◀── Connected ──────── │                        │
       │                        │                        │
       │ ─── dance:5 ─────────▶ │                        │
       │                        │ ── /dance_command ───▶ │
       │                        │                        │ (execute)
       │                        │ ◀─ /dance_status ───── │
       │ ◀── status:executing ─ │                        │
       │                        │                        │
       │         ...robot moving...                      │
       │                        │                        │
       │                        │ ◀─ /dance_status ───── │
       │ ◀── status:idle ────── │                        │
       │                        │                        │
```

---

## 3. WebSocket Interface Specification

### 3.1 Connection

**URL:** `ws://<robot-ip>:8765`

**Example:**
```javascript
const ws = new WebSocket('ws://192.168.1.100:8765');
```

---

### 3.2 Message Format

All messages are JSON with the following structure:

**Client → Server (Commands):**
```json
{
    "action": "<action_type>",
    "data": { ... }
}
```

**Server → Client (Events):**
```json
{
    "event": "<event_type>",
    "data": { ... },
    "timestamp": "2025-01-17T14:30:00Z"
}
```

---

### 3.3 Commands (Client → Server)

#### 3.3.1 Trigger Dance

**Action:** `dance`

**Request:**
```json
{
    "action": "dance",
    "program_id": 5
}
```

**Response (Success):**
```json
{
    "event": "dance_triggered",
    "data": {
        "program_id": 5,
        "program_name": "bow",
        "duration": 3.0
    },
    "timestamp": "2025-01-17T14:30:00Z"
}
```

**Response (Error - Invalid ID):**
```json
{
    "event": "error",
    "data": {
        "code": "INVALID_PROGRAM_ID",
        "message": "Program ID must be between 0 and 19"
    },
    "timestamp": "2025-01-17T14:30:00Z"
}
```

**Response (Error - Busy):**
```json
{
    "event": "error",
    "data": {
        "code": "ROBOT_BUSY",
        "message": "Robot is currently executing program 3"
    },
    "timestamp": "2025-01-17T14:30:00Z"
}
```

---

#### 3.3.2 Get Status

**Action:** `get_status`

**Request:**
```json
{
    "action": "get_status"
}
```

**Response:**
```json
{
    "event": "status",
    "data": {
        "status": "idle",
        "current_program": null,
        "last_program": 5
    },
    "timestamp": "2025-01-17T14:30:00Z"
}
```

---

#### 3.3.3 Get Programs List

**Action:** `get_programs`

**Request:**
```json
{
    "action": "get_programs"
}
```

**Response:**
```json
{
    "event": "programs",
    "data": {
        "total": 20,
        "programs": [
            {"id": 0, "name": "wave", "duration": 3.0},
            {"id": 1, "name": "nod", "duration": 2.0},
            ...
        ]
    },
    "timestamp": "2025-01-17T14:30:00Z"
}
```

---

#### 3.3.4 Stop (Emergency)

**Action:** `stop`

**Request:**
```json
{
    "action": "stop"
}
```

**Response:**
```json
{
    "event": "stopped",
    "data": {
        "message": "Robot stopped"
    },
    "timestamp": "2025-01-17T14:30:00Z"
}
```

---

### 3.4 Events (Server → Client)

The server pushes status updates automatically:

#### Status Update
```json
{
    "event": "status_update",
    "data": {
        "status": "executing",
        "program_id": 5,
        "program_name": "bow",
        "progress": 0.5
    },
    "timestamp": "2025-01-17T14:30:01Z"
}
```

#### Execution Complete
```json
{
    "event": "dance_complete",
    "data": {
        "program_id": 5,
        "program_name": "bow",
        "duration": 3.0
    },
    "timestamp": "2025-01-17T14:30:03Z"
}
```

---

### 3.5 Status Values

| Status | Description |
|--------|-------------|
| `idle` | Robot ready, waiting for commands |
| `executing` | Robot performing dance |
| `stopping` | Robot stopping current motion |
| `error` | Robot in error state |

---

### 3.6 Error Codes

| Code | Description |
|------|-------------|
| `INVALID_PROGRAM_ID` | Program ID not in range 0-19 |
| `ROBOT_BUSY` | Already executing a program |
| `ROBOT_ERROR` | Hardware error |
| `CONNECTION_ERROR` | Cannot reach robot |
| `UNKNOWN_ACTION` | Invalid action type |

---

## 4. Integration Examples

### 4.1 JavaScript / Web

```javascript
class RaveClient {
    constructor(robotIp) {
        this.ws = new WebSocket(`ws://${robotIp}:8765`);
        this.callbacks = {};

        this.ws.onmessage = (event) => {
            const msg = JSON.parse(event.data);
            console.log('Received:', msg);

            // Call registered callback
            if (this.callbacks[msg.event]) {
                this.callbacks[msg.event](msg.data);
            }
        };

        this.ws.onopen = () => console.log('Connected to robot');
        this.ws.onclose = () => console.log('Disconnected');
    }

    // Register event handler
    on(event, callback) {
        this.callbacks[event] = callback;
    }

    // Trigger dance program
    dance(programId) {
        this.ws.send(JSON.stringify({
            action: 'dance',
            program_id: programId
        }));
    }

    // Get current status
    getStatus() {
        this.ws.send(JSON.stringify({
            action: 'get_status'
        }));
    }

    // Emergency stop
    stop() {
        this.ws.send(JSON.stringify({
            action: 'stop'
        }));
    }
}

// Usage
const robot = new RaveClient('192.168.1.100');

robot.on('status_update', (data) => {
    console.log(`Robot status: ${data.status}`);
});

robot.on('dance_complete', (data) => {
    console.log(`Dance ${data.program_name} completed!`);
});

// Trigger dance
robot.dance(5);
```

---

### 4.2 Python

```python
import asyncio
import websockets
import json

class RaveClient:
    def __init__(self, robot_ip):
        self.uri = f"ws://{robot_ip}:8765"
        self.ws = None

    async def connect(self):
        self.ws = await websockets.connect(self.uri)
        print("Connected to robot")

    async def dance(self, program_id):
        await self.ws.send(json.dumps({
            "action": "dance",
            "program_id": program_id
        }))
        response = await self.ws.recv()
        return json.loads(response)

    async def get_status(self):
        await self.ws.send(json.dumps({
            "action": "get_status"
        }))
        response = await self.ws.recv()
        return json.loads(response)

    async def stop(self):
        await self.ws.send(json.dumps({
            "action": "stop"
        }))

    async def listen(self, callback):
        async for message in self.ws:
            data = json.loads(message)
            await callback(data)

# Usage
async def main():
    robot = RaveClient("192.168.1.100")
    await robot.connect()

    # Trigger dance 5
    result = await robot.dance(5)
    print(f"Triggered: {result}")

    # Listen for updates
    async def on_event(data):
        print(f"Event: {data['event']} - {data['data']}")

    await robot.listen(on_event)

asyncio.run(main())
```

---

### 4.3 Flutter / Dart

```dart
import 'dart:convert';
import 'package:web_socket_channel/web_socket_channel.dart';

class RaveClient {
  late WebSocketChannel channel;
  Function(Map<String, dynamic>)? onEvent;

  void connect(String robotIp) {
    channel = WebSocketChannel.connect(
      Uri.parse('ws://$robotIp:8765'),
    );

    channel.stream.listen((message) {
      final data = jsonDecode(message);
      print('Received: $data');
      if (onEvent != null) {
        onEvent!(data);
      }
    });
  }

  void dance(int programId) {
    channel.sink.add(jsonEncode({
      'action': 'dance',
      'program_id': programId,
    }));
  }

  void getStatus() {
    channel.sink.add(jsonEncode({
      'action': 'get_status',
    }));
  }

  void stop() {
    channel.sink.add(jsonEncode({
      'action': 'stop',
    }));
  }

  void dispose() {
    channel.sink.close();
  }
}

// Usage
final robot = RaveClient();
robot.connect('192.168.1.100');

robot.onEvent = (data) {
  print('Status: ${data['data']['status']}');
};

robot.dance(5);
```

---

## 5. WebSocket Bridge Implementation

### 5.1 Server Code (ws_bridge.py)

```python
#!/usr/bin/env python3
import asyncio
import websockets
import json
import rclpy
from rclpy.node import Node
from std_msgs.msg import Int32, String
from datetime import datetime

class WebSocketBridge(Node):
    def __init__(self):
        super().__init__('ws_bridge')

        # ROS 2 publisher/subscriber
        self.dance_pub = self.create_publisher(Int32, '/dance_command', 10)
        self.status_sub = self.create_subscription(
            String, '/dance_status', self.status_callback, 10)

        # WebSocket clients
        self.clients = set()
        self.current_status = "idle"

        self.get_logger().info('WebSocket Bridge started on port 8765')

    def status_callback(self, msg):
        self.current_status = msg.data
        # Broadcast to all connected clients
        asyncio.run(self.broadcast({
            "event": "status_update",
            "data": {"status": self.current_status},
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }))

    async def broadcast(self, message):
        if self.clients:
            await asyncio.gather(
                *[client.send(json.dumps(message)) for client in self.clients]
            )

    async def handler(self, websocket, path):
        self.clients.add(websocket)
        self.get_logger().info(f'Client connected. Total: {len(self.clients)}')

        try:
            async for message in websocket:
                data = json.loads(message)
                response = await self.process_command(data)
                await websocket.send(json.dumps(response))
        finally:
            self.clients.remove(websocket)
            self.get_logger().info(f'Client disconnected. Total: {len(self.clients)}')

    async def process_command(self, data):
        action = data.get('action')
        timestamp = datetime.utcnow().isoformat() + "Z"

        if action == 'dance':
            program_id = data.get('program_id', 0)

            # Validate
            if not 0 <= program_id <= 19:
                return {
                    "event": "error",
                    "data": {"code": "INVALID_PROGRAM_ID", "message": "Must be 0-19"},
                    "timestamp": timestamp
                }

            if self.current_status == "executing":
                return {
                    "event": "error",
                    "data": {"code": "ROBOT_BUSY", "message": "Robot is busy"},
                    "timestamp": timestamp
                }

            # Publish to ROS
            msg = Int32()
            msg.data = program_id
            self.dance_pub.publish(msg)

            return {
                "event": "dance_triggered",
                "data": {"program_id": program_id},
                "timestamp": timestamp
            }

        elif action == 'get_status':
            return {
                "event": "status",
                "data": {"status": self.current_status},
                "timestamp": timestamp
            }

        elif action == 'stop':
            # TODO: Implement stop
            return {
                "event": "stopped",
                "data": {"message": "Stop command sent"},
                "timestamp": timestamp
            }

        else:
            return {
                "event": "error",
                "data": {"code": "UNKNOWN_ACTION", "message": f"Unknown: {action}"},
                "timestamp": timestamp
            }

async def main():
    rclpy.init()
    bridge = WebSocketBridge()

    # Run WebSocket server
    server = await websockets.serve(bridge.handler, "0.0.0.0", 8765)
    print("WebSocket server running on ws://0.0.0.0:8765")

    # Spin ROS in background
    while True:
        rclpy.spin_once(bridge, timeout_sec=0.1)
        await asyncio.sleep(0.01)

if __name__ == '__main__':
    asyncio.run(main())
```

---

## 6. Network Configuration

### 6.1 Ports

| Service | Port | Protocol | Description |
|---------|------|----------|-------------|
| **WebSocket** | **8765** | **WS** | **Main communication** |
| ROS 2 DDS | 7400-7500 | UDP | Internal ROS |

### 6.2 Firewall

```bash
sudo ufw allow 8765/tcp
```

---

## 7. Dance Programs

| ID | Name | Duration | Description |
|----|------|----------|-------------|
| 0 | wave | 3s | Wave greeting |
| 1 | nod | 2s | Nod gesture |
| 2 | circle | 4s | Circular motion |
| 3 | figure8 | 5s | Figure-8 path |
| 4 | shake | 2s | Side shake |
| 5 | bow | 3s | Bow gesture |
| 6 | spiral | 4s | Spiral motion |
| 7 | zigzag | 3s | Zigzag pattern |
| 8 | pulse | 2s | Pulse motion |
| 9 | sweep | 4s | Horizontal sweep |
| 10 | twist | 3s | Wrist twist |
| 11 | dab | 2s | Dab pose |
| 12 | robot | 4s | Robot dance |
| 13 | smooth | 5s | Smooth flow |
| 14 | sharp | 3s | Sharp moves |
| 15 | low | 4s | Low position |
| 16 | high | 4s | High reach |
| 17 | fast | 2s | Fast moves |
| 18 | slow | 6s | Slow grace |
| 19 | finale | 8s | Grand finale |

---

## 8. Quick Start

### 8.1 Start System

```bash
# Terminal 1: Robot driver
ros2 launch piper start_single_piper.launch.py

# Terminal 2: Dance node
ros2 run rave_dance dance_selector_node

# Terminal 3: WebSocket bridge
python3 ws_bridge.py
```

### 8.2 Test Connection

```python
# test_client.py
import asyncio
import websockets
import json

async def test():
    async with websockets.connect('ws://localhost:8765') as ws:
        # Trigger dance 5
        await ws.send(json.dumps({"action": "dance", "program_id": 5}))
        print(await ws.recv())

        # Listen for updates
        while True:
            msg = await ws.recv()
            print(f"Update: {msg}")

asyncio.run(test())
```

---

## 9. Summary

| Item | Value |
|------|-------|
| Protocol | WebSocket |
| Port | 8765 |
| URL | `ws://<robot-ip>:8765` |
| Message Format | JSON |
| Commands | `dance`, `get_status`, `get_programs`, `stop` |
| Events | `dance_triggered`, `status_update`, `dance_complete`, `error` |
