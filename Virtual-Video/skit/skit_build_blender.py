# -*- coding: utf-8 -*-
"""③ 场景 / 多角色 / 表演 / 相机 —— 生成「深夜加班的两具骷髅」Blender 工程并渲染
运行: blender.exe --background --python skit_build_blender.py
      SKIP_RENDER=1 只出快拍验证（skit/snap/*.png），不整段渲染
输入: skit/timeline.json（导演时间轴）
输出: skit/night_office.blend, skit/frames/f_%04d.png（或 skit/snap/*.png）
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
# 材质 & 建模小工具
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


def add_text(name, body, loc, size, mat, extrude=0.0):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    cu.font = get_font()
    cu.size = size
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    cu.extrude = extrude
    ob = bpy.data.objects.new(name, cu)
    scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (math.radians(90), 0, 0)     # 面向 -Y（镜头方向）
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


# ============================================================
# 场景：深夜赛博办公室
# ============================================================
# 只留后排霓虹柱做背景，挡镜头的前排柱隐藏（index 1,3,4）
for ob in list(bpy.data.objects):
    nm = ob.name
    for pref in ('Pillar', 'PillarCap', 'PillarBase', 'PillarLight'):
        if nm.startswith(pref):
            if nm in ('Pillar_1', 'PillarCap_1', 'PillarBase_1', 'PillarLight_1',
                      'Pillar_3', 'PillarCap_3', 'PillarBase_3', 'PillarLight_3',
                      'Pillar_4', 'PillarCap_4', 'PillarBase_4', 'PillarLight_4'):
                ob.hide_render = True
            break

# 现有灯稍压暗，突出深夜氛围
for nm, e in (('Key', 150.0), ('Fill', 70.0), ('Rim', 190.0), ('Soul', 30.0)):
    lo = bpy.data.objects.get(nm)
    if lo is not None:
        lo.data.energy = e

mat_wall = make_mat('Wall', (0.018, 0.022, 0.040), rough=0.75)
mat_desk = make_mat('DeskTop', (0.045, 0.050, 0.065), rough=0.35, metal=0.25)
mat_metal = make_mat('DeskMetal', (0.030, 0.034, 0.045), rough=0.30, metal=0.6)
mat_black = make_mat('MonFrame', (0.010, 0.010, 0.014), rough=0.3)
mat_screen = make_mat('Screen', (0.02, 0.05, 0.10), rough=0.2, emit=(0.10, 0.42, 0.85), emit_strength=2.2)
mat_code_a = make_mat('CodeCyan', (0.1, 0.3, 0.4), emit=(0.45, 0.9, 1.0), emit_strength=2.2)
mat_code_b = make_mat('CodeAmber', (0.3, 0.2, 0.1), emit=(1.0, 0.65, 0.25), emit_strength=2.2)
mat_mug = make_mat('Mug', (0.75, 0.72, 0.66), rough=0.35)
mat_paper = make_mat('Paper', (0.82, 0.82, 0.78), rough=0.6)
mat_keyb = make_mat('Keyboard', (0.03, 0.032, 0.04), rough=0.5)
mat_cyan_neon = make_mat('NeonCyan', (0.05, 0.2, 0.25), emit=(0.25, 0.9, 1.0), emit_strength=4.0)
mat_pink_neon = make_mat('NeonPink', (0.3, 0.05, 0.2), emit=(1.0, 0.22, 0.72), emit_strength=4.0)
mat_tie = make_mat('TieCyan', (0.05, 0.25, 0.3), emit=(0.1, 0.85, 1.0), emit_strength=0.9)
mat_bow = make_mat('BowPink', (0.4, 0.08, 0.28), emit=(1.0, 0.25, 0.75), emit_strength=0.9)

# 背景墙（挡住中间天际线，两侧仍露出城市霓虹）
add_box('OfficeWall', (0.0, 2.78, 1.28), (4.5, 0.10, 2.56), mat_wall)
add_box('WallTrim', (0.0, 2.715, 0.05), (4.5, 0.03, 0.025), mat_cyan_neon)
for sx in (-2.22, 2.22):
    add_box(f'WallStrip{sx}', (sx, 2.715, 1.3), (0.035, 0.03, 2.45), mat_cyan_neon)
# 墙面装饰横条（暗）
for zz in (0.85, 1.55):
    add_box(f'WallSeam{zz}', (0.0, 2.72, zz), (4.4, 0.01, 0.012), mat_metal)

# 桌上工位：左右各一套
for side, sx in (('A', -0.98), ('B', 0.98)):
    y = 1.20
    add_box(f'Desk_{side}', (sx, y, 0.42), (0.98, 0.52, 0.05), mat_desk)
    for lx in (-0.42, 0.42):
        add_box(f'DeskLeg_{side}_{lx}', (sx + lx, y, 0.21), (0.05, 0.46, 0.40), mat_metal)
    add_box(f'DeskDrawer_{side}', (sx + 0.28, y, 0.30), (0.30, 0.44, 0.16), mat_metal)
    # 显示器（面向镜头 -Y）
    add_box(f'MonFrame_{side}', (sx, y + 0.12, 0.76), (0.64, 0.05, 0.42), mat_black)
    add_box(f'MonScreen_{side}', (sx, y + 0.092, 0.76), (0.58, 0.012, 0.35), mat_screen)
    # 屏幕上的代码条
    bars = [(0.34, 0.865, 0), (0.42, 0.82, 1), (0.26, 0.775, 0), (0.38, 0.73, 1), (0.30, 0.685, 0), (0.18, 0.64, 0)]
    for i, (ln, bz, kind) in enumerate(bars):
        add_box(f'Code_{side}_{i}', (sx - 0.24 + ln / 2, y + 0.083, bz), (ln, 0.004, 0.017),
                mat_code_a if kind == 0 else mat_code_b)
    # 支架
    add_box(f'MonNeck_{side}', (sx, y + 0.18, 0.53), (0.05, 0.045, 0.15), mat_black)
    add_box(f'MonBase_{side}', (sx, y + 0.16, 0.455), (0.24, 0.15, 0.018), mat_black)
    # 键盘 & 纸张 & 马克杯
    add_box(f'Keyb_{side}', (sx - 0.06, y - 0.16, 0.458), (0.36, 0.13, 0.018), mat_keyb)
    ob = add_box(f'Paper_{side}', (sx - 0.34, y - 0.10, 0.455), (0.17, 0.23, 0.010), mat_paper, rot=(0, 0, 0.12))
    add_box(f'Paper2_{side}', (sx - 0.35, y - 0.09, 0.468), (0.17, 0.23, 0.010), mat_paper, rot=(0, 0, -0.08))
    add_cyl(f'Mug_{side}', (sx + 0.39, y - 0.14, 0.492), 0.046, 0.095, mat_mug)
    # 暖色台灯氛围光
    add_point(f'WarmDesk_{side}', (sx, y - 0.12, 0.92), (1.0, 0.62, 0.30), 26.0, 0.3)

# 墙面：时钟（03:00）与「加班中」霓虹字
add_text('ClockText', '03:00', (-1.08, 2.70, 2.10), 0.40, mat_cyan_neon, extrude=0.01)
add_box('ClockBar', (-1.08, 2.70, 1.86), (0.86, 0.02, 0.022), mat_cyan_neon)
add_text('SignText', '加班中', (1.08, 2.70, 2.08), 0.38, mat_pink_neon, extrude=0.012)
add_box('SignBar', (1.08, 2.70, 1.86), (1.24, 0.02, 0.022), mat_pink_neon)
add_point('ClockGlow', (-1.08, 2.30, 2.05), (0.25, 0.85, 1.0), 22.0, 0.35)
add_point('SignGlow', (1.08, 2.30, 2.05), (1.0, 0.25, 0.78), 22.0, 0.35)


# ============================================================
# 角色：复制一份骨架 + 154 块骨头网格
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

    meshes = []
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
        meshes.append(nb)
    return root2, arm2, meshes


# 清理原角色动画/约束
for ob in (orig_root, orig_arm):
    clear_anim(ob)
for c in list(orig_root.constraints):
    orig_root.constraints.remove(c)
reset_rig_pose(orig_arm)
rootA, armA = orig_root, orig_arm
rootB, armB, meshesB = clone_character(orig_root, orig_arm, 'B')
reset_rig_pose(armA)
reset_rig_pose(armB)

# 角色小配饰：老骨=青色领带，小骨=粉色蝴蝶结（挂到 DEF 骨上跟着动）
armA.location = (0, 0, 0)
armB.location = (0, 0, 0)
bpy.context.view_layer.update()


def attach_to_bone(ob, arm, bone_name, world_loc):
    sc = ob.scale.copy()
    ob.parent = arm
    ob.parent_type = 'BONE'
    ob.parent_bone = bone_name
    ob.matrix_world = Matrix.Translation(Vector(world_loc)) @ Matrix.Diagonal((sc.x, sc.y, sc.z, 1.0))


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

# 舞台位置
CAST = TL["cast"]
for key, root, arm in (('A', rootA, armA), ('B', rootB, armB)):
    base = CAST[key]["base"]
    yaw = math.radians(CAST[key]["yaw"])
    root.location = (base[0], base[1], 0.0)
    root.rotation_euler = (0.0, 0.0, yaw)
    root["base"] = (base[0], base[1], 0.0)
    root["yaw"] = yaw


# ============================================================
# 姿态应用（按角色 base / yaw 把 root 整体搬过去；IK 目标仍在角色局部帧求解）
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
    """口型 + 眨眼：CTRL_Mouth 沿骨骼 -Y 下拉 0~0.062m；CTRL_Blink 沿骨骼 Y 压扁眼窝幽光"""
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
    # 空档：用待机呼吸补满，首尾恰好是 P0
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


# ============================================================
# 逐帧表演 + 相机
# ============================================================
def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def cam_state(t):
    shots = TL["shots"]
    sh = shots[-1]
    for s in shots:
        if s["start"] <= t < s["end"]:
            sh = s
            break
    p = (t - sh["start"]) / max(1e-6, (sh["end"] - sh["start"]))
    p = p * p * (3 - 2 * p) if False else p     # 线性缓动保持平稳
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

# 全部关键帧 LINEAR
def linearize(ob_or_data):
    ad = getattr(ob_or_data, 'animation_data', None)
    if ad and ad.action:
        for fc in ad.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'


for ob in (rootA, armA, rootB, armB, cam, cam.data):
    linearize(ob)

# ============================================================
# 渲染设置
# ============================================================
scene.render.fps = FPS
scene.frame_start = 1
scene.frame_end = NFRAMES
scene.render.resolution_x = 720
scene.render.resolution_y = 406
scene.render.resolution_percentage = 100
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 10
try:
    scene.eevee.use_bloom = True
    scene.eevee.bloom_threshold = 1.0
    scene.eevee.bloom_intensity = 0.05
    scene.eevee.bloom_radius = 4.5
except Exception as e:
    print('BLOOM_SKIP', e)

cam.data.clip_start = 0.1
cam.data.clip_end = 200.0

blend_out = os.path.join(HERE, "night_office.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend_out)
print('SAVED', blend_out)

if SNAP_ONLY:
    snap_dir = os.path.join(HERE, "snap")
    os.makedirs(snap_dir, exist_ok=True)
    snaps = [1.1, 4.8, 8.0, 8.9, 11.5, 14.2, 17.4, 18.6, 20.8, 21.2, 24.0, 24.4, 27.0, 29.4]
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
