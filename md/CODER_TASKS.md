# Coder Tasks - Piper Dance Robot

## Overview
Implement a ROS 2 system that executes 1 of 20 predefined dance programs on the Piper robot, triggered by an integer command (0-19) from an external application.

---

## Task 1: Environment Setup
**Priority:** Critical | **Estimated Complexity:** Low

### 1.1 Create Workspace
```bash
mkdir -p ~/rave_ws/src
cd ~/rave_ws/src
```

### 1.2 Clone Piper ROS 2 Package
```bash
git clone -b humble https://github.com/agilexrobotics/piper_ros.git
```

### 1.3 Install Dependencies
```bash
pip3 install python-can scipy piper_sdk
sudo apt install ros-humble-ros2-control ros-humble-ros2-controllers
sudo apt install ros-humble-controller-manager
sudo apt install ros-humble-moveit  # optional
```

### 1.4 Build & Test
```bash
cd ~/rave_ws
colcon build
source install/setup.bash

# Test: View robot in RViz
ros2 launch piper_description display_piper.launch.py
```

**Done when:** Robot appears in RViz and joints can be moved with joint_state_publisher_gui

---

## Task 2: Create rave_dance Package
**Priority:** Critical | **Estimated Complexity:** Low

### 2.1 Create Package
```bash
cd ~/rave_ws/src
ros2 pkg create --build-type ament_python rave_dance \
  --dependencies rclpy std_msgs sensor_msgs trajectory_msgs control_msgs
```

### 2.2 Package Structure
Create this structure:
```
rave_dance/
├── rave_dance/
│   ├── __init__.py
│   ├── dance_selector_node.py
│   ├── motion_executor.py
│   └── motions/
│       └── (yaml files go here)
├── launch/
│   └── dance.launch.py
├── config/
│   └── dance_params.yaml
├── package.xml
├── setup.py
└── setup.cfg
```

### 2.3 Update setup.py
```python
from setuptools import setup
import os
from glob import glob

package_name = 'rave_dance'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.py')),
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml')),
        (os.path.join('share', package_name, 'motions'), glob('rave_dance/motions/*.yaml')),
    ],
    install_requires=['setuptools', 'pyyaml'],
    zip_safe=True,
    entry_points={
        'console_scripts': [
            'dance_selector_node = rave_dance.dance_selector_node:main',
        ],
    },
)
```

**Done when:** `colcon build` succeeds without errors

---

## Task 3: Implement dance_selector_node.py
**Priority:** Critical | **Estimated Complexity:** Medium

### 3.1 Core Functionality
- Subscribe to `/dance_command` (std_msgs/Int32)
- Publish to `/dance_status` (std_msgs/String)
- Load motion YAML files from motions/ folder
- Dispatch to motion executor when command received

### 3.2 Implementation Skeleton
```python
#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from std_msgs.msg import Int32, String
import yaml
import os
from ament_index_python.packages import get_package_share_directory

class DanceSelectorNode(Node):
    def __init__(self):
        super().__init__('dance_selector')

        # Publishers
        self.status_pub = self.create_publisher(String, '/dance_status', 10)

        # Subscribers
        self.command_sub = self.create_subscription(
            Int32, '/dance_command', self.command_callback, 10)

        # Load motions
        self.motions = {}
        self.load_motions()

        # State
        self.is_executing = False

        self.publish_status('idle')
        self.get_logger().info('Dance Selector Node started')
        self.get_logger().info(f'Loaded {len(self.motions)} motion programs')

    def load_motions(self):
        """Load all motion YAML files from motions folder"""
        # TODO: Implement - load from package share directory
        pass

    def command_callback(self, msg):
        """Handle incoming dance command"""
        program_id = msg.data

        if self.is_executing:
            self.get_logger().warn(f'Already executing, ignoring command {program_id}')
            return

        if program_id not in self.motions:
            self.get_logger().error(f'Unknown program ID: {program_id}')
            self.publish_status('error')
            return

        self.get_logger().info(f'Executing program {program_id}')
        self.execute_motion(program_id)

    def execute_motion(self, program_id):
        """Execute the motion program"""
        self.is_executing = True
        self.publish_status('executing')

        # TODO: Call motion executor

        self.is_executing = False
        self.publish_status('idle')

    def publish_status(self, status):
        msg = String()
        msg.data = status
        self.status_pub.publish(msg)

def main(args=None):
    rclpy.init(args=args)
    node = DanceSelectorNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
```

