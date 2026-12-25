from __future__ import annotations

import math
from collections.abc import Iterable

import numpy as np

from .math3d import quat_slerp
from .pose import Pose
from .skeleton import Skeleton


def blend_pose_layer(
    skeleton: Skeleton,
    base: Pose,
    overlay: Pose,
    weight: float,
    bones: Iterable[str],
    *,
    include_root: bool = False,
) -> Pose:
    """Apply an override layer to selected bones; the base owns the root by default.

    ``bones`` is an explicit mask. Unmasked bones always remain from ``base``.
    Root translation is blended only when ``include_root=True``.
    """
    if not isinstance(skeleton, Skeleton):
        raise TypeError("skeleton must be a Skeleton")
    if not isinstance(base, Pose) or not isinstance(overlay, Pose):
        raise TypeError("base and overlay must be Pose instances")
    if isinstance(bones, (str, bytes)):
        raise TypeError("bones must be an iterable of bone names, not a string")
    try:
        mask = set(bones)
    except TypeError as exc:
        raise TypeError("bones must be an iterable of bone names") from exc
    if not all(isinstance(name, str) for name in mask):
        raise TypeError("bone names must be strings")
    unknown = mask - set(skeleton.bones)
    if unknown:
        raise ValueError(f"Unknown bones in layer mask: {sorted(unknown)}")
    amount = float(weight)
    if not math.isfinite(amount):
        raise ValueError("Layer weight must be finite")
    amount = float(np.clip(amount, 0.0, 1.0))
    base.validate(skeleton)
    overlay.validate(skeleton)

    rotations = {}
    for name in skeleton.order:
        source = base.get_rotation(name)
        rotations[name] = (
            quat_slerp(source, overlay.get_rotation(name), amount)
            if name in mask else source
        )
    root = base.root_translation.copy()
    if include_root:
        root = root + (overlay.root_translation - root) * amount
    return Pose(rotations=rotations, root_translation=root)
