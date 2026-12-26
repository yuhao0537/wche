# LittleBone — IP Art Upgrade

This branch adds a first procedural character-art and collectible-print prototype without replacing the existing Virtual-Video animation pipeline.

## What's included
- `character/littlebone_builder.py`: Blender 3.6+ procedural LittleBone model generator.
- `character/littlebone_config.json`: art direction, dimensions and print settings.
- `character/README.md`: build, assembly and print notes.
- `environment/cinematic_environment.py`: reusable cinematic environment/light/render preset helper.
- `rendering/render_profiles.py`: preview / standard / cinematic profiles.

## Build the character
From this directory:

```bash
blender --background --python character/littlebone_builder.py
```

Outputs go to `character/output/` by default (or set `LITTLEBONE_OUT`):
- `LittleBone_IP.blend`
- `LittleBone_preview.png`
- individual `LittleBone_*.stl` part files
- `LittleBone_manifest.json`

The builder deliberately leaves existing `build_chibi_rig.py`, `build_walk_world.py`, `fortune/`, `skit/`, and `skit2/` untouched. The generated character is a separate art/print asset. The current animation rigs use different bone naming and coordinate conventions; automatic replacement would risk breaking existing NLA/lipsync workflows. A dedicated rig adapter is the next integration step after the generated mesh proportions are approved.

## Print safety / fit
The STL set is a prototype, not yet a validated production toy. Print a small joint-fit coupon first. Printer/material tolerances vary; tune the 0.30 mm nominal radial clearance in the builder. Use a non-toxic, durable filament/resin and deburr all moving interfaces. Small pins and finger parts can be choking hazards; this is a display collectible, not a child-safe toy until independently tested.

## Video rendering upgrade

The skit pipeline now imports `rendering.cinematic_finish.apply_cinematic_finish`
without changing its Rigify animation, action clips, camera timeline, or lipsync data.
The helper enables Eevee ambient occlusion, soft/contact shadows, Filmic color
management, and restrained compositor fog glow. Depth of field remains off by
default so both dialogue characters stay readable.

Choose output quality before running Blender:

```bash
VIDEO_QUALITY=preview blender --background --python skit/skit_build_blender.py
VIDEO_QUALITY=standard blender --background --python skit/skit_build_blender.py
VIDEO_QUALITY=cinematic blender --background --python skit/skit_build_blender.py
```

Profiles: preview 640x360 / 24 samples; standard 1280x720 / 64 samples;
cinematic 1920x1080 / 96 samples. These are starting points; render time depends
on the GPU/CPU, Blender version, scene complexity, and driver. The changes have
been committed to the feature branch but still require a Blender runtime render
and visual review before they can be called validated.
