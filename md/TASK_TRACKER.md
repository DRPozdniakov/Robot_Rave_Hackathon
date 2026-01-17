# Hackathon Task Tracker

**Start Time:** _______________
**End Time:** _______________

---

## Phase 1: Simulation Setup (Hours 0-5)

### Environment Setup
| Time | Task | Status | Notes |
|------|------|--------|-------|
| 0:00 | Create ROS 2 workspace | ⬜ | `mkdir -p ~/rave_ws/src` |
| 0:15 | Install Gazebo dependencies | ⬜ | `sudo apt install ros-humble-gazebo-ros-pkgs` |
| 0:30 | Download Agile Piper URDF | ⬜ | From manufacturer |
| 1:00 | Place URDF in agile_piper_description | ⬜ | Check mesh paths |

### Gazebo Configuration
| Time | Task | Status | Notes |
|------|------|--------|-------|
| 1:30 | Create agile_piper_gazebo package | ⬜ | |
| 2:00 | Create simple world file | ⬜ | dance_floor.world |
| 2:30 | Configure ros2_control YAML | ⬜ | JointTrajectoryController |
| 3:00 | Create sim.launch.py | ⬜ | |
| 3:30 | Test: Robot spawns in Gazebo | ⬜ | Visual check |
| 4:00 | Test: Joints respond to commands | ⬜ | `ros2 topic pub` |
| 4:30 | Document actual joint names | ⬜ | Update motion template |

**Phase 1 Complete:** ⬜

---

## Phase 2: Core Nodes (Hours 5-8)

### Dance Selector Node
| Time | Task | Status | Notes |
|------|------|--------|-------|
| 5:00 | Create rave_dance package | ⬜ | `ros2 pkg create` |
| 5:15 | Implement dance_selector_node.py | ⬜ | |
| 5:30 | Add /dance_command subscriber | ⬜ | std_msgs/Int32 |
| 5:45 | Add /dance_status publisher | ⬜ | std_msgs/String |
| 6:00 | Test: Node starts without errors | ⬜ | |

### Motion Executor
| Time | Task | Status | Notes |
|------|------|--------|-------|
| 6:15 | Implement motion_executor.py | ⬜ | |
| 6:30 | Add YAML motion loader | ⬜ | Load from motions/ folder |
| 6:45 | Implement trajectory publisher | ⬜ | JointTrajectory msg |
| 7:00 | Connect to JointTrajectoryController | ⬜ | Action client |
| 7:30 | Test: Single hardcoded motion | ⬜ | |

### Integration Test
| Time | Task | Status | Notes |
|------|------|--------|-------|
| 7:45 | Test: /dance_command triggers motion | ⬜ | End-to-end |
| 8:00 | Test: Status updates correctly | ⬜ | idle/executing |

**Phase 2 Complete:** ⬜

---

## Phase 3: Motion Creation (Hours 8-16)

### Motion Definition Setup
| Time | Task | Status | Notes |
|------|------|--------|-------|
| 8:00 | Update motion_template.yaml | ⬜ | Real joint names/limits |
| 8:15 | Test template loads correctly | ⬜ | |

### MVP Dance Programs (10 programs)
| ID | Name | Created | Tested in Sim | Notes |
|----|------|---------|---------------|-------|
| 0 | Wave | ⬜ | ⬜ | Priority 1 |
| 1 | Nod | ⬜ | ⬜ | Priority 2 |
| 4 | Shake | ⬜ | ⬜ | Priority 3 |
| 5 | Bow | ⬜ | ⬜ | Priority 4 |
| 2 | Circle | ⬜ | ⬜ | Priority 5 |
| 10 | Twist | ⬜ | ⬜ | Priority 6 |
| 12 | Robot | ⬜ | ⬜ | Priority 7 |
| 8 | Pulse | ⬜ | ⬜ | Priority 8 |
| 9 | Sweep | ⬜ | ⬜ | Priority 9 |
| 19 | Finale | ⬜ | ⬜ | Priority 10 |

**MVP Programs Complete (10/10):** ⬜

### Secondary Programs (if time permits)
| ID | Name | Created | Tested | Notes |
|----|------|---------|--------|-------|
| 3 | Figure8 | ⬜ | ⬜ | |
| 6 | Spiral | ⬜ | ⬜ | |
| 7 | Zigzag | ⬜ | ⬜ | |
| 11 | Dab | ⬜ | ⬜ | |
| 13 | Smooth | ⬜ | ⬜ | |
| 14 | Sharp | ⬜ | ⬜ | |
| 15 | Low | ⬜ | ⬜ | |
| 16 | High | ⬜ | ⬜ | |
| 17 | Fast | ⬜ | ⬜ | |
| 18 | Slow | ⬜ | ⬜ | |

