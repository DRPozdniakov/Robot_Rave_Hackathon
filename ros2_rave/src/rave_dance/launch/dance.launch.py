#!/usr/bin/env python3
"""
Launch file for Piper Rave Dance System.

Launches:
- dance_selector_node: Handles dance commands (Int32, 0-19)
- motion_executor: Executes joint trajectories
"""

import os
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    # Get package share directory
    pkg_share = get_package_share_directory('rave_dance')
    motions_dir = os.path.join(pkg_share, 'motions')

    # Launch arguments
    controller_name_arg = DeclareLaunchArgument(
        'controller_name',
        default_value='/joint_trajectory_controller',
        description='Name of the joint trajectory controller'
    )

    velocity_scaling_arg = DeclareLaunchArgument(
        'velocity_scaling',
        default_value='1.0',
        description='Velocity scaling factor (0.1-2.0)'
    )

    joint_states_topic_arg = DeclareLaunchArgument(
        'joint_states_topic',
        default_value='/joint_states',
        description='Joint states topic (use /joint_states_single for real Piper)'
    )

    # Dance Selector Node
    dance_selector_node = Node(
        package='rave_dance',
        executable='dance_selector_node',
        name='dance_selector_node',
        output='screen',
        parameters=[{
            'motions_dir': motions_dir,
        }]
    )

    # Motion Executor Node
    motion_executor_node = Node(
        package='rave_dance',
        executable='motion_executor',
        name='motion_executor',
        output='screen',
        parameters=[{
            'controller_name': LaunchConfiguration('controller_name'),
            'velocity_scaling': LaunchConfiguration('velocity_scaling'),
            'joint_states_topic': LaunchConfiguration('joint_states_topic'),
            'joint_names': ['joint1', 'joint2', 'joint3', 'joint4', 'joint5', 'joint6'],
            'enable_safety_checks': True,
            'clamp_to_limits': True,
        }]
    )

    return LaunchDescription([
        controller_name_arg,
        velocity_scaling_arg,
        joint_states_topic_arg,
        dance_selector_node,
        motion_executor_node,
    ])
