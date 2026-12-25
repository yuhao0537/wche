import numpy as np
import pytest

from aigirl3d.character import CharacterRuntime
from aigirl3d.humanoid import make_starter_humanoid
from aigirl3d.math3d import quat_from_euler_xyz_degrees
from aigirl3d.motion import AnimationClip, Keyframe
from aigirl3d.motion_state import MotionStateMachine
from aigirl3d.pose import Pose
from aigirl3d.scene import SceneRuntime
from aigirl3d.story import EmitEvent, FaceCharacter, MotionTransition, MoveTo, StoryTimeline


def make_scene():
    rig = make_starter_humanoid()
    scene = SceneRuntime()
    scene.add_character(CharacterRuntime("alice", rig, position=[0, 0, 0]))
    scene.add_character(CharacterRuntime("bob", rig, position=[2, 0, 0]))
    return scene


def test_move_to_interpolates_position_on_shared_timeline():
    scene = make_scene()
    timeline = StoryTimeline([MoveTo(1.0, 2.0, character_id="alice", destination=[2, 0, 0])])
    timeline.apply(scene, 1.0)
    assert np.allclose(scene.get_character("alice").world.position, [0, 0, 0])
    timeline.apply(scene, 2.0)
    assert np.allclose(scene.get_character("alice").world.position, [1, 0, 0], atol=1e-6)
    timeline.apply(scene, 3.0)
    assert np.allclose(scene.get_character("alice").world.position, [2, 0, 0])


def test_face_character_turns_towards_target():
    scene = make_scene()
    timeline = StoryTimeline([FaceCharacter(0.0, 1.0, character_id="alice", target_id="bob")])
    timeline.apply(scene, 1.0)
    actual = scene.get_character("alice").world.rotation
    expected = quat_from_euler_xyz_degrees([0, 90, 0])
    assert np.allclose(actual, expected, atol=1e-6)


def test_emit_event_occurs_once_when_timeline_reaches_start():
    scene = make_scene()
    timeline = StoryTimeline([EmitEvent(1.0, 0.0, name="gift_received", payload={"by": "bob"})])
    timeline.apply(scene, 0.5)
    assert scene.drain_events() == []
    timeline.apply(scene, 1.0)
    timeline.apply(scene, 2.0)
    events = scene.drain_events()
    assert len(events) == 1
    assert events[0]["name"] == "gift_received"
    assert events[0]["payload"] == {"by": "bob"}


def test_motion_transition_action_triggers_character_state():
    scene = make_scene()
    rig = make_starter_humanoid()
    machine = MotionStateMachine()
    idle = AnimationClip("idle", [Keyframe(0, Pose()), Keyframe(1, Pose())])
    wave = AnimationClip("wave", [Keyframe(0, Pose()), Keyframe(1, Pose())])
    machine.add_state("idle", idle)
    machine.add_state("wave", wave)
    machine.start("idle")
    scene.get_character("alice").motion = machine
    timeline = StoryTimeline([MotionTransition(0.5, 0.0, character_id="alice", state_name="wave")])
    timeline.apply(scene, 0.49)
    assert machine.current_state == "idle"
    timeline.apply(scene, 0.5)
    assert machine.transitioning


def test_timeline_rejects_backwards_time_and_invalid_actions():
    timeline = StoryTimeline([EmitEvent(1.0, 0.0, name="beat")])
    timeline.apply(make_scene(), 1.0)
    with pytest.raises(ValueError):
        timeline.apply(make_scene(), 0.5)
    with pytest.raises(ValueError):
        MoveTo(-1, 1, character_id="alice", destination=[0, 0, 0])
    with pytest.raises(ValueError):
        FaceCharacter(0, float("nan"), character_id="a", target_id="b")


def test_scene_update_runs_attached_story_timeline_and_emits_events():
    scene = make_scene()
    timeline = StoryTimeline([
        MoveTo(0.0, 1.0, character_id="alice", destination=[1, 0, 0]),
        EmitEvent(0.5, 0.0, name="arrived_mid_scene"),
    ])
    scene.set_timeline(timeline)
    scene.update(0.5)
    assert scene.time == pytest.approx(0.5)
    assert scene.drain_events()[0]["name"] == "arrived_mid_scene"
    scene.update(0.5)
    assert np.allclose(scene.get_character("alice").world.position, [1, 0, 0])
