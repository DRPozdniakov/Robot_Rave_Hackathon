#!/usr/bin/env python3
"""
Safety Limits Module for AgileX Piper Robot.

Provides joint limit checking and velocity limiting for safe operation.
Based on piper_description.urdf joint limits.
"""

import math
from dataclasses import dataclass
from typing import List, Optional, Tuple


@dataclass
class JointLimits:
    """Joint limit configuration."""
    name: str
    min_position: float  # radians
    max_position: float  # radians
    max_velocity: float  # rad/s
    max_acceleration: float  # rad/s^2


# Piper 6-DOF arm limits from URDF
PIPER_JOINT_LIMITS = [
    JointLimits('joint1', -2.618, 2.618, 5.0, 10.0),   # Base rotation ±150°
    JointLimits('joint2', 0.0, 3.14, 5.0, 10.0),       # Shoulder 0° to 180°
    JointLimits('joint3', -2.967, 0.0, 5.0, 10.0),     # Elbow -170° to 0°
    JointLimits('joint4', -1.745, 1.745, 5.0, 10.0),   # Wrist 1 ±100°
    JointLimits('joint5', -1.22, 1.22, 5.0, 10.0),     # Wrist 2 ±70°
    JointLimits('joint6', -2.0944, 2.0944, 3.0, 6.0),  # Wrist 3 ±120°
]

# Piper home position (safe starting point)
PIPER_HOME_POSITION = [0.0, 1.57, -1.57, 0.0, 0.0, 0.0]


class SafetyChecker:
    """Safety checker for joint trajectories."""

    def __init__(self, joint_limits: Optional[List[JointLimits]] = None):
        """Initialize with joint limits."""
        self.joint_limits = joint_limits or PIPER_JOINT_LIMITS
        self.limits_dict = {jl.name: jl for jl in self.joint_limits}
        self.home_position = PIPER_HOME_POSITION

    def check_position_limits(
        self,
        joint_names: List[str],
        positions: List[float]
    ) -> Tuple[bool, Optional[str]]:
        """
        Check if positions are within limits.

        Returns:
            Tuple of (is_valid, error_message)
        """
        for name, pos in zip(joint_names, positions):
            if name in self.limits_dict:
                limits = self.limits_dict[name]
                if pos < limits.min_position or pos > limits.max_position:
                    return False, (
                        f'{name} position {pos:.3f} rad ({math.degrees(pos):.1f}°) '
                        f'out of limits [{limits.min_position:.3f}, {limits.max_position:.3f}]'
                    )
        return True, None

    def check_velocity_limits(
        self,
        joint_names: List[str],
        velocities: List[float]
    ) -> Tuple[bool, Optional[str]]:
        """
        Check if velocities are within limits.

        Returns:
            Tuple of (is_valid, error_message)
        """
        for name, vel in zip(joint_names, velocities):
            if name in self.limits_dict:
                limits = self.limits_dict[name]
                if abs(vel) > limits.max_velocity:
                    return False, (
                        f'{name} velocity {abs(vel):.3f} rad/s exceeds limit '
                        f'{limits.max_velocity:.3f} rad/s'
                    )
        return True, None

    def clamp_positions(
        self,
        joint_names: List[str],
        positions: List[float],
        margin: float = 0.05
    ) -> List[float]:
        """
        Clamp positions to be within limits with margin.

        Args:
            joint_names: List of joint names
            positions: List of target positions
            margin: Safety margin from limits (radians)

        Returns:
            Clamped positions
        """
        clamped = []
        for name, pos in zip(joint_names, positions):
            if name in self.limits_dict:
                limits = self.limits_dict[name]
                min_pos = limits.min_position + margin
                max_pos = limits.max_position - margin
                clamped.append(max(min_pos, min(max_pos, pos)))
            else:
                clamped.append(pos)
        return clamped

    def scale_velocities(
        self,
        joint_names: List[str],
        velocities: List[float],
        scale: float = 0.8
    ) -> List[float]:
        """
        Scale velocities to stay within limits.

        Args:
            joint_names: List of joint names
            velocities: List of velocities
            scale: Scale factor (0.8 = 80% of max)

        Returns:
            Scaled velocities
        """
        scaled = []
        for name, vel in zip(joint_names, velocities):
            if name in self.limits_dict:
                limits = self.limits_dict[name]
                max_vel = limits.max_velocity * scale
                if abs(vel) > max_vel:
                    vel = math.copysign(max_vel, vel)
            scaled.append(vel)
        return scaled

    def estimate_velocity(
        self,
        positions_start: List[float],
        positions_end: List[float],
        duration: float
    ) -> List[float]:
        """
        Estimate average velocity between two positions.

        Returns:
            List of estimated velocities
        """
        if duration <= 0:
            return [0.0] * len(positions_start)

        velocities = []
        for p1, p2 in zip(positions_start, positions_end):
            velocities.append((p2 - p1) / duration)
        return velocities

    def validate_trajectory_timing(
        self,
        joint_names: List[str],
        waypoints: List[dict]
    ) -> Tuple[bool, List[str]]:
        """
        Validate that trajectory timing allows for safe velocities.

        Returns:
            Tuple of (is_valid, list of warnings)
        """
        warnings = []

        if len(waypoints) < 2:
            return True, warnings

        for i in range(1, len(waypoints)):
            prev_wp = waypoints[i - 1]
            curr_wp = waypoints[i]

            prev_pos = prev_wp['positions']
            curr_pos = curr_wp['positions']

            # Get duration from time field
            prev_time = prev_wp.get('time', 0.0)
            curr_time = curr_wp.get('time', prev_time + 1.0)
            duration = curr_time - prev_time

            if duration <= 0:
                warnings.append(f'Waypoint {i}: invalid duration {duration}')
                continue

            # Estimate velocities
            velocities = self.estimate_velocity(prev_pos, curr_pos, duration)

            # Check velocity limits
            for j, (name, vel) in enumerate(zip(joint_names, velocities)):
                if name in self.limits_dict:
                    limits = self.limits_dict[name]
                    if abs(vel) > limits.max_velocity:
                        warnings.append(
                            f'Waypoint {i}: {name} velocity {abs(vel):.2f} rad/s '
                            f'exceeds limit {limits.max_velocity:.2f} rad/s'
                        )

        return len(warnings) == 0, warnings

    def get_home_position(self) -> List[float]:
        """Return the safe home position."""
        return self.home_position.copy()
