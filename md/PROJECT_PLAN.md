# Rave - Agile Piper Dance Robot

## Project Overview
**Hackathon Duration:** 24 hours
**Robot:** Agile Piper (Manipulator)
**Framework:** ROS 2 Humble
**Simulation:** Gazebo + URDF from manufacturer

### MVP Goal
Execute 1 of 20 predefined dance movement programs on the manipulator, triggered by an integer command (0-19) from an external application.

### Development Approach
1. **Phase A:** Build & test everything in Gazebo simulation
2. **Phase B:** Deploy same code to real Agile Piper robot

---

## System Architecture

```
                           ┌─────────────────────────────────────────────┐
                           │            ROS 2 HUMBLE                     │
                           │                                             │
┌─────────────┐            │  ┌──────────────┐    ┌──────────────────┐  │
│  External   │  int 0-19  │  │   Dance      │    │  Motion          │  │
│  App        │───────────────▶  Selector    │───▶│  Executor        │  │
└─────────────┘            │  │   Node       │    │  Node            │  │
                           │  └──────────────┘    └────────┬─────────┘  │
                           │                               │            │
                           │         ┌─────────────────────┼────────┐   │
                           │         │                     ▼        │   │
                           │         │  ┌──────────────────────┐    │   │
                           │         │  │ JointTrajectory      │    │   │
                           │         │  │ Controller           │    │   │
                           │         │  └──────────┬───────────┘    │   │
                           │         │             │                │   │
                           │         │    ┌────────┴────────┐       │   │
                           │         │    ▼                 ▼       │   │
                           │         │ ┌───────┐      ┌──────────┐  │   │
                           │         │ │GAZEBO │      │REAL ROBOT│  │   │
                           │         │ │(sim)  │      │(hardware)│  │   │
                           │         │ └───────┘      └──────────┘  │   │
                           │         │     ros2_control             │   │
                           │         └──────────────────────────────┘   │
                           └─────────────────────────────────────────────┘
```

### Key Principle: Same Code for Sim & Real
- Motion definitions are hardware-agnostic (joint trajectories)
- ros2_control switches between Gazebo plugin and real hardware interface
- Only launch file changes between sim and real

---

## Piper Robot Setup

### Official Repository
**GitHub:** https://github.com/agilexrobotics/piper_ros/tree/humble
**Manufacturer:** AgileX Robotics

### Clone & Install
```bash
mkdir -p ~/rave_ws/src
cd ~/rave_ws/src

# Clone official Piper ROS 2 package
git clone -b humble https://github.com/agilexrobotics/piper_ros.git

# Install dependencies
pip3 install python-can scipy piper_sdk
sudo apt install ros-humble-ros2-control ros-humble-ros2-controllers
sudo apt install ros-humble-controller-manager ros-humble-moveit

# Build
cd ~/rave_ws && colcon build && source install/setup.bash
```

### Official Package Structure (from piper_ros)
```
piper_ros/src/
├── piper/                  # Core control node
├── piper_control/          # Control implementation
├── piper_description/      # URDF models ← Robot description
│   └── urdf/
│       ├── piper_description.urdf      # Current (firmware >= S-V1.6-3)
│       └── piper_description_old.urdf  # Legacy firmware
├── piper_msgs/             # Custom messages
├── piper_moveit/           # MoveIt2 integration
└── piper_sim/              # Simulation package
```

### Our Dance Package (add to same workspace)
```
rave_ws/src/
├── piper_ros/              # Official (cloned from GitHub)
│   └── ...
│
└── rave_dance/             # Our dance logic package
    ├── rave_dance/
    │   ├── __init__.py
    │   ├── dance_selector_node.py
    │   ├── motion_executor.py
    │   └── motions/
    │       ├── program_00_wave.yaml
    │       ├── program_01_nod.yaml
    │       └── ...
    ├── launch/
    │   ├── dance_sim.launch.py
    │   └── dance_real.launch.py
    ├── config/
    │   └── dance_params.yaml
    ├── package.xml
    └── setup.py
```