### 3.3 Test
```bash
# Terminal 1
ros2 run rave_dance dance_selector_node

# Terminal 2
ros2 topic echo /dance_status

# Terminal 3
ros2 topic pub --once /dance_command std_msgs/Int32 "{data: 0}"
```

**Done when:** Node starts, responds to commands, publishes status

---

## Task 4: Implement motion_executor.py
**Priority:** Critical | **Estimated Complexity:** High

### 4.1 Core Functionality
- Parse motion YAML waypoints
- Convert to JointTrajectory message
- Send to Piper control topic or action server
- Wait for completion

### 4.2 Key Piper Topics
```
# Subscribe (feedback)
/joint_states_single    # Current joint positions

# Publish (control) - check which one Piper uses
/joint_ctrl_single      # Joint control commands
/pos_cmd                # Position commands
```

### 4.3 Implementation Approach

**Option A: Direct Topic Publishing**
```python
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint

def execute_trajectory(self, motion_data):
    traj = JointTrajectory()
    traj.joint_names = motion_data['joint_names']

    for wp in motion_data['waypoints']:
        point = JointTrajectoryPoint()
        point.positions = wp['positions']
        point.velocities = wp.get('velocities', [0.0] * 6)
        point.time_from_start.sec = int(wp['time'])
        point.time_from_start.nanosec = int((wp['time'] % 1) * 1e9)
        traj.points.append(point)

    self.trajectory_pub.publish(traj)
```

**Option B: Action Client (if using JointTrajectoryController)**
```python
from control_msgs.action import FollowJointTrajectory
from rclpy.action import ActionClient

self.action_client = ActionClient(
    self,
    FollowJointTrajectory,
    '/joint_trajectory_controller/follow_joint_trajectory'
)
```

### 4.4 Motion YAML Loader
```python
def load_motion(self, filepath):
    with open(filepath, 'r') as f:
        return yaml.safe_load(f)
```

**Done when:** Robot moves according to waypoints in YAML file

---

## Task 5: Create Motion YAML Files
**Priority:** High | **Estimated Complexity:** Medium

### 5.1 Template Location
Use: `src/rave_dance/motions/motion_template.yaml`

### 5.2 Create MVP Programs (10 total)
Copy template and modify for each:

| File | ID | Description |
|------|-----|-------------|
| program_00_wave.yaml | 0 | Wave gesture |
| program_01_nod.yaml | 1 | Nod up/down |
| program_02_circle.yaml | 2 | Circular motion |
| program_04_shake.yaml | 4 | Side-to-side shake |
| program_05_bow.yaml | 5 | Bow gesture |
| program_08_pulse.yaml | 8 | Extend/retract pulse |
| program_09_sweep.yaml | 9 | Horizontal sweep |
| program_10_twist.yaml | 10 | Wrist twist |
| program_12_robot.yaml | 12 | Robot dance |
| program_19_finale.yaml | 19 | Finale combo |

### 5.3 Testing Each Motion
```bash
# Test individual motion
ros2 topic pub --once /dance_command std_msgs/Int32 "{data: 0}"

# Watch robot in RViz or real hardware
```

**Done when:** All 10 MVP motions execute correctly

---

## Task 6: Create Launch File
**Priority:** Medium | **Estimated Complexity:** Low

### 6.1 Create launch/dance.launch.py
```python
from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        Node(
            package='rave_dance',
            executable='dance_selector_node',
            name='dance_selector',
            output='screen',
            parameters=[{
                'motion_dir': 'motions/',
            }]
        ),
    ])
```

### 6.2 Full System Launch (with Piper)
```python
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory
import os

def generate_launch_description():
    piper_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([
            os.path.join(get_package_share_directory('piper'), 'launch'),
            '/start_single_piper_rviz.launch.py'
        ])
    )

    dance_node = Node(
        package='rave_dance',
        executable='dance_selector_node',
        name='dance_selector',
        output='screen',
    )

    return LaunchDescription([
        piper_launch,
        dance_node,
    ])
```

