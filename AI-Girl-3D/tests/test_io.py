import numpy as np

from aigirl3d.humanoid import make_starter_humanoid
from aigirl3d.io import load_pose, load_skeleton, save_pose, save_skeleton
from aigirl3d.kinematics import forward_kinematics
from aigirl3d.pose import Pose


def test_skeleton_json_round_trip(tmp_path):
    original = make_starter_humanoid()
    path = tmp_path / "skeleton.json"
    save_skeleton(original, path)
    loaded = load_skeleton(path)
    assert loaded.order == original.order
    assert np.allclose(
        forward_kinematics(original)["head"].position,
        forward_kinematics(loaded)["head"].position,
    )


def test_pose_json_round_trip(tmp_path):
    rig = make_starter_humanoid()
    original = Pose(root_translation=[1, 0, 2])
    original.set_euler(rig, "head", [0, 12, 0])
    path = tmp_path / "pose.json"
    save_pose(original, path)
    loaded = load_pose(path)
    assert np.allclose(loaded.root_translation, original.root_translation)
    assert np.allclose(loaded.get_rotation("head"), original.get_rotation("head"))
