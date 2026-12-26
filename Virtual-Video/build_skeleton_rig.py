# -*- coding: utf-8 -*-
"""
程序化生成骷髅骨架 + 手搓人形 Armature + 8 套动作 + 贝塞尔丝滑路径
Blender 3.6 LTS, 运行: blender.exe --background --python build_skeleton_rig.py
"""
import bpy
import math
import os
from mathutils import Vector

OUT_DIR = r"D:\虚拟视频"
FPS = 24

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

scene = bpy.context.scene
scene.render.fps = FPS
scene.frame_start = 1
scene.frame_end = 120
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 16
scene.render.resolution_x = 640
scene.render.resolution_y = 480
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.film_transparent = False
scene.world.color = (0.09, 0.10, 0.14)


# ---------- 材质 ----------
def make_mat(name, color, roughness=0.6, metallic=0.0, emission=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (*color, 1.0)
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['Metallic'].default_value = metallic
    if emission:
        em = bsdf.inputs.get('Emission Color') or bsdf.inputs.get('Emission')
        if em:
            em.default_value = (*color, 1.0)
        if 'Emission Strength' in bsdf.inputs:
            bsdf.inputs['Emission Strength'].default_value = emission
    return m

MAT = {
    'bone':      make_mat('Bone',      (0.90, 0.86, 0.76), 0.55),
    'bone_dark': make_mat('BoneDark',  (0.72, 0.67, 0.57), 0.65),
    'socket':    make_mat('Socket',    (0.04, 0.05, 0.07), 0.9),
    'glow':      make_mat('SoulGlow',  (0.38, 0.96, 0.88), 0.2, emission=2.2),
    'bg':        make_mat('Bg',        (0.13, 0.15, 0.21), 0.9),
    'floor':     make_mat('Floor',     (0.18, 0.20, 0.27), 0.9),
}

# ---------- 几何辅助 ----------
PARTS = []

def add_part(ob, bone):
    PARTS.append((ob, bone))
    return ob

def sphere(name, loc, scale, mat, bone, segments=16, rings=10):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=1.0, location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.data.materials.append(mat)
    for p in ob.data.polygons:
        p.use_smooth = True
    return add_part(ob, bone)

def box(name, loc, scale, mat, bone, rot=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if rot:
        ob.rotation_euler = tuple(math.radians(v) for v in rot)
    ob.data.materials.append(mat)
    return add_part(ob, bone)

def rod(name, p1, p2, radius, mat, bone, verts=10):
    a, b = Vector(p1), Vector(p2)
    vec = b - a
    if vec.length < 1e-5:
        return None
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=vec.length, location=(a + b) / 2)
    ob = bpy.context.object
    ob.name = name
    ob.rotation_euler = vec.to_track_quat('Z', 'Y').to_euler()
    ob.data.materials.append(mat)
    for p in ob.data.polygons:
        p.use_smooth = True
    return add_part(ob, bone)

def long_bone(name, p1, p2, radius, bone, mat=None):
    """骨干 + 两端骨骺，标准长骨造型"""
    m = mat or MAT['bone']
    rod(name + '_shaft', p1, p2, radius, m, bone)
    sphere(name + '_ep1', p1, (radius * 1.75,) * 3, m, bone, 12, 8)
    sphere(name + '_ep2', p2, (radius * 1.75,) * 3, m, bone, 12, 8)

# ---------- 1. 手搓人形骨骼 (Armature) ----------
arm_data = bpy.data.armatures.new('SkeletonRig')
arm = bpy.data.objects.new('SkeletonRig', arm_data)
scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
arm.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')

BONES = {
    'Hips':       ((0, 0, 0.45), (0, 0, 0.54), None),
    'Spine':      ((0, 0, 0.54), (0, 0, 0.66), 'Hips'),
    'Chest':      ((0, 0, 0.66), (0, 0, 0.75), 'Spine'),
    'Neck':       ((0, 0, 0.75), (0, 0, 0.83), 'Chest'),
    'Head':       ((0, 0, 0.83), (0, 0, 1.24), 'Neck'),
    'Shoulder.L': ((0.04, 0, 0.73), (0.19, 0, 0.71), 'Chest'),
    'UpperArm.L': ((0.19, 0, 0.71), (0.27, 0, 0.55), 'Shoulder.L'),
    'LowerArm.L': ((0.27, 0, 0.55), (0.31, 0, 0.41), 'UpperArm.L'),
    'Hand.L':     ((0.31, 0, 0.41), (0.33, 0, 0.34), 'LowerArm.L'),
    'Shoulder.R': ((-0.04, 0, 0.73), (-0.19, 0, 0.71), 'Chest'),
    'UpperArm.R': ((-0.19, 0, 0.71), (-0.27, 0, 0.55), 'Shoulder.R'),
    'LowerArm.R': ((-0.27, 0, 0.55), (-0.31, 0, 0.41), 'UpperArm.R'),
    'Hand.R':     ((-0.31, 0, 0.41), (-0.33, 0, 0.34), 'LowerArm.R'),
    'UpperLeg.L': ((0.09, 0, 0.45), (0.10, 0, 0.27), 'Hips'),
    'LowerLeg.L': ((0.10, 0, 0.27), (0.10, 0, 0.10), 'UpperLeg.L'),
    'Foot.L':     ((0.10, 0, 0.10), (0.10, -0.12, 0.04), 'LowerLeg.L'),
    'UpperLeg.R': ((-0.09, 0, 0.45), (-0.10, 0, 0.27), 'Hips'),
    'LowerLeg.R': ((-0.10, 0, 0.27), (-0.10, 0, 0.10), 'UpperLeg.R'),
    'Foot.R':     ((-0.10, 0, 0.10), (-0.10, -0.12, 0.04), 'LowerLeg.R'),
    'Twin.L':     ((0.23, 0.02, 1.15), (0.36, 0.05, 0.88), 'Head'),
    'Twin.R':     ((-0.23, 0.02, 1.15), (-0.36, 0.05, 0.88), 'Head'),
    'Blink.L':    ((0.095, -0.245, 1.005), (0.095, -0.245, 1.06), 'Head'),
    'Blink.R':    ((-0.095, -0.245, 1.005), (-0.095, -0.245, 1.06), 'Head'),
    'Mouth':      ((0, -0.20, 0.905), (0, -0.20, 0.95), 'Head'),
}

eb = arm_data.edit_bones
for name, (head, tail, parent) in BONES.items():
    b = eb.new(name)
    b.head = Vector(head)
    b.tail = Vector(tail)
    b.use_connect = False
    if parent:
        b.parent = eb[parent]
    b.roll = 0.0
bpy.ops.object.mode_set(mode='OBJECT')
arm.show_in_front = True
arm_data.display_type = 'OCTAHEDRAL'

# ---------- 2. 骷髅网格 ----------
sphere('Cranium', (0, 0.015, 1.045), (0.225, 0.225, 0.215), MAT['bone'], 'Head', 24, 16)
sphere('Occiput', (0, 0.075, 0.985), (0.195, 0.165, 0.155), MAT['bone_dark'], 'Head', 18, 12)
sphere('BrowRidge', (0, -0.195, 1.075), (0.185, 0.045, 0.038), MAT['bone_dark'], 'Head', 16, 10)
sphere('Maxilla', (0, -0.185, 0.915), (0.115, 0.065, 0.042), MAT['bone'], 'Head', 16, 10)

for side, sgn in (('L', 1), ('R', -1)):
    sphere(f'EyeSocket.{side}', (sgn * 0.095, -0.205, 1.005), (0.062, 0.045, 0.058), MAT['socket'], 'Head', 16, 10)
    sphere(f'SoulGlow.{side}', (sgn * 0.095, -0.243, 1.005), (0.028, 0.014, 0.028), MAT['glow'], f'Blink.{side}', 12, 8)
    sphere(f'CheekBone.{side}', (sgn * 0.185, -0.155, 0.965), (0.055, 0.045, 0.038), MAT['bone'], 'Head', 12, 8)
    sphere(f'Temple.{side}', (sgn * 0.205, 0.01, 1.045), (0.032, 0.055, 0.075), MAT['bone_dark'], 'Head', 12, 8)

bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=0.032, radius2=0.0, depth=0.055, location=(0, -0.225, 0.955))
nasal = bpy.context.object
nasal.name = 'NasalCavity'
nasal.rotation_euler = (math.radians(90), 0, 0)
nasal.data.materials.append(MAT['socket'])
add_part(nasal, 'Head')

