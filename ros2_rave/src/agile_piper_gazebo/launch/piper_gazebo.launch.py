#!/usr/bin/env python3
"""
Launch Piper robot in Gazebo simulation with ros2_control.
"""

import os
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    ExecuteProcess,
    IncludeLaunchDescription,
    RegisterEventHandler,
    TimerAction,
)
from launch.event_handlers import OnProcessExit, OnProcessStart
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, FindExecutable, LaunchConfiguration
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    # Paths
    pkg_gazebo = get_package_share_directory('agile_piper_gazebo')
    pkg_description = get_package_share_directory('agile_piper_description')
    pkg_gazebo_ros = get_package_share_directory('gazebo_ros')

    # URDF/XACRO file
    xacro_file = os.path.join(pkg_description, 'urdf', 'piper_gazebo.urdf.xacro')

    # World file
    world_file = os.path.join(pkg_gazebo, 'worlds', 'empty.world')

    # Launch arguments
    use_sim_time = LaunchConfiguration('use_sim_time', default='true')

    declare_use_sim_time = DeclareLaunchArgument(
        'use_sim_time',
        default_value='true',
        description='Use simulation time'
    )

    # Process xacro to get robot description
    robot_description_content = Command([
        FindExecutable(name='xacro'), ' ', xacro_file
    ])
    robot_description = {'robot_description': robot_description_content}

    # Robot State Publisher
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher',
        output='screen',
        parameters=[robot_description, {'use_sim_time': use_sim_time}]
    )

    # Start Gazebo server
    gzserver = ExecuteProcess(
        cmd=['gzserver', '--verbose', world_file, '-s', 'libgazebo_ros_init.so', '-s', 'libgazebo_ros_factory.so'],
        output='screen'
    )

    # Start Gazebo client (GUI)
    gzclient = ExecuteProcess(
        cmd=['gzclient'],
        output='screen'
    )

    # Spawn robot - delayed to ensure Gazebo is ready
    spawn_entity = TimerAction(
        period=3.0,
        actions=[
            Node(
                package='gazebo_ros',
                executable='spawn_entity.py',
                arguments=[
                    '-topic', 'robot_description',
                    '-entity', 'piper',
                    '-x', '0.0',
                    '-y', '0.0',
                    '-z', '0.0',
                ],
                output='screen'
            )
        ]
    )

    # Load controllers - delayed to ensure robot is spawned
    load_controllers = TimerAction(
        period=8.0,
        actions=[
            ExecuteProcess(
                cmd=['ros2', 'control', 'load_controller', '--set-state', 'active',
                     'joint_state_broadcaster'],
                output='screen'
            ),
        ]
    )

    load_trajectory_controller = TimerAction(
        period=10.0,
        actions=[
            ExecuteProcess(
                cmd=['ros2', 'control', 'load_controller', '--set-state', 'active',
                     'joint_trajectory_controller'],
                output='screen'
            ),
        ]
    )

    return LaunchDescription([
        declare_use_sim_time,
        robot_state_publisher,
        gzserver,
        gzclient,
        spawn_entity,
        load_controllers,
        load_trajectory_controller,
    ])
