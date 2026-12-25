from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

import numpy as np

from .math3d import vec3


@dataclass
class Bone:
    """A bone's rest translation is expressed in its parent's local space."""
    name: str
    parent: Optional[str]
    rest_translation: np.ndarray = field(default_factory=lambda: np.zeros(3))
    rotation_limits: Optional[np.ndarray] = None

    def __post_init__(self):
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("Bone name cannot be empty")
        if self.parent is not None and (not isinstance(self.parent, str) or not self.parent.strip()):
            raise ValueError(f"{self.name}: parent must be a bone name or None")
        self.rest_translation = vec3(self.rest_translation)
        if self.rotation_limits is not None:
            limits = np.asarray(self.rotation_limits, dtype=float)
            if limits.shape != (3, 2) or not np.isfinite(limits).all():
                raise ValueError(f"{self.name}: rotation_limits must be a finite (3,2) array")
            if np.any(limits[:, 0] > limits[:, 1]):
                raise ValueError(f"{self.name}: lower rotation limits exceed upper limits")
            self.rotation_limits = limits.copy()


class Skeleton:
    """Validated named bone hierarchy with deterministic parent-before-child order."""

    def __init__(self, bones: list[Bone]):
        if not bones:
            raise ValueError("Skeleton must contain at least one bone")
        if not all(isinstance(bone, Bone) for bone in bones):
            raise TypeError("Skeleton entries must be Bone instances")
        self.bones = {bone.name: bone for bone in bones}
        if len(self.bones) != len(bones):
            raise ValueError("Bone names must be unique")
        roots = [bone for bone in bones if bone.parent is None]
        if len(roots) > 1:
            raise ValueError("Skeleton must contain exactly one root bone")
        for bone in bones:
            if bone.parent is not None and bone.parent not in self.bones:
                raise ValueError(f"{bone.name}: unknown parent {bone.parent}")
            if bone.parent == bone.name:
                raise ValueError(f"{bone.name}: cannot parent itself")
        self.root_name = roots[0].name if roots else None
        self.order = self._topological_order()
        if self.root_name is None:
            raise ValueError("Skeleton must contain exactly one root bone")

    def _topological_order(self) -> list[str]:
        order: list[str] = []
        pending = set(self.bones)
        while pending:
            ready = sorted(
                name for name in pending
                if self.bones[name].parent is None or self.bones[name].parent in order
            )
            if not ready:
                raise ValueError("Skeleton contains a cycle or disconnected hierarchy")
            order.extend(ready)
            pending.difference_update(ready)
        return order

    def to_dict(self) -> dict:
        return {
            "coordinate_system": "right_handed_y_up_z_forward",
            "rotation_order": "XYZ",
            "quaternion_order": "wxyz",
            "bones": [
                {
                    "name": bone.name,
                    "parent": bone.parent,
                    "rest_translation": bone.rest_translation.tolist(),
                    "rotation_limits": None if bone.rotation_limits is None else bone.rotation_limits.tolist(),
                }
                for bone in (self.bones[name] for name in self.order)
            ],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Skeleton":
        if not isinstance(data, dict) or not isinstance(data.get("bones"), list):
            raise ValueError("Skeleton data must contain a 'bones' list")
        return cls([
            Bone(
                item["name"],
                item.get("parent"),
                item.get("rest_translation", [0.0, 0.0, 0.0]),
                item.get("rotation_limits"),
            )
            for item in data["bones"]
        ])
