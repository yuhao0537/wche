import numpy as np
import pytest

from aigirl3d.humanoid import make_starter_humanoid
from aigirl3d.kinematics import forward_kinematics
from aigirl3d.math3d import quat_from_euler_xyz_degrees, quat_rotate
from aigirl3d.pose import Pose
from aigirl3d.skeleton import Bone, Skeleton


def test_humanoid_bones():
    rig = make_starter_humanoid()
    assert "head" in rig.bones and "right_foot" in rig.bones
    assert len(rig.order) == len(rig.bones)
    assert rig.order.index("root") == 0


def test_rest_pose_positions():
    world = forward_kinematics(make_starter_humanoid(), Pose())
    assert np.allclose(world["head"].position, [0, 1.62, 0])
    assert np.allclose(world["left_foot"].position, [-0.10, 0.00, 0.04])
    assert np.allclose(world["right_foot"].position, [0.10, 0.00, 0.04])


def test_root_translation():
    pose = Pose(root_translation=np.array([1.0, 0.0, 2.0]))
    world = forward_kinematics(make_starter_humanoid(), pose)
    assert np.allclose(world["head"].position, [1, 1.62, 2])


def test_joint_limit_clamp():
    rig = make_starter_humanoid()
    pose = Pose()
    pose.set_euler(rig, "right_forearm", [999, 0, 0])
    assert np.isfinite(pose.get_rotation("right_forearm")).all()


def test_unknown_bone():
    with pytest.raises(KeyError):
        Pose().set_euler(make_starter_humanoid(), "wing", [0, 0, 0])


def test_quaternion_rotation():
    q = quat_from_euler_xyz_degrees([0, 90, 0])
    assert np.allclose(quat_rotate(q, [0, 0, 1]), [1, 0, 0], atol=1e-6)


def test_parent_rotation_moves_child_offset():
    rig = Skeleton([Bone("root", None), Bone("child", "root", [0, 0, 1])])
    pose = Pose()
    pose.set_euler(rig, "root", [0, 90, 0])
    world = forward_kinematics(rig, pose)
    assert np.allclose(world["child"].position, [1, 0, 0], atol=1e-6)


def test_pose_rejects_unknown_rotation_names():
    rig = make_starter_humanoid()
    pose = Pose(rotations={"not_a_bone": [1, 0, 0, 0]})
    with pytest.raises(ValueError, match="unknown bones"):
        forward_kinematics(rig, pose)


def test_skeleton_rejects_multiple_roots():
    with pytest.raises(ValueError, match="exactly one root"):
        Skeleton([Bone("root_a", None), Bone("root_b", None)])


def test_skeleton_rejects_cycles():
    with pytest.raises(ValueError, match="cycle"):
        Skeleton([Bone("a", "b"), Bone("b", "a")])


def test_zero_quaternion_is_rejected():
    with pytest.raises(ValueError, match="Zero-length"):
        Pose(rotations={"head": [0, 0, 0, 0]})


def test_non_finite_root_translation_is_rejected():
    with pytest.raises(ValueError, match="finite 3D"):
        Pose(root_translation=[0, float("nan"), 0])
