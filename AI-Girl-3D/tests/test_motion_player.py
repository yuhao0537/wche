import numpy as np
import pytest

from aigirl3d.humanoid import make_starter_humanoid
from aigirl3d.motion import AnimationClip, Keyframe
from aigirl3d.motion_player import AnimationPlayer
from aigirl3d.pose import Pose


def make_clip():
    return AnimationClip("root_move", [
        Keyframe(0.0, Pose(root_translation=[0, 0, 0])),
        Keyframe(2.0, Pose(root_translation=[2, 0, 0])),
    ])


def test_player_advances_and_stops_at_end():
    rig = make_starter_humanoid()
    player = AnimationPlayer(make_clip())
    middle = player.update(0.5, rig)
    assert np.allclose(middle.root_translation, [0.5, 0, 0])
    assert player.playing
    end = player.update(5.0, rig)
    assert np.allclose(end.root_translation, [2, 0, 0])
    assert not player.playing


def test_pause_resume_and_stop():
    rig = make_starter_humanoid()
    player = AnimationPlayer(make_clip())
    player.update(0.5, rig)
    player.pause()
    player.update(0.5, rig)
    assert player.time == pytest.approx(0.5)
    player.resume()
    player.update(0.5, rig)
    assert player.time == pytest.approx(1.0)
    player.stop()
    assert player.time == 0.0
    assert not player.playing


def test_looping_and_seek():
    rig = make_starter_humanoid()
    player = AnimationPlayer(make_clip(), loop=True)
    player.update(2.5, rig)
    assert player.time == pytest.approx(0.5)
    assert np.allclose(player.update(0.0, rig).root_translation, [0.5, 0, 0])
    player.seek(5.0)
    assert player.time == pytest.approx(1.0)


def test_speed_and_validation():
    rig = make_starter_humanoid()
    player = AnimationPlayer(make_clip(), speed=2.0)
    player.update(0.25, rig)
    assert player.time == pytest.approx(0.5)
    with pytest.raises(ValueError):
        player.speed = player._validate_speed(0)
    with pytest.raises(ValueError):
        player.update(-0.1, rig)
    with pytest.raises(ValueError):
        player.seek(float("nan"))


def test_play_without_clip_fails_clearly():
    player = AnimationPlayer()
    with pytest.raises(ValueError):
        player.play()