for i in range(6):
    x = (i - 2.5) * 0.032
    box(f'UpperTooth_{i}', (x, -0.238, 0.882), (0.024, 0.016, 0.030), MAT['bone'], 'Head')

sphere('Chin', (0, -0.195, 0.845), (0.098, 0.055, 0.030), MAT['bone'], 'Mouth', 16, 10)
for side, sgn in (('L', 1), ('R', -1)):
    rod(f'JawRamus.{side}', (sgn * 0.095, -0.17, 0.855), (sgn * 0.155, -0.09, 0.975), 0.020, MAT['bone'], 'Mouth')
    rod(f'JawBody.{side}', (sgn * 0.095, -0.19, 0.850), (sgn * 0.14, -0.145, 0.855), 0.018, MAT['bone'], 'Mouth')
for i in range(6):
    x = (i - 2.5) * 0.030
    box(f'LowerTooth_{i}', (x, -0.228, 0.868), (0.022, 0.014, 0.026), MAT['bone_dark'], 'Mouth')

for i in range(3):
    z = 0.76 + i * 0.028
    sphere(f'Cervical_{i}', (0, 0.015, z), (0.032, 0.032, 0.018), MAT['bone'], 'Neck', 10, 6)
    rod(f'CervicalSpin_{i}', (0, 0.035, z), (0, 0.075, z + 0.008), 0.010, MAT['bone_dark'], 'Neck')
