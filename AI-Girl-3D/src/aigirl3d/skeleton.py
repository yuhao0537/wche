from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional
import numpy as np
from .math3d import vec3

@dataclass
class Bone:
    name: str
    parent: Optional[str]
    rest_translation: np.ndarray = field(default_factory=lambda: np.zeros(3))
    rotation_limits: Optional[np.ndarray] = None

    def __post_init__(self):
        if not self.name:
            raise ValueError("Bone name cannot be empty")
        self.rest_translation = vec3(self.rest_translation)
        if self.rotation_limits is not None:
            self.rotation_limits = np.asarray(self.rotation_limits, dtype=float)
            if self.rotation_limits.shape != (3, 2):
                raise ValueError(f"{self.name}: rotation_limits must be (3,2)")
            if np.any(self.rotation_limits[:, 0] > self.rotation_limits[:, 1]):
                raise ValueError(f"{self.name}: invalid rotation limits")

class Skeleton:
    def __init__(self, bones: list[Bone]):
        if not bones:
            raise ValueError("Skeleton must contain at least one bone")
        self.bones = {b.name: b for b in bones}
        if len(self.bones) != len(bones):
            raise ValueError("Bone names must be unique")
        for b in bones:
            if b.parent is not None and b.parent not in self.bones:
                raise ValueError(f"{b.name}: unknown parent {b.parent}")
            if b.parent == b.name:
                raise ValueError(f"{b.name}: cannot parent itself")
        self.order = self._topological_order()

    def _topological_order(self):
        order, pending = [], set(self.bones)
        while pending:
            ready = sorted(n for n in pending
                           if self.bones[n].parent is None or self.bones[n].parent in order)
            if not ready:
                raise ValueError("Skeleton contains a cycle")
            order.extend(ready)
            pending.difference_update(ready)
        return order

    def to_dict(self):
        return {"coordinate_system": "right_handed_y_up_z_forward",
                "rotation_order": "XYZ", "bones": [
            {"name": b.name, "parent": b.parent,
             "rest_translation": b.rest_translation.tolist(),
             "rotation_limits": None if b.rotation_limits is None else b.rotation_limits.tolist()}
            for b in (self.bones[n] for n in self.order)
        ]}

    @classmethod
    def from_dict(cls, data):
        return cls([Bone(x["name"], x.get("parent"), x.get("rest_translation", [0,0,0]),
                         x.get("rotation_limits")) for x in data["bones"]])
