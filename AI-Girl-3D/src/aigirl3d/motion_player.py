from __future__ import annotations

import math

from .motion import AnimationClip
from .pose import Pose
from .skeleton import Skeleton


class AnimationPlayer:
    """Deterministic clip clock with play, pause, resume, stop, seek and speed control.

    The player does not own a renderer or a wall-clock timer. The host application
    advances it by calling update(dt), making playback reproducible in tests and
    suitable for offline CPU processing.
    """

    def __init__(self, clip: AnimationClip | None = None, *, loop: bool = False, speed: float = 1.0):
        self.clip: AnimationClip | None = None
        self.loop = bool(loop)
        self._speed = self._validate_speed(speed)
        self.time = 0.0
        self.playing = False
        if clip is not None:
            self.play(clip)

    @staticmethod
    def _validate_speed(speed: float) -> float:
        value = float(speed)
        if not math.isfinite(value) or value <= 0.0:
            raise ValueError("Playback speed must be finite and greater than zero")
        return value

    @property
    def speed(self) -> float:
        return self._speed

    @speed.setter
    def speed(self, value: float) -> None:
        self._speed = self._validate_speed(value)

    def play(self, clip: AnimationClip | None = None, *, restart: bool = True) -> None:
        if clip is not None:
            if not isinstance(clip, AnimationClip):
                raise TypeError("clip must be an AnimationClip")
            self.clip = clip
            self.time = 0.0
        elif self.clip is None:
            raise ValueError("No animation clip is assigned")
        elif restart:
            self.time = 0.0
        self.playing = True

    def pause(self) -> None:
        self.playing = False

    def resume(self) -> None:
        if self.clip is None:
            raise ValueError("No animation clip is assigned")
        self.playing = True

    def stop(self) -> None:
        self.playing = False
        self.time = 0.0

    def seek(self, seconds: float) -> None:
        if self.clip is None:
            raise ValueError("No animation clip is assigned")
        value = float(seconds)
        if not math.isfinite(value):
            raise ValueError("Seek time must be finite")
        if self.loop and self.clip.duration > 0.0:
            self.time = value % self.clip.duration
        else:
            self.time = min(max(value, 0.0), self.clip.duration)

    def update(self, dt: float, skeleton: Skeleton) -> Pose:
        if self.clip is None:
            raise ValueError("No animation clip is assigned")
        delta = float(dt)
        if not math.isfinite(delta) or delta < 0.0:
            raise ValueError("Delta time must be finite and non-negative")

        if self.playing and self.clip.duration > 0.0:
            self.time += delta * self.speed
            if self.loop:
                self.time %= self.clip.duration
            elif self.time >= self.clip.duration:
                self.time = self.clip.duration
                self.playing = False

        return self.clip.sample(skeleton, self.time, loop=self.loop)
