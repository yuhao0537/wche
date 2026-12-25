import numpy as np
import pytest

from aigirl3d.character import CharacterRuntime
from aigirl3d.humanoid import make_starter_humanoid
from aigirl3d.math3d import quat_from_euler_xyz_degrees
from aigirl3d.motion import AnimationClip, Keyframe
from aigirl3d.motion_state import MotionStateMachine
from aigirl3d.pose import Pose
from aigirl3d.scene import SceneRuntime


def constant_clip(name, x):
    pose = Pose(root_translation=[x, 0, 0])
    return AnimationClip(name, [Keyframe(0, pose), Keyframe(1, pose)])


def test_character_clones_skeleton_and_pose_state():
    rig = make_starter_humanoid()
    initial = Pose(root_translation=[1, 0, 0])
    first = CharacterRuntime("one", rig, pose=initial)
    second = CharacterRuntime("two", rig, pose=initial)
    assert first.skeleton is not second.skeleton
    assert first.skeleton.bones["root"] is not second.skeleton.bones["root"]
    assert first.pose is not second.pose
    first.pose.root_translation[0] = 9
    assert second.pose.root_translation[0] == 1
    assert rig.bones["root"].rest_translation.tolist() == [0, 0, 0]


def test_character_owns_world_transform_and_applies_it_to_fk():
    rig = make_starter_humanoid()
    a = CharacterRuntime("a", rig, position=[2, 0, 0])
    b = CharacterRuntime("b", rig, position=[-2, 0, 0])
    a_hand = a.world_transforms()["right_hand"].position
    b_hand = b.world_transforms()["right_hand"].position
    assert np.allclose(a_hand - b_hand, [4, 0, 0])


def test_character_world_rotation_is_composed_with_joint_fk():
    character = CharacterRuntime(
        "turner", make_starter_humanoid(),
        rotation=quat_from_euler_xyz_degrees([0, 90, 0]),
    )
    root = character.world_transforms()["root"]
    assert np.allclose(root.rotation, quat_from_euler_xyz_degrees([0, 90, 0]))


def test_scene_advances_all_characters_with_one_shared_delta():
    rig = make_starter_humanoid()
    a_machine = MotionStateMachine()
    a_machine.add_state("move", constant_clip("a", 1), loop=False)
    a_machine.start("move")
    b_machine = MotionStateMachine()
    b_machine.add_state("move", constant_clip("b", 3), loop=False)
    b_machine.start("move")
    scene = SceneRuntime()
    scene.add_character(CharacterRuntime("a", rig, motion=a_machine))
    scene.add_character(CharacterRuntime("b", rig, motion=b_machine))
    result = scene.update(0.25)
    assert scene.time == pytest.approx(0.25)
    assert set(result) == {"a", "b"}
    assert result["a"]["root"].position[0] == pytest.approx(1)
    assert result["b"]["root"].position[0] == pytest.approx(3)


def test_scene_rejects_duplicate_ids_and_supports_lookup_removal():
    scene = SceneRuntime()
    character = CharacterRuntime("hero", make_starter_humanoid())
    scene.add_character(character)
    with pytest.raises(ValueError):
        scene.add_character(CharacterRuntime("hero", make_starter_humanoid()))
    assert scene.get_character("hero") is character
    assert scene.remove_character("hero") is character
    with pytest.raises(KeyError):
        scene.get_character("hero")


@pytest.mark.parametrize("dt", [-1, float("nan"), float("inf")])
def test_scene_rejects_invalid_delta_without_advancing_clock(dt):
    scene = SceneRuntime()
    with pytest.raises(ValueError):
        scene.update(dt)
    assert scene.time == 0


def test_character_rejects_invalid_pose_and_world_transform():
    character = CharacterRuntime("hero", make_starter_humanoid())
    with pytest.raises(ValueError):
        character.set_pose(Pose(rotations={"not_a_bone": [1, 0, 0, 0]}))
    with pytest.raises(ValueError):
        character.set_world_transform(position=[0, float("nan"), 0])


def test_scene_rejects_shared_motion_state_machine():
    rig = make_starter_humanoid()
    machine = MotionStateMachine()
    machine.add_state("idle", constant_clip("idle", 0))
    machine.start("idle")
    scene = SceneRuntime()
    scene.add_character(CharacterRuntime("first", rig, motion=machine))
    with pytest.raises(ValueError, match="independent motion state machine"):
        scene.add_character(CharacterRuntime("second", rig, motion=machine))