### Piper Joint Names (6-DOF)
```
joint1 - Base rotation
joint2 - Shoulder
joint3 - Elbow
joint4 - Wrist 1
joint5 - Wrist 2
joint6 - Wrist 3
```

---

## Motion Definition & Storage

### Motion File Format (YAML)
Each dance program is saved as a YAML file with waypoints:

```yaml
# motions/program_00_wave.yaml
name: "wave"
id: 0
duration: 3.0
description: "Friendly wave gesture"

waypoints:
  - time: 0.0
    positions: [0.0, -0.5, 1.0, 0.0, 0.5, 0.0]   # 6 joints
    velocities: [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]

  - time: 0.5
    positions: [0.0, -0.3, 0.8, 0.0, 0.8, 0.3]
    velocities: [0.0, 0.1, -0.1, 0.0, 0.2, 0.2]

  - time: 1.0
    positions: [0.0, -0.3, 0.8, 0.0, 0.8, -0.3]
    velocities: [0.0, 0.0, 0.0, 0.0, 0.0, -0.3]

  # ... more waypoints

  - time: 3.0
    positions: [0.0, -0.5, 1.0, 0.0, 0.5, 0.0]  # Return to home
    velocities: [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]

joint_names:
  - joint1
  - joint2
  - joint3
  - joint4
  - joint5
  - joint6
```

### Motion Creation Workflow

```
┌─────────────────────────────────────────────────────────────┐
│                   MOTION CREATION                           │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Option A: Manual Definition                                │
│  ┌──────────┐    ┌──────────┐    ┌──────────┐             │
│  │ Edit     │───▶│ Load in  │───▶│ Test in  │             │
│  │ YAML     │    │ Sim      │    │ Gazebo   │             │
│  └──────────┘    └──────────┘    └──────────┘             │
│                                       │                     │
│                                       ▼                     │
│                                  ┌──────────┐              │
│                                  │ Refine   │◀─────┐       │
│                                  │ & Save   │──────┘       │
│                                  └──────────┘              │
│                                                             │
│  Option B: Teach Mode (if time permits)                    │
│  ┌──────────┐    ┌──────────┐    ┌──────────┐             │
│  │ Jog robot│───▶│ Record   │───▶│ Save to  │             │
│  │ in sim   │    │ waypoints│    │ YAML     │             │
│  └──────────┘    └──────────┘    └──────────┘             │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## Communication Interface

### Topic: `/dance_command`
- **Type:** `std_msgs/msg/Int32`
- **Values:** 0-19 (program ID)
- **Behavior:** Triggers corresponding program execution

### Topic: `/dance_status`
- **Type:** `std_msgs/msg/String`
- **Values:** "idle", "executing", "error"
- **Purpose:** External app can check robot state

### Service: `/trigger_dance` (alternative)
- **Type:** Custom service
- **Request:** `int32 program_id`
- **Response:** `bool success, string message`

---

## Dance Programs (0-19)

| ID | Name | Description | Duration | Priority |
|----|------|-------------|----------|----------|
| 0 | Wave | Simple wave gesture | 3s | MVP |
| 1 | Nod | Up-down nodding motion | 2s | MVP |
| 2 | Circle | Circular end-effector path | 4s | MVP |
| 3 | Figure8 | Figure-8 trajectory | 5s | Secondary |
| 4 | Shake | Side-to-side shake | 2s | MVP |
| 5 | Bow | Bow down and up | 3s | MVP |
| 6 | Spiral | Spiral outward motion | 4s | Secondary |
| 7 | Zigzag | Zigzag pattern | 3s | Secondary |
| 8 | Pulse | Extend/retract pulsing | 2s | MVP |
| 9 | Sweep | Wide horizontal sweep | 4s | MVP |
| 10 | Twist | Joint rotation twist | 3s | MVP |
| 11 | Dab | Dab pose motion | 2s | Secondary |
| 12 | Robot | Classic robot dance | 4s | MVP |
| 13 | Smooth | Smooth flowing motion | 5s | Secondary |
| 14 | Sharp | Sharp staccato moves | 3s | Secondary |
| 15 | Low | Low position dance | 4s | Secondary |
| 16 | High | High position dance | 4s | Secondary |
| 17 | Fast | Quick movements | 2s | Secondary |
| 18 | Slow | Slow graceful motion | 6s | Secondary |
| 19 | Finale | Combination finale | 8s | MVP |

---

## Revised Task Breakdown (24 hours)

### Phase 1: Simulation Setup (Hours 0-5)
- [ ] Set up ROS 2 workspace
- [ ] Download/configure Agile Piper URDF
- [ ] Create Gazebo world (simple floor)
- [ ] Configure ros2_control for Gazebo
- [ ] Launch robot in Gazebo & verify joints move
- [ ] Create rave_dance package skeleton

### Phase 2: Core Nodes (Hours 5-8)
- [ ] Implement dance_selector_node.py
- [ ] Implement motion_executor.py
- [ ] Create motion YAML loader
- [ ] Test with single hardcoded motion
- [ ] Verify /dance_command topic works

### Phase 3: Motion Creation (Hours 8-16)
- [ ] Define motion YAML template
- [ ] Create program_00_wave.yaml
- [ ] Test wave in Gazebo
- [ ] Create remaining MVP programs (9 more)
- [ ] Test all MVP programs
- [ ] Create secondary programs (if time)

### Phase 4: Integration & Polish (Hours 16-20)
- [ ] External app integration test
- [ ] Add /dance_status feedback
- [ ] Handle edge cases
- [ ] Fine-tune motion timing
- [ ] Full simulation demo run

### Phase 5: Real Robot (Hours 20-24)
- [ ] Configure ros2_control for real hardware
- [ ] Test connection to real Agile Piper
- [ ] Run MVP programs on real robot
- [ ] Fine-tune for real hardware
- [ ] Final demo preparation

---

## Quick Reference Commands

```bash
# ===== BUILD =====
cd ~/rave_ws && colcon build --symlink-install
source install/setup.bash

