from .skeleton import Bone, Skeleton


def make_starter_humanoid() -> Skeleton:
    """Create a simple 20-joint, approximately 1.62 m tall humanoid rig."""
    arm = [[-120, 120], [-100, 100], [-120, 120]]
    elbow = [[-5, 150], [-10, 10], [-10, 10]]
    leg = [[-100, 100], [-35, 35], [-45, 45]]
    knee = [[0, 150], [-8, 8], [-8, 8]]
    return Skeleton([
        Bone("root", None, [0, 0, 0]),
        Bone("pelvis", "root", [0, 0.90, 0]),
        Bone("spine", "pelvis", [0, 0.18, 0]),
        Bone("chest", "spine", [0, 0.22, 0]),
        Bone("neck", "chest", [0, 0.20, 0]),
        Bone("head", "neck", [0, 0.12, 0]),
        Bone("left_shoulder", "chest", [-0.18, 0.14, 0]),
        Bone("left_upper_arm", "left_shoulder", [-0.12, 0, 0], arm),
        Bone("left_forearm", "left_upper_arm", [-0.27, 0, 0], elbow),
        Bone("left_hand", "left_forearm", [-0.24, 0, 0]),
        Bone("right_shoulder", "chest", [0.18, 0.14, 0]),
        Bone("right_upper_arm", "right_shoulder", [0.12, 0, 0], arm),
        Bone("right_forearm", "right_upper_arm", [0.27, 0, 0], elbow),
        Bone("right_hand", "right_forearm", [0.24, 0, 0]),
        Bone("left_thigh", "pelvis", [-0.10, -0.08, 0], leg),
        Bone("left_shin", "left_thigh", [0, -0.40, 0], knee),
        Bone("left_foot", "left_shin", [0, -0.42, 0.04]),
        Bone("right_thigh", "pelvis", [0.10, -0.08, 0], leg),
        Bone("right_shin", "right_thigh", [0, -0.40, 0], knee),
        Bone("right_foot", "right_shin", [0, -0.42, 0.04]),
    ])
