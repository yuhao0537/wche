from aigirl3d.humanoid import make_starter_humanoid
from aigirl3d.kinematics import forward_kinematics
from aigirl3d.motion_gait import ProceduralGait


rig = make_starter_humanoid()
gait = ProceduralGait(cycles_per_second=1.0)

for timestamp in (0.0, 0.25, 0.5, 0.75, 1.0):
    pose = gait.sample(rig, timestamp)
    world = forward_kinematics(rig, pose)
    left = world["left_foot"].position
    right = world["right_foot"].position
    print(f"t={timestamp:.2f}s left_foot={left.round(3)} right_foot={right.round(3)}")