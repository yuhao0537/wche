# -*- coding: utf-8 -*-
"""《报菜名》· 赛博相声园子 —— 场景 / 双角色 / 表演 / 相机 / 渲染
运行: blender.exe --background --python crosstalk_build_blender.py
      SKIP_RENDER=1 只出快拍验证（skit2/snap/*.png）
"""
import bpy
import math
import os
import sys
import json
from mathutils import Vector, Matrix, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
ROOTDIR = os.path.dirname(HERE)
sys.path.insert(0, ROOTDIR)
import clip_library as lib

TL = json.load(open(os.path.join(HERE, "timeline.json"), encoding="utf-8"))
LIPS_PATH = os.path.join(HERE, "lipsync.json")
LIPS = json.load(open(LIPS_PATH, encoding="utf-8")) if os.path.exists(LIPS_PATH) else None
FPS = TL["fps"]
DUR = float(TL["duration"])
NFRAMES = int(TL["frames"])
SNAP_ONLY = os.environ.get("SKIP_RENDER", "0") == "1"

bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOTDIR, "walk_world.blend"))
scene = bpy.context.scene
if bpy.context.object and bpy.context.object.mode != 'OBJECT':
    bpy.ops.object.mode_set(mode='OBJECT')

orig_root = bpy.data.objects['RigRoot']
orig_arm = bpy.data.objects['RigifySkeleton']
cam = bpy.data.objects['Cam']


