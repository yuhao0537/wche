# Cat Desktop Robot — Exterior Enclosure

**Target repository path:** `cat-desktop-robot/`  
**Model status:** Parametric exterior-shell engineering draft (V3)  
**Units:** millimetres

## Confirmed design inputs

| Feature | Dimension / requirement |
|---|---:|
| Main body width | 50 mm |
| Overall height incl. ears | 58 mm |
| Overall depth | 25 mm (increased from 22 mm for board clearance) |
| Screen module outer size | 30 × 30 mm |
| Visible display aperture | 27 × 27 mm |
| Side buttons | 2 |
| Button base | 11.7 × 11.7 × 3.3 mm |
| Button cap | Ø6.6 × 4.3 mm projection |
| Microphone holes | 2 |
| USB-C opening | 1 |
| Ear inserts | 2 separate pink parts |

## Geometry approach

- The main enclosure is a three-axis rounded volume, not a 2D silhouette extrusion.
- Each ear is built as a volumetric loft-like hull through multiple ellipsoidal stations. Both width and front-to-back thickness taper toward the rounded tip, creating a rounded triangular-pyramid character rather than a constant-section prism.
- Pink ear pads are independent convex 3D parts intended to follow the front slope of each ear.
- The front screen opening exposes a 27 × 27 mm area. A rear counterbore locates the 30 × 30 mm screen module. A small relief below the module provides a preliminary flex-cable exit.
- The rear panel recess is cosmetic. No PCB, battery, speaker bracket, or internal electronics layout is included, per request.
- Two side button stations have rounded 11.95 mm square seats for the 11.7 mm button bases, plus Ø7.1 mm actuator clearances; two microphone apertures and a lower USB-C clearance are included.

## OpenSCAD usage

Open `cat_shell_surface_v3.scad` in OpenSCAD. Change the `PART` variable near the top to export individual STLs:

- `assembly`
- `front_shell`
- `rear_shell`
- `ear_insert_L`
- `ear_insert_R`
- `button`
- `rear_trim`

Render with F6, then use **File → Export → Export as STL**.

## Important engineering caveats

This is a photo-proportion-based parametric draft, not a scan-accurate reconstruction. The original image does not provide calibrated orthographic dimensions or depth data, so exact surface radii cannot be uniquely recovered from it. The body and ear radii are editable parameters and should be refined against the physical reference or a measured side profile.

Before printing a final fit-check, verify:
1. Actual display module thickness, corner radius, and flex-tail direction/width.
2. Actual side-switch actuator dimensions and required travel.
3. Actual microphone acoustic-port placement.
4. Actual USB-C receptacle body and cable clearance.
5. The split seam, wall thickness, and print tolerances for the chosen printer/material.

The revised ear tip is set to Y=58.6 mm. OpenSCAD CGAL renders produced closed STL meshes; measured body shell bounds are approximately 49.88 × 57.96 × 12.45 mm per half, and the assembly is approximately 54.24 × 57.96 × 24.91 mm including protruding side buttons. The 50 × 58 × 25 mm target applies to the main enclosure body; side button caps extend beyond the 50 mm body width.
