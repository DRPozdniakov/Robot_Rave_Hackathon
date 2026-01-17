# Piper Dance System - Complete Launch Instructions

---

## Terminal 1: Gazebo Simulation

```bash
conda deactivate
source /opt/ros/humble/setup.bash
source /home/latoff/ros2_rave/install/setup.bash
ros2 launch piper_gazebo piper_no_gripper_gazebo.launch.py
```

**If robot doesn't spawn, run this in Terminal 2:**
```bash
source /opt/ros/humble/setup.bash
source /home/latoff/ros2_rave/install/setup.bash
/usr/bin/python3 /opt/ros/humble/lib/gazebo_ros/spawn_entity.py -topic robot_description -entity piper
```

**Wait for "Successfully loaded controller" messages**

---

## Terminal 2: Dance System

```bash
conda deactivate
source /opt/ros/humble/setup.bash
source /home/latoff/ros2_rave/install/setup.bash
ros2 launch rave_dance dance.launch.py controller_name:=/arm_controller
```

---

## Terminal 3: WebSocket Bridge

```bash
conda deactivate
source /opt/ros/humble/setup.bash
source /home/latoff/ros2_rave/install/setup.bash
ros2 run rave_dance ws_bridge
```

**Listens on ws://192.168.5.10:8765**

---

## Terminal 4: Send Dance Commands

### Via ROS:
```bash
source /home/latoff/ros2_rave/install/setup.bash
ros2 topic pub --once /dance_command std_msgs/msg/Int32 "{data: 0}"
```

### Via WebSocket:
```bash
echo '{"action": "dance", "program_id": 0}' | websocat ws://localhost:8765
```

---

## Available Dances (0-19)

| ID | Name | ID | Name |
|----|------|----|------|
| 0 | Intro Rise | 10 | Robot |
| 1 | Arm Wave | 11 | Bass Drop |
| 2 | Mil Windmill | 12 | Pump |
| 3 | Piston Pump | 13 | Sweep |
| 4 | Glide Sweep | 14 | Twist |
| 5 | Snake | 15 | Double Tap |
| 6 | Points | 16 | Cross |
| 7 | Lock & Pop | 17 | Reach |
| 8 | Wrist Roll | 18 | Combo |
| 9 | Figure Eight | 19 | Finale |
