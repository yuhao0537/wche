import numpy as np
import pytest

from aigirl3d.character import CharacterRuntime
from aigirl3d.humanoid import make_starter_humanoid
from aigirl3d.prop import PropRuntime
from aigirl3d.scene import SceneRuntime
from aigirl3d.story import AttachProp, DialogueLine, StoryTimeline, TransferProp


def make_scene():
    rig = make_starter_humanoid()
    scene = SceneRuntime()
    scene.add_character(CharacterRuntime("alice", rig, position=[0, 0, 0]))
    scene.add_character(CharacterRuntime("bob", rig, position=[0.6, 0, 0]))
    scene.add_prop(PropRuntime("letter", position=[0.2, 1.1, 0]))
    return scene


def test_prop_attaches_to_hand_and_follows_character_motion():
    scene = make_scene()
    prop = scene.get_prop("letter")
    prop.attach(scene, "alice", "right_hand", [0.05, 0, 0])
    before = prop.world_transform(scene).position.copy()
    scene.get_character("alice").set_world_transform(position=[1, 0, 0])
    after = prop.world_transform(scene).position
    assert np.allclose(after - before, [1, 0, 0])


def test_releasing_prop_preserves_last_world_transform():
    scene = make_scene()
    prop = scene.get_prop("letter")
    prop.attach(scene, "alice")
    held = prop.world_transform(scene).position.copy()
    prop.release(scene)
    assert not prop.is_held
    assert np.allclose(prop.position, held)


def test_timeline_attaches_then_transfers_prop_and_emits_events():
    scene = make_scene()
    timeline = StoryTimeline([
        AttachProp(0.0, 0.0, prop_id="letter", character_id="alice"),
        TransferProp(1.0, 0.0, prop_id="letter", giver_id="alice", receiver_id="bob"),
    ])
    timeline.apply(scene, 0.0)
    assert scene.get_prop("letter").holder_id == "alice"
    first_events = scene.drain_events()
    assert first_events[0]["name"] == "prop_attached"
    timeline.apply(scene, 1.0)
    assert scene.get_prop("letter").holder_id == "bob"
    transfer = scene.drain_events()
    assert transfer[0]["name"] == "prop_transferred"
    assert transfer[0]["payload"]["giver_id"] == "alice"


def test_transfer_rejects_wrong_owner_and_excessive_distance():
    scene = make_scene()
    prop = scene.get_prop("letter")
    prop.attach(scene, "alice")
    action = TransferProp(0.0, 0.0, prop_id="letter", giver_id="bob", receiver_id="alice")
    with pytest.raises(RuntimeError, match="does not hold"):
        action.apply(scene, 0.0)
    scene.get_character("bob").set_world_transform(position=[8, 0, 0])
    far = TransferProp(0.0, 0.0, prop_id="letter", giver_id="alice", receiver_id="bob")
    with pytest.raises(RuntimeError, match="too far"):
        far.apply(scene, 0.0)
    assert prop.holder_id == "alice"


def test_prop_rejects_unknown_attachment_bone():
    scene = make_scene()
    with pytest.raises(ValueError, match="Unknown hand"):
        scene.get_prop("letter").attach(scene, "alice", "not_a_hand")


def test_dialogue_line_emits_start_and_finish_events_once():
    scene = make_scene()
    line = DialogueLine(
        1.0, 2.0, speaker_id="alice", text="Here, this is for you.",
        emotion="warm", voice="gentle",
    )
    timeline = StoryTimeline([line])
    timeline.apply(scene, 0.5)
    assert scene.drain_events() == []
    timeline.apply(scene, 1.0)
    started = scene.drain_events()
    assert started[0]["name"] == "dialogue_started"
    assert started[0]["payload"]["speaker_id"] == "alice"
    timeline.apply(scene, 3.0)
    finished = scene.drain_events()
    assert finished[0]["name"] == "dialogue_finished"
    timeline.apply(scene, 4.0)
    assert scene.drain_events() == []


def test_dialogue_requires_a_real_speaker_and_nonempty_text():
    scene = make_scene()
    bad = DialogueLine(0, 1, speaker_id="ghost", text="Hello")
    with pytest.raises(KeyError):
        bad.apply(scene, 0)
    with pytest.raises(ValueError):
        DialogueLine(0, 1, speaker_id="alice", text="  ")
