# -*- coding: utf-8 -*-
"""
程序化生成 Q 版卡通角色 + 手搓人形骨骼 + 动作库 + 丝滑路径
Blender 3.6 LTS, 运行: blender.exe --background --python build_chibi_rig.py
"""
import bpy
import math
from mathutils import Vector

OUT_DIR = r"D:\虚拟视频"
FPS = 24

# ---------- 场景清理 ----------
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
for block in list(bpy.data.meshes) + list(bpy.data.materials) + list(bpy.data.armatures) + list(bpy.data.actions):
    if block.users == 0:
        pass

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
scene.world.color = (0.12, 0.13, 0.18)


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
    'skin':    make_mat('Skin',    (0.99, 0.86, 0.78), 0.7),
    'hair':    make_mat('Hair',    (0.42, 0.55, 0.92), 0.45),
    'hair_hi': make_mat('HairHi',  (0.62, 0.74, 0.99), 0.45),
    'dress':   make_mat('Dress',   (0.96, 0.52, 0.68), 0.65),
    'trim':    make_mat('Trim',    (1.00, 0.94, 0.82), 0.6),
    'shoe':    make_mat('Shoe',    (0.88, 0.36, 0.50), 0.5),
    'eye':     make_mat('Eye',     (0.14, 0.20, 0.36), 0.15),
    'eye_hi':  make_mat('EyeHi',   (1.00, 1.00, 1.00), 0.1, emission=0.25),
    'blush':   make_mat('Blush',   (0.99, 0.58, 0.62), 0.8),
    'mouth':   make_mat('Mouth',   (0.62, 0.22, 0.28), 0.6),
    'bg':      make_mat('Bg',      (0.16, 0.18, 0.26), 0.9),
}

# ---------- 几何辅助 ----------
def sphere(name, loc, scale, mat, segments=20, rings=14):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=1.0, location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.data.materials.append(mat)
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob

def cone(name, loc, scale, mat, verts=20):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=1.0, radius2=0.0, depth=2.0, location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.data.materials.append(mat)
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob

# ---------- 1. 手搓人形骨骼 (Armature) ----------
arm_data = bpy.data.armatures.new('ChibiRig')
arm = bpy.data.objects.new('ChibiRig', arm_data)
scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
arm.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')

