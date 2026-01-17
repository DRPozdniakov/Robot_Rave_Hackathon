# Gazebo Simulation Setup Guide

## Prerequisites

### System Requirements
- Ubuntu 22.04 (recommended) or Windows with WSL2
- ROS 2 Humble installed
- Gazebo Ignition or Gazebo Classic

### Install Dependencies

```bash
# ROS 2 Gazebo packages
sudo apt update
sudo apt install ros-humble-gazebo-ros-pkgs
sudo apt install ros-humble-gazebo-ros2-control
sudo apt install ros-humble-ros2-control
sudo apt install ros-humble-ros2-controllers

# Additional tools
sudo apt install ros-humble-xacro
sudo apt install ros-humble-robot-state-publisher
sudo apt install ros-humble-joint-state-publisher-gui
```

---

## Step 1: Create Workspace

```bash
# Create workspace
mkdir -p ~/rave_ws/src
cd ~/rave_ws/src

# Clone/copy your packages here
# - agile_piper_description (URDF from manufacturer)
# - agile_piper_gazebo (simulation config)
# - rave_dance (dance logic)
```

---

## Step 2: Robot Description Package

### Structure
```
agile_piper_description/
├── urdf/
│   ├── agile_piper.urdf.xacro       # Main robot description
│   └── agile_piper.ros2_control.xacro  # ros2_control config
├── meshes/
│   ├── visual/                       # Visual meshes (STL/DAE)
│   └── collision/                    # Collision meshes (simplified)
├── launch/
│   └── view_robot.launch.py          # RViz visualization
├── config/
│   └── rviz_config.rviz
├── package.xml
└── CMakeLists.txt
```

### Verify URDF

```bash
# Check URDF syntax
ros2 run xacro xacro agile_piper.urdf.xacro > /tmp/robot.urdf
check_urdf /tmp/robot.urdf

# View in RViz
ros2 launch agile_piper_description view_robot.launch.py
```

---

## Step 3: Gazebo Simulation Package

### Structure
```
agile_piper_gazebo/
├── worlds/
│   └── dance_floor.world
├── launch/
│   └── sim.launch.py
├── config/
│   └── gazebo_controllers.yaml
├── package.xml
└── CMakeLists.txt
```

### World File (worlds/dance_floor.world)

```xml
<?xml version="1.0" ?>
<sdf version="1.6">
  <world name="dance_floor">
    <!-- Lighting -->
    <include>
      <uri>model://sun</uri>
    </include>

    <!-- Ground plane -->
    <include>
      <uri>model://ground_plane</uri>
    </include>

    <!-- Optional: Dance floor texture -->
    <model name="dance_floor">
      <static>true</static>
      <pose>0 0 0.001 0 0 0</pose>
      <link name="floor">
        <visual name="visual">
          <geometry>
            <plane>
              <normal>0 0 1</normal>
              <size>5 5</size>
            </plane>
          </geometry>
          <material>
            <ambient>0.3 0.3 0.3 1</ambient>
            <diffuse>0.5 0.5 0.5 1</diffuse>
          </material>
        </visual>
      </link>
    </model>
  </world>
</sdf>
```

### Controllers Config (config/gazebo_controllers.yaml)

```yaml
controller_manager:
  ros__parameters:
    update_rate: 100  # Hz

    joint_state_broadcaster:
      type: joint_state_broadcaster/JointStateBroadcaster

    joint_trajectory_controller:
      type: joint_trajectory_controller/JointTrajectoryController

joint_trajectory_controller:
  ros__parameters:
    joints:
      - piper_joint1
      - piper_joint2
      - piper_joint3
      - piper_joint4
      - piper_joint5
      - piper_joint6

    command_interfaces:
      - position

    state_interfaces:
      - position
      - velocity

    state_publish_rate: 50.0
    action_monitor_rate: 20.0

    allow_partial_joints_goal: false
    open_loop_control: true

    constraints:
      stopped_velocity_tolerance: 0.01
      goal_time: 0.0
```

### Launch File (launch/sim.launch.py)

