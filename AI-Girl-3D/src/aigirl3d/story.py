from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable

import numpy as np

from .math3d import quat_from_euler_xyz_degrees, quat_rotate, quat_slerp, vec3\nfrom .pose import Pose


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


__all__ = ["TimelineAction", "MoveTo", "FaceCharacter", "MotionTransition", "EmitEvent", "AttachProp", "TransferProp", "DialogueLine", "ApproachCharacter", "PoseGesture", "ReachForProp", "FacialExpression", "StoryTimeline"]




@dataclass
class AttachProp(TimelineAction):
    """Attach a free prop to one character hand at the action start."""
    prop_id: str = ""
    character_id: str = ""
    hand_bone: str = "right_hand"
    local_offset: object = (0.0, 0.0, 0.0)
    _triggered: bool = field(default=False, init=False, repr=False)

    def __post_init__(self):
        super().__post_init__()
        if not self.prop_id or not self.character_id:
            raise ValueError("AttachProp requires prop_id and character_id")
        self.local_offset = vec3(self.local_offset)

    def apply(self, scene, time: float) -> None:
        if self._triggered or time < self.start:
            return
        prop = scene.get_prop(self.prop_id)
        if prop.is_held:
            raise RuntimeError(f"Prop {self.prop_id} is already held")
        prop.attach(scene, self.character_id, self.hand_bone, self.local_offset)
        scene.emit_event("prop_attached", {
            "prop_id": self.prop_id, "character_id": self.character_id,
            "hand_bone": self.hand_bone,
        })
        self._triggered = True


@dataclass
class TransferProp(TimelineAction):
    """Atomically transfer a prop from one character to another."""
    prop_id: str = ""
    giver_id: str = ""
    receiver_id: str = ""
    receiver_hand_bone: str = "right_hand"
    local_offset: object = (0.0, 0.0, 0.0)
    max_distance: float = 1.5
    _triggered: bool = field(default=False, init=False, repr=False)

    def __post_init__(self):
        super().__post_init__()
        if not self.prop_id or not self.giver_id or not self.receiver_id:
            raise ValueError("TransferProp requires prop_id, giver_id and receiver_id")
        if self.giver_id == self.receiver_id:
            raise ValueError("A character cannot transfer a prop to itself")
        self.local_offset = vec3(self.local_offset)
        self.max_distance = float(self.max_distance)
        if not math.isfinite(self.max_distance) or self.max_distance <= 0.0:
            raise ValueError("max_distance must be finite and positive")

    def apply(self, scene, time: float) -> None:
        if self._triggered or time < self.start:
            return
        prop = scene.get_prop(self.prop_id)
        if prop.holder_id != self.giver_id:
            raise RuntimeError(f"{self.giver_id} does not hold prop {self.prop_id}")
        receiver = scene.get_character(self.receiver_id)
        if self.receiver_hand_bone not in receiver.skeleton.bones:
            raise ValueError(f"Unknown receiver hand bone: {self.receiver_hand_bone}")
        receiver_hand = receiver.world_transforms()[self.receiver_hand_bone]
        giver_position = prop.world_transform(scene).position
        receiver_position = receiver_hand.position + quat_rotate(receiver_hand.rotation, self.local_offset)
        distance = float(np.linalg.norm(giver_position - receiver_position))
        if distance > self.max_distance:
            raise RuntimeError(
                f"Characters are too far apart to transfer {self.prop_id}: {distance:.3f}m"
            )
        prop.release(scene)
        prop.attach(scene, self.receiver_id, self.receiver_hand_bone, self.local_offset)
        scene.emit_event("prop_transferred", {
            "prop_id": self.prop_id, "giver_id": self.giver_id,
            "receiver_id": self.receiver_id,
        })
        self._triggered = True


@dataclass
class DialogueLine(TimelineAction):
    """Timed dialogue cue; emits events but does not synthesize audio."""
    speaker_id: str = ""
    text: str = ""
    emotion: str | None = None
    voice: str | None = None
    _started: bool = field(default=False, init=False, repr=False)
    _finished: bool = field(default=False, init=False, repr=False)

    def __post_init__(self):
        super().__post_init__()
        if not isinstance(self.speaker_id, str) or not self.speaker_id.strip():
            raise ValueError("DialogueLine requires a speaker_id")
        if not isinstance(self.text, str) or not self.text.strip():
            raise ValueError("DialogueLine text cannot be empty")
        self.speaker_id = self.speaker_id.strip()
        self.text = self.text.strip()

    def apply(self, scene, time: float) -> None:
        if not self._started and time >= self.start:
            scene.get_character(self.speaker_id)
            scene.emit_event("dialogue_started", {
                "speaker_id": self.speaker_id, "text": self.text,
                "emotion": self.emotion, "voice": self.voice,
                "duration": self.duration,
            })
            self._started = True
        if self._started and not self._finished and time >= self.end:
            scene.emit_event("dialogue_finished", {
                "speaker_id": self.speaker_id, "text": self.text,
            })
            self._finished = True


