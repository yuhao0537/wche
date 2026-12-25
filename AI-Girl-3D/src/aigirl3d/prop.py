from __future__ import annotations

import numpy as np

from .math3d import quat_normalize, quat_rotate, vec3


class PropRuntime:
    """Renderer-free prop with a single optional character-hand attachment."""

    def __init__(self, prop_id: str, *, position=(0.0, 0.0, 0.0),
                 rotation=(1.0, 0.0, 0.0, 0.0)):
        if not isinstance(prop_id, str) or not prop_id.strip():
            raise ValueError("prop_id must be a non-empty string")
        self.prop_id = prop_id.strip()
        self.position = vec3(position)
        self.rotation = quat_normalize(rotation)
        self.holder_id: str | None = None
        self.hand_bone: str | None = None
        self.local_offset = np.zeros(3, dtype=float)

    @property
    def is_held(self) -> bool:
        return self.holder_id is not None

    def attach(self, scene, character_id: str, hand_bone: str = "right_hand",
               local_offset=(0.0, 0.0, 0.0)) -> None:
        character = scene.get_character(character_id)
        if not isinstance(hand_bone, str) or hand_bone not in character.skeleton.bones:
            raise ValueError(f"Unknown hand attachment bone: {hand_bone}")
        if self.is_held and self.holder_id != character_id:
            raise RuntimeError(f"Prop {self.prop_id} is already held by {self.holder_id}")
        self.holder_id = character_id
        self.hand_bone = hand_bone
        self.local_offset = vec3(local_offset)

    def release(self, scene) -> None:
        if self.is_held:
            transform = self.world_transform(scene)
            self.position = transform.position.copy()
            self.rotation = transform.rotation.copy()
        self.holder_id = None
        self.hand_bone = None
        self.local_offset = np.zeros(3, dtype=float)

    def world_transform(self, scene):
        from .kinematics import Transform
        if not self.is_held:
            return Transform(self.position.copy(), self.rotation.copy())
        character = scene.get_character(self.holder_id)
        joints = character.world_transforms()
        hand = joints[self.hand_bone]
        return Transform(
            hand.position + quat_rotate(hand.rotation, self.local_offset),
            quat_normalize(hand.rotation),
        )


__all__ = ["PropRuntime"]
