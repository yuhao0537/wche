import numpy as np
import pytest

from aigirl3d.humanoid import make_starter_humanoid
from aigirl3d.math3d import quat_from_euler_xyz_degrees
from aigirl3d.motion_layers import blend_pose_layer
from aigirl3d.pose import Pose


def test_layer_only_changes_masked_bones():
    rig = make_starter_humanoid()
    base = Pose()
    overlay = Pose(root_translation=[5, 0, 0])
    overlay.set_rotation(rig, "head", quat_from_euler_xyz_degrees([0, 90, 0]))
    overlay.set_rotation(rig, "left_hand", quat_from_euler_xyz_degrees([30, 0, 0]))

    result = blend_pose_layer(rig, base, overlay, 1.0, ["head"])

    assert np.allclose(result.get_rotation("head"), overlay.get_rotation("head"))
    assert np.allclose(result.get_rotation("left_hand"), base.get_rotation("left_hand"))
    assert np.allclose(result.root_translation, base.root_translation)


def test_layer_blends_masked_rotation_and_keeps_unmasked_pose():
    rig = make_starter_humanoid()
    base = Pose()
    overlay = Pose()
    overlay.set_rotation(rig, "head", quat_from_euler_xyz_degrees([0, 90, 0]))
    overlay.set_rotation(rig, "right_hand", quat_from_euler_xyz_degrees([45, 0, 0]))

    result = blend_pose_layer(rig, base, overlay, 0.5, ["head"])
    expected = quat_from_euler_xyz_degrees([0, 45, 0])

    assert np.allclose(result.get_rotation("head"), expected)
    assert np.allclose(result.get_rotation("right_hand"), base.get_rotation("right_hand"))


def test_layer_can_explicitly_blend_root_translation():
    rig = make_starter_humanoid()
    base = Pose(root_translation=[0, 0, 0])
    overlay = Pose(root_translation=[4, 2, 0])

    result = blend_pose_layer(rig, base, overlay, 0.25, [], include_root=True)
    assert np.allclose(result.root_translation, [1, 0.5, 0])


def test_layer_validates_mask_and_weight():
    rig = make_starter_humanoid()
    with pytest.raises(ValueError):
        blend_pose_layer(rig, Pose(), Pose(), 1.0, ["not_a_bone"])
    with pytest.raises(TypeError):
        blend_pose_layer(rig, Pose(), Pose(), 1.0, "head")
    with pytest.raises(ValueError):
        blend_pose_layer(rig, Pose(), Pose(), float("nan"), ["head"])
