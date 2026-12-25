from aigirl3d.character import CharacterRuntime
from aigirl3d.humanoid import make_starter_humanoid
from aigirl3d.scene import SceneRuntime
from aigirl3d.story import EmitEvent, FaceCharacter, MoveTo, StoryTimeline


rig = make_starter_humanoid()
scene = SceneRuntime()
scene.add_character(CharacterRuntime("alice", rig, position=[-1.5, 0, 0]))
scene.add_character(CharacterRuntime("bob", rig, position=[1.5, 0, 0]))

timeline = StoryTimeline([
    MoveTo(0.0, 2.0, character_id="alice", destination=[0.0, 0.0, 0.0]),
    FaceCharacter(2.0, 0.5, character_id="alice", target_id="bob"),
    FaceCharacter(2.0, 0.5, character_id="bob", target_id="alice"),
    EmitEvent(2.6, 0.0, name="conversation_started", payload={"characters": ["alice", "bob"]}),
])

for step in range(7):
    timestamp = step * 0.5
    timeline.apply(scene, timestamp)
    world = scene.sample_world_transforms()
    alice = scene.get_character("alice").world.position.round(2)
    bob = scene.get_character("bob").world.position.round(2)
    print(f"t={timestamp:.1f}s alice={alice} bob={bob}")
    for event in scene.drain_events():
        print("EVENT", event)
