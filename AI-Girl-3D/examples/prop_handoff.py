"""A small, renderer-free staged handoff scene driven by one story clock."""
from aigirl3d.character import CharacterRuntime
from aigirl3d.humanoid import make_starter_humanoid
from aigirl3d.prop import PropRuntime
from aigirl3d.scene import SceneRuntime
from aigirl3d.story import (
    ApproachCharacter, AttachProp, DialogueLine, FacialExpression,
    FaceCharacter, PoseGesture, ReachForProp, StoryTimeline, TransferProp,
)

rig = make_starter_humanoid()
scene = SceneRuntime()
scene.add_character(CharacterRuntime("alice", rig, position=[-0.25, 0, 0]))
scene.add_character(CharacterRuntime("bob", rig, position=[0.35, 0, 0]))
scene.add_prop(PropRuntime("letter", position=[0.0, 1.1, 0.0]))

scene.set_timeline(StoryTimeline([
    # 1. Bob moves into a comfortable handoff distance; both turn to face each other.
    ApproachCharacter(0.0, 1.0, character_id="bob", target_id="alice", distance=0.8),
    FaceCharacter(0.0, 0.8, character_id="alice", target_id="bob"),
    FaceCharacter(0.0, 0.8, character_id="bob", target_id="alice"),

    # 2. Alice reaches for the letter, then takes it into her hand.
    ReachForProp(
        0.8, 0.7, character_id="alice", prop_id="letter",
        target_rotations={"right_upper_arm": [0, -55, 0],
                          "right_forearm": [0, 0, -28]},
    ),
    AttachProp(1.5, 0.0, prop_id="letter", character_id="alice",
               hand_bone="right_hand"),
    FacialExpression(1.0, 0.4, character_id="alice", weights={"warm_smile": 0.85}),
    DialogueLine(1.1, 1.1, speaker_id="alice",
                 text="I wanted you to have this.", emotion="warm"),

    # 3. Bob reaches; the prop changes hands only when both hands are close enough.
    ReachForProp(
        2.0, 0.6, character_id="bob", prop_id="letter",
        target_rotations={"left_upper_arm": [0, 55, 0],
                          "left_forearm": [0, 0, 30]},
    ),
    TransferProp(2.6, 0.0, prop_id="letter", giver_id="alice",
                 receiver_id="bob", receiver_hand_bone="left_hand",
                 max_distance=1.5),

    # 4. Both characters lower their arms after the transfer.
    PoseGesture(
        2.6, 0.7, character_id="alice",
        target_rotations={"right_upper_arm": [0, 0, 0],
                          "right_forearm": [0, 0, 0]},
    ),
    PoseGesture(
        2.6, 0.7, character_id="bob",
        target_rotations={"left_upper_arm": [0, 0, 0],
                          "left_forearm": [0, 0, 0]},
    ),
    FacialExpression(2.6, 0.4, character_id="bob", weights={"happy": 0.9}),
    DialogueLine(2.8, 1.0, speaker_id="bob",
                 text="I'll treasure it. Thank you.", emotion="happy"),
]))

for _ in range(8):
    scene.update(0.5)
    prop = scene.get_prop("letter")
    position = prop.world_transform(scene).position.round(3)
    print(f"t={scene.time:.1f}s holder={prop.holder_id} prop={position}")
    for event in scene.drain_events():
        print("EVENT", event)
