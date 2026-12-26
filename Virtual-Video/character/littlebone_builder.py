# -*- coding: utf-8 -*-
"""LittleBone v2 — sculptural chibi skeleton character for Blender 3.6+.
Design target: warm ivory collectible toy, hollow eye sockets, rounded anatomical bones.
Run: blender --background --python littlebone_builder.py
All dimensions are millimetres. This is a visual/fit prototype; validate every joint before production.
"""
import bpy, math, os, json
from mathutils import Vector

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("LITTLEBONE_OUT", os.path.join(ROOT, "output"))
HEIGHT = 120.0
CLEARANCE = 0.30
EXPORT_STL = os.environ.get("LITTLEBONE_EXPORT", "1") == "1"
os.makedirs(OUT, exist_ok=True)

# Reset scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.materials):
    for block in list(datablocks):
        if block.users == 0:
            datablocks.remove(block)

def material(name, color, roughness=0.34, subsurface=0.05):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = roughness
    if "Subsurface Weight" in p.inputs:
        p.inputs["Subsurface Weight"].default_value = subsurface
    return m

BONE = material("LittleBone • warm ivory resin", (0.78, 0.66, 0.48), 0.31, 0.09)
BONE_LIGHT = material("LittleBone • tooth ivory", (0.94, 0.86, 0.69), 0.28, 0.04)
CAVITY = material("LittleBone • socket shadow", (0.025, 0.018, 0.012), 0.7, 0)
SCARF = material("LittleBone • signature teal", (0.015, 0.29, 0.30), 0.4, 0.02)
FLOOR = material("Studio • sky blue", (0.12, 0.43, 0.68), 0.78, 0)

parts = {}
def smooth(obj, mat=None):
    if mat: obj.data.materials.append(mat)
    if obj.type == 'MESH':
        for p in obj.data.polygons: p.use_smooth = True
    return obj

