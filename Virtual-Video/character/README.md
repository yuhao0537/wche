# LittleBone character prototype

## Visual identity
- Cinematic soft 3D, rounded but recognizably complete skeleton anatomy.
- Warm ivory bone, deep brown/honey eyes with catchlights, independently modeled mandible and teeth.
- Signature teal scarf as a removable accessory.
- Face points toward -Y; Z is vertical. Nominal assembled height: 120 mm.

## Build
```bash
blender --background --python littlebone_builder.py
```

Set `LITTLEBONE_OUT=/absolute/path` to change output folder and `LITTLEBONE_EXPORT=0` to skip STL export.

## Print and articulation
The generator exports separated STLs for skull, jaw, upper teeth, spine, rib cage, pelvis, limbs, hands, feet, scarf and pins. The first pass is a scale/assembly prototype. Before a full print:
1. Print one joint test at the intended scale and material.
2. Tune `CLEARANCE` (default 0.30 mm radial) for your printer.
3. Check ball/socket retention, pin diameter and moving range in your slicer.
4. Add chamfers or split the socket shells if your material cannot flex safely.

Important: this first model uses separated anatomical parts and pin prototypes; it is not yet a validated snap-fit articulated toy. The generated assembled-reference STL is for visual reference, not a mechanically assembled one-piece model. Use adult supervision around small pins/parts.