for i in range(6):
    z = 0.565 + i * 0.032
    b = 'Chest' if z >= 0.66 else 'Spine'
    sphere(f'Thoracic_{i}', (0, 0.025, z), (0.036, 0.036, 0.018), MAT['bone'], b, 10, 6)
    rod(f'ThoracicSpin_{i}', (0, 0.05, z), (0, 0.105, z - 0.012), 0.010, MAT['bone_dark'], b)
for i in range(3):
    z = 0.475 + i * 0.030
    sphere(f'Lumbar_{i}', (0, 0.025, z), (0.042, 0.040, 0.018), MAT['bone'], 'Hips', 10, 6)
    rod(f'LumbarSpin_{i}', (0, 0.055, z), (0, 0.10, z - 0.01), 0.011, MAT['bone_dark'], 'Hips')

for i in range(6):
    z = 0.72 - i * 0.032
    w = 0.115 + 0.045 * math.sin((i + 1) / 7.0 * math.pi)
    drop = 0.025 + 0.006 * i
    b = 'Chest' if i < 3 else 'Spine'
    for side, sgn in (('L', 1), ('R', -1)):
        p0 = (sgn * 0.035, 0.045, z)
        p1 = (sgn * w, 0.015, z - drop * 0.4)
        p2 = (sgn * w * 0.85, -0.105, z - drop)
        p3 = (sgn * 0.025, -0.135, z - drop * 0.85)
        rod(f'Rib{i}_{side}_a', p0, p1, 0.011, MAT['bone'], b, 8)
        rod(f'Rib{i}_{side}_b', p1, p2, 0.011, MAT['bone'], b, 8)
        rod(f'Rib{i}_{side}_c', p2, p3, 0.011, MAT['bone_dark'], b, 8)