BONES = {
    # name: (head, tail, parent)
    'Hips':       ((0, 0, 0.44), (0, 0, 0.53), None),
    'Spine':      ((0, 0, 0.53), (0, 0, 0.65), 'Hips'),
    'Chest':      ((0, 0, 0.65), (0, 0, 0.74), 'Spine'),
    'Neck':       ((0, 0, 0.74), (0, 0, 0.81), 'Chest'),
    'Head':       ((0, 0, 0.81), (0, 0, 1.22), 'Neck'),
    'Shoulder.L': ((0.07, 0, 0.71), (0.19, 0, 0.69), 'Chest'),
    'UpperArm.L': ((0.19, 0, 0.69), (0.27, 0, 0.55), 'Shoulder.L'),
    'LowerArm.L': ((0.27, 0, 0.55), (0.31, 0, 0.42), 'UpperArm.L'),
    'Hand.L':     ((0.31, 0, 0.42), (0.34, 0, 0.35), 'LowerArm.L'),
    'Shoulder.R': ((-0.07, 0, 0.71), (-0.19, 0, 0.69), 'Chest'),
    'UpperArm.R': ((-0.19, 0, 0.69), (-0.27, 0, 0.55), 'Shoulder.R'),
    'LowerArm.R': ((-0.27, 0, 0.55), (-0.31, 0, 0.42), 'UpperArm.R'),
    'Hand.R':     ((-0.31, 0, 0.42), (-0.34, 0, 0.35), 'LowerArm.R'),
    'UpperLeg.L': ((0.09, 0, 0.45), (0.10, 0, 0.27), 'Hips'),
    'LowerLeg.L': ((0.10, 0, 0.27), (0.10, 0, 0.10), 'UpperLeg.L'),
    'Foot.L':     ((0.10, 0, 0.10), (0.10, -0.10, 0.04), 'LowerLeg.L'),
    'UpperLeg.R': ((-0.09, 0, 0.45), (-0.10, 0, 0.27), 'Hips'),
    'LowerLeg.R': ((-0.10, 0, 0.27), (-0.10, 0, 0.10), 'UpperLeg.R'),
    'Foot.R':     ((-0.10, 0, 0.10), (-0.10, -0.10, 0.04), 'LowerLeg.R'),
    # 双马尾弹簧骨
    'Twin.L':     ((0.23, 0.02, 1.15), (0.36, 0.05, 0.88), 'Head'),
    'Twin.R':     ((-0.23, 0.02, 1.15), (-0.36, 0.05, 0.88), 'Head'),
    # 表情骨（眨眼 / 嘴型，全部纳入 NLA 统一混融）
    'Blink.L':    ((0.105, -0.252, 1.010), (0.105, -0.252, 1.065), 'Head'),
    'Blink.R':    ((-0.105, -0.252, 1.010), (-0.105, -0.252, 1.065), 'Head'),
    'Mouth':      ((0, -0.252, 0.895), (0, -0.252, 0.94), 'Head'),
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

# ---------- 2. 角色网格 (Q 版可爱比例) ----------
PARTS = []  # (object, bone_name)

def add_part(ob, bone):
    PARTS.append((ob, bone))
    return ob

# 躯干与裙子
add_part(sphere('Body',    (0, 0, 0.60), (0.175, 0.125, 0.17), MAT['dress']), 'Spine')
add_part(cone('Skirt',     (0, 0, 0.47), (0.235, 0.235, 0.13), MAT['dress']), 'Hips')
add_part(sphere('Collar',  (0, -0.02, 0.735), (0.135, 0.115, 0.045), MAT['trim']), 'Chest')
add_part(sphere('Neck',    (0, 0, 0.78), (0.055, 0.055, 0.06), MAT['skin']), 'Neck')

# 头与五官
add_part(sphere('Head',    (0, 0, 1.00), (0.275, 0.255, 0.255), MAT['skin']), 'Head')
add_part(sphere('Ear.L',   (0.265, 0.0, 0.98), (0.045, 0.035, 0.06), MAT['skin']), 'Head')
add_part(sphere('Ear.R',   (-0.265, 0.0, 0.98), (0.045, 0.035, 0.06), MAT['skin']), 'Head')

# 头发
add_part(sphere('HairTop', (0, 0.025, 1.12), (0.285, 0.265, 0.185), MAT['hair']), 'Head')
add_part(sphere('Bangs',   (0, -0.205, 1.155), (0.245, 0.065, 0.075), MAT['hair_hi']), 'Head')
for side, sgn in (('L', 1), ('R', -1)):
    add_part(sphere(f'TwinBase.{side}', (sgn * 0.255, 0.02, 1.15), (0.075, 0.075, 0.075), MAT['trim']), f'Twin.{side}')
    add_part(sphere(f'TwinMid.{side}',  (sgn * 0.31, 0.045, 1.04), (0.085, 0.085, 0.115), MAT['hair']), f'Twin.{side}')
    add_part(sphere(f'TwinTip.{side}',  (sgn * 0.36, 0.06, 0.88), (0.065, 0.065, 0.10), MAT['hair_hi']), f'Twin.{side}')

# 可动画的眼睛、腮红、嘴（眼睛/嘴绑到表情骨，随 NLA 一起混融）
for side, sgn in (('L', 1), ('R', -1)):
    add_part(sphere(f'Eye.{side}', (sgn * 0.105, -0.252, 1.010), (0.055, 0.030, 0.072), MAT['eye']), f'Blink.{side}')
    add_part(sphere(f'EyeHi.{side}', (sgn * 0.092, -0.280, 1.038), (0.018, 0.009, 0.024), MAT['eye_hi']), f'Blink.{side}')
    add_part(sphere(f'Blush.{side}', (sgn * 0.175, -0.218, 0.935), (0.045, 0.014, 0.022), MAT['blush']), 'Head')

add_part(sphere('Mouth', (0, -0.252, 0.895), (0.036, 0.015, 0.018), MAT['mouth']), 'Mouth')

# 手臂与腿
for side, sgn in (('L', 1), ('R', -1)):
    add_part(sphere(f'UpperArm.{side}', (sgn * 0.23, 0, 0.62), (0.058, 0.058, 0.095), MAT['dress']), f'UpperArm.{side}')
    add_part(sphere(f'LowerArm.{side}', (sgn * 0.29, 0, 0.49), (0.048, 0.048, 0.085), MAT['skin']), f'LowerArm.{side}')
    add_part(sphere(f'Hand.{side}', (sgn * 0.32, 0, 0.39), (0.052, 0.042, 0.055), MAT['skin']), f'Hand.{side}')
    add_part(sphere(f'UpperLeg.{side}', (sgn * 0.095, 0, 0.34), (0.065, 0.065, 0.115), MAT['skin']), f'UpperLeg.{side}')
    add_part(sphere(f'LowerLeg.{side}', (sgn * 0.10, 0, 0.17), (0.055, 0.055, 0.105), MAT['skin']), f'LowerLeg.{side}')
    add_part(sphere(f'Shoe.{side}', (sgn * 0.10, -0.035, 0.055), (0.07, 0.095, 0.055), MAT['shoe']), f'Foot.{side}')

# ---------- 3. 蒙皮绑定 ----------
for ob, bone in PARTS:
    vg = ob.vertex_groups.new(name=bone)
    vg.add(list(range(len(ob.data.vertices))), 1.0, 'REPLACE')
    mod = ob.modifiers.new('Armature', 'ARMATURE')
    mod.object = arm
    mod.use_deform_preserve_volume = True

# ---------- 4. 关键帧丝滑化工具 ----------
def smooth_all(action):
    """把所有关键帧手柄改成 AUTO_CLAMPED，杜绝过冲和生硬折角"""
    if not action:
        return
    try:
        fcurves = action.fcurves
    except AttributeError:
        return
    for fc in fcurves:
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
    z = 0.06 if closed else 1.0
    key_bone(action, 'Blink.L', frame, scale=(1, 1, z))
    key_bone(action, 'Blink.R', frame, scale=(1, 1, z))

def key_mouth(action, frame, sx=1.0, sz=1.0):
    key_bone(action, 'Mouth', frame, scale=(sx, 1.0, sz))

def reset_pose():
    for b in arm.pose.bones:
        b.rotation_mode = 'XYZ'
        b.rotation_euler = (0, 0, 0)
        b.location = (0, 0, 0)
        b.scale = (1, 1, 1)

def key_baseline(action, frame):
    """给全部骨骼打基准帧，保证 NLA 交叉淡化时每个动作都是完整姿态，不会散架"""
    for name in BONES:
        key_bone(action, name, frame, rot=(0, 0, 0), loc=(0, 0, 0), scale=(1, 1, 1))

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

# --- Action 1: Idle 呼吸 + 眨眼 + 轻微摇摆 ---
a = new_action('01_Idle_呼吸')
for f in (1, 30, 60, 90, 120):
    t = (f - 1) / 120.0 * 2 * math.pi
    key_bone(a, 'Chest', f, scale=(1 + 0.015 * math.sin(t), 1 + 0.015 * math.sin(t), 1 + 0.02 * math.sin(t)))
    key_bone(a, 'Head', f, rot=(2 * math.sin(t), 3 * math.sin(t * 2), 4 * math.sin(t)))
    key_bone(a, 'Hips', f, loc=(0, 0, 0.008 * math.sin(t)))
    key_bone(a, 'Twin.L', f, rot=(0, 0, 6 * math.sin(t * 2 + 0.4)))
    key_bone(a, 'Twin.R', f, rot=(0, 0, -6 * math.sin(t * 2 + 0.4)))
for f in (22, 26, 30, 78, 82, 86):
    key_blink(a, f, f in (26, 82))
key_baseline(a, 120)
smooth_all(a)
ACTIONS.append(a)

# --- Action 2: Talk 口播 (说话 + 点头 + 手势) ---
a = new_action('02_Talk_口播')
for f in range(1, 97, 6):
    phase = (f // 6) % 4
    key_mouth(a, f, sx=1.05 + 0.18 * (phase % 2), sz=(3.0, 0.6, 2.3, 1.0)[phase])
    key_bone(a, 'Head', f, rot=(3 * math.sin(f * 0.12), 4 * math.sin(f * 0.07), 3 * math.sin(f * 0.05)))
    key_bone(a, 'Chest', f, scale=(1 + 0.01 * math.sin(f * 0.2), 1, 1 + 0.015 * math.sin(f * 0.2)))
    key_bone(a, 'UpperArm.R', f, rot=(-12 - 8 * math.sin(f * 0.1), 0, -8))
    key_bone(a, 'LowerArm.R', f, rot=(-25 - 10 * math.sin(f * 0.14), 0, 0))
    key_bone(a, 'UpperArm.L', f, rot=(-8 + 5 * math.sin(f * 0.09), 0, 8))
    key_bone(a, 'Twin.L', f, rot=(6 * math.sin(f * 0.1), 0, 5 * math.sin(f * 0.12)))
    key_bone(a, 'Twin.R', f, rot=(6 * math.sin(f * 0.1 + 0.5), 0, -5 * math.sin(f * 0.12 + 0.5)))
for f in (30, 34, 38, 72, 76, 80):
    key_blink(a, f, f in (34, 76))
key_mouth(a, 97, sx=1.0, sz=1.0)
key_baseline(a, 120)
smooth_all(a)
ACTIONS.append(a)

# --- Action 3: Wave 挥手 ---
a = new_action('03_Wave_挥手')
for f, ang in ((1, 0), (16, -115), (28, -100), (40, -130), (52, -100), (64, -130), (76, -100), (90, -115), (105, 0)):
    key_bone(a, 'UpperArm.R', f, rot=(ang, 0, -18 if ang else 0))
    key_bone(a, 'LowerArm.R', f, rot=(-30 if ang else 0, 0, 0))
    key_bone(a, 'Head', f, rot=(0, 0, -8 if ang else 0))
    key_bone(a, 'Twin.R', f, rot=(0, 0, 12 if ang else 0))
key_mouth(a, 1, sx=1.25, sz=1.8)
key_mouth(a, 105, sx=1.0, sz=1.0)
key_baseline(a, 120)
smooth_all(a)
ACTIONS.append(a)

# --- Action 4: Nod 点头 / Shake 摇头 / Tilt 歪头 / Happy 开心跳 / Bow 鞠躬 ---
a = new_action('04_Nod_点头')
for f, x in ((1, 0), (15, 16), (30, -6), (45, 14), (60, 0)):
    key_bone(a, 'Head', f, rot=(x, 0, 0))
    key_bone(a, 'Twin.L', f, rot=(-x * 0.5, 0, 0))
    key_bone(a, 'Twin.R', f, rot=(-x * 0.5, 0, 0))
key_baseline(a, 120)
smooth_all(a)
ACTIONS.append(a)

a = new_action('05_Shake_摇头')
for f, z in ((1, 0), (15, 16), (30, -16), (45, 12), (60, -8), (75, 0)):
    key_bone(a, 'Head', f, rot=(0, 0, z))
    key_bone(a, 'Twin.L', f, rot=(0, 0, z * 0.6))
    key_bone(a, 'Twin.R', f, rot=(0, 0, z * 0.6))
key_baseline(a, 120)
smooth_all(a)
ACTIONS.append(a)

a = new_action('06_Tilt_歪头')
for f, z in ((1, 0), (20, 22), (55, 22), (80, 0)):
    key_bone(a, 'Head', f, rot=(0, 0, z))
    key_bone(a, 'Twin.L', f, rot=(0, 0, -z * 0.4))
    key_bone(a, 'Twin.R', f, rot=(0, 0, -z * 0.4))
key_baseline(a, 120)
smooth_all(a)
ACTIONS.append(a)

a = new_action('07_Happy_开心跳')
for f in (1, 15, 30, 45, 60, 75):
    hop = (0, 0.14, 0, 0.10, 0, 0)[(f - 1) // 15]
    arm_rot = (0, -70, -20, -70, -20, 0)[(f - 1) // 15]
    key_bone(a, 'Hips', f, loc=(0, 0, hop))
    key_bone(a, 'UpperArm.L', f, rot=(arm_rot, 0, 20 if hop else 0))
    key_bone(a, 'UpperArm.R', f, rot=(arm_rot, 0, -20 if hop else 0))
    key_bone(a, 'LowerLeg.L', f, rot=(-35 if hop else 0, 0, 0))
    key_bone(a, 'LowerLeg.R', f, rot=(-35 if hop else 0, 0, 0))
    key_bone(a, 'Twin.L', f, rot=(-18 if hop else 0, 0, 8 if hop else 0))
    key_bone(a, 'Twin.R', f, rot=(-18 if hop else 0, 0, -8 if hop else 0))
key_mouth(a, 1, sx=1.4, sz=2.8)
key_mouth(a, 75, sx=1.4, sz=2.8)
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

# ---------- 5. NLA 编排：丝滑过渡 + 演示时间轴 ----------
arm.animation_data.action = None
nla = arm.animation_data.nla_tracks

def add_strip(action_name, start, end, blend='REPLACE', influence_start=0.0, influence_end=1.0):
    tr = nla.new()
    tr.name = action_name
    s = tr.strips.new(action_name, start, bpy.data.actions[action_name])
    s.frame_end = end
    s.blend_type = blend
    if blend != 'REPLACE':
        s.extrapolation = 'HOLD_FORWARD'
    return s

# Idle 作为底轨常驻
add_strip('01_Idle_呼吸', 1, 200, 'REPLACE')
# 上叠动作，用 REPLACE 的 blend_in/out 实现丝滑交叉淡化
s_talk = add_strip('02_Talk_口播', 42, 86, 'REPLACE')
s_talk.blend_in = 8
s_talk.blend_out = 8
s_wave = add_strip('03_Wave_挥手', 86, 120, 'REPLACE')
s_wave.blend_in = 8
s_wave.blend_out = 8
s_happy = add_strip('07_Happy_开心跳', 120, 165, 'REPLACE')
s_happy.blend_in = 8
s_happy.blend_out = 8
add_strip('01_Idle_呼吸', 165, 200, 'REPLACE')

# ---------- 6. 丝滑贝塞尔运动路径 ----------
curve_data = bpy.data.curves.new('MotionPath', 'CURVE')
curve_data.dimensions = '3D'
curve_data.use_path = True
curve_data.path_duration = 120
sp = curve_data.splines.new('BEZIER')
sp.bezier_points.add(2)
pts = [(-1.9, 0.55, 0.0), (0.0, 0.0, 0.0), (1.9, 0.55, 0.0)]
for bp, co in zip(sp.bezier_points, pts):
    bp.co = co
    bp.handle_left_type = 'AUTO'
    bp.handle_right_type = 'AUTO'
path = bpy.data.objects.new('MotionPath', curve_data)
scene.collection.objects.link(path)
path.hide_render = True
path.hide_viewport = False

cons = arm.constraints.new('FOLLOW_PATH')
cons.target = path
cons.use_curve_follow = False
cons.use_fixed_location = False
# 丝滑路径：eval_time 独立于角色 NLA，左侧滑入 -> 中位停驻表演 -> 右侧滑出
for f, v in ((1, 0.0), (10, 0.0), (48, 60.0), (86, 60.0), (120, 120.0)):
    curve_data.eval_time = v
    curve_data.keyframe_insert('eval_time', frame=f)
act_path = curve_data.animation_data.action
smooth_all(act_path)

# ---------- 7. 背景板 + 灯光 + 相机 ----------
bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 1.2, 0))
bg = bpy.context.object
bg.name = 'Backdrop'
bg.rotation_euler = (math.radians(90), 0, 0)
bg.data.materials.append(MAT['bg'])

bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, -0.01))
floor = bpy.context.object
floor.name = 'Floor'
floor.data.materials.append(make_mat('Floor', (0.20, 0.22, 0.30), 0.9))

