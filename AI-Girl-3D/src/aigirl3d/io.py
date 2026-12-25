import json
from pathlib import Path
from .skeleton import Skeleton
from .pose import Pose

def save_skeleton(skeleton: Skeleton, path):
    Path(path).write_text(json.dumps(skeleton.to_dict(), indent=2), encoding="utf-8")

def load_skeleton(path):
    return Skeleton.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))

def save_pose(pose: Pose, path):
    Path(path).write_text(json.dumps(pose.to_dict(), indent=2), encoding="utf-8")

def load_pose(path):
    return Pose.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))
