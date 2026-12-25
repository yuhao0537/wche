from __future__ import annotations

import math

from .pose import Pose
from .skeleton import Skeleton


class ProceduralGait:
    """Deterministic, lightweight walk-cycle generator for the starter humanoid.

    This is a kinematic animation source, not a physical foot-contact solver.
    Time is supplied by the caller, so playback is reproducible and independent
    of wall-clock timers or rendering.
    """

    def __init__(
        self,
        *,
        cycles_per_second: float = 1.0,
        leg_swing_degrees: float = 28.0,
        knee_bend_degrees: float = 38.0,
        arm_swing_degrees: float = 18.0,
        bob_height: float = 0.025,
    ):
        self.cycles_per_second = self._positive(cycles_per_second, "cycles_per_second")
        self.leg_swing_degrees = self._non_negative(leg_swing_degrees, "leg_swing_degrees")
        self.knee_bend_degrees = self._non_negative(knee_bend_degrees, "knee_bend_degrees")
        self.arm_swing_degrees = self._non_negative(arm_swing_degrees, "arm_swing_degrees")
        self.bob_height = self._non_negative(bob_height, "bob_height")

    @staticmethod
    def _positive(value: float, name: str) -> float:
        result = float(value)
        if not math.isfinite(result) or result <= 0.0:
            raise ValueError(f"{name} must be finite and greater than zero")
        return result

    @staticmethod
    def _non_negative(value: float, name: str) -> float:
        result = float(value)
        if not math.isfinite(result) or result < 0.0:
            raise ValueError(f"{name} must be finite and non-negative")
        return result

    def sample(self, skeleton: Skeleton, time: float, base_pose: Pose | None = None) -> Pose:
        """Return a walk pose at ``time`` seconds, optionally layered over a base pose."""
        if not isinstance(skeleton, Skeleton):
            raise TypeError("skeleton must be a Skeleton")
        timestamp = float(time)
        if not math.isfinite(timestamp) or timestamp < 0.0:
            raise ValueError("Gait time must be finite and non-negative")
        pose = Pose() if base_pose is None else Pose(
            rotations={name: value.copy() for name, value in base_pose.rotations.items()},
            root_translation=base_pose.root_translation.copy(),
        )
        pose.validate(skeleton)

        required = {"left_thigh", "right_thigh", "left_shin", "right_shin"}
        missing = required - set(skeleton.bones)
        if missing:
            raise ValueError(f"Skeleton is missing gait bones: {sorted(missing)}")

        phase = (timestamp * self.cycles_per_second * math.tau) % math.tau
        swing = math.sin(phase)
        left_leg = swing * self.leg_swing_degrees
        right_leg = -left_leg

        # Knees bend during the rearward half of each leg's cycle.
        left_knee = max(0.0, -swing) * self.knee_bend_degrees
        right_knee = max(0.0, swing) * self.knee_bend_degrees

        pose.set_euler(skeleton, "left_thigh", [left_leg, 0.0, 0.0])
        pose.set_euler(skeleton, "right_thigh", [right_leg, 0.0, 0.0])
        pose.set_euler(skeleton, "left_shin", [left_knee, 0.0, 0.0])
        pose.set_euler(skeleton, "right_shin", [right_knee, 0.0, 0.0])

        if "left_foot" in skeleton.bones:
            pose.set_euler(skeleton, "left_foot", [-left_leg * 0.35 - left_knee * 0.5, 0.0, 0.0])
        if "right_foot" in skeleton.bones:
            pose.set_euler(skeleton, "right_foot", [-right_leg * 0.35 - right_knee * 0.5, 0.0, 0.0])

        # Arms counter-swing around their local long axis.
        if "left_upper_arm" in skeleton.bones:
            pose.set_euler(skeleton, "left_upper_arm", [0.0, 0.0, -swing * self.arm_swing_degrees])
        if "right_upper_arm" in skeleton.bones:
            pose.set_euler(skeleton, "right_upper_arm", [0.0, 0.0, swing * self.arm_swing_degrees])

        # A small double-frequency body bounce; root remains unchanged at phase zero.
        pose.root_translation[1] += self.bob_height * 0.5 * (1.0 - math.cos(2.0 * phase))
        return pose