def area_light(name, loc, rot, energy, size, color):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = energy
    ld.size = size
    ld.color = color
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = tuple(math.radians(v) for v in rot)
    return lo

area_light('Key',  (-1.6, -2.2, 2.4), (55, 0, -35), 320, 2.0, (1.0, 0.95, 0.90))
area_light('Fill', (1.8, -1.5, 1.6),  (65, 0, 45),  150, 2.2, (0.80, 0.88, 1.0))
area_light('Rim',  (0.2, 1.6, 2.0),   (-55, 0, 0),  220, 1.6, (0.95, 0.80, 1.0))

cam_data = bpy.data.cameras.new('Cam')
cam = bpy.data.objects.new('Cam', cam_data)
scene.collection.objects.link(cam)
cam.location = (0, -3.6, 0.95)
cam.rotation_euler = (math.radians(84), 0, 0)
cam_data.lens = 50
scene.camera = cam

# ---------- 8. 保存与渲染预览 ----------
blend_path = OUT_DIR + r"\chibi_rig.blend"
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
print('SAVED:', blend_path)
print('BONES:', len(arm_data.bones), 'PARTS:', len(PARTS), 'ACTIONS:', len(ACTIONS))

# 渲染 1~120 帧 PNG 序列
frame_dir = OUT_DIR + r"\preview_frames"
import os
os.makedirs(frame_dir, exist_ok=True)
scene.frame_start = 1
scene.frame_end = 120
scene.render.filepath = frame_dir + r"\f_"
bpy.ops.render.render(animation=True)
print('RENDER_DONE')