rod('Sternum', (0, -0.14, 0.725), (0, -0.135, 0.60), 0.022, MAT['bone'], 'Chest')

for side, sgn in (('L', 1), ('R', -1)):
    sphere(f'Ilium.{side}', (sgn * 0.095, 0.01, 0.475), (0.075, 0.045, 0.065), MAT['bone'], 'Hips', 14, 10)
    rod(f'Pubis.{side}', (sgn * 0.095, -0.01, 0.445), (sgn * 0.015, -0.065, 0.425), 0.016, MAT['bone'], 'Hips')
sphere('Sacrum', (0, 0.05, 0.455), (0.050, 0.030, 0.055), MAT['bone_dark'], 'Hips', 12, 8)

for side, sgn in (('L', 1), ('R', -1)):
    rod(f'Clavicle.{side}', (sgn * 0.03, -0.02, 0.74), (sgn * 0.19, 0.0, 0.715), 0.015, MAT['bone'], f'Shoulder.{side}')
    box(f'Scapula.{side}', (sgn * 0.135, 0.075, 0.685), (0.095, 0.018, 0.115), MAT['bone_dark'], f'Shoulder.{side}', rot=(0, sgn * 18, 0))
    long_bone(f'Humerus.{side}', (sgn * 0.19, 0, 0.705), (sgn * 0.27, 0, 0.555), 0.022, f'UpperArm.{side}')
    long_bone(f'Ulna.{side}', (sgn * 0.262, 0.008, 0.55), (sgn * 0.30, 0.008, 0.415), 0.013, f'LowerArm.{side}')
    long_bone(f'Radius.{side}', (sgn * 0.278, -0.012, 0.55), (sgn * 0.32, -0.012, 0.415), 0.012, f'LowerArm.{side}')
    for j in range(3):
        fx = sgn * (0.298 + j * 0.018)
        rod(f'Metacarpal.{side}_{j}', (fx, 0, 0.41), (fx + sgn * 0.005, -0.005, 0.365), 0.008, MAT['bone'], f'Hand.{side}')
        rod(f'Phalanx.{side}_{j}', (fx + sgn * 0.005, -0.005, 0.365), (fx + sgn * 0.010, -0.012, 0.325), 0.006, MAT['bone_dark'], f'Hand.{side}')
    long_bone(f'Femur.{side}', (sgn * 0.09, 0, 0.445), (sgn * 0.10, 0, 0.275), 0.026, f'UpperLeg.{side}')
    sphere(f'Patella.{side}', (sgn * 0.10, -0.032, 0.27), (0.028, 0.018, 0.028), MAT['bone_dark'], f'LowerLeg.{side}', 10, 8)
    long_bone(f'Tibia.{side}', (sgn * 0.095, 0, 0.265), (sgn * 0.10, 0, 0.105), 0.020, f'LowerLeg.{side}')
    rod(f'Fibula.{side}', (sgn * 0.122, 0.005, 0.255), (sgn * 0.122, 0.005, 0.105), 0.009, MAT['bone_dark'], f'LowerLeg.{side}')
    sphere(f'Calcaneus.{side}', (sgn * 0.10, 0.02, 0.055), (0.038, 0.042, 0.032), MAT['bone'], f'Foot.{side}', 10, 8)
    for j in range(3):
        fx = sgn * (0.075 + j * 0.025)
        rod(f'Metatarsal.{side}_{j}', (sgn * 0.10, 0.0, 0.055), (fx, -0.13, 0.035), 0.009, MAT['bone'], f'Foot.{side}')

# ---------- 3. 蒙皮绑定 ----------
for ob, bone in PARTS:
    vg = ob.vertex_groups.new(name=bone)
    vg.add(list(range(len(ob.data.vertices))), 1.0, 'REPLACE')
    mod = ob.modifiers.new('Armature', 'ARMATURE')
    mod.object = arm
    mod.use_deform_preserve_volume = True

