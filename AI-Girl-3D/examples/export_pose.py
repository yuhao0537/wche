"""Write a sample skeleton and pose as portable JSON files."""

from pathlib import Path

from aigirl3d.humanoid import make_starter_humanoid
from aigirl3d.io import save_pose, save_skeleton
from aigirl3d.pose import Pose


output = Path("output")
output.mkdir(exist_ok=True)

skeleton = make_starter_humanoid()
pose = Pose(root_translation=[0.0, 0.0, 0.0])
pose.set_euler(skeleton, "head", [0.0, 8.0, 0.0])
pose.set_euler(skeleton, "left_upper_arm", [-15.0, 0.0, -12.0])
pose.set_euler(skeleton, "right_upper_arm", [-15.0, 0.0, 12.0])

save_skeleton(skeleton, output / "humanoid_skeleton.json")
save_pose(pose, output / "stand_pose.json")
print(f"Wrote sample files to: {output.resolve()}")
