from aigirl3d.humanoid import make_starter_humanoid
from aigirl3d.pose import Pose
from aigirl3d.kinematics import forward_kinematics

rig = make_starter_humanoid()
pose = Pose()
pose.set_euler(rig, "head", [0, 8, 0])
pose.set_euler(rig, "left_upper_arm", [-15, 0, -12])
pose.set_euler(rig, "right_upper_arm", [-15, 0, 12])

world = forward_kinematics(rig, pose)
for name in ("head", "left_hand", "right_hand", "left_foot", "right_foot"):
    print(f"{name:>12}: position={world[name].position.round(3)}")
