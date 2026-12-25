# AI-Girl-3D

CPU-first, renderer-independent humanoid motion engine.

## Architecture

- Humanoid skeleton is the stable contract between motion, physics, character assets and AI.
- Hybrid motion: authored keyframes + procedural motion layers + blending.
- Physics is a separate fixed-step subsystem: rigid bodies, collision/contact, joint constraints, balance and secondary motion.
- The runtime computes transforms and motion data without requiring a renderer or GPU.
- AI emits validated high-level action scripts; it does not invent arbitrary joint rotations.

## Milestones

1. **Skeleton core (current):** skeleton schema, quaternion math, joint limits, forward kinematics, JSON pose I/O and tests.
2. Motion library: keyframes, interpolation, blending, procedural gait and transitions.
3. Physics: fixed-step simulation, rigid bodies, contacts, collisions, center-of-mass and balance control.
4. Character binding: mesh/skin binding, GLB import/export and offline Blender tooling.
5. AI Director: typed action schema, timeline planner, validation and action API.
6. Voice integration: TTS/ASR events, visemes, emotion and LLM adapter.

## Install

Python 3.10+ and NumPy are required.

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
pytest
python examples/stand_pose.py
```

## Coordinate convention

Right-handed; +Y up, +Z forward, +X character-right. Quaternions use (w,x,y,z). Bone translations are parent-local. Public Euler inputs are degrees.

## Scope of this milestone

This is a small, testable kinematics foundation, not yet a complete animation/physics engine. It does not yet implement inverse kinematics, collision detection, contact solving, balance, skinning, mesh import or rendering. Advanced CPU physics will be added behind a separate interface in milestone 3.
