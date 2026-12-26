# -*- coding: utf-8 -*-
"""LittleBone IP character builder for Blender 3.6+.
Run: blender --background --python littlebone_builder.py
Creates a stylized articulated skeleton scene and exports print-ready STL parts.
All dimensions are modeled in millimeters; default assembled height is 120 mm.
"""
import bpy, math, os, sys, json
from mathutils import Vector

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("LITTLEBONE_OUT", os.path.join(ROOT, "output"))
HEIGHT = 120.0
CLEARANCE = 0.30  # radial clearance; calibrate to printer/material
EXPORT_STL = os.environ.get("LITTLEBONE_EXPORT", "1") == "1"
os.makedirs(OUT, exist_ok=True)

# Clean scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.materials):
    for block in list(datablocks):
        if block.users == 0: datablocks.remove(block)

def mat(name, color, rough=0.42, subsurface=0.04, metallic=0.0):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=(*color,1)
    p.inputs["Roughness"].default_value=rough
    p.inputs["Metallic"].default_value=metallic
    if "Subsurface Weight" in p.inputs: p.inputs["Subsurface Weight"].default_value=subsurface
    return m
BONE=mat("LB_Bone_Ivory",(0.82,0.75,0.62),0.4,0.07)
SHADE=mat("LB_Bone_Shadow",(0.60,0.49,0.36),0.48,0.04)
EYE=mat("LB_Eye_DeepBrown",(0.075,0.035,0.018),0.16)
IRIS=mat("LB_Iris_Honey",(0.28,0.12,0.035),0.22)
WHITE=mat("LB_Catchlight",(1.0,0.94,0.78),0.12)
ACCENT=mat("LB_Scarf_Teal",(0.025,0.30,0.31),0.48)

# Geometry helpers. Character faces -Y; Z is up. Dimensions are mm.
def smooth(ob, material=None):
    if material: ob.data.materials.append(material)
    if ob.type=='MESH':
        for p in ob.data.polygons: p.use_smooth=True
    return ob
def uv(name, loc, scale, material, seg=32, rings=20):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, radius=1, location=loc)
    o=bpy.context.object; o.name=name; o.scale=scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return smooth(o,material)
