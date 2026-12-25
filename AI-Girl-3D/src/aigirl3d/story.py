from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable

import numpy as np

from .math3d import quat_from_euler_xyz_degrees, quat_slerp, vec3


def _finite_time(value: float, label: str) -> float:
    result = float(value)
    if not math.isfinite(result) or result < 0.0:
        raise ValueError(f"{label} must be finite and non-negative")
    return result


def _smoothstep(value: float) -> float:
    x = float(np.clip(value, 0.0, 1.0))
    return x * x * (3.0 - 2.0 * x)


@dataclass
class TimelineAction:
    """Base class for an action scheduled on the shared scene clock."""
    start: float
    duration: float
    _activated: bool = field(default=False, init=False, repr=False)

    def __post_init__(self):
        self.start = _finite_time(self.start, "Action start")
        self.duration = _finite_time(self.duration, "Action duration")

    @property
    def end(self) -> float:
        return self.start + self.duration

    def activate(self, scene) -> None:
        self._activated = True

    def apply(self, scene, time: float) -> None:
        raise NotImplementedError


@dataclass
class MoveTo(TimelineAction):
    character_id: str = ""
    destination: object = (0.0, 0.0, 0.0)
    easing: str = "smooth"
    _origin: object = field(default=None, init=False, repr=False)

    def __post_init__(self):
        super().__post_init__()
        if not isinstance(self.character_id, str) or not self.character_id:
            raise ValueError("MoveTo requires a character_id")
        self.destination = vec3(self.destination)
        if self.easing not in ("linear", "smooth"):
            raise ValueError("easing must be 'linear' or 'smooth'")

    def activate(self, scene) -> None:
        super().activate(scene)
        self._origin = scene.get_character(self.character_id).world.position.copy()

    def apply(self, scene, time: float) -> None:
        character = scene.get_character(self.character_id)
        if self._origin is None:
            self.activate(scene)
        if self.duration == 0.0:
            amount = 1.0
        else:
            amount = float(np.clip((time - self.start) / self.duration, 0.0, 1.0))
        if self.easing == "smooth":
            amount = _smoothstep(amount)
        character.set_world_transform(position=self._origin + (self.destination - self._origin) * amount)


@dataclass
class FaceCharacter(TimelineAction):
    character_id: str = ""
    target_id: str = ""
    _origin: object = field(default=None, init=False, repr=False)
    _destination: object = field(default=None, init=False, repr=False)

    def activate(self, scene) -> None:
        super().activate(scene)
        actor = scene.get_character(self.character_id)
        target = scene.get_character(self.target_id)
        delta = target.world.position - actor.world.position
        if float(np.linalg.norm(delta[[0, 2]])) < 1e-9:
            self._destination = actor.world.rotation.copy()
        else:
            yaw = math.degrees(math.atan2(float(delta[0]), float(delta[2])))
            self._destination = quat_from_euler_xyz_degrees([0.0, yaw, 0.0])
        self._origin = actor.world.rotation.copy()

    def apply(self, scene, time: float) -> None:
        actor = scene.get_character(self.character_id)
        scene.get_character(self.target_id)
        if self._origin is None:
            self.activate(scene)
        amount = 1.0 if self.duration == 0.0 else float(np.clip((time - self.start) / self.duration, 0.0, 1.0))
        actor.set_world_transform(rotation=quat_slerp(self._origin, self._destination, _smoothstep(amount)))


@dataclass
class MotionTransition(TimelineAction):
    character_id: str = ""
    state_name: str = ""
    fade_duration: float = 0.25
    _triggered: bool = field(default=False, init=False, repr=False)

    def __post_init__(self):
        super().__post_init__()
        self.fade_duration = _finite_time(self.fade_duration, "Fade duration")
        if not self.character_id or not self.state_name:
            raise ValueError("MotionTransition requires character_id and state_name")

    def apply(self, scene, time: float) -> None:
        if self._triggered or time < self.start:
            return
        character = scene.get_character(self.character_id)
        if character.motion is None:
            raise RuntimeError(f"Character {self.character_id} has no motion state machine")
        character.motion.transition_to(self.state_name, self.fade_duration)
        self._triggered = True


@dataclass
class EmitEvent(TimelineAction):
    name: str = ""
    payload: dict = field(default_factory=dict)
    _emitted: bool = field(default=False, init=False, repr=False)

    def __post_init__(self):
        super().__post_init__()
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("Event name cannot be empty")
        self.name = self.name.strip()

    def apply(self, scene, time: float) -> None:
        if not self._emitted and time >= self.start:
            scene.emit_event(self.name, dict(self.payload))
            self._emitted = True


class StoryTimeline:
    """Deterministic absolute-time action schedule; actions may overlap."""

    def __init__(self, actions=None):
        self.actions: list[TimelineAction] = []
        self._last_time = 0.0
        for action in actions or []:
            self.add(action)

    def add(self, action: TimelineAction) -> None:
        if not isinstance(action, TimelineAction):
            raise TypeError("action must be a TimelineAction")
        if action in self.actions:
            raise ValueError("Action is already on this timeline")
        self.actions.append(action)
        self.actions.sort(key=lambda item: (item.start, item.end))

    def apply(self, scene, time: float) -> None:
        timestamp = _finite_time(time, "Timeline time")
        if timestamp + 1e-12 < self._last_time:
            raise ValueError("StoryTimeline cannot move backwards")
        for action in self.actions:
            if timestamp + 1e-12 < action.start:
                continue
            if not action._activated and isinstance(action, (MoveTo, FaceCharacter)):
                action.activate(scene)
            action.apply(scene, timestamp)
        self._last_time = timestamp


__all__ = ["TimelineAction", "MoveTo", "FaceCharacter", "MotionTransition", "EmitEvent", "StoryTimeline"]
