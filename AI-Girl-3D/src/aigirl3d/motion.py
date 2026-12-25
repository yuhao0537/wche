from __future__ import annotations

import math
from bisect import bisect_right
from dataclasses import dataclass
from typing import Iterable

import numpy as np

from .math3d import quat_slerp, vec3
from .pose import Pose
from .skeleton import Skeleton


def _copy_pose(pose: Pose) -> Pose:
    return Pose(
        rotations={name: rotation.copy() for name, rotation in pose.rotations.items()},
        root_translation=pose.root_translation.copy(),
    )


def blend_poses(skeleton: Skeleton, source: Pose, target: Pose, weight: float) -> Pose:
    """Blend two local poses; weight=0 selects source and weight=1 selects target."""
    if not isinstance(skeleton, Skeleton):
        raise TypeError("skeleton must be a Skeleton")
    if not isinstance(source, Pose) or not isinstance(target, Pose):
        raise TypeError("source and target must be Pose instances")
    amount = float(weight)
    if not math.isfinite(amount):
        raise ValueError("Blend weight must be finite")
    amount = float(np.clip(amount, 0.0, 1.0))
    source.validate(skeleton)
    target.validate(skeleton)

    rotations = {
        name: quat_slerp(source.get_rotation(name), target.get_rotation(name), amount)
        for name in skeleton.order
    }
    root = source.root_translation + (target.root_translation - source.root_translation) * amount
    return Pose(rotations=rotations, root_translation=root)


@dataclass(frozen=True)
class Keyframe:
    """A timestamped local pose. The pose is copied when the keyframe is created."""
    time: float
    pose: Pose

    def __post_init__(self):
        timestamp = float(self.time)
        if not math.isfinite(timestamp) or timestamp < 0.0:
            raise ValueError("Keyframe time must be finite and non-negative")
        if not isinstance(self.pose, Pose):
            raise TypeError("Keyframe pose must be a Pose")
        object.__setattr__(self, "time", timestamp)
        object.__setattr__(self, "pose", _copy_pose(self.pose))


class AnimationClip:
    """Small keyframe clip with linear root motion and quaternion rotation interpolation."""

    def __init__(
        self,
        name: str,
        keyframes: Iterable[Keyframe],
        duration: float | None = None,
    ):
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Animation clip name cannot be empty")
        frames = tuple(keyframes)
        if not frames:
            raise ValueError("Animation clip must contain at least one keyframe")
        if not all(isinstance(frame, Keyframe) for frame in frames):
            raise TypeError("keyframes must contain Keyframe instances")

        times = [frame.time for frame in frames]
        if any(right <= left for left, right in zip(times, times[1:])):
            raise ValueError("Keyframe times must be strictly increasing")

        clip_duration = times[-1] if duration is None else float(duration)
        if not math.isfinite(clip_duration) or clip_duration < times[-1]:
            raise ValueError("Clip duration must be finite and >= the last keyframe time")

        self.name = name.strip()
        self.keyframes = tuple(Keyframe(frame.time, frame.pose) for frame in frames)
        self.duration = clip_duration
        self._times = tuple(times)

    def sample(self, skeleton: Skeleton, time: float, loop: bool = False) -> Pose:
        """Sample a clip at seconds. Non-looping samples clamp; looping samples wrap."""
        if not isinstance(skeleton, Skeleton):
            raise TypeError("skeleton must be a Skeleton")
        timestamp = float(time)
        if not math.isfinite(timestamp):
            raise ValueError("Sample time must be finite")
        for frame in self.keyframes:
            frame.pose.validate(skeleton)

        if len(self.keyframes) == 1:
            return _copy_pose(self.keyframes[0].pose)

        if loop and self.duration > 0.0:
            timestamp %= self.duration
            first_time, last_time = self._times[0], self._times[-1]
            if timestamp < first_time or timestamp > last_time:
                span = self.duration - last_time + first_time
                if span <= 0.0:
                    return _copy_pose(self.keyframes[0].pose)
                offset = timestamp + self.duration - last_time if timestamp > last_time else timestamp + self.duration - last_time
                amount = offset / span
                return blend_poses(
                    skeleton,
                    self.keyframes[-1].pose,
                    self.keyframes[0].pose,
                    amount,
                )
        else:
            timestamp = float(np.clip(timestamp, 0.0, self.duration))

        index = bisect_right(self._times, timestamp)
        if index == 0:
            return _copy_pose(self.keyframes[0].pose)
        if index >= len(self.keyframes):
            return _copy_pose(self.keyframes[-1].pose)

        left, right = self.keyframes[index - 1], self.keyframes[index]
        amount = (timestamp - left.time) / (right.time - left.time)
        return blend_poses(skeleton, left.pose, right.pose, amount)
