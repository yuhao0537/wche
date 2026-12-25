import numpy as np
import pytest

from aigirl3d.humanoid import make_starter_humanoid
from aigirl3d.motion_gait import ProceduralGait
from aigirl3d.pose import Pose


def test_gait_swings_legs_in_opposite_directions():
    rig = make_starter_humanoid()
    gait = ProceduralGait(cycles_per_second=1.0)
    pose = gait.sample(rig, 0.25)

    left = pose.get_rotation("left_thigh")
    right = pose.get_rotation("right_thigh")
    assert not np.allclose(left, right)
    assert np.allclose(pose.get_rotation("left_shin"), [1.0, 0.0, 0.0, 0.0])
    assert not np.allclose(pose.get_rotation("right_shin"), [1.0, 0.0, 0.0, 0.0])


def test_gait_is_periodic_and_deterministic():
    rig = make_starter_humanoid()
    gait = ProceduralGait(cycles_per_second=1.25)
    first = gait.sample(rig, 0.37)
    repeated = gait.sample(rig, 0.37)
    next_cycle = gait.sample(rig, 0.37 + 0.8)

    for bone in ("left_thigh", "right_thigh", "left_shin", "right_shin", "left_upper_arm"):
        assert np.allclose(first.get_rotation(bone), repeated.get_rotation(bone))
        assert np.allclose(first.get_rotation(bone), next_cycle.get_rotation(bone), atol=1e-7)


def test_gait_preserves_unrelated_base_pose_and_root_xz():
    rig = make_starter_humanoid()
    base = Pose(root_translation=[2.0, 0.5, -3.0])
    base.set_euler(rig, "head", [0.0, 20.0, 0.0])
    pose = ProceduralGait().sample(rig, 0.2, base_pose=base)

    assert np.allclose(pose.get_rotation("head"), base.get_rotation("head"))
    assert pose.root_translation[0] == pytest.approx(2.0)
    assert pose.root_translation[2] == pytest.approx(-3.0)
    assert pose.root_translation[1] >= 0.5


def test_gait_starts_at_neutral_and_validates_inputs():
    rig = make_starter_humanoid()
    gait = ProceduralGait()
    pose = gait.sample(rig, 0.0)
    assert np.allclose(pose.root_translation, [0.0, 0.0, 0.0])
    assert np.allclose(pose.get_rotation("left_thigh"), [1.0, 0.0, 0.0, 0.0])
    with pytest.raises(ValueError):
        gait.sample(rig, -0.1)
    with pytest.raises(ValueError):
        ProceduralGait(cycles_per_second=0)