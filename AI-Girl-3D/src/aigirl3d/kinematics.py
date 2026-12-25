from dataclasses import dataclass
import numpy as np
from .math3d import quat_multiply, quat_rotate, vec3
from .pose import Pose
from .skeleton import Skeleton

@dataclass
class Transform:
    position: np.ndarray
    rotation: np.ndarray

def forward_kinematics(skeleton: Skeleton, pose: Pose) -> dict[str, Transform]:
    """Compute world transforms on CPU; no renderer or GPU required."""
    result = {}
    root_offset = vec3(pose.root_translation)
    for name in skeleton.order:
        bone = skeleton.bones[name]
        local_rot = pose.get_rotation(name)
        if bone.parent is None:
            result[name] = Transform(root_offset + bone.rest_translation, local_rot)
        else:
            parent = result[bone.parent]
            result[name] = Transform(
                parent.position + quat_rotate(parent.rotation, bone.rest_translation),
                quat_multiply(parent.rotation, local_rot))
    return result
