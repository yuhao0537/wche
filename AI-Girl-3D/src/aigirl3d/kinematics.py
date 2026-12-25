from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .math3d import quat_multiply, quat_rotate, vec3
from .pose import Pose
from .skeleton import Skeleton


@dataclass
class Transform:
    """World-space rigid transform for a bone joint."""
    position: np.ndarray
    rotation: np.ndarray


def forward_kinematics(skeleton: Skeleton, pose: Pose | None = None) -> dict[str, Transform]:
    """Compute world transforms on CPU; no renderer, GPU or physics engine required."""
    if pose is None:
        pose = Pose()
    if not isinstance(skeleton, Skeleton):
        raise TypeError("skeleton must be a Skeleton")
    if not isinstance(pose, Pose):
        raise TypeError("pose must be a Pose")
    pose.validate(skeleton)

    result: dict[str, Transform] = {}
    root_offset = vec3(pose.root_translation)
    for name in skeleton.order:
        bone = skeleton.bones[name]
        local_rotation = pose.get_rotation(name)
        if bone.parent is None:
            result[name] = Transform(
                root_offset + bone.rest_translation,
                local_rotation,
            )
        else:
            parent = result[bone.parent]
            result[name] = Transform(
                parent.position + quat_rotate(parent.rotation, bone.rest_translation),
                quat_multiply(parent.rotation, local_rotation),
            )
    return result
