from __future__ import annotations

from .character import CharacterRuntime
from .humanoid import make_starter_humanoid
from .prop import PropRuntime
from .render import render_scene_gif
from .scene import SceneRuntime
from .story import (
    ApproachCharacter, AttachProp, DialogueLine, FacialExpression,
    FaceCharacter, PoseGesture, ReachForProp, StoryTimeline, TransferProp,
)


def build_demo_scene() -> SceneRuntime:
    """Build the bundled two-character letter handoff short scene."""
    rig = make_starter_humanoid()
    scene = SceneRuntime()
    scene.add_character(CharacterRuntime("Alice", rig, position=[-0.25, 0, 0]))
    scene.add_character(CharacterRuntime("Bob", rig, position=[0.35, 0, 0]))
    scene.add_prop(PropRuntime("letter", position=[0.0, 1.1, 0.0]))
    scene.set_timeline(StoryTimeline([
        ApproachCharacter(0.0, 1.0, character_id="Bob", target_id="Alice", distance=0.8),
        FaceCharacter(0.0, 0.8, character_id="Alice", target_id="Bob"),
        FaceCharacter(0.0, 0.8, character_id="Bob", target_id="Alice"),
        ReachForProp(
            0.8, 0.7, character_id="Alice", prop_id="letter",
            target_rotations={"right_upper_arm": [0, -55, 0],
                              "right_forearm": [0, 0, -28]},
        ),
        AttachProp(1.5, 0.0, prop_id="letter", character_id="Alice",
                   hand_bone="right_hand"),
        FacialExpression(1.0, 0.4, character_id="Alice", weights={"warm_smile": 0.85}),
        DialogueLine(1.1, 1.1, speaker_id="Alice",
                     text="I wanted you to have this.", emotion="warm"),
        ReachForProp(
            2.0, 0.6, character_id="Bob", prop_id="letter",
            target_rotations={"left_upper_arm": [0, 55, 0],
                              "left_forearm": [0, 0, 30]},
        ),
        TransferProp(2.6, 0.0, prop_id="letter", giver_id="Alice",
                     receiver_id="Bob", receiver_hand_bone="left_hand",
                     max_distance=1.5),
        PoseGesture(
            2.6, 0.7, character_id="Alice",
            target_rotations={"right_upper_arm": [0, 0, 0],
                              "right_forearm": [0, 0, 0]},
        ),
        PoseGesture(
            2.6, 0.7, character_id="Bob",
            target_rotations={"left_upper_arm": [0, 0, 0],
                              "left_forearm": [0, 0, 0]},
        ),
        FacialExpression(2.6, 0.4, character_id="Bob", weights={"happy": 0.9}),
        DialogueLine(2.8, 1.0, speaker_id="Bob",
                     text="I'll treasure it. Thank you.", emotion="happy"),
    ]))
    return scene


def make_demo_film(output_path="output/first_short.gif", *, fps=12):
    scene = build_demo_scene()
    return render_scene_gif(
        scene,
        output_path,
        duration=4.0,
        fps=fps,
        title="The Letter  |  AI-Girl-3D",
    )


__all__ = ["build_demo_scene", "make_demo_film"]
