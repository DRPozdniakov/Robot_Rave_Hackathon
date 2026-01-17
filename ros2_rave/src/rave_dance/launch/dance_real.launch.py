#!/usr/bin/env python3
"""
Launch file for Piper Dance System on REAL robot.
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory
import os


def generate_launch_description():
    pkg_share = get_package_share_directory('rave_dance')
    motions_dir = os.path.join(pkg_share, 'motions')

    # Launch arguments
    velocity_scaling = LaunchConfiguration('velocity_scaling', default='1.0')

    declare_velocity_scaling = DeclareLaunchArgument(
        'velocity_scaling',
        default_value='1.0',
        description='Velocity scaling factor for motions'
    )

    # Dance selector node
    dance_selector = Node(
        package='rave_dance',
        executable='dance_selector_node',
        name='dance_selector_node',
        output='screen',
        parameters=[{
            'motions_directory': motions_dir,
        }]
    )

    # Motion executor for REAL robot
    motion_executor = Node(
        package='rave_dance',
        executable='motion_executor_real',
        name='motion_executor_real',
        output='screen',
        parameters=[{
            'velocity_scaling': velocity_scaling,
        }]
    )

    return LaunchDescription([
        declare_velocity_scaling,
        dance_selector,
        motion_executor,
    ])
