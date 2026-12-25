from aigirl3d.humanoid import make_starter_humanoid
from aigirl3d.kinematics import forward_kinematics
from aigirl3d.motion import AnimationClip, Keyframe
from aigirl3d.pose import Pose

skeleton = make_starter_humanoid()

stand = Pose()
wave = Pose()
wave.set_euler(skeleton, "right_upper_arm", [-35, 0, 65])
wave.set_euler(skeleton, "right_forearm", [0, 0, 35])

clip = AnimationClip(
    "raise_right_arm",
    [
        Keyframe(0.0, stand),
        Keyframe(1.0, wave),
    ],
)

for timestamp in (0.0, 0.25, 0.5, 0.75, 1.0):
    pose = clip.sample(skeleton, timestamp)
    world = forward_kinematics(skeleton, pose)
    hand = world["right_hand"].position.round(3)
    print(f"t={timestamp:>4.2f}s  right_hand={hand}")