```python
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, ExecuteProcess
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory
import os

def generate_launch_description():
    pkg_description = get_package_share_directory('agile_piper_description')
    pkg_gazebo = get_package_share_directory('agile_piper_gazebo')

    # Robot description
    urdf_file = os.path.join(pkg_description, 'urdf', 'agile_piper.urdf.xacro')

    # World file
    world_file = os.path.join(pkg_gazebo, 'worlds', 'dance_floor.world')

    # Controllers config
    controllers_file = os.path.join(pkg_gazebo, 'config', 'gazebo_controllers.yaml')

    return LaunchDescription([
        # Start Gazebo
        ExecuteProcess(
            cmd=['gazebo', '--verbose', world_file, '-s', 'libgazebo_ros_factory.so'],
            output='screen'
        ),

        # Robot state publisher
        Node(
            package='robot_state_publisher',
            executable='robot_state_publisher',
            parameters=[{'robot_description': open(urdf_file).read()}],
            output='screen'
        ),

        # Spawn robot in Gazebo
        Node(
            package='gazebo_ros',
            executable='spawn_entity.py',
            arguments=['-entity', 'agile_piper', '-topic', 'robot_description'],
            output='screen'
        ),

        # Load controllers
        Node(
            package='controller_manager',
            executable='spawner',
            arguments=['joint_state_broadcaster', '--controller-manager', '/controller_manager'],
        ),
        Node(
            package='controller_manager',
            executable='spawner',
            arguments=['joint_trajectory_controller', '--controller-manager', '/controller_manager'],
        ),
    ])
```

---

## Step 4: Test Simulation

### Launch
```bash
# Terminal 1: Build and source
cd ~/rave_ws
colcon build
source install/setup.bash

# Terminal 1: Launch simulation
ros2 launch agile_piper_gazebo sim.launch.py
```

### Verify

```bash
# Terminal 2: Check topics
ros2 topic list

# Expected topics:
# /joint_states
# /joint_trajectory_controller/joint_trajectory
# /joint_trajectory_controller/state
# /tf
# /tf_static

# Check joint states
ros2 topic echo /joint_states

# Check controllers
ros2 control list_controllers
```

### Test Motion

```bash
# Send test trajectory
ros2 action send_goal /joint_trajectory_controller/follow_joint_trajectory \
  control_msgs/action/FollowJointTrajectory \
  "{
    trajectory: {
      joint_names: [piper_joint1, piper_joint2, piper_joint3, piper_joint4, piper_joint5, piper_joint6],
      points: [
        {positions: [0.5, 0.0, 0.0, 0.0, 0.0, 0.0], time_from_start: {sec: 2, nanosec: 0}},
        {positions: [0.0, 0.0, 0.0, 0.0, 0.0, 0.0], time_from_start: {sec: 4, nanosec: 0}}
      ]
    }
  }"
```

---

## Step 5: Add ros2_control to URDF

If not already in the URDF, add ros2_control tags:

```xml
<!-- Add to URDF for Gazebo simulation -->
<ros2_control name="GazeboSystem" type="system">
  <hardware>
    <plugin>gazebo_ros2_control/GazeboSystem</plugin>
  </hardware>

  <joint name="piper_joint1">
    <command_interface name="position"/>
    <state_interface name="position"/>
    <state_interface name="velocity"/>
  </joint>

  <!-- Repeat for all joints -->
</ros2_control>

<!-- Gazebo plugin -->
<gazebo>
  <plugin filename="libgazebo_ros2_control.so" name="gazebo_ros2_control">
    <parameters>$(find agile_piper_gazebo)/config/gazebo_controllers.yaml</parameters>
  </plugin>
</gazebo>
```

---

## Troubleshooting

### Robot doesn't appear in Gazebo
- Check URDF/xacro for errors
- Verify mesh paths are correct
- Check Gazebo console for error messages

### Joints don't move
- Verify controllers are loaded: `ros2 control list_controllers`
- Check joint names match between URDF and controller config
- Ensure ros2_control plugin is in URDF

### Physics unstable
- Reduce update_rate in controllers
- Add damping to joints in URDF
- Simplify collision meshes

### Performance issues
- Use simplified collision meshes
- Reduce Gazebo physics update rate
- Disable shadows in Gazebo

---

## Quick Validation Checklist

- [ ] Gazebo launches without errors
- [ ] Robot visible and standing correctly
- [ ] `ros2 topic list` shows expected topics
- [ ] `ros2 control list_controllers` shows active controllers
- [ ] Test trajectory moves the robot
- [ ] No physics glitches (robot stays stable)