**Done when:** `ros2 launch rave_dance dance.launch.py` starts full system

---

## Task 7: External App Integration
**Priority:** Medium | **Estimated Complexity:** Low

### 7.1 Simple Test (ros2 topic pub)
```bash
ros2 topic pub --once /dance_command std_msgs/Int32 "{data: 5}"
```

### 7.2 Python Script for External App
```python
#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from std_msgs.msg import Int32

class DanceCommander(Node):
    def __init__(self):
        super().__init__('dance_commander')
        self.pub = self.create_publisher(Int32, '/dance_command', 10)

    def send_command(self, program_id):
        msg = Int32()
        msg.data = program_id
        self.pub.publish(msg)

# Usage
rclpy.init()
commander = DanceCommander()
commander.send_command(5)  # Trigger program 5
```

### 7.3 TCP Socket Option (for non-ROS apps)
```python
import socket
import threading

def tcp_listener(self):
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(('0.0.0.0', 9999))
    server.listen(1)

    while True:
        conn, addr = server.accept()
        data = conn.recv(1024).decode()
        program_id = int(data)
        self.execute_motion(program_id)
        conn.close()
```

**Done when:** External app can trigger dances

---

## Task 8: Safety & Edge Cases
**Priority:** Medium | **Estimated Complexity:** Low

### 8.1 Input Validation
```python
def command_callback(self, msg):
    program_id = msg.data

    # Validate range
    if program_id < 0 or program_id > 19:
        self.get_logger().error(f'Invalid program ID: {program_id} (must be 0-19)')
        return

    # Check if program exists
    if program_id not in self.motions:
        self.get_logger().warn(f'Program {program_id} not loaded')
        return
```

### 8.2 Busy State Handling
```python
if self.is_executing:
    self.get_logger().warn('Robot busy, command ignored')
    return
```

### 8.3 Emergency Stop
```python
def emergency_stop(self):
    # Cancel current trajectory
    # Send robot to safe position
    pass
```

**Done when:** System handles bad input gracefully, no crashes

---

## Task 9: Real Robot Testing
**Priority:** High | **Estimated Complexity:** Medium

### 9.1 CAN Bus Setup
```bash
# Find CAN ports
./find_all_can_port.sh

# Activate CAN
sudo ip link set can0 up type can bitrate 1000000
```

### 9.2 Connect to Real Robot
```bash
ros2 launch piper start_single_piper.launch.py
```

### 9.3 Test Sequence
1. Start with slow, small movements
2. Test program 0 (Wave) first
3. Gradually test other programs
4. Keep emergency stop ready

### 9.4 Fine-tuning
- Adjust velocities if too fast/slow
- Adjust positions if hitting limits
- Adjust timing for smoothness

**Done when:** All MVP programs work on real robot

---

## Task Summary Checklist

| # | Task | Status |
|---|------|--------|
| 1 | Environment Setup | ⬜ |
| 2 | Create rave_dance Package | ⬜ |
| 3 | Implement dance_selector_node.py | ⬜ |
| 4 | Implement motion_executor.py | ⬜ |
| 5 | Create Motion YAML Files (10 MVP) | ⬜ |
| 6 | Create Launch File | ⬜ |
| 7 | External App Integration | ⬜ |
| 8 | Safety & Edge Cases | ⬜ |
| 9 | Real Robot Testing | ⬜ |

---

## Quick Test Commands

```bash
# Build
cd ~/rave_ws && colcon build --packages-select rave_dance
source install/setup.bash

# Run node
ros2 run rave_dance dance_selector_node

# Trigger dance
ros2 topic pub --once /dance_command std_msgs/Int32 "{data: 0}"

# Check status
ros2 topic echo /dance_status

# View joint states
ros2 topic echo /joint_states_single
```

---

## Resources

- **Piper ROS 2:** https://github.com/agilexrobotics/piper_ros/tree/humble
- **Motion Template:** `src/rave_dance/motions/motion_template.yaml`
- **Dance Specs:** `docs/DANCE_PROGRAMS_SPEC.md`
