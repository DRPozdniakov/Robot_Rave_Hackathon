#!/usr/bin/env python3
"""
Complete Piper Dance Simulation Launch File.

Launches:
1. Gazebo with Piper robot and ros2_control
2. Dance system (dance_selector_node + motion_executor)

Usage:
  ros2 launch agile_piper_bringup piper_dance_sim.launch.py

Then send dance commands:
  ros2 topic pub /dance_command std_msgs/msg/Int32 "{data: 0}"
"""

import os
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    TimerAction,
)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    # Package directories
    pkg_gazebo = get_package_share_directory('agile_piper_gazebo')
    pkg_dance = get_package_share_directory('rave_dance')

    # Launch arguments
    use_sim_time = LaunchConfiguration('use_sim_time', default='true')
    velocity_scaling = LaunchConfiguration('velocity_scaling', default='1.0')

    declare_use_sim_time = DeclareLaunchArgument(
        'use_sim_time',
        default_value='true',
        description='Use simulation time'
    )

    declare_velocity_scaling = DeclareLaunchArgument(
        'velocity_scaling',
        default_value='1.0',
        description='Velocity scaling for dance motions'
    )

    # Include Gazebo simulation
    gazebo_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([
            os.path.join(pkg_gazebo, 'launch', 'piper_gazebo.launch.py')
        ]),
        launch_arguments={
            'use_sim_time': use_sim_time,
        }.items()
    )

    # Include Dance system (delayed to allow controllers to start)
    dance_launch = TimerAction(
        period=15.0,  # Wait 15 seconds for Gazebo and controllers
        actions=[
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource([
                    os.path.join(pkg_dance, 'launch', 'dance.launch.py')
                ]),
                launch_arguments={
                    'velocity_scaling': velocity_scaling,
                    'controller_name': '/joint_trajectory_controller',
                    'joint_states_topic': '/joint_states',
                }.items()
            )
        ]
    )

    return LaunchDescription([
        declare_use_sim_time,
        declare_velocity_scaling,
        gazebo_launch,
        dance_launch,
    ])