@dataclass
class ApproachCharacter(TimelineAction):
    """Move an actor to a target-relative staging point."""
    character_id: str = ""
    target_id: str = ""
    distance: float = 0.85
    _origin: object = field(default=None, init=False, repr=False)
    _destination: object = field(default=None, init=False, repr=False)

    def __post_init__(self):
        super().__post_init__()
        if not self.character_id or not self.target_id or self.character_id == self.target_id:
            raise ValueError("ApproachCharacter requires two different character IDs")
        self.distance = float(self.distance)
        if not math.isfinite(self.distance) or self.distance <= 0.0:
            raise ValueError("Approach distance must be finite and positive")

    def activate(self, scene) -> None:
        super().activate(scene)
        actor = scene.get_character(self.character_id)
        target = scene.get_character(self.target_id)
        delta = actor.world.position - target.world.position
        planar = delta[[0, 2]]
        length = float(np.linalg.norm(planar))
        if length < 1e-9:
            direction = np.array([0.0, 0.0, 1.0])
        else:
            direction = planar / length
        self._origin = actor.world.position.copy()
        self._destination = target.world.position.copy()
        self._destination[[0, 2]] += direction * self.distance

    def apply(self, scene, time: float) -> None:
        actor = scene.get_character(self.character_id)
        scene.get_character(self.target_id)
        if self._origin is None:
            self.activate(scene)
        amount = 1.0 if self.duration == 0.0 else float(np.clip((time - self.start) / self.duration, 0.0, 1.0))
        actor.set_world_transform(position=self._origin + (self._destination - self._origin) * _smoothstep(amount))


@dataclass
class PoseGesture(TimelineAction):
    """Smoothly override selected local bone rotations over the base motion."""
    character_id: str = ""
    target_rotations: dict = field(default_factory=dict)
    easing: str = "smooth"
    _origin_rotations: dict = field(default_factory=dict, init=False, repr=False)

    def __post_init__(self):
        super().__post_init__()
        if not isinstance(self.character_id, str) or not self.character_id:
            raise ValueError("PoseGesture requires a character_id")
        if not isinstance(self.target_rotations, dict) or not self.target_rotations:
            raise ValueError("PoseGesture requires target_rotations")
        if self.easing not in ("linear", "smooth"):
            raise ValueError("easing must be 'linear' or 'smooth'")
        self.target_rotations = {
            name: quat_from_euler_xyz_degrees(angles)
            for name, angles in self.target_rotations.items()
        }

    def activate(self, scene) -> None:
        super().activate(scene)
        character = scene.get_character(self.character_id)
        unknown = set(self.target_rotations) - set(character.skeleton.bones)
        if unknown:
            raise ValueError(f"Unknown gesture bones: {sorted(unknown)}")
        self._origin_rotations = {
            name: character.pose.get_rotation(name)
            for name in self.target_rotations
        }

    def apply(self, scene, time: float) -> None:
        character = scene.get_character(self.character_id)
        if not self._activated:
            self.activate(scene)
        amount = 1.0 if self.duration == 0.0 else float(np.clip((time - self.start) / self.duration, 0.0, 1.0))
        if self.easing == "smooth":
            amount = _smoothstep(amount)
        pose = Pose.from_dict(character.pose.to_dict())
        for name, target in self.target_rotations.items():
            pose.set_rotation(character.skeleton, name, quat_slerp(self._origin_rotations[name], target, amount))
        character.set_pose(pose)


@dataclass
class ReachForProp(PoseGesture):
    """A named reach gesture with lifecycle events; bone targets are rig-tunable."""
    prop_id: str = ""
    _reach_started: bool = field(default=False, init=False, repr=False)
    _reach_finished: bool = field(default=False, init=False, repr=False)

    def __post_init__(self):
        super().__post_init__()
        if not isinstance(self.prop_id, str) or not self.prop_id.strip():
            raise ValueError("ReachForProp requires a prop_id")
        self.prop_id = self.prop_id.strip()

    def apply(self, scene, time: float) -> None:
        scene.get_prop(self.prop_id)
        super().apply(scene, time)
        if time >= self.start and not self._reach_started:
            scene.emit_event("reach_started", {
                "character_id": self.character_id, "prop_id": self.prop_id
            })
            self._reach_started = True
        if time >= self.end and not self._reach_finished:
            scene.emit_event("reach_finished", {
                "character_id": self.character_id, "prop_id": self.prop_id
            })
            self._reach_finished = True


@dataclass
class FacialExpression(TimelineAction):
    """Timed semantic facial-expression weights for a future face renderer."""
    character_id: str = ""
    weights: dict = field(default_factory=dict)
    _origin: dict = field(default_factory=dict, init=False, repr=False)

    def __post_init__(self):
        super().__post_init__()
        if not isinstance(self.character_id, str) or not self.character_id:
            raise ValueError("FacialExpression requires a character_id")
        if not isinstance(self.weights, dict) or not self.weights:
            raise ValueError("FacialExpression requires expression weights")
        clean = {}
        for name, value in self.weights.items():
            amount = float(value)
            if not isinstance(name, str) or not name or not math.isfinite(amount) or not 0.0 <= amount <= 1.0:
                raise ValueError("Expression names must be non-empty and weights must be in [0, 1]")
            clean[name] = amount
        self.weights = clean

    def activate(self, scene) -> None:
        super().activate(scene)
        character = scene.get_character(self.character_id)
        self._origin = dict(character.expressions)

    def apply(self, scene, time: float) -> None:
        character = scene.get_character(self.character_id)
        if not self._activated:
            self.activate(scene)
        amount = 1.0 if self.duration == 0.0 else _smoothstep((time - self.start) / self.duration)
        names = set(self._origin) | set(self.weights)
        character.expressions = {
            name: float(np.clip(
                self._origin.get(name, 0.0) +
                (self.weights.get(name, 0.0) - self._origin.get(name, 0.0)) * amount,
                0.0, 1.0
            ))
            for name in names
        }
        if time >= self.end and not getattr(self, "_event_emitted", False):
            scene.emit_event("expression_changed", {
                "character_id": self.character_id, "weights": dict(character.expressions)
            })
            self._event_emitted = True
