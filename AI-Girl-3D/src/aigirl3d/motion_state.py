from __future__ import annotations

import math

from .motion import AnimationClip, blend_poses
from .pose import Pose
from .skeleton import Skeleton


class MotionStateMachine:
    """Named clip states with deterministic cross-fade transitions.

    Register clips with add_state(), select the initial state with start(),
    then request transitions with transition_to(). Advance only through update(dt).
    A transition already in progress must finish before another is requested.
    """

    def __init__(self):
        self._states: dict[str, tuple[AnimationClip, bool]] = {}
        self._times: dict[str, float] = {}
        self.current_state: str | None = None
        self.target_state: str | None = None
        self.transition_duration = 0.0
        self.transition_elapsed = 0.0

    @property
    def transitioning(self) -> bool:
        return self.target_state is not None

    def add_state(self, name: str, clip: AnimationClip, *, loop: bool = True) -> None:
        if not isinstance(name, str) or not name.strip():
            raise ValueError("State name cannot be empty")
        if not isinstance(clip, AnimationClip):
            raise TypeError("clip must be an AnimationClip")
        key = name.strip()
        if key in self._states:
            raise ValueError(f"State already exists: {key}")
        self._states[key] = (clip, bool(loop))
        self._times[key] = 0.0

    def start(self, name: str, *, restart: bool = True) -> None:
        if name not in self._states:
            raise KeyError(f"Unknown motion state: {name}")
        if self.transitioning:
            raise RuntimeError("Cannot start a state during a transition")
        if restart or self.current_state != name:
            self._times[name] = 0.0
        self.current_state = name

    def transition_to(self, name: str, duration: float) -> None:
        if name not in self._states:
            raise KeyError(f"Unknown motion state: {name}")
        if self.current_state is None:
            raise RuntimeError("Start an initial state before transitioning")
        if self.transitioning:
            raise RuntimeError("A transition is already in progress")
        fade = float(duration)
        if not math.isfinite(fade) or fade < 0.0:
            raise ValueError("Transition duration must be finite and non-negative")
        if name == self.current_state:
            return
        self._times[name] = 0.0
        if fade == 0.0:
            self.current_state = name
            return
        self.target_state = name
        self.transition_duration = fade
        self.transition_elapsed = 0.0

    def _advance_and_sample(self, name: str, delta: float, skeleton: Skeleton) -> Pose:
        clip, loop = self._states[name]
        time = self._times[name] + delta
        if loop and clip.duration > 0.0:
            time %= clip.duration
        else:
            time = min(time, clip.duration)
        self._times[name] = time
        return clip.sample(skeleton, time, loop=loop)

    def update(self, dt: float, skeleton: Skeleton) -> Pose:
        if not isinstance(skeleton, Skeleton):
            raise TypeError("skeleton must be a Skeleton")
        delta = float(dt)
        if not math.isfinite(delta) or delta < 0.0:
            raise ValueError("Delta time must be finite and non-negative")
        if self.current_state is None:
            raise RuntimeError("No motion state has been started")

        source_name = self.current_state
        source_pose = self._advance_and_sample(source_name, delta, skeleton)

        if not self.transitioning:
            return source_pose

        target_name = self.target_state
        target_pose = self._advance_and_sample(target_name, delta, skeleton)
        self.transition_elapsed = min(self.transition_elapsed + delta, self.transition_duration)
        weight = self.transition_elapsed / self.transition_duration
        result = blend_poses(skeleton, source_pose, target_pose, weight)

        if self.transition_elapsed >= self.transition_duration:
            self.current_state = target_name
            self.target_state = None
            self.transition_duration = 0.0
            self.transition_elapsed = 0.0
        return result