# ---------- 4. 丝滑关键帧工具 ----------
def smooth_all(action):
    if not action:
        return
    for fc in action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'
            kp.handle_left_type = 'AUTO_CLAMPED'
            kp.handle_right_type = 'AUTO_CLAMPED'

def pb(name):
    return arm.pose.bones[name]

def key_bone(action, name, frame, rot=None, loc=None, scale=None):
    b = pb(name)
    if rot is not None:
        b.rotation_mode = 'XYZ'
        b.rotation_euler = tuple(math.radians(v) for v in rot)
        b.keyframe_insert('rotation_euler', frame=frame, group=name)
    if loc is not None:
        b.location = loc
        b.keyframe_insert('location', frame=frame, group=name)
    if scale is not None:
        b.scale = scale
        b.keyframe_insert('scale', frame=frame, group=name)

def key_blink(action, frame, closed):
    z = 0.08 if closed else 1.0
    key_bone(action, 'Blink.L', frame, scale=(1, 1, z))
    key_bone(action, 'Blink.R', frame, scale=(1, 1, z))

def key_mouth(action, frame, open_deg=0.0, sx=1.0):
    key_bone(action, 'Mouth', frame,
             rot=(open_deg, 0, 0),
             loc=(0, 0, -0.022 * (open_deg / 28.0)),
             scale=(sx, 1, 1))

def key_baseline(action, frame):
    for name in BONES:
        key_bone(action, name, frame, rot=(0, 0, 0), loc=(0, 0, 0), scale=(1, 1, 1))

def reset_pose():
    for b in arm.pose.bones:
        b.rotation_mode = 'XYZ'
        b.rotation_euler = (0, 0, 0)
        b.location = (0, 0, 0)
        b.scale = (1, 1, 1)

def new_action(name):
    reset_pose()
    a = bpy.data.actions.new(name)
    a.use_fake_user = True
    if not arm.animation_data:
        arm.animation_data_create()
    arm.animation_data.action = a
    key_baseline(a, 1)
    return a

ACTIONS = []

a = new_action('01_Idle_呼吸')
for f in (1, 30, 60, 90):
    t = (f - 1) / 120.0 * 2 * math.pi
    key_bone(a, 'Chest', f, scale=(1 + 0.015 * math.sin(t), 1 + 0.015 * math.sin(t), 1 + 0.02 * math.sin(t)))
    key_bone(a, 'Head', f, rot=(2 * math.sin(t), 3 * math.sin(t * 2), 4 * math.sin(t)))
    key_bone(a, 'Hips', f, loc=(0, 0, 0.006 * math.sin(t)))
    key_bone(a, 'UpperArm.L', f, rot=(4 * math.sin(t), 0, 6))
    key_bone(a, 'UpperArm.R', f, rot=(4 * math.sin(t), 0, -6))
for f in (22, 26, 30, 78, 82, 86):
    key_blink(a, f, f in (26, 82))
key_baseline(a, 120)
smooth_all(a)
ACTIONS.append(a)

