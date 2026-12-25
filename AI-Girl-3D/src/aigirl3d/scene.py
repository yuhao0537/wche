from __future__ import annotations

import math

from .character import CharacterRuntime


class SceneRuntime:
    """A shared deterministic clock and registry for independent characters."""

    def __init__(self):
        self.characters: dict[str, CharacterRuntime] = {}
        self.time = 0.0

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

    def get_character(self, character_id: str) -> CharacterRuntime:
        try:
            return self.characters[character_id]
        except KeyError:
            raise KeyError(f"Unknown character: {character_id}") from None

    def update(self, dt: float) -> dict:
        """Advance every character by the same validated delta and return world FK."""
        delta = float(dt)
        if not math.isfinite(delta) or delta < 0.0:
            raise ValueError("Delta time must be finite and non-negative")
        for character in self.characters.values():
            character.update(delta)
        self.time += delta
        return self.sample_world_transforms()

    def sample_world_transforms(self) -> dict:
        return {
            character_id: character.world_transforms()
            for character_id, character in self.characters.items()
        }


__all__ = ["SceneRuntime"]
