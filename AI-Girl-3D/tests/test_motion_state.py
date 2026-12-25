import numpy as np
import pytest

from aigirl3d.humanoid import make_starter_humanoid
from aigirl3d.math3d import quat_from_euler_xyz_degrees, quat_rotate
from aigirl3d.motion import AnimationClip, Keyframe
from aigirl3d.motion_state import MotionStateMachine
from aigirl3d.pose import Pose


def make_clip(name, x0, x1):
    return AnimationClip(name, [
        Keyframe(0.0, Pose(root_translation=[x0, 0, 0])),
        Keyframe(1.0, Pose(root_translation=[x1, 0, 0])),
    ])


def test_state_machine_starts_and_samples_state():
    rig = make_starter_humanoid()
    machine = MotionStateMachine()
    machine.add_state("idle", make_clip("idle", 0, 0))
    machine.start("idle")
    assert np.allclose(machine.update(0.2, rig).root_translation, [0, 0, 0])


def test_crossfade_interpolates_between_states():
    rig = make_starter_humanoid()
    machine = MotionStateMachine()
    machine.add_state("idle", make_clip("idle", 0, 0), loop=True)
    machine.add_state("move", make_clip("move", 2, 2), loop=True)
    machine.start("idle")
    machine.transition_to("move", 1.0)
    halfway = machine.update(0.5, rig)
    assert np.allclose(halfway.root_translation, [1, 0, 0])
    assert machine.transitioning
    end = machine.update(0.5, rig)
    assert np.allclose(end.root_translation, [2, 0, 0])
    assert machine.current_state == "move"
    assert not machine.transitioning


def test_zero_duration_transition_is_immediate():
    machine = MotionStateMachine()
    machine.add_state("a", make_clip("a", 0, 0))
    machine.add_state("b", make_clip("b", 1, 1))
    machine.start("a")
    machine.transition_to("b", 0)
    assert machine.current_state == "b"
    assert not machine.transitioning


def test_invalid_state_and_transition_are_rejected():
    machine = MotionStateMachine()
    machine.add_state("a", make_clip("a", 0, 0))
    with pytest.raises(RuntimeError):
        machine.transition_to("a", 0.2)
    with pytest.raises(KeyError):
        machine.start("missing")
    machine.start("a")
    with pytest.raises(ValueError):
        machine.transition_to("a", -1)
    machine.add_state("b", make_clip("b", 1, 1))
    machine.transition_to("b", 1)
    with pytest.raises(RuntimeError):
        machine.transition_to("a", 1)


def test_update_rejects_invalid_delta_and_requires_start():
    rig = make_starter_humanoid()
    machine = MotionStateMachine()
    machine.add_state("a", make_clip("a", 0, 0))
    with pytest.raises(RuntimeError):
        machine.update(0.1, rig)
    machine.start("a")
    with pytest.raises(ValueError):
        machine.update(-0.1, rig)

def test_crossfade_blends_joint_rotations_not_only_root_position():
    rig = make_starter_humanoid()
    idle = Pose()
    turned = Pose(rotations={"head": quat_from_euler_xyz_degrees([0, 90, 0])})
    machine = MotionStateMachine()
    machine.add_state("idle", AnimationClip("idle", [Keyframe(0, idle), Keyframe(1, idle)]))
    machine.add_state("look", AnimationClip("look", [Keyframe(0, turned), Keyframe(1, turned)]))
    machine.start("idle")
    machine.transition_to("look", 1.0)
    halfway = machine.update(0.5, rig)
    forward = quat_rotate(halfway.get_rotation("head"), [0, 0, 1])
    assert np.allclose(forward, [np.sqrt(0.5), 0, np.sqrt(0.5)], atol=1e-6)
