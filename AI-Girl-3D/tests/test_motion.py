import numpy as np
import pytest

from aigirl3d.humanoid import make_starter_humanoid
from aigirl3d.math3d import quat_from_euler_xyz_degrees, quat_rotate
from aigirl3d.motion import AnimationClip, Keyframe, blend_poses
from aigirl3d.pose import Pose


def _pose(root_x=0.0, head_yaw=0.0):
    pose = Pose(root_translation=[root_x, 0.0, 0.0])
    if head_yaw:
        pose.rotations["head"] = quat_from_euler_xyz_degrees([0.0, head_yaw, 0.0])
    return pose


def test_blend_poses_interpolates_root_and_rotation():
    rig = make_starter_humanoid()
    result = blend_poses(rig, _pose(0.0, 0.0), _pose(2.0, 90.0), 0.5)

    assert np.allclose(result.root_translation, [1.0, 0.0, 0.0])
    assert np.allclose(quat_rotate(result.get_rotation("head"), [0, 0, 1]), [np.sqrt(0.5), 0, np.sqrt(0.5)])


def test_blend_weight_is_clamped():
    rig = make_starter_humanoid()
    source, target = _pose(1.0), _pose(3.0)

    assert np.allclose(blend_poses(rig, source, target, -1).root_translation, source.root_translation)
    assert np.allclose(blend_poses(rig, source, target, 2).root_translation, target.root_translation)


def test_clip_samples_between_keyframes():
    rig = make_starter_humanoid()
    clip = AnimationClip("turn", [
        Keyframe(0.0, _pose(0.0, 0.0)),
        Keyframe(2.0, _pose(2.0, 90.0)),
    ])

    middle = clip.sample(rig, 1.0)
    assert np.allclose(middle.root_translation, [1.0, 0.0, 0.0])
    assert np.allclose(quat_rotate(middle.get_rotation("head"), [0, 0, 1]), [np.sqrt(0.5), 0, np.sqrt(0.5)])


def test_non_looping_clip_clamps_to_endpoints():
    rig = make_starter_humanoid()
    clip = AnimationClip("move", [Keyframe(0.0, _pose(1.0)), Keyframe(1.0, _pose(2.0))])

    assert np.allclose(clip.sample(rig, -3).root_translation, [1, 0, 0])
    assert np.allclose(clip.sample(rig, 8).root_translation, [2, 0, 0])


def test_looping_clip_interpolates_across_end_boundary():
    rig = make_starter_humanoid()
    clip = AnimationClip(
        "loop",
        [Keyframe(0.0, _pose(0.0)), Keyframe(1.0, _pose(1.0))],
        duration=2.0,
    )

    assert np.allclose(clip.sample(rig, 1.5, loop=True).root_translation, [0.5, 0, 0])
    assert np.allclose(clip.sample(rig, 2.0, loop=True).root_translation, [0, 0, 0])


def test_clip_rejects_duplicate_or_invalid_keyframe_times():
    with pytest.raises(ValueError):
        Keyframe(-1.0, Pose())
    with pytest.raises(ValueError):
        AnimationClip("bad", [Keyframe(0.0, Pose()), Keyframe(0.0, Pose())])
    with pytest.raises(ValueError):
        AnimationClip("bad", [Keyframe(2.0, Pose())], duration=1.0)


def test_clip_rejects_pose_for_different_skeleton():
    rig = make_starter_humanoid()
    clip = AnimationClip("bad", [Keyframe(0.0, Pose(rotations={"missing": [1, 0, 0, 0]}))])

    with pytest.raises(ValueError):
        clip.sample(rig, 0.0)



def test_looping_clip_interpolates_before_first_keyframe():
    rig = make_starter_humanoid()
    clip = AnimationClip(
        "offset_loop",
        [Keyframe(0.25, _pose(0.0)), Keyframe(1.25, _pose(1.0))],
        duration=2.0,
    )

    assert np.allclose(clip.sample(rig, 0.0, loop=True).root_translation, [0.25, 0, 0])
    assert np.allclose(
        clip.sample(rig, 0.0, loop=True).root_translation,
        clip.sample(rig, 2.0, loop=True).root_translation,
    )