# ===== VIEW ROBOT (RViz only, no hardware) =====
ros2 launch piper_description display_piper.launch.py

# ===== SIMULATION =====
# Use piper_sim package for Gazebo simulation
ros2 launch piper_sim [check available launch files]

# ===== REAL ROBOT =====
# Single arm with RViz
ros2 launch piper start_single_piper_rviz.launch.py

# Single arm control only
ros2 launch piper start_single_piper.launch.py

# ===== MOVEIT2 =====
ros2 launch piper_moveit_config_v5 demo.launch.py

# ===== DANCE COMMANDS =====
# Launch dance node
ros2 launch rave_dance dance.launch.py

# Trigger dance program 5
ros2 topic pub --once /dance_command std_msgs/Int32 "{data: 5}"

# Check dance status
ros2 topic echo /dance_status

# ===== PIPER TOPICS =====
# Joint states feedback
ros2 topic echo /joint_states_single

# Arm status
ros2 topic echo /arm_status

# End effector pose
ros2 topic echo /end_pose

# ===== DEBUG =====
ros2 topic list
ros2 control list_controllers
```

---

## Risk Register

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| URDF issues | Medium | High | Test early, simplify if needed |
| Gazebo physics unstable | Medium | Medium | Use simple world, tune parameters |
| Motion timing off | High | Medium | Iterate in sim before real robot |
| Real robot behaves differently | Medium | High | Conservative velocities, test carefully |
| Time overrun | High | Medium | Focus on MVP 10 programs |

---

## Definition of Done

### Simulation MVP
- [ ] Gazebo launches with Agile Piper
- [ ] 10 dance programs work in simulation
- [ ] /dance_command triggers programs correctly
- [ ] Motions saved as reusable YAML files

### Real Robot MVP
- [ ] Same code runs on real hardware
- [ ] At least 5 programs demonstrated on real robot
- [ ] Safe operation (no collisions, smooth motion)

---

## Team Notes

- ROS programming handled separately
- This document tracks project management only
- Update task checkboxes as work progresses
- **Simulation first, real robot second**