a = new_action('02_Talk_口播')
for f in range(1, 97, 6):
    phase = (f // 6) % 4
    key_mouth(a, f, open_deg=(26, 4, 18, 8)[phase], sx=1.0 + 0.08 * (phase % 2))
    key_bone(a, 'Head', f, rot=(3 * math.sin(f * 0.12), 4 * math.sin(f * 0.07), 3 * math.sin(f * 0.05)))
    key_bone(a, 'Chest', f, scale=(1 + 0.01 * math.sin(f * 0.2), 1, 1 + 0.015 * math.sin(f * 0.2)))
    key_bone(a, 'UpperArm.R', f, rot=(-14 - 8 * math.sin(f * 0.1), 0, -10))
    key_bone(a, 'LowerArm.R', f, rot=(-28 - 10 * math.sin(f * 0.14), 0, 0))
    key_bone(a, 'UpperArm.L', f, rot=(-8 + 5 * math.sin(f * 0.09), 0, 10))
for f in (30, 34, 38, 72, 76, 80):
    key_blink(a, f, f in (34, 76))
key_mouth(a, 97, open_deg=0)
key_baseline(a, 120)
smooth_all(a)
ACTIONS.append(a)

a = new_action('03_Wave_挥手')
for f, ang in ((1, 0), (16, -115), (28, -100), (40, -130), (52, -100), (64, -130), (76, -100), (90, -115), (105, 0)):
    key_bone(a, 'UpperArm.R', f, rot=(ang, 0, -18 if ang else 0))
    key_bone(a, 'LowerArm.R', f, rot=(-30 if ang else 0, 0, 0))
    key_bone(a, 'Head', f, rot=(0, 0, -8 if ang else 0))
key_mouth(a, 1, open_deg=16, sx=1.15)
key_mouth(a, 105, open_deg=0)
key_baseline(a, 120)
smooth_all(a)
ACTIONS.append(a)

a = new_action('04_Nod_点头')
for f, x in ((1, 0), (15, 16), (30, -6), (45, 14), (60, 0)):
    key_bone(a, 'Head', f, rot=(x, 0, 0))
key_baseline(a, 120)
smooth_all(a)
ACTIONS.append(a)

a = new_action('05_Shake_摇头')
for f, z in ((1, 0), (15, 16), (30, -16), (45, 12), (60, -8), (75, 0)):
    key_bone(a, 'Head', f, rot=(0, 0, z))
key_baseline(a, 120)
smooth_all(a)
ACTIONS.append(a)

a = new_action('06_Tilt_歪头')
for f, z in ((1, 0), (20, 22), (55, 22), (80, 0)):
    key_bone(a, 'Head', f, rot=(0, 0, z))
key_baseline(a, 120)
smooth_all(a)
ACTIONS.append(a)

a = new_action('07_Happy_开心跳')
for f in (1, 15, 30, 45, 60, 75):
    k = (f - 1) // 15
    hop = (0, 0.14, 0, 0.10, 0, 0)[k]
    arm_rot = (0, -70, -20, -70, -20, 0)[k]
    key_bone(a, 'Hips', f, loc=(0, 0, hop))
    key_bone(a, 'UpperArm.L', f, rot=(arm_rot, 0, 20 if hop else 0))
    key_bone(a, 'UpperArm.R', f, rot=(arm_rot, 0, -20 if hop else 0))
    key_bone(a, 'LowerLeg.L', f, rot=(-35 if hop else 0, 0, 0))
    key_bone(a, 'LowerLeg.R', f, rot=(-35 if hop else 0, 0, 0))
key_mouth(a, 1, open_deg=24, sx=1.2)
key_mouth(a, 75, open_deg=24, sx=1.2)
key_baseline(a, 120)
smooth_all(a)
ACTIONS.append(a)

a = new_action('08_Bow_鞠躬')
for f, x in ((1, 0), (25, 32), (50, 32), (75, 0)):
    key_bone(a, 'Hips', f, rot=(x * 0.35, 0, 0))
    key_bone(a, 'Spine', f, rot=(x * 0.4, 0, 0))
    key_bone(a, 'Chest', f, rot=(x * 0.3, 0, 0))
    key_bone(a, 'Head', f, rot=(x * 0.2, 0, 0))
key_baseline(a, 120)
smooth_all(a)
ACTIONS.append(a)

# ---------- 5. NLA 丝滑编排 ----------
arm.animation_data.action = None
nla = arm.animation_data.nla_tracks

def add_strip(action_name, start, end):
    tr = nla.new()
    tr.name = action_name
    s = tr.strips.new(action_name, start, bpy.data.actions[action_name])
    s.frame_end = end
    s.blend_type = 'REPLACE'
    return s

add_strip('01_Idle_呼吸', 1, 200)
s_talk = add_strip('02_Talk_口播', 42, 86); s_talk.blend_in = 8; s_talk.blend_out = 8
s_wave = add_strip('03_Wave_挥手', 86, 120); s_wave.blend_in = 8; s_wave.blend_out = 8
s_happy = add_strip('07_Happy_开心跳', 120, 165); s_happy.blend_in = 8; s_happy.blend_out = 8
add_strip('01_Idle_呼吸', 165, 200)

# ---------- 6. 贝塞尔丝滑运动路径 ----------
curve_data = bpy.data.curves.new('MotionPath', 'CURVE')
curve_data.dimensions = '3D'
curve_data.use_path = True
curve_data.path_duration = 120
sp = curve_data.splines.new('BEZIER')
sp.bezier_points.add(2)
for bp, co in zip(sp.bezier_points, [(-1.15, 0.35, 0.0), (0.0, 0.0, 0.0), (1.15, 0.35, 0.0)]):
    bp.co = co
    bp.handle_left_type = 'AUTO'
    bp.handle_right_type = 'AUTO'
path = bpy.data.objects.new('MotionPath', curve_data)
scene.collection.objects.link(path)
path.hide_render = True

# 路径根节点：骨架和所有骨头网格一起挂到它下面，否则 Armature 修改器会把对象位移抵消掉
root = bpy.data.objects.new('RigRoot', None)
scene.collection.objects.link(root)
arm.parent = root
for ob, _ in PARTS:
    ob.parent = root

cons = root.constraints.new('FOLLOW_PATH')
cons.target = path
cons.use_curve_follow = False
cons.use_fixed_location = False
for f, v in ((1, 0.0), (10, 0.0), (48, 60.0), (86, 60.0), (120, 120.0)):
    curve_data.eval_time = v
    curve_data.keyframe_insert('eval_time', frame=f)
smooth_all(curve_data.animation_data.action)

# ---------- 7. 背景 / 灯光 / 相机 ----------
bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 1.2, 0))
bg = bpy.context.object; bg.name = 'Backdrop'
bg.rotation_euler = (math.radians(90), 0, 0)
bg.data.materials.append(MAT['bg'])

bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, -0.01))
floor = bpy.context.object; floor.name = 'Floor'
floor.data.materials.append(MAT['floor'])

def area_light(name, loc, rot, energy, size, color):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = energy; ld.size = size; ld.color = color
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = tuple(math.radians(v) for v in rot)
    return lo

area_light('Key',  (-1.6, -2.2, 2.4), (55, 0, -35), 380, 2.0, (1.0, 0.96, 0.90))
area_light('Fill', (1.8, -1.5, 1.6),  (65, 0, 45),  180, 2.2, (0.78, 0.88, 1.0))
area_light('Soul', (0.0, -1.2, 1.1),  (80, 0, 0),    80, 0.8, (0.40, 1.0, 0.92))
area_light('Rim',  (0.2, 1.6, 2.0),   (-55, 0, 0),  260, 1.6, (0.85, 0.80, 1.0))

cam_data = bpy.data.cameras.new('Cam')
cam = bpy.data.objects.new('Cam', cam_data)
scene.collection.objects.link(cam)
cam.location = (0, -3.5, 0.92)
cam.rotation_euler = (math.radians(85), 0, 0)
cam_data.lens = 50
scene.camera = cam

# ---------- 8. 保存与渲染 ----------
blend_path = OUT_DIR + r"\skeleton_rig.blend"
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
print('SAVED:', blend_path)
print('BONES:', len(arm_data.bones), 'PARTS:', len(PARTS), 'ACTIONS:', len(ACTIONS))

frame_dir = OUT_DIR + r"\skeleton_frames"
os.makedirs(frame_dir, exist_ok=True)
scene.render.filepath = frame_dir + r"\f_"
bpy.ops.render.render(animation=True)
print('RENDER_DONE')
