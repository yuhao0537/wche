import numpy as np
import pytest

from aigirl3d.character import CharacterRuntime
from aigirl3d.humanoid import make_starter_humanoid
from aigirl3d.scene import SceneRuntime
from aigirl3d.story import (
    ApproachCharacter, FacialExpression, PoseGesture, ReachForProp, StoryTimeline,
)
from aigirl3d.prop import PropRuntime


def make_scene():
    rig = make_starter_humanoid()
    scene = SceneRuntime()
    scene.add_character(CharacterRuntime("alice", rig, position=[-1.0, 0.0, 0.0]))
    scene.add_character(CharacterRuntime("bob", rig, position=[1.0, 0.0, 0.0]))
    scene.add_prop(PropRuntime("letter", position=[0.0, 1.0, 0.0]))
    return scene


def test_approach_character_stages_actor_at_target_relative_distance():
    scene = make_scene()
    action = ApproachCharacter(
        0.0, 2.0, character_id="bob", target_id="alice", distance=0.8
    )
    timeline = StoryTimeline([action])
    timeline.apply(scene, 0.0)
    timeline.apply(scene, 1.0)
    alice = scene.get_character("alice").world.position
    bob = scene.get_character("bob").world.position
    assert np.linalg.norm((bob - alice)[[0, 2]]) == pytest.approx(1.4, abs=1e-6)
    timeline.apply(scene, 2.0)
    assert np.linalg.norm(
        (scene.get_character("bob").world.position - alice)[[0, 2]]
    ) == pytest.approx(0.8, abs=1e-6)


def test_pose_gesture_interpolates_bone_rotation_and_holds_target():
    scene = make_scene()
    action = PoseGesture(
        0.0, 1.0, character_id="alice",
        target_rotations={"right_upper_arm": [0, -60, 0]},
    )
    timeline = StoryTimeline([action])
    timeline.apply(scene, 0.0)
    start = scene.get_character("alice").pose.get_rotation("right_upper_arm")
    timeline.apply(scene, 0.5)
    middle = scene.get_character("alice").pose.get_rotation("right_upper_arm")
    timeline.apply(scene, 1.0)
    end = scene.get_character("alice").pose.get_rotation("right_upper_arm")
    assert not np.allclose(start, middle)
    assert not np.allclose(start, end)
    assert np.allclose(np.linalg.norm(end), 1.0)


def test_reach_for_prop_emits_started_and_finished_events():
    scene = make_scene()
    action = ReachForProp(
        0.5, 1.0, character_id="alice", prop_id="letter",
        target_rotations={"right_upper_arm": [0, -45, 0],
                          "right_forearm": [0, 0, -30]},
    )
    timeline = StoryTimeline([action])
    timeline.apply(scene, 0.5)
    started = scene.drain_events()
    assert [event["name"] for event in started] == ["reach_started"]
    timeline.apply(scene, 1.5)
    finished = scene.drain_events()
    assert [event["name"] for event in finished] == ["reach_finished"]
    timeline.apply(scene, 2.0)
    assert scene.drain_events() == []


def test_facial_expression_weights_blend_and_emit_completion_event():
    scene = make_scene()
    action = FacialExpression(
        0.0, 1.0, character_id="bob", weights={"happy": 0.8, "surprised": 0.2}
    )
    timeline = StoryTimeline([action])
    timeline.apply(scene, 0.5)
    assert 0.0 < scene.get_character("bob").expressions["happy"] < 0.8
    timeline.apply(scene, 1.0)
    assert scene.get_character("bob").expressions["happy"] == pytest.approx(0.8)
    event = scene.drain_events()
    assert event[-1]["name"] == "expression_changed"


def test_approach_rejects_same_character_and_invalid_distance():
    with pytest.raises(ValueError):
        ApproachCharacter(0, 1, character_id="alice", target_id="alice")
    with pytest.raises(ValueError):
        ApproachCharacter(0, 1, character_id="alice", target_id="bob", distance=0)
