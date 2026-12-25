from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .math3d import (
    clamp_euler_degrees,
    quat_from_euler_xyz_degrees,
    quat_identity,
    quat_normalize,
    vec3,
)


@dataclass
class Pose:
    """Local bone rotations plus a world-space translation for the skeleton root."""
    rotations: dict[str, np.ndarray] = field(default_factory=dict)
    root_translation: np.ndarray = field(default_factory=lambda: np.zeros(3))

    def __post_init__(self):
        self.root_translation = vec3(self.root_translation)
        normalized = {}
        for name, rotation in self.rotations.items():
            if not isinstance(name, str) or not name:
                raise ValueError("Pose rotation keys must be non-empty bone names")
            normalized[name] = quat_normalize(rotation)
        self.rotations = normalized

    def set_euler(self, skeleton, bone_name: str, euler_degrees):
        if bone_name not in skeleton.bones:
            raise KeyError(f"Unknown bone: {bone_name}")
        bone = skeleton.bones[bone_name]
        angles = vec3(euler_degrees)
        if bone.rotation_limits is not None:
            angles = clamp_euler_degrees(angles, bone.rotation_limits)
        self.rotations[bone_name] = quat_from_euler_xyz_degrees(angles)

    def set_rotation(self, skeleton, bone_name: str, quaternion):
        if bone_name not in skeleton.bones:
            raise KeyError(f"Unknown bone: {bone_name}")
        self.rotations[bone_name] = quat_normalize(quaternion)

    def get_rotation(self, bone_name: str) -> np.ndarray:
        return self.rotations.get(bone_name, quat_identity()).copy()

    def validate(self, skeleton) -> None:
        unknown = set(self.rotations) - set(skeleton.bones)
        if unknown:
            raise ValueError(f"Pose contains unknown bones: {sorted(unknown)}")
        self.root_translation = vec3(self.root_translation)
        self.rotations = {name: quat_normalize(q) for name, q in self.rotations.items()}

    def to_dict(self) -> dict:
        return {
            "root_translation": self.root_translation.tolist(),
            "rotations": {name: self.rotations[name].tolist() for name in sorted(self.rotations)},
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Pose":
        if not isinstance(data, dict):
            raise ValueError("Pose data must be an object")
        return cls(
            rotations={name: np.asarray(value, dtype=float) for name, value in data.get("rotations", {}).items()},
            root_translation=np.asarray(data.get("root_translation", [0.0, 0.0, 0.0]), dtype=float),
        )
