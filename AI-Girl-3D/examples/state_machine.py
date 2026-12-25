from aigirl3d.humanoid import make_starter_humanoid
from aigirl3d.kinematics import forward_kinematics
from aigirl3d.motion import AnimationClip, Keyframe
from aigirl3d.motion_state import MotionStateMachine
from aigirl3d.pose import Pose


skeleton = make_starter_humanoid()
idle = Pose()
wave = Pose()
wave.set_euler(skeleton, "right_upper_arm", [-35, 0, 65])
wave.set_euler(skeleton, "right_forearm", [0, 0, 35])

idle_clip = AnimationClip("idle", [Keyframe(0.0, idle), Keyframe(1.0, idle)])
wave_clip = AnimationClip("wave", [Keyframe(0.0, idle), Keyframe(0.6, wave)], duration=1.2)

machine = MotionStateMachine()
machine.add_state("idle", idle_clip, loop=True)
machine.add_state("wave", wave_clip, loop=False)
machine.start("idle")
machine.transition_to("wave", duration=0.4)

for step in range(9):
    pose = machine.update(0.15, skeleton)
    world = forward_kinematics(skeleton, pose)
    hand = world["right_hand"].position.round(3)
    print(f"t={(step + 1) * 0.15:>4.2f}s state={machine.current_state} "
          f"transitioning={machine.transitioning} right_hand={hand}")