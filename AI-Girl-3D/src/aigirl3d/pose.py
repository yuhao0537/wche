from dataclasses import dataclass, field
import numpy as np
from .math3d import quat_identity, quat_from_euler_xyz_degrees, clamp_euler_degrees

@dataclass
class Pose:
    rotations: dict[str, np.ndarray] = field(default_factory=dict)
    root_translation: np.ndarray = field(default_factory=lambda: np.zeros(3))

    def set_euler(self, skeleton, bone_name: str, euler_degrees):
        if bone_name not in skeleton.bones:
            raise KeyError(f"Unknown bone: {bone_name}")
        bone = skeleton.bones[bone_name]
        angles = np.asarray(euler_degrees, dtype=float)
        if bone.rotation_limits is not None:
            angles = clamp_euler_degrees(angles, bone.rotation_limits)
        self.rotations[bone_name] = quat_from_euler_xyz_degrees(angles)

    def get_rotation(self, bone_name):
        return self.rotations.get(bone_name, quat_identity())

    def to_dict(self):
        return {"root_translation": np.asarray(self.root_translation).tolist(),
                "rotations": {k: np.asarray(v).tolist() for k, v in sorted(self.rotations.items())}}

    @classmethod
    def from_dict(cls, data):
        return cls({k: np.asarray(v, dtype=float) for k, v in data.get("rotations", {}).items()},
                   np.asarray(data.get("root_translation", [0,0,0]), dtype=float))
