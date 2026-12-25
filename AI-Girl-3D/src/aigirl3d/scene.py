from __future__ import annotations

import math

from .character import CharacterRuntime


class SceneRuntime:
    """A shared deterministic clock and registry for independent characters."""

    def __init__(self):
        self.characters: dict[str, CharacterRuntime] = {}
        self.props = {}
        self.time = 0.0
        self.timeline = None
        self._events: list[dict] = []

    def add_character(self, character: CharacterRuntime) -> None:
        if not isinstance(character, CharacterRuntime):
            raise TypeError("character must be a CharacterRuntime")
        key = character.character_id
        if key in self.characters:
            raise ValueError(f"Character already exists: {key}")
        if character.motion is not None and any(
            existing.motion is character.motion for existing in self.characters.values()
        ):
            raise ValueError("Each character must own an independent motion state machine")
        self.characters[key] = character

    def remove_character(self, character_id: str) -> CharacterRuntime:
        try:
            return self.characters.pop(character_id)
        except KeyError:
            raise KeyError(f"Unknown character: {character_id}") from None

    def add_prop(self, prop) -> None:
        from .prop import PropRuntime
        if not isinstance(prop, PropRuntime):
            raise TypeError("prop must be a PropRuntime")
        if prop.prop_id in self.props:
            raise ValueError(f"Prop already exists: {prop.prop_id}")
        self.props[prop.prop_id] = prop

    def get_prop(self, prop_id: str):
        try:
            return self.props[prop_id]
        except KeyError:
            raise KeyError(f"Unknown prop: {prop_id}") from None

    def sample_props(self) -> dict:
        return {prop_id: prop.world_transform(self) for prop_id, prop in self.props.items()}

    def get_character(self, character_id: str) -> CharacterRuntime:
        try:
            return self.characters[character_id]
        except KeyError:
            raise KeyError(f"Unknown character: {character_id}") from None

    def set_timeline(self, timeline) -> None:
        from .story import StoryTimeline
        if not isinstance(timeline, StoryTimeline):
            raise TypeError("timeline must be a StoryTimeline")
        if timeline._last_time > self.time + 1e-12:
            raise ValueError("Timeline has already advanced beyond this scene")
        self.timeline = timeline

    def emit_event(self, name: str, payload: dict | None = None) -> None:
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Event name cannot be empty")
        self._events.append({
            "time": self.time,
            "name": name.strip(),
            "payload": dict(payload or {}),
        })

    def drain_events(self) -> list[dict]:
        events = self._events
        self._events = []
        return events

    def update(self, dt: float) -> dict:
        """Advance characters on one clock, then apply story actions at the new time."""
        delta = float(dt)
        if not math.isfinite(delta) or delta < 0.0:
            raise ValueError("Delta time must be finite and non-negative")
        for character in self.characters.values():
            character.update(delta)
        self.time += delta
        if self.timeline is not None:
            self.timeline.apply(self, self.time)
        return self.sample_world_transforms()

    def sample_world_transforms(self) -> dict:
        return {
            character_id: character.world_transforms()
            for character_id, character in self.characters.items()
        }


__all__ = ["SceneRuntime"]
