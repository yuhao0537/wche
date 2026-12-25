from __future__ import annotations

from dataclasses import dataclass

from .kinematics import Transform, forward_kinematics
from .math3d import quat_multiply, quat_normalize, quat_rotate, vec3
from .motion_state import MotionStateMachine
from .pose import Pose
from .skeleton import Skeleton


@dataclass
class WorldTransform:
    """Position and orientation of a character in scene/world space."""
    position: object
    rotation: object

    def __post_init__(self):
        self.position = vec3(self.position)
        self.rotation = quat_normalize(self.rotation)


class CharacterRuntime:
    """Independent character motion instance, deliberately renderer-free."""

    def __init__(
        self,
        character_id: str,
        skeleton: Skeleton,
        *,
        pose: Pose | None = None,
        motion: MotionStateMachine | None = None,
        position=(0.0, 0.0, 0.0),
        rotation=(1.0, 0.0, 0.0, 0.0),
    ):
        if not isinstance(character_id, str) or not character_id.strip():
            raise ValueError("character_id must be a non-empty string")
        if not isinstance(skeleton, Skeleton):
            raise TypeError("skeleton must be a Skeleton")
        if pose is not None and not isinstance(pose, Pose):
            raise TypeError("pose must be a Pose")
        if motion is not None and not isinstance(motion, MotionStateMachine):
            raise TypeError("motion must be a MotionStateMachine")

        self.character_id = character_id.strip()
        # Clone mutable rig data so two characters never share bone instances.
        self.skeleton = Skeleton.from_dict(skeleton.to_dict())
        self.pose = Pose.from_dict((pose or Pose()).to_dict())
        self.pose.validate(self.skeleton)
        self.motion = motion
        self.expressions: dict[str, float] = {}
        self.world = WorldTransform(position, rotation)

    def update(self, dt: float) -> Pose:
        """Advance this character's local motion by the scene-supplied delta."""
        if self.motion is not None:
            self.pose = self.motion.update(dt, self.skeleton)
        return Pose.from_dict(self.pose.to_dict())

    def set_pose(self, pose: Pose) -> None:
        if not isinstance(pose, Pose):
            raise TypeError("pose must be a Pose")
        candidate = Pose.from_dict(pose.to_dict())
        candidate.validate(self.skeleton)
        self.pose = candidate

    def set_world_transform(self, *, position=None, rotation=None) -> None:
        if position is not None:
            self.world.position = vec3(position)
        if rotation is not None:
            self.world.rotation = quat_normalize(rotation)

    def world_transforms(self) -> dict[str, Transform]:
        """Return FK joint transforms after applying the character scene transform."""
        local = forward_kinematics(self.skeleton, self.pose)
        result = {}
        for name, transform in local.items():
            result[name] = Transform(
                self.world.position + quat_rotate(self.world.rotation, transform.position),
                quat_multiply(self.world.rotation, transform.rotation),
            )
        return result


__all__ = ["CharacterRuntime", "WorldTransform"]
