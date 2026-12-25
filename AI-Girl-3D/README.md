# AI-Girl-3D

CPU-first, renderer-independent humanoid motion runtime foundation.

The core calculates humanoid transforms and motion on a normal CPU without requiring a GPU, renderer, Blender runtime or window.

## Current milestone: multi-character scene runtime

Implemented:
- Validated humanoid bone hierarchy, rest-pose offsets and optional joint rotation limits.
- Quaternion math, local poses and forward kinematics (FK).
- JSON load/save helpers for skeletons and poses.
- Keyframe clips, quaternion interpolation, deterministic playback and named motion states with cross-fade transitions.
- Masked pose layers: gesture/head/upper-body overlays can affect selected bones while the base motion retains the remaining bones and root translation by default.
- Deterministic procedural walk-cycle generator with alternating legs, knee bends, counter-swinging arms and subtle body bounce.
- Independent character instances with cloned skeleton/pose data, per-character motion state and scene-space transforms.
- A shared deterministic scene clock that advances all characters together and returns each character's world-space FK transforms.
- A story timeline with overlapping move-to, face-character, motion-transition and one-shot event actions.
- Renderer-free props that can attach to character hand bones, follow their world transforms, and transfer ownership between characters.
- Dialogue-line timeline cues with speaker, text, emotion/voice metadata and start/end events; audio synthesis is not included yet.
- Target-relative character approach, smooth per-bone reach gestures, handoff lifecycle events and semantic facial-expression weights on the shared scene clock.
- A 20-bone starter humanoid and automated tests.

Not implemented yet: contact-aware foot locking, IK, physics/contact solving, balance, mesh skinning, GLB import/export, rendering, script planning or video output. The current gait is a simple kinematic cycle, not physically grounded locomotion. These are future milestones.

## Project layout

```text
AI-Girl-3D/
├── config/humanoid_starter.json
├── examples/
│   ├── export_pose.py
│   ├── multi_character_scene.py
│   ├── play_clip.py
│   ├── procedural_gait.py
│   ├── state_machine.py
│   ├── story_scene.py
│   ├── prop_handoff.py
│   └── stand_pose.py
├── src/aigirl3d/
│   ├── __init__.py
│   ├── character.py
│   ├── humanoid.py
│   ├── io.py
│   ├── kinematics.py
│   ├── math3d.py
│   ├── motion.py
│   ├── motion_gait.py
│   ├── motion_layers.py
│   ├── motion_player.py
│   ├── motion_state.py
│   ├── pose.py
│   ├── prop.py
│   ├── scene.py
│   ├── skeleton.py
│   └── story.py
├── tests/
│   ├── test_io.py
│   ├── test_kinematics.py
│   ├── test_math3d.py
│   ├── test_motion.py
│   ├── test_motion_gait.py
│   ├── test_motion_layers.py
│   ├── test_motion_player.py
│   └── test_motion_state.py
└── pyproject.toml
```

## Install and test

Run from the `AI-Girl-3D` directory:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -U pip
pip install -e ".[dev]"
pytest -q
python examples/stand_pose.py
python examples/play_clip.py
python examples/state_machine.py
python examples/multi_character_scene.py
python examples/story_scene.py
python examples/prop_handoff.py
python examples/export_pose.py
```

## Coordinate conventions

- Right-handed coordinate system; +Y is up, +Z is forward, +X is character-right.
- Quaternions use `(w, x, y, z)`; Euler inputs and joint limits use degrees.
- Bone rest translations are parent-relative; `Pose.root_translation` moves the skeleton root in world space.
- FK returns world-space joint transforms; it does not calculate mesh vertices.

## Roadmap

1. **Motion quality:** improve gait with foot contact/locking, IK, turning and motion transitions.
2. **Richer interaction:** target-relative movement, animated handoff/contact actions, collision-aware blocking and dialogue/voice synchronization.
3. **Story staging:** richer scene objects, dialogue/action timeline, beat sequencing and continuity checks.
4. **Director and cameras:** convert a script into validated scene/action data, then plan coverage and cuts.
5. **Output:** optional render, voice, subtitles and video adapters.

The priority is story clarity and believable character performance. AIGC is an optional production assistant, not the product's purpose. The core will accept explicit, validated actions and remain usable without an LLM.

Blender may be used as an offline asset or rendering tool, but it is not the runtime core. Physics and renderers will be replaceable adapters.