# ============================================================
# 材质 / 建模工具
# ============================================================
def make_mat(name, color, rough=0.5, metal=0.0, emit=None, emit_strength=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (*color, 1.0)
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    if emit is not None:
        bsdf.inputs['Emission'].default_value = (*emit, 1.0)
        bsdf.inputs['Emission Strength'].default_value = emit_strength
    return mat


def add_box(name, loc, dims, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = dims
    ob.data.materials.append(mat)
    return ob


def add_cyl(name, loc, r, d, mat, rot=(0, 0, 0), verts=28):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d, vertices=verts, location=loc, rotation=rot)
    ob = bpy.context.active_object
    ob.name = name
    ob.data.materials.append(mat)
    return ob


def add_sphere(name, loc, scale, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, segments=20, ring_count=12, location=loc)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = scale
    ob.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return ob


FONT_PATH = r"C:\Windows\Fonts\simhei.ttf"
_font = None


def get_font():
    global _font
    if _font is None:
        _font = bpy.data.fonts.load(FONT_PATH, check_existing=True)
    return _font


def add_text(name, body, loc, size, mat, extrude=0.0, spacing=1.0, line_spacing=1.0):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    cu.font = get_font()
    cu.size = size
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    cu.extrude = extrude
    cu.space_character = spacing
    cu.space_line = line_spacing
    ob = bpy.data.objects.new(name, cu)
    scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (math.radians(90), 0, 0)
    ob.data.materials.append(mat)
    return ob


def add_point(name, loc, color, energy, radius=0.25):
    ld = bpy.data.lights.new(name, 'POINT')
    ld.color = color
    ld.energy = energy
    ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(ob)
    ob.location = loc
    return ob


def add_spot(name, loc, target, color, energy, angle_deg=58, blend=0.35, radius=0.3):
    ld = bpy.data.lights.new(name, 'SPOT')
    ld.color = color
    ld.energy = energy
    ld.spot_size = math.radians(angle_deg)
    ld.spot_blend = blend
    ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(ob)
    ob.location = loc
    d = Vector(target) - Vector(loc)
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return ob


# ============================================================
# 赛博相声园子
# ============================================================
# 隐藏前排挡镜头的霓虹柱（只留后排做远景）
for ob in list(bpy.data.objects):
    nm = ob.name
    for pref in ('Pillar', 'PillarCap', 'PillarBase', 'PillarLight'):
        if nm.startswith(pref):
            if nm in ('Pillar_1', 'PillarCap_1', 'PillarBase_1', 'PillarLight_1',
                      'Pillar_3', 'PillarCap_3', 'PillarBase_3', 'PillarLight_3',
                      'Pillar_4', 'PillarCap_4', 'PillarBase_4', 'PillarLight_4'):
                ob.hide_render = True
            break

for nm, e in (('Key', 110.0), ('Fill', 45.0), ('Rim', 150.0), ('Soul', 25.0)):
    lo = bpy.data.objects.get(nm)
    if lo is not None:
        lo.data.energy = e

mat_curtain = make_mat('CurtainRed', (0.26, 0.015, 0.028), rough=0.82)
mat_curtain_d = make_mat('CurtainDark', (0.16, 0.010, 0.020), rough=0.85)
mat_valance = make_mat('Valance', (0.20, 0.012, 0.022), rough=0.8)
mat_gold = make_mat('Gold', (0.62, 0.42, 0.10), rough=0.30, metal=0.85)
mat_gold_emit = make_mat('GoldGlow', (0.35, 0.22, 0.06), rough=0.35, metal=0.4, emit=(1.0, 0.68, 0.22), emit_strength=1.2)
mat_wood = make_mat('Wood', (0.085, 0.028, 0.018), rough=0.42)
mat_wood_l = make_mat('WoodLight', (0.26, 0.12, 0.05), rough=0.45)
mat_lacquer = make_mat('Lacquer', (0.012, 0.010, 0.012), rough=0.22)
mat_carpet = make_mat('Carpet', (0.20, 0.012, 0.020), rough=0.9)
mat_cloth = make_mat('TableCloth', (0.36, 0.020, 0.030), rough=0.72)
mat_paper = make_mat('Paper', (0.82, 0.82, 0.78), rough=0.6)
mat_cup = make_mat('Cup', (0.80, 0.78, 0.70), rough=0.3)
mat_plaque_txt = make_mat('PlaqueText', (0.4, 0.25, 0.06), emit=(1.0, 0.62, 0.18), emit_strength=4.2)
mat_neon_cyan = make_mat('NeonCyan', (0.05, 0.2, 0.25), emit=(0.20, 0.88, 1.0), emit_strength=3.6)
mat_neon_pink = make_mat('NeonPink', (0.3, 0.05, 0.2), emit=(1.0, 0.22, 0.65), emit_strength=3.6)
mat_lantern = make_mat('Lantern', (0.40, 0.03, 0.02), emit=(1.0, 0.17, 0.07), emit_strength=2.6)
mat_tie = make_mat('TieCyan', (0.05, 0.25, 0.3), emit=(0.10, 0.85, 1.0), emit_strength=0.9)
mat_bow = make_mat('BowAmber', (0.45, 0.26, 0.05), emit=(1.0, 0.60, 0.18), emit_strength=0.9)
mat_seal = make_mat('SealRed', (0.45, 0.02, 0.02), rough=0.5, emit=(1.0, 0.08, 0.05), emit_strength=0.55)

# 舞台红毯 + 金边
add_cyl('CarpetRim', (0.0, 0.15, 0.002), 1.78, 0.012, mat_gold, verts=64)
add_cyl('Carpet', (0.0, 0.15, 0.012), 1.68, 0.014, mat_carpet, verts=64)

# 大幕：竖向褶皱（27 根半嵌入的圆柱）+ 顶部帷幔 + 金穗
n_pleats = 27
for i in range(n_pleats):
    x = -2.60 + i * 0.20
    mat = mat_curtain if i % 2 == 0 else mat_curtain_d
    add_cyl(f'CurtainPleat_{i}', (x, 2.54 + (0.03 if i % 2 else 0.0), 1.37), 0.115, 2.74, mat, verts=20)
add_box('Valance', (0.0, 2.42, 2.50), (5.40, 0.22, 0.40), mat_valance)
add_box('ValanceFringe', (0.0, 2.305, 2.30), (5.40, 0.025, 0.055), mat_gold)

# 匾额「相声」
add_box('Plaque', (0.0, 2.30, 2.35), (1.62, 0.08, 0.48), mat_lacquer)
add_box('PlaqueTop', (0.0, 2.295, 2.59), (1.70, 0.09, 0.035), mat_gold)
add_box('PlaqueBot', (0.0, 2.295, 2.11), (1.70, 0.09, 0.035), mat_gold)
for sx in (-0.83, 0.83):
    add_box(f'PlaqueSide{sx}', (sx, 2.295, 2.35), (0.035, 0.09, 0.48), mat_gold)
add_text('PlaqueText', '相声', (0.0, 2.245, 2.36), 0.36, mat_plaque_txt, extrude=0.012, spacing=1.25)

# 两侧竖排霓虹对联
add_text('CoupletL', '说\n学\n逗\n唱', (-2.02, 2.365, 1.52), 0.24, mat_neon_cyan, extrude=0.008, line_spacing=1.08)
add_text('CoupletR', '笑\n口\n常\n开', (2.02, 2.365, 1.52), 0.24, mat_neon_pink, extrude=0.008, line_spacing=1.08)

# 红灯笼两盏
for sx in (-1.50, 1.50):
    add_sphere(f'Lantern{sx}', (sx, 2.08, 2.14), (0.155, 0.155, 0.175), mat_lantern)
    add_cyl(f'LanternCapT{sx}', (sx, 2.08, 2.325), 0.062, 0.035, mat_gold, verts=20)
    add_cyl(f'LanternCapB{sx}', (sx, 2.08, 1.955), 0.062, 0.035, mat_gold, verts=20)
    add_cyl(f'LanternString{sx}', (sx, 2.08, 2.55), 0.006, 0.42, mat_lacquer, verts=8)
    add_cyl(f'LanternTassel{sx}', (sx, 2.08, 1.88), 0.014, 0.12, mat_gold, verts=8)

# 相声桌（中间偏前）：桌布 + 桌围子「说学逗唱」+ 折扇/醒木/手绢/茶杯
TY = -0.30
add_box('TableTop', (0.0, TY, 0.52), (0.74, 0.44, 0.05), mat_wood)
for lx in (-0.31, 0.31):
    for ly in (TY - 0.16, TY + 0.16):
        add_box(f'TableLeg{lx}_{ly}', (lx, ly, 0.25), (0.048, 0.048, 0.50), mat_lacquer)
add_box('TableClothFront', (0.0, TY - 0.225, 0.275), (0.76, 0.028, 0.50), mat_cloth)
add_box('TableClothTop', (0.0, TY, 0.547), (0.76, 0.46, 0.008), mat_cloth)
add_box('ClothTrimTop', (0.0, TY - 0.243, 0.515), (0.78, 0.02, 0.025), mat_gold)
add_box('ClothTrimBot', (0.0, TY - 0.243, 0.045), (0.78, 0.022, 0.05), mat_gold)
add_text('ClothText', '说学逗唱', (0.0, TY - 0.262, 0.30), 0.135, mat_gold_emit, extrude=0.006, spacing=1.45)

# 桌上道具
add_box('Fan', (-0.19, TY - 0.03, 0.566), (0.30, 0.030, 0.024), mat_wood_l, rot=(0, 0.06, -0.30))
add_sphere('FanRivet', (-0.325, TY - 0.085, 0.568), (0.018, 0.018, 0.018), mat_gold)
add_box('Gavel', (0.20, TY + 0.02, 0.572), (0.085, 0.055, 0.042), mat_lacquer)
add_box('Handkerchief', (0.02, TY - 0.10, 0.562), (0.115, 0.085, 0.014), mat_paper, rot=(0, 0, 0.2))
add_cyl('TeaCup', (0.29, TY - 0.12, 0.585), 0.034, 0.062, mat_cup, verts=20)
add_cyl('TeaCup2', (-0.30, TY + 0.13, 0.585), 0.034, 0.062, mat_cup, verts=20)

# 舞台灯：暖色主光 + 冷青侧逆 + 幕布红洗 + 霓虹辉光
add_spot('SpotWarm', (-1.9, -3.6, 3.45), (0.0, 0.1, 0.62), (1.0, 0.80, 0.55), 900.0, 54, 0.4, 0.35)
add_spot('SpotCool', (1.9, -3.6, 3.45), (0.0, 0.1, 0.62), (0.55, 0.82, 1.0), 520.0, 54, 0.4, 0.35)
add_point('CurtainWash', (0.0, 1.85, 2.05), (1.0, 0.30, 0.20), 46.0, 0.6)
add_point('CurtainWashL', (-1.6, 1.75, 1.45), (1.0, 0.26, 0.16), 26.0, 0.5)
add_point('CurtainWashR', (1.6, 1.75, 1.45), (1.0, 0.26, 0.16), 26.0, 0.5)
add_point('PlaqueGlow', (0.0, 1.85, 2.30), (1.0, 0.60, 0.22), 24.0, 0.35)
add_point('CoupletGlowL', (-2.0, 1.85, 1.50), (0.25, 0.85, 1.0), 18.0, 0.35)
add_point('CoupletGlowR', (2.0, 1.85, 1.50), (1.0, 0.25, 0.65), 18.0, 0.35)
add_point('LanternGlowL', (-1.5, 1.86, 2.1), (1.0, 0.30, 0.12), 20.0, 0.3)
add_point('LanternGlowR', (1.5, 1.86, 2.1), (1.0, 0.30, 0.12), 20.0, 0.3)


# ============================================================
# 角色：复制 + 骨架重置
# ============================================================
def reset_rig_pose(rig):
    for pb in rig.pose.bones:
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
        pb.scale = (1, 1, 1)
    for side, deg in (('L', 90.0), ('R', -90.0)):
        pb = rig.pose.bones[f'thigh_ik.{side}']
        pb.rotation_mode = 'XYZ'
        pb.rotation_euler = (0, math.radians(deg), 0)
    for side in ('L', 'R'):
        rp = rig.pose.bones.get(f'upper_arm_parent.{side}')
        if rp is not None:
            rp['IK_FK'] = 0.0


def clear_anim(ob):
    ob.animation_data_clear()
    ob.animation_data_create()


def clone_character(root, arm, tag):
    root2 = root.copy()
    root2.name = tag + '_Root'
    scene.collection.objects.link(root2)
    root2.animation_data_clear()
    root2.animation_data_create()
    for c in list(root2.constraints):
        root2.constraints.remove(c)
    arm2 = arm.copy()
    arm2.data = arm.data.copy()
    arm2.name = tag + '_Rig'
    arm2.parent = root2
    arm2.matrix_parent_inverse = arm.matrix_parent_inverse.copy()
    scene.collection.objects.link(arm2)
    arm2.animation_data_clear()
    arm2.animation_data_create()
    for ob in [o for o in bpy.data.objects if o.parent == root and o.type == 'MESH']:
        nb = ob.copy()
        nb.data = ob.data.copy()
        nb.name = tag + '_' + ob.name
        nb.parent = root2
        nb.matrix_parent_inverse = ob.matrix_parent_inverse.copy()
        scene.collection.objects.link(nb)
        for m in nb.modifiers:
            if m.type == 'ARMATURE':
                m.object = arm2
    return root2, arm2


for ob in (orig_root, orig_arm):
    clear_anim(ob)
for c in list(orig_root.constraints):
    orig_root.constraints.remove(c)
reset_rig_pose(orig_arm)
rootA, armA = orig_root, orig_arm
rootB, armB = clone_character(orig_root, orig_arm, 'B')
reset_rig_pose(armA)
reset_rig_pose(armB)
armA.location = (0, 0, 0)
armB.location = (0, 0, 0)
bpy.context.view_layer.update()


def attach_to_bone(ob, arm, bone_name, world_loc):
    sc = ob.scale.copy()
    ob.parent = arm
    ob.parent_type = 'BONE'
    ob.parent_bone = bone_name
    ob.matrix_world = Matrix.Translation(Vector(world_loc)) @ Matrix.Diagonal((sc.x, sc.y, sc.z, 1.0))


# 大骨：青色领带；二骨：琥珀色蝴蝶结
tie = add_box('Tie_A', (0, 0, 0), (0.07, 0.022, 0.21), mat_tie)
knot = add_box('TieKnot_A', (0, 0, 0), (0.05, 0.028, 0.05), mat_tie)
attach_to_bone(tie, armA, 'DEF-spine.003', (0.0, -0.172, 0.655))
attach_to_bone(knot, armA, 'DEF-spine.003', (0.0, -0.175, 0.768))
bowL = add_sphere('BowL_B', (0, 0, 0), (0.085, 0.035, 0.060), mat_bow)
bowR = add_sphere('BowR_B', (0, 0, 0), (0.085, 0.035, 0.060), mat_bow)
bowC = add_sphere('BowC_B', (0, 0, 0), (0.042, 0.040, 0.042), mat_bow)
attach_to_bone(bowL, armB, 'DEF-spine.006', (0.085, 0.0, 1.215))
attach_to_bone(bowR, armB, 'DEF-spine.006', (-0.085, 0.0, 1.215))
attach_to_bone(bowC, armB, 'DEF-spine.006', (0.0, -0.01, 1.205))

CAST = TL["cast"]
for key, root, arm in (('A', rootA, armA), ('B', rootB, armB)):
    base = CAST[key]["base"]
    yaw = math.radians(CAST[key]["yaw"])
    root.location = (base[0], base[1], 0.0)
    root.rotation_euler = (0.0, 0.0, yaw)


# ============================================================
# 姿态 / 口型 / 表演
# ============================================================
SPINE = ('spine_fk', 'spine_fk.001', 'spine_fk.002', 'spine_fk.003')


def set_fk(pb, rot, frame):
    rest = pb.bone.matrix_local.to_quaternion()
    ax, ay, az = (math.radians(v) for v in rot)
    q = Quaternion((1, 0, 0), ax) @ Quaternion((0, 1, 0), ay) @ Quaternion((0, 0, 1), az)
    pb.rotation_mode = 'QUATERNION'
    pb.rotation_quaternion = rest.inverted() @ q @ rest
    pb.keyframe_insert('rotation_quaternion', frame=frame, group=pb.name)


def apply_pose(f, rig, root, base, yaw, P):
    rloc_l = Vector(P['rloc'])
    rx = math.radians(P['rx'])
    Rz = Matrix.Rotation(yaw, 4, 'Z')
    root.location = Vector((base[0], base[1], 0.0)) + Rz @ rloc_l
    root.rotation_euler = (rx, 0.0, yaw)
    root.keyframe_insert('location', frame=f)
    root.keyframe_insert('rotation_euler', frame=f)
    inv = (Matrix.Translation(rloc_l) @ Matrix.Rotation(rx, 4, 'X')).inverted()
    for cname in ('hips', 'chest'):
        pb = rig.pose.bones[cname]
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = (1, 0, 0, 0)
        rest_q = pb.bone.matrix_local.to_quaternion()
        pb.location = rest_q.inverted() @ Vector(P['hips'])
        pb.keyframe_insert('location', frame=f, group=cname)
        pb.keyframe_insert('rotation_quaternion', frame=f, group=cname)
    set_fk(rig.pose.bones['torso'], P.get('torso', [0, 0, 0]), f)
    for i, name in enumerate(SPINE):
        set_fk(rig.pose.bones[name], P['spine'][i], f)
    set_fk(rig.pose.bones['neck'], P['neck'], f)
    set_fk(rig.pose.bones['head'], P['head'], f)
    for name, key, rkey in (('hand_ik.L', 'handL', 'hrotL'), ('hand_ik.R', 'handR', 'hrotR'),
                            ('foot_ik.L', 'footL', None), ('foot_ik.R', 'footR', None)):
        pb = rig.pose.bones[name]
        tgt = inv @ Vector(P[key])
        pb.location = tgt - pb.bone.head_local
        pb.keyframe_insert('location', frame=f, group=name)
        if rkey:
            set_fk(pb, P[rkey], f)


def apply_face(f, rig, jaw, blink):
    mp = rig.pose.bones.get('CTRL_Mouth')
    if mp is not None:
        mp.rotation_mode = 'QUATERNION'
        mp.rotation_quaternion = (1, 0, 0, 0)
        mp.location = (0.0, -0.062 * jaw, 0.0)
        mp.keyframe_insert('location', frame=f)
    sy = max(0.07, 1.0 - 0.93 * blink)
    for bn in ('CTRL_Blink.L', 'CTRL_Blink.R'):
        bp = rig.pose.bones.get(bn)
        if bp is not None:
            bp.scale = (1.0, sy, 1.0)
            bp.keyframe_insert('scale', frame=f)


def clip_dur(name):
    return lib.CLIP_SPECS[name][1] / 30.0


def char_pose(ch, t):
    clips = ch["clips"]
    for c in clips:
        d = clip_dur(c["clip"])
        if c["start"] <= t < c["start"] + d - 1e-9:
            u = (t - c["start"]) / d
            return lib.CLIP_SPECS[c["clip"]][0](u)
    a, b = 0.0, DUR
    for c in clips:
        e = c["start"] + clip_dur(c["clip"])
        if e <= t:
            a = max(a, e)
        if c["start"] >= t:
            b = min(b, c["start"])
    if b - a < 1e-4:
        return lib.cp(lib.P0)
    p = (t - a) / (b - a)
    cycles = max(1, int(round((b - a) / 1.3333)))
    return lib.P_rest((p * cycles) % 1.0)


def cam_state(t):
    shots = TL["shots"]
    sh = shots[-1]
    for s in shots:
        if s["start"] <= t < s["end"]:
            sh = s
            break
    p = (t - sh["start"]) / max(1e-6, (sh["end"] - sh["start"]))
    c0, c1 = Vector(sh["cam0"]), Vector(sh["cam1"])
    t0, t1 = Vector(sh["tgt0"]), Vector(sh["tgt1"])
    loc = c0.lerp(c1, p)
    tgt = t0.lerp(t1, p)
    lens = sh["lens0"] + (sh["lens1"] - sh["lens0"]) * p
    rot = (tgt - loc).to_track_quat('-Z', 'Y').to_euler()
    return loc, rot, lens


for f in range(1, NFRAMES + 1):
    t = (f - 1) / FPS
    for key, root, arm in (('A', rootA, armA), ('B', rootB, armB)):
        ch = CAST[key]
        P = char_pose(ch, t)
        apply_pose(f, arm, root, ch["base"], math.radians(ch["yaw"]), P)
        if LIPS is not None:
            apply_face(f, arm, LIPS["jaw"][key][f - 1], LIPS["blink"][key][f - 1])
    loc, rot, lens = cam_state(t)
    cam.location = loc
    cam.rotation_euler = rot
    cam.data.lens = lens
    cam.keyframe_insert('location', frame=f)
    cam.keyframe_insert('rotation_euler', frame=f)
    cam.data.keyframe_insert('lens', frame=f)


def linearize(ob_or_data):
    ad = getattr(ob_or_data, 'animation_data', None)
    if ad and ad.action:
        for fc in ad.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'


for ob in (rootA, armA, rootB, armB, cam, cam.data):
    linearize(ob)

scene.render.fps = FPS
scene.frame_start = 1
scene.frame_end = NFRAMES
scene.render.resolution_x = 720
scene.render.resolution_y = 406
scene.render.resolution_percentage = 100
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 8
try:
    scene.eevee.use_bloom = True
    scene.eevee.bloom_threshold = 0.95
    scene.eevee.bloom_intensity = 0.06
    scene.eevee.bloom_radius = 4.5
except Exception as e:
    print('BLOOM_SKIP', e)
cam.data.clip_start = 0.1
cam.data.clip_end = 200.0

blend_out = os.path.join(HERE, "crosstalk_stage.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend_out)
print('SAVED', blend_out)

if SNAP_ONLY:
    snap_dir = os.path.join(HERE, "snap")
    os.makedirs(snap_dir, exist_ok=True)
    snaps = [1.4, 4.7, 6.9, 10.3, 13.3, 18.6, 24.0, 29.3, 32.0, 36.5, 41.0, 44.3, 48.2, 52.0]
    for s in snaps:
        fr = int(round(s * FPS)) + 1
        scene.frame_set(fr)
        scene.render.filepath = os.path.join(snap_dir, f"snap_{s:04.1f}.png")
        bpy.ops.render.render(write_still=True)
        if LIPS is not None:
            i = fr - 1
            print(f"SNAP {s} frame {fr} jawA={LIPS['jaw']['A'][i]:.2f} jawB={LIPS['jaw']['B'][i]:.2f} blinkA={LIPS['blink']['A'][i]:.2f} blinkB={LIPS['blink']['B'][i]:.2f}")
        else:
            print('SNAP', s, 'frame', fr)
    print('SNAP_DONE')
else:
    frame_dir = os.path.join(HERE, "frames")
    os.makedirs(frame_dir, exist_ok=True)
    scene.render.filepath = os.path.join(frame_dir, "f_")
    bpy.ops.render.render(animation=True)
    print('RENDER_DONE')
