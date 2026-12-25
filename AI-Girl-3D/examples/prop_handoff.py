from aigirl3d.character import CharacterRuntime
from aigirl3d.humanoid import make_starter_humanoid
from aigirl3d.prop import PropRuntime
from aigirl3d.scene import SceneRuntime
from aigirl3d.story import AttachProp, DialogueLine, StoryTimeline, TransferProp

rig = make_starter_humanoid()
scene = SceneRuntime()
scene.add_character(CharacterRuntime("alice", rig, position=[-0.25, 0, 0]))
scene.add_character(CharacterRuntime("bob", rig, position=[0.35, 0, 0]))
scene.add_prop(PropRuntime("letter", position=[0, 1.1, 0]))

scene.set_timeline(StoryTimeline([
    AttachProp(0.5, 0.0, prop_id="letter", character_id="alice"),
    DialogueLine(0.7, 1.4, speaker_id="alice", text="This is for you.", emotion="warm"),
    TransferProp(2.2, 0.0, prop_id="letter", giver_id="alice", receiver_id="bob"),
    DialogueLine(2.3, 1.2, speaker_id="bob", text="Thank you!", emotion="happy"),
]))

for _ in range(8):
    scene.update(0.5)
    prop = scene.get_prop("letter")
    prop_position = prop.world_transform(scene).position.round(3)
    print(f"t={scene.time:.1f}s holder={prop.holder_id} prop={prop_position}")
    for event in scene.drain_events():
        print("EVENT", event)
