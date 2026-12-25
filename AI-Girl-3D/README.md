# AI-Girl-3D

CPU-first, renderer-independent humanoid skeleton and motion runtime foundation.

The project is designed so that the core can calculate humanoid transforms on a normal CPU without a GPU, renderer, Blender runtime or window.

## Current milestone: skeleton, kinematics and basic motion playback

Implemented:
- Named humanoid bone hierarchy with one-root, parent-reference and cycle validation.
- Rest-pose offsets and optional per-axis XYZ Euler rotation limits.
- Quaternion utilities: normalization, multiplication, vector rotation and spherical interpolation (slerp).
- Pose data with root translation and local bone rotations.
- Forward kinematics (FK), producing a world-space position and rotation for every bone.
- JSON load/save helpers for skeletons and poses.
- Keyframe animation clips with quaternion interpolation and root translation blending.
- Deterministic animation player with play, pause, resume, stop, seek, looping and playback speed.
- A 20-bone starter humanoid, sample JSON rig, console example and automated tests.

Not implemented yet: layered/additive animation blending, inverse kinematics (IK), procedural gait generation, physics/contact solving, balance, mesh skinning, GLB import/export, rendering or AI orchestration. These remain later milestones, not hidden dependencies.

## Project layout

```text
AI-Girl-3D/
├── config/
│   └── humanoid_starter.json
├── examples/
│   ├── export_pose.py
│   ├── play_clip.py
│   ├── state_machine.py
│   └── stand_pose.py
├── src/aigirl3d/
│   ├── __init__.py
│   ├── humanoid.py
│   ├── io.py
│   ├── kinematics.py
│   ├── motion.py
│   ├── motion_player.py
│   ├── motion_state.py
│   ├── math3d.py
│   ├── pose.py
│   └── skeleton.py
├── tests/
│   ├── test_io.py
│   ├── test_kinematics.py
│   └── test_math3d.py
├── pyproject.toml
└── README.md
```

## Requirements

- Python 3.10+
- NumPy 1.24+
- pytest 7.4+ (development/test extra)

## Install and test

Run these commands from the `AI-Girl-3D` directory.

Windows PowerShell:
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -U pip
pip install -e ".[dev]"
pytest -q
python examples/stand_pose.py
python examples/play_clip.py
python examples/state_machine.py
python examples/export_pose.py
```

macOS / Linux:
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -U pip
pip install -e ".[dev]"
pytest -q
python examples/stand_pose.py
python examples/export_pose.py
```

The export example writes `output/humanoid_skeleton.json` and `output/stand_pose.json`.

## Quick API example

```python
from aigirl3d.humanoid import make_starter_humanoid
from aigirl3d.pose import Pose
from aigirl3d.kinematics import forward_kinematics

skeleton = make_starter_humanoid()
pose = Pose()
pose.set_euler(skeleton, "head", [0, 10, 0])
world = forward_kinematics(skeleton, pose)

print(world["head"].position)
print(world["head"].rotation)  # quaternion (w, x, y, z)
```

## Coordinate and transform conventions

- Right-handed coordinate system.
- +Y is up, +Z is forward, +X is character-right.
- Quaternion storage order is `(w, x, y, z)`.
- Euler inputs and joint limits are degrees.
- A bone's `rest_translation` is relative to its parent.
- `Pose.root_translation` translates the skeleton root in world space.
- FK returns world-space joint transforms; it does not calculate mesh vertices.

## Architecture roadmap

1. **Skeleton core (current):** hierarchy, quaternion math, joint limits, FK, JSON I/O.
2. **Motion system (in progress):** authored keyframe clips, quaternion interpolation, pose blending, deterministic playback, named states and cross-fade transitions are implemented. Next: layered/additive motion and procedural gait.
3. **CPU physics:** fixed-step rigid-body dynamics, collision/contact, joint constraints, center of mass and balance. Physics will remain behind a replaceable adapter.
4. **Character binding:** mesh/skin binding, GLB import/export and offline Blender tooling.
5. **AI Director:** validated high-level action schema, timeline planner and action API.
6. **Voice integration:** speech events, visemes, emotion and LLM adapter.

The AI layer will issue validated semantic actions; it will not directly write arbitrary bone rotations. The renderer, voice stack and LLM remain optional adapters around the core.