**Phase 3 Complete:** ⬜

---

## Phase 4: Integration & Polish (Hours 16-20)

### External App Integration
| Time | Task | Status | Notes |
|------|------|--------|-------|
| 16:00 | Define external app interface | ⬜ | TCP/roslibpy? |
| 16:30 | Implement connection handler | ⬜ | |
| 17:00 | Test: External app → robot moves | ⬜ | |

### Edge Cases & Safety
| Time | Task | Status | Notes |
|------|------|--------|-------|
| 17:30 | Handle invalid program ID | ⬜ | Reject gracefully |
| 17:45 | Handle command while executing | ⬜ | Queue/reject? |
| 18:00 | Add velocity limits | ⬜ | Safety |
| 18:15 | Test emergency stop | ⬜ | |

### Polish
| Time | Task | Status | Notes |
|------|------|--------|-------|
| 18:30 | Fine-tune motion timing | ⬜ | |
| 19:00 | Fine-tune motion positions | ⬜ | |
| 19:30 | Full simulation demo run | ⬜ | All 10 MVP |
| 20:00 | Fix any issues found | ⬜ | |

**Phase 4 Complete:** ⬜

---

## Phase 5: Real Robot (Hours 20-24)

### Hardware Setup
| Time | Task | Status | Notes |
|------|------|--------|-------|
| 20:00 | Configure ros2_control for real HW | ⬜ | Update YAML |
| 20:30 | Create dance_real.launch.py | ⬜ | |
| 21:00 | Connect to real Agile Piper | ⬜ | Test connection |
| 21:15 | Verify joint feedback | ⬜ | `ros2 topic echo` |

### Real Robot Testing
| ID | Name | Tested on Real | Notes |
|----|------|----------------|-------|
| 0 | Wave | ⬜ | Test first |
| 1 | Nod | ⬜ | |
| 4 | Shake | ⬜ | |
| 5 | Bow | ⬜ | |
| 2 | Circle | ⬜ | |

### Final Preparation
| Time | Task | Status | Notes |
|------|------|--------|-------|
| 23:00 | Create demo script | ⬜ | Sequence of programs |
| 23:15 | Practice demo | ⬜ | |
| 23:30 | Final documentation | ⬜ | |
| 23:45 | Prepare presentation | ⬜ | |
| 24:00 | **DEMO TIME** | ⬜ | |

**Phase 5 Complete:** ⬜

---

## Blockers & Issues Log

| Time | Issue | Resolution | Resolved |
|------|-------|------------|----------|
| | | | ⬜ |
| | | | ⬜ |
| | | | ⬜ |

---

## Quick Status

| Metric | Count |
|--------|-------|
| Simulation Working | ⬜ Yes / ⬜ No |
| MVP Programs Done | /10 |
| Programs Tested in Sim | /10 |
| Programs Tested on Real | /10 |
| Blockers Open | |

---

## Key Commands Reference

```bash
# ========== BUILD ==========
cd ~/rave_ws && colcon build --symlink-install

# ========== SIMULATION ==========
# Terminal 1: Launch Gazebo with robot
ros2 launch agile_piper_gazebo sim.launch.py

# Terminal 2: Launch dance nodes
ros2 launch rave_dance dance_sim.launch.py

# ========== TRIGGER DANCES ==========
# Trigger program 0 (Wave)
ros2 topic pub --once /dance_command std_msgs/Int32 "{data: 0}"

# Check status
ros2 topic echo /dance_status

# ========== REAL ROBOT ==========
ros2 launch rave_dance dance_real.launch.py

# ========== DEBUG ==========
# List all topics
ros2 topic list

# Check joint states
ros2 topic echo /joint_states

# Check controller status
ros2 control list_controllers
```

---

## Demo Checklist

### Simulation Demo
- [ ] Gazebo launches cleanly
- [ ] Robot visible in world
- [ ] All 10 MVP programs play
- [ ] External trigger works
- [ ] No crashes

### Real Robot Demo
- [ ] Robot powered and connected
- [ ] ROS nodes running
- [ ] Emergency stop accessible
- [ ] Tested key programs
- [ ] Backup plan ready (show sim if robot fails)