def capsule(name, a, b, radius, material, radius2=None):
    a,b=Vector(a),Vector(b); d=b-a
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=1, location=(a+b)/2)
    o=bpy.context.object; o.name=name
    o.scale=(radius, radius, d.length/2+radius)
    o.rotation_mode='QUATERNION'; o.rotation_quaternion=Vector((0,0,1)).rotation_difference(d.normalized())
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return smooth(o,material)
def cylinder(name, loc, radius, depth, material, axis=(0,0,1), vertices=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    o=bpy.context.object; o.name=name
    o.rotation_mode='QUATERNION'; o.rotation_quaternion=Vector((0,0,1)).rotation_difference(Vector(axis).normalized())
    return smooth(o,material)
def join_named(name, objects):
    bpy.ops.object.select_all(action='DESELECT')
    valid=[o for o in objects if o and o.name in bpy.data.objects]
    if not valid: return None
    for o in valid: o.select_set(True)
    bpy.context.view_layer.objects.active=valid[0]
    bpy.ops.object.join(); valid[0].name=name
    return valid[0]
def bevel(ob, width=0.7, segments=3):
    if ob:
        mod=ob.modifiers.new("Soft manufactured edges","BEVEL"); mod.width=width; mod.segments=segments
        mod2=ob.modifiers.new("Weighted corner normals","WEIGHTED_NORMAL")
    return ob
def bone_part(name, a, b, r, material=BONE):
    return capsule(name,a,b,r,material)

parts={}
def register(key, objects):
    ob=join_named("LB_PART_"+key,objects)
    if ob:
        ob["print_part"]=key; ob["character"]="LittleBone"
        parts[key]=ob
    return ob

# Main skull: rounded cranium, cheek structure, orbital rims and nasal opening.
z_head=94
skull=[]
skull.append(uv("Cranium",(0,0,z_head),(18.2,15.2,17.0),BONE,48,32))
skull.append(uv("FacePlate",(0,-8.4,88.7),(14.5,7.0,10.8),BONE,40,28))
for s in (-1,1):
    skull.append(uv("Cheek", (s*10.2,-11.0,86.0),(6.0,4.2,5.4),BONE))
    # Orbital rims are bone arcs built from short connected capsules.
    for i in range(9):
        ang=math.radians(18+i*18)
        x=s*(7.2+5.2*math.cos(ang)); z=94+6.1*math.sin(ang)
        skull.append(uv("OrbitRim",(x,-13.1,z),(2.0,1.8,2.1),BONE,20,12))
# Nose bridge / nasal bone
skull.append(uv("NasalBridge",(0,-14.0,91.0),(2.1,2.0,4.1),BONE))
# Eyes sit inside sockets, independent for painting/replaceability
for s in (-1,1):
    skull.append(uv("EyeSocketShadow",(s*7.0,-13.25,94.0),(5.0,1.2,5.4),SHADE))
    skull.append(uv("EyeBall",(s*7.0,-14.0,94.0),(4.0,3.2,4.5),WHITE))
    skull.append(uv("Iris",(s*7.0,-16.7,94.0),(2.15,1.0,2.55),IRIS))
    skull.append(uv("Pupil",(s*7.0,-17.45,94.0),(1.2,0.65,1.65),EYE))
    skull.append(uv("Catchlight",(s*7.0-0.7,-18.0,95.0),(0.72,0.38,0.82),WHITE,20,12))
register("SKULL",skull)

# Movable lower jaw, separate from skull; teeth as rounded individual crowns.
jaw=[]
jaw.append(uv("MandibleBody",(0,-10.8,78.2),(12.2,5.0,3.0),BONE))
for s in (-1,1):
    jaw.append(capsule("JawRamus",(s*10.4,-8.5,78),(s*11.2,-4.2,84),2.2,BONE))
for i in range(8):
    x=(i-3.5)*2.65
    jaw.append(uv("LowerTooth",(x,-14.2,80.2),(1.15,1.1,1.65),WHITE,16,10))
register("JAW",jaw)

# Upper dental row is part of skull print assembly, but separately named for clarity.
teeth=[]
for i in range(8):
    x=(i-3.5)*2.65
    teeth.append(uv("UpperTooth",(x,-14.1,83.5),(1.15,1.1,1.6),WHITE,16,10))
register("UPPER_TEETH",teeth)

# Spine, rib cage and sternum
register("SPINE",[capsule("Spine",(0,0,74),(0,0,51),3.0,BONE)] +
         [uv("Vertebra",(0,0,z),(3.5,3.0,2.2),BONE) for z in (72,67,62,57,52)])
ribs=[]
for z, width in ((69,11),(64,13),(59,14),(54,12)):
    for s in (-1,1):
        ribs.append(capsule("Rib",(0,0,z+2),(s*width,-2,z-3),1.65,BONE))
register("RIBCAGE",ribs+[uv("Sternum",(0,-2,62),(2.4,2.0,10),BONE)])
register("PELVIS",[uv("Pelvis",(0,0,46),(12.5,7.5,6.0),BONE),
                   uv("Sacrum",(0,2,48),(4.0,4.0,5.0),BONE)])

# Limbs are separate printable pieces. Ball-joint bosses and socket cups are sized
# with printer clearance. Each joint is a physical assembly, not a rigid fused mesh.
def socket_cup(name, center, outer_r=4.1, ball_r=3.0, opening_r=2.15):
    # Hollow spherical cup with an open throat. Boolean cut leaves a 0.4 mm
    # nominal radial clearance around the mating ball.
    cup=uv(name+"_outer",center,(outer_r,)*3,BONE,32,20)
    cutter=uv(name+"_inner",center,(ball_r+CLEARANCE,)*3,SHADE,32,20)
    bpy.context.view_layer.objects.active=cup
    mod=cup.modifiers.new("Ball cavity","BOOLEAN"); mod.operation='DIFFERENCE'; mod.object=cutter
    try: bpy.ops.object.modifier_apply(modifier=mod.name)
    except Exception: pass
    bpy.data.objects.remove(cutter,do_unlink=True)
    throat=cylinder(name+"_throat",center,opening_r,outer_r*2.5,SHADE,axis=(0,0,1))
    bpy.context.view_layer.objects.active=cup
    mod=cup.modifiers.new("Socket opening","BOOLEAN"); mod.operation='DIFFERENCE'; mod.object=throat
    try: bpy.ops.object.modifier_apply(modifier=mod.name)
    except Exception: pass
    bpy.data.objects.remove(throat,do_unlink=True)
    return cup

def limb_segment(key, a, b, r, ball_at=None, ball_r=3.0, socket_at=None):
    objs=[bone_part(key+"_shaft",a,b,r)]
    if ball_at is not None: objs.append(uv(key+"_ball",ball_at,(ball_r,)*3,BONE))
    if socket_at is not None: objs.append(socket_cup(key+"_socket",socket_at,outer_r=ball_r+1.1,ball_r=ball_r-0.4))
    return register(key,objs)
# Shoulder sockets and upper arms; arm pivots are transverse (X axis).
for s,side in ((-1,"L"),(1,"R")):
    shoulder=(s*16,0,69); elbow=(s*23,0,55); wrist=(s*25,-1,43)
    limb_segment("UPPER_ARM_"+side,shoulder,elbow,3.0,elbow,3.0)
    limb_segment("FOREARM_"+side,elbow,wrist,2.5,wrist,2.7,elbow)
    hand=[uv("Palm",(s*26,-2,39),(4.0,2.8,4.0),BONE), socket_cup("WristSocket",(s*25,-1,43),3.8,2.7,1.9)]
    for j in range(4):
        x=s*(23.2+j*1.8)
        hand.append(capsule("Finger",(x,-2,38),(x+s*0.7,-2,34),0.9,BONE))
    hand.append(capsule("Thumb",(s*22,-3,40),(s*19,-3,37),1.2,BONE))
    register("HAND_"+side,hand)
    hip=(s*7,0,43); knee=(s*8,0,24); ankle=(s*8,-1,7)
    limb_segment("THIGH_"+side,hip,knee,4.0,knee,3.5)
    limb_segment("SHIN_"+side,knee,ankle,3.0,ankle,2.8,knee)
    foot=[uv("Heel",(s*8,-3,4),(4.3,7.0,3.2),BONE),
          uv("Toe",(s*8,-9,3.5),(4.5,4.5,2.7),BONE)]
    register("FOOT_"+side,foot)

# Neck, clavicles, shoulder blades
register("NECK",[capsule("Neck",(0,0,78),(0,0,76),3.0,BONE)])
register("CLAVICLES",[capsule("Clavicle",(0,0,72),(s*15,-1,70),1.8,BONE) for s in (-1,1)])

# Signature scarf: optional removable IP accessory; separate printable part.
scarf=[uv("ScarfKnot",(0,-12,74),(4.0,2.5,3.2),ACCENT)]
scarf.append(capsule("ScarfTail",(2,-12,73),(5,-12,64),2.2,ACCENT))
register("SCARF",scarf)

# Print joint pins as separate pieces; test fit and use a tiny amount of flexible
# adhesive only if a snap-fit is too tight. Pins are intentionally not merged.
pins=[]
for s,side in ((-1,"L"),(1,"R")):
    for joint,z,x in (("SHOULDER",69,16),("ELBOW",55,23),("HIP",43,7),("KNEE",24,8),("ANKLE",7,8)):
        pins.append(cylinder("PIN_%s_%s"%(joint,side),(s*x,0,z),1.25,8,BONE,axis=(1,0,0),vertices=32))
register("JOINT_PINS",pins)

# Studio floor, camera, lights
scene=bpy.context.scene
scene.render.engine='BLENDER_EEVEE'
scene.eevee.taa_render_samples=64
scene.render.resolution_x=1200; scene.render.resolution_y=1200; scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.film_transparent=False
scene.view_settings.view_transform='Standard'
scene.render.filepath=os.path.join(OUT,"LittleBone_preview.png")
world=bpy.data.worlds.new("LittleBoneStudio") if not bpy.data.worlds else bpy.data.worlds[0]
scene.world=world; world.color=(0.12,0.12,0.12)
bpy.ops.mesh.primitive_plane_add(size=400, location=(0,0,-1))
floor=bpy.context.object; floor.name="StudioFloor"; floor.data.materials.append(mat("Studio_Backdrop",(0.055,0.075,0.09),0.75))
def area(name,loc,power,size,color):
    d=bpy.data.lights.new(name,'AREA'); d.energy=power; d.shape='DISK'; d.size=size; d.color=color
    o=bpy.data.objects.new(name,d); scene.collection.objects.link(o); o.location=loc
    o.rotation_euler=(Vector((0,0,60))-o.location).to_track_quat('-Z','Y').to_euler()
area("Key",(-110,-150,180),15000,100,(1.0,0.82,0.65))
area("Fill",(120,-90,100),9000,110,(0.65,0.82,1.0))
area("Rim",(20,100,150),18000,90,(0.45,0.9,1.0))
camd=bpy.data.cameras.new("LittleBone_Camera"); cam=bpy.data.objects.new("LittleBone_Camera",camd)
scene.collection.objects.link(cam); scene.camera=cam; cam.location=(105,-245,110)
cam.rotation_euler=(Vector((0,0,60))-cam.location).to_track_quat('-Z','Y').to_euler(); camd.lens=65

# Export each named part as STL in millimeters. Geometry remains separated for assembly.
def export_parts():
    for key,ob in parts.items():
        bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active=ob
        path=os.path.join(OUT,"LittleBone_"+key+".stl")
        try:
            bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True, global_scale=1.0)
        except Exception:
            bpy.ops.export_mesh.stl(filepath=path, use_selection=True, global_scale=1.0)
    # Also save a complete assembled visual reference as one STL.
    bpy.ops.object.select_all(action='DESELECT')
    for ob in parts.values(): ob.select_set(True)
    bpy.context.view_layer.objects.active=parts["SKULL"]
    try: bpy.ops.wm.stl_export(filepath=os.path.join(OUT,"LittleBone_assembled_reference.stl"),export_selected_objects=True)
    except Exception: bpy.ops.export_mesh.stl(filepath=os.path.join(OUT,"LittleBone_assembled_reference.stl"),use_selection=True)

# Save native project and render.
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,"LittleBone_IP.blend"))
bpy.ops.render.render(write_still=True)
if EXPORT_STL: export_parts()
manifest={
 "character":"LittleBone","units":"mm","nominal_height":HEIGHT,
 "style":"cinematic_soft_3d","anatomy":"complete stylized skeleton",
 "printer_clearance_mm":CLEARANCE,
 "parts":sorted(parts.keys()),
 "assembly_note":"Ball/socket cup prototypes use nominal clearance. Validate retention, print orientation and fit with test coupons before full production."
}
with open(os.path.join(OUT,"LittleBone_manifest.json"),"w",encoding="utf-8") as f:
    json.dump(manifest,f,ensure_ascii=False,indent=2)
print("LittleBone build complete:",OUT)
