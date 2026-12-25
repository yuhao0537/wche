from __future__ import annotations

import json
from pathlib import Path

from .character import CharacterRuntime
from .humanoid import make_starter_humanoid
from .prop import PropRuntime
from .scene import SceneRuntime
from .story import (
    ApproachCharacter, AttachProp, DialogueLine, FaceCharacter, FacialExpression,
    MoveTo, PoseGesture, ReachForProp, StoryTimeline, TransferProp,
)


def scene_from_dict(data: dict) -> SceneRuntime:
    """Compile a small, validated JSON story description into a live scene."""
    if not isinstance(data, dict):
        raise TypeError("Story document must be a JSON object")
    characters = data.get("characters")
    if not isinstance(characters, list) or not characters:
        raise ValueError("Story must define a non-empty characters list")
    scene = SceneRuntime()
    rig = make_starter_humanoid()
    for item in characters:
        if not isinstance(item, dict) or not item.get("id"):
            raise ValueError("Each character requires an id")
        scene.add_character(CharacterRuntime(
            str(item["id"]), rig,
            position=item.get("position", [0.0, 0.0, 0.0]),
            rotation=item.get("rotation", [1.0, 0.0, 0.0, 0.0]),
        ))

    for item in data.get("props", []):
        if not isinstance(item, dict) or not item.get("id"):
            raise ValueError("Each prop requires an id")
        scene.add_prop(PropRuntime(
            str(item["id"]), position=item.get("position", [0.0, 0.0, 0.0])
        ))

    constructors = {
        "approach": lambda a: ApproachCharacter(
            a["start"], a["duration"], character_id=a["character"],
            target_id=a["target"], distance=a.get("distance", 0.85)),
        "move": lambda a: MoveTo(
            a["start"], a["duration"], character_id=a["character"],
            destination=a["destination"], easing=a.get("easing", "smooth")),
        "face": lambda a: FaceCharacter(
            a["start"], a["duration"], character_id=a["character"],
            target_id=a["target"]),
        "reach": lambda a: ReachForProp(
            a["start"], a["duration"], character_id=a["character"],
            prop_id=a["prop"], target_rotations=a["target_rotations"]),
        "pose": lambda a: PoseGesture(
            a["start"], a["duration"], character_id=a["character"],
            target_rotations=a["target_rotations"], easing=a.get("easing", "smooth")),
        "attach": lambda a: AttachProp(
            a["start"], a.get("duration", 0.0), prop_id=a["prop"],
            character_id=a["character"], hand_bone=a.get("hand", "right_hand"),
            local_offset=a.get("offset", [0.0, 0.0, 0.0])),
        "transfer": lambda a: TransferProp(
            a["start"], a.get("duration", 0.0), prop_id=a["prop"],
            giver_id=a["giver"], receiver_id=a["receiver"],
            receiver_hand_bone=a.get("hand", "right_hand"),
            local_offset=a.get("offset", [0.0, 0.0, 0.0]),
            max_distance=a.get("max_distance", 1.5)),
        "dialogue": lambda a: DialogueLine(
            a["start"], a["duration"], speaker_id=a["speaker"],
            text=a["text"], emotion=a.get("emotion"), voice=a.get("voice")),
        "expression": lambda a: FacialExpression(
            a["start"], a["duration"], character_id=a["character"],
            weights=a["weights"]),
    }
    actions = []
    for index, action in enumerate(data.get("actions", [])):
        if not isinstance(action, dict):
            raise ValueError(f"Action {index} must be an object")
        kind = action.get("type")
        if kind not in constructors:
            raise ValueError(f"Action {index} has unsupported type: {kind}")
        try:
            actions.append(constructors[kind](action))
        except KeyError as exc:
            raise ValueError(f"Action {index} ({kind}) is missing field: {exc.args[0]}") from None
    scene.set_timeline(StoryTimeline(actions))
    return scene


def load_story_json(path: str | Path) -> tuple[SceneRuntime, float, str]:
    """Load a story JSON file; returns (scene, duration_seconds, title)."""
    source = Path(path)
    with source.open("r", encoding="utf-8") as stream:
        data = json.load(stream)
    scene = scene_from_dict(data)
    duration = float(data.get("duration", 4.0))
    title = str(data.get("title", "AI-Girl-3D"))
    if duration <= 0:
        raise ValueError("Story duration must be positive")
    return scene, duration, title


__all__ = ["scene_from_dict", "load_story_json"]
