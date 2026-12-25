from aigirl3d.character import CharacterRuntime
from aigirl3d.humanoid import make_starter_humanoid
from aigirl3d.motion import AnimationClip, Keyframe
from aigirl3d.motion_state import MotionStateMachine
from aigirl3d.pose import Pose
from aigirl3d.scene import SceneRuntime


def make_wave_machine(rig):
    neutral = Pose()
    wave = Pose()
    wave.set_euler(rig, "right_upper_arm", [-35, 0, 65])
    wave.set_euler(rig, "right_forearm", [0, 0, 35])
    clip = AnimationClip("wave", [Keyframe(0, neutral), Keyframe(0.5, wave)], duration=1.0)
    machine = MotionStateMachine()
    machine.add_state("wave", clip, loop=True)
    machine.start("wave")
    return machine


rig = make_starter_humanoid()
scene = SceneRuntime()
scene.add_character(CharacterRuntime(
    "alice", rig, motion=make_wave_machine(rig), position=[-0.8, 0, 0],
))
scene.add_character(CharacterRuntime(
    "bob", rig, motion=make_wave_machine(rig), position=[0.8, 0, 0],
))

for _ in range(5):
    world = scene.update(0.2)
    alice_hand = world["alice"]["right_hand"].position.round(3)
    bob_hand = world["bob"]["right_hand"].position.round(3)
    print(f"scene_t={scene.time:.1f}s alice_hand={alice_hand} bob_hand={bob_hand}")
