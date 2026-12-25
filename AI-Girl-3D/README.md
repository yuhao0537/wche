# AI-Girl-3D

CPU-first character story runtime with a runnable short-film preview.

The project now includes an end-to-end **first playable vertical slice**: create a two-character scene, stage a letter handoff with a shared story timeline, project the 3D skeleton transforms through a simple camera, and export an animated GIF. It runs on CPU and does not require Blender, a GPU, or an external video encoder.

## Run the short-film demo

From the `AI-Girl-3D` directory on Windows PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -U pip
pip install -e ".[dev]"
pytest -q
python -m aigirl3d --script stories/letter_handoff.json --output output/first_short.gif
```

The generated file is `output/first_short.gif`. Open it in a browser or image viewer. The bundled JSON story shows Alice and Bob approaching, turning toward each other, reaching for a letter, transferring it, and speaking timed dialogue. You can edit `stories/letter_handoff.json` or pass your own JSON story with `--script path/to/story.json`; supported action types are `approach`, `move`, `face`, `reach`, `pose`, `attach`, `transfer`, `dialogue`, and `expression`.

You can also run the individual engineering examples:

```powershell
python examples/stand_pose.py
python examples/play_clip.py
python examples/state_machine.py
python examples/multi_character_scene.py
python examples/story_scene.py
python examples/prop_handoff.py
python examples/export_pose.py
```

## What is implemented

- Validated 20-bone humanoid hierarchy, quaternion math, local poses and forward kinematics (FK).
- Keyframe clips, quaternion interpolation, deterministic playback, named motion states and cross-fade transitions.
- Masked pose layers and deterministic procedural gait.
- Independent character instances, shared scene clock and scene-space transforms.
- Story timeline actions: approach, move, face, reach gesture, pose gesture, facial-expression weights, dialogue cues and events.
- Props that attach to hand bones and transfer ownership between characters.
- CPU preview renderer that projects the live FK skeleton, characters, props and timed dialogue captions into an animated GIF.
- Command-line entry point: `python -m aigirl3d` or installed `aigirl3d` command.
- Automated tests and GitHub Actions CI.

## Honest limits of this first runnable version

The preview renderer is a **2D projection of the 3D skeleton runtime**, not a full 3D mesh renderer. The starter character is a stick-rig visualization, not a skinned model. Dialogue appears as captions; no TTS audio or lip-sync is generated. Expressions are semantic weights only. Reaching is currently rig-tuned bone rotation, not IK. Prop handoff changes attachment ownership at the timeline event; it is not yet a continuous two-hand physical transfer. The output is animated GIF, not MP4.

These limits are explicit so the first runnable path stays lightweight and dependable. The scene, timeline and FK runtime remain CPU-first and renderer-independent; a proper mesh/GLB and MP4 backend can be added behind the same scene interface.

## Project layout

```text
AI-Girl-3D/
├── config/
├── examples/
├── src/aigirl3d/
│   ├── __main__.py
│   ├── demo.py
│   ├── render.py
│   ├── character.py
│   ├── humanoid.py
│   ├── kinematics.py
│   ├── motion*.py
│   ├── pose.py
│   ├── prop.py
│   ├── scene.py
│   └── story.py
├── tests/
└── pyproject.toml
```

## Coordinate conventions

- Right-handed coordinate system; +Y is up, +Z is forward, +X is character-right.
- Quaternions use `(w, x, y, z)`; Euler inputs and joint limits use degrees.
- Bone rest translations are parent-relative; `Pose.root_translation` moves the skeleton root in world space.
- FK returns world-space joint transforms; the preview renderer projects those transforms and does not calculate skinned mesh vertices.

## Product direction

The priority is story clarity and believable character performance, not visual effects for their own sake. AIGC is an optional production assistant, not the product's purpose. The core accepts explicit, validated actions and remains usable without an LLM.

Blender may be used as an offline asset or rendering tool, but it is not the runtime core. Physics and renderers remain replaceable adapters.