def uv(name, loc, scale, mat=BONE, segments=48, rings=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return smooth(o, mat)

def curve_tube(name, points, radius, mat=BONE, resolution=16):
    c = bpy.data.curves.new(name, 'CURVE')
    c.dimensions = '3D'
    c.resolution_u = 16
    c.bevel_depth = radius
    c.bevel_resolution = 5
    s = c.splines.new('BEZIER')
    s.bezier_points.add(len(points)-1)
    for bp, co in zip(s.bezier_points, points):
        bp.co = co
        bp.handle_left_type = 'AUTO'
        bp.handle_right_type = 'AUTO'
    o = bpy.data.objects.new(name, c)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(mat)
    return o

def capsule(name, a, b, radius, mat=BONE):
    a, b = Vector(a), Vector(b)
    d = b-a
    o = uv(name, (a+b)/2, (radius, radius, d.length/2+radius), mat, 32, 20)
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = Vector((0,0,1)).rotation_difference(d.normalized())
    return o

def join_part(key, objects):
    valid = [o for o in objects if o and o.name in bpy.data.objects]
    if not valid: return None
    # Convert curves to printable mesh before joining.
    for o in list(valid):
        if o.type == 'CURVE':
            bpy.ops.object.select_all(action='DESELECT')
            o.select_set(True)
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.convert(target='MESH')
    valid = [o for o in valid if o.name in bpy.data.objects]
    bpy.ops.object.select_all(action='DESELECT')
    for o in valid: o.select_set(True)
    bpy.context.view_layer.objects.active = valid[0]
    bpy.ops.object.join()
    obj = valid[0]
    obj.name = "LB_" + key
    obj["print_part"] = key
    obj["character"] = "LittleBone"
    parts[key] = obj
    return obj

def boolean_cut(target, cutter, name):
    bpy.context.view_layer.objects.active = target
    mod = target.modifiers.new(name, 'BOOLEAN')
    mod.operation = 'DIFFERENCE'
    mod.solver = 'EXACT'
    mod.object = cutter
    try:
        bpy.ops.object.modifier_apply(modifier=mod.name)
    except Exception as exc:
        print("Boolean warning:", name, exc)
    bpy.data.objects.remove(cutter, do_unlink=True)

# HEAD — broad rounded cranium with genuinely recessed orbital cavities.
skull = []
cranium = uv("Cranium", (0, 0, 98), (22.0, 17.0, 21.0), BONE, 64, 48)
# Gentle lower face / cheek mass, blended visually into the cranium.
skull += [cranium,
          uv("Midface", (0, -8.0, 86.0), (17.0, 10.0, 9.0), BONE, 56, 40),
          uv("Chin", (0, -8.0, 78.5), (12.5, 8.0, 5.5), BONE, 48, 32)]
for side in (-1, 1):
    # Cheek arches frame the sockets.
    skull.append(curve_tube("Zygomatic arch",
        [(side*5,-13,87),(side*12,-14,86),(side*18,-8,89)], 2.1, BONE))
    # Deep eye sockets cut into the skull, not eyeballs pasted on top.
    cutter = uv("Orbital cutter", (side*9.0, -15.0, 99.0), (6.2, 8.0, 7.2), CAVITY, 48, 32)
    boolean_cut(cranium, cutter, "Deep orbital recess")
# Nasal aperture — vertical oval cavity at the centre.
nose_cut = uv("Nasal aperture cutter", (0, -15.0, 88.5), (3.1, 7.0, 4.8), CAVITY, 40, 28)
boolean_cut(cranium, nose_cut, "Nasal cavity")
# Small sculptural brow ridges and lower orbital rims.
for side in (-1,1):
    skull.append(curve_tube("Brow ridge",
        [(side*3,-15,106),(side*8,-16,108),(side*14,-13,106)], 1.7, BONE))
    skull.append(curve_tube("Lower orbital rim",
        [(side*3,-15,93),(side*8,-16,91),(side*14,-13,93)], 1.35, BONE))
# Individual rounded upper teeth, subtly varied in width.
for i in range(8):
    x = (i-3.5)*3.0
    width = 1.42 if abs(i-3.5) < 2 else 1.25
    skull.append(uv("Upper tooth", (x,-16.0,83.2), (width,1.8,2.5), BONE_LIGHT, 32, 24))
join_part("SKULL", skull)

# LOWER JAW, separate moving component with a curved horseshoe body.
jaw = [curve_tube("Mandible", [(-12,-10,79),(-9,-15,76),(0,-16,75),(9,-15,76),(12,-10,79)], 2.7, BONE),
       uv("Jaw hinge L",(-12,-7,81),(3.0,3.0,3.0),BONE),
       uv("Jaw hinge R",(12,-7,81),(3.0,3.0,3.0),BONE)]
for i in range(8):
    x=(i-3.5)*3.0
    jaw.append(uv("Lower tooth",(x,-15.7,78.3),(1.28,1.65,1.8),BONE_LIGHT,28,20))
join_part("JAW", jaw)

# CHEST: clavicles, sternum and individually curved, thick ribs.
chest = []
chest.append(curve_tube("Sternum", [(0,-5,77),(0,-8,67),(0,-7,56)], 2.6, BONE))
for side in (-1,1):
    chest.append(curve_tube("Clavicle",
        [(0,-6,77),(side*7,-9,78),(side*14,-7,76),(side*17,-3,73)], 2.1, BONE))
    for idx, z in enumerate((72,67,62,57,52)):
        w = (11,14,16,15,12)[idx]
        chest.append(curve_tube("Rib",
            [(side*2,-5,z+2),(side*w*0.72,-8,z+1),(side*w,-6,z-2),(side*(w-1),-2,z-5)],
            1.65 if idx < 4 else 1.45, BONE))
join_part("RIBCAGE", chest)

# Segmented spine and sculpted pelvic ring.
spine=[]
for z, r in ((76,2.4),(72,2.7),(68,2.9),(64,2.8),(60,2.7),(56,2.5),(52,2.3),(48,2.1)):
    spine.append(uv("Vertebra",(0,1,z),(r,r*0.9,1.8),BONE,32,20))
join_part("SPINE", spine)
pelvis=[curve_tube("Iliac ring",
    [(-14,0,47),(-12,-5,43),(-7,-8,41),(0,-9,42),(7,-8,41),(12,-5,43),(14,0,47)],
    2.8,BONE),
    uv("Sacrum",(0,1,47),(4.5,3.5,5.0),BONE),
    uv("Pubic symphysis",(0,-7,41),(3.2,2.2,2.4),BONE)]
join_part("PELVIS", pelvis)

# Limbs: paired sculpted bone shafts with rounded epiphyses; separate pieces for assembly.
for side, label in ((-1,"L"),(1,"R")):
    # Shoulder / upper arm / forearm
    shoulder=(side*17,-1,73); elbow=(side*22,-1,56); wrist=(side*24,-2,41)
    join_part("SHOULDER_"+label, [uv("Shoulder",(side*17,-1,73),(4.0,4.0,4.5),BONE)])
    join_part("HUMERUS_"+label, [
        capsule("Humerus shaft",(side*18,-1,70),(side*21,-1,59),2.15,BONE),
        uv("Humeral head",(side*17,-1,72),(3.3,3.2,3.4),BONE),
        uv("Distal condyle",(side*22,-1,56),(3.0,3.0,3.1),BONE)])
    join_part("RADIUS_ULNA_"+label, [
        capsule("Forearm bone A",(side*22,-1,54),(side*24,-2,43),1.35,BONE),
        capsule("Forearm bone B",(side*25,-0.5,54),(side*26,-1.5,43),1.15,BONE),
        uv("Wrist end",(side*25,-2,42),(2.6,2.6,2.5),BONE)])
    # Hands: palm, five digits and thumb, each as rounded phalange segments.
    hand=[uv("Palm",(side*26,-3,37),(4.2,2.8,4.8),BONE)]
    for finger in range(4):
        x=side*(23.1+finger*1.9)
        base=(x,-3,35.5); mid=(x+side*0.35,-3,32.8); tip=(x+side*0.55,-3,30.6)
        hand += [capsule("Proximal phalanx",base,mid,0.95,BONE),
                 capsule("Distal phalanx",mid,tip,0.82,BONE),
                 uv("Finger tip",tip,(0.9,0.9,0.95),BONE)]
    hand += [capsule("Thumb proximal",(side*22,-4,38),(side*19.5,-5,35.5),1.15,BONE),
             capsule("Thumb distal",(side*19.5,-5,35.5),(side*18.5,-5,33.5),0.95,BONE)]
    join_part("HAND_"+label, hand)
    # Legs: femur, paired lower-leg bones and sculpted feet.
    hip=(side*8,0,42); knee=(side*9,0,24); ankle=(side*9,-1,7)
    join_part("FEMUR_"+label, [
        capsule("Femur shaft",hip,knee,2.8,BONE),
        uv("Femoral head",(side*7,0,43),(3.6,3.6,3.6),BONE),
        uv("Knee condyles",(side*9,-1,24),(3.6,3.4,3.2),BONE)])
    join_part("TIBIA_FIBULA_"+label, [
        capsule("Tibia",(side*9,0,22),(side*9,-1,8),2.0,BONE),
        capsule("Fibula",(side*11,0,22),(side*11,-1,8),1.05,BONE),
        uv("Ankle",(side*9,-1,7),(2.8,2.8,2.7),BONE)])
    foot=[uv("Heel",(side*9,-3,4),(4.0,5.5,2.8),BONE),
          uv("Midfoot",(side*9,-7,3.5),(4.0,4.5,2.5),BONE)]
    for toe in range(5):
        x=side*(6.0+toe*1.45)
        length=(5.0,4.3,3.8,3.2,2.7)[toe]
        foot.append(capsule("Metatarsal",(x,-8,3.5),(x,-8-length*0.55,3.2),0.9,BONE))
        foot.append(uv("Toe",(x,-8-length*0.75,3.2),(0.95,1.6,0.9),BONE))
    join_part("FOOT_"+label, foot)

# Removable signature scarf, sculpted as thick rounded fabric-like curves.
scarf=[curve_tube("Scarf collar",[(-7,-12,78),(-4,-14,76),(0,-14,75),(4,-14,76),(7,-12,78)],2.0,SCARF),
       curve_tube("Scarf tail",[(3,-14,75),(5,-15,69),(7,-15,63),(6,-14,60)],2.2,SCARF)]
join_part("SCARF", scarf)

# Presentation studio
scene=bpy.context.scene
scene.render.engine='BLENDER_EEVEE'
scene.eevee.taa_render_samples=96
scene.render.resolution_x=1200
scene.render.resolution_y=1200
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.view_settings.view_transform='Standard'
scene.view_settings.look='Medium High Contrast'
scene.view_settings.exposure=0
scene.view_settings.gamma=1
world=bpy.data.worlds.new("LittleBone Blue Studio") if not bpy.data.worlds else bpy.data.worlds[0]
scene.world=world
world.use_nodes=True
world.node_tree.nodes["Background"].inputs["Color"].default_value=(0.12,0.32,0.5,1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value=0.65
bpy.ops.mesh.primitive_plane_add(size=500, location=(0,0,-1))
floor=bpy.context.object
floor.name="StudioFloor"
floor.data.materials.append(FLOOR)

def area(name, loc, power, size, color):
    data=bpy.data.lights.new(name,'AREA')
    data.energy=power; data.shape='DISK'; data.size=size; data.color=color
    obj=bpy.data.objects.new(name,data); scene.collection.objects.link(obj); obj.location=loc
    obj.rotation_euler=(Vector((0,0,62))-obj.location).to_track_quat('-Z','Y').to_euler()
area("Key softbox",(-100,-150,170),12500,100,(1.0,0.82,0.65))
area("Fill softbox",(110,-100,100),9500,120,(0.72,0.86,1.0))
area("Rim softbox",(10,90,150),15000,90,(0.65,0.85,1.0))
cam_data=bpy.data.cameras.new("LittleBone_Camera")
cam=bpy.data.objects.new("LittleBone_Camera",cam_data)
scene.collection.objects.link(cam); scene.camera=cam
cam.location=(105,-260,112)
cam.rotation_euler=(Vector((0,0,62))-cam.location).to_track_quat('-Z','Y').to_euler()
cam_data.lens=70
scene.render.filepath=os.path.join(OUT,"LittleBone_v2_preview.png")

def export_parts():
    for key, obj in parts.items():
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True); bpy.context.view_layer.objects.active=obj
        path=os.path.join(OUT,"LittleBone_"+key+".stl")
        try:
            bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True, global_scale=1.0)
        except Exception:
            bpy.ops.export_mesh.stl(filepath=path, use_selection=True, global_scale=1.0)
    # Visual assembly reference only; separate STLs remain the actual components.
    bpy.ops.object.select_all(action='DESELECT')
    for obj in parts.values(): obj.select_set(True)
    bpy.context.view_layer.objects.active=parts["SKULL"]
    try:
        bpy.ops.wm.stl_export(filepath=os.path.join(OUT,"LittleBone_assembled_reference.stl"), export_selected_objects=True)
    except Exception:
        bpy.ops.export_mesh.stl(filepath=os.path.join(OUT,"LittleBone_assembled_reference.stl"), use_selection=True)

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,"LittleBone_IP_v2.blend"))
bpy.ops.render.render(write_still=True)
if EXPORT_STL:
    export_parts()
manifest={
    "character":"LittleBone","version":2,"units":"mm","nominal_height":HEIGHT,
    "style":"warm_ivory_chibi_skeleton_collectible",
    "reference":"large rounded skull, hollow orbital sockets, sculptural ribs and segmented limbs",
    "printer_clearance_mm":CLEARANCE,
    "parts":sorted(parts.keys()),
    "validation":"Not production-certified. Boolean integrity, manifoldness, joint retention, clearances and print fit require Blender and slicer validation."
}
with open(os.path.join(OUT,"LittleBone_manifest.json"),"w",encoding="utf-8") as f:
    json.dump(manifest,f,ensure_ascii=False,indent=2)
print("LittleBone v2 build complete:",OUT)
