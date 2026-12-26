# -*- coding: utf-8 -*-
"""
6 个动作 clip + 时间轴编排 demo（纯 CPU，30fps）
  squat 蹲 / stand_up 站起 / get_down 趴下成俯卧撑高位 / pushup 俯卧撑 / wave 挥手 / jump 跳
运行: blender.exe --background --python action_demo.py
      SKIP_RENDER=1 只生成 blend 不渲染
"""
import bpy
import math
import os
from mathutils import Vector, Matrix, Quaternion

OUT = r"D:\虚拟视频"
bpy.ops.wm.open_mainfile(filepath=OUT + r"\walk_world.blend")
scene = bpy.context.scene
rig = bpy.data.objects['RigifySkeleton']
root = bpy.data.objects['RigRoot']

# ---------- 清掉旧走路驱动 ----------
rig.animation_data_clear()
rig.animation_data_create()
root.animation_data_clear()
root.animation_data_create()
for c in list(root.constraints):
    root.constraints.remove(c)
root.location = (0, 0, 0)
root.rotation_euler = (0, 0, 0)

for pb in rig.pose.bones:
    pb.rotation_mode = 'QUATERNION'
    pb.rotation_quaternion = (1, 0, 0, 0)
    pb.location = (0, 0, 0)
    pb.scale = (1, 1, 1)

# 膝盖极向量（之前扫出来的正确方向：左 +90 / 右 -90）
for side, deg in (('L', 90.0), ('R', -90.0)):
    pb = rig.pose.bones[f'thigh_ik.{side}']
    pb.rotation_mode = 'XYZ'
    pb.rotation_euler = (0, math.radians(deg), 0)

# 手臂保持 IK 模式（默认：ORG 上 IK 约束排后覆盖 FK）
for side in ('L', 'R'):
    rp = rig.pose.bones.get(f'upper_arm_parent.{side}')
    if rp is not None:
        rp['IK_FK'] = 0.0

# ---------- 姿态工具 ----------
P0 = dict(
    rloc=[0.0, 0.0, 0.0], rx=0.0,
    hips=[0.0, 0.0, 0.0],
    spine=[[0.0, 0.0, 0.0], [0.0, 0.0, 0.0], [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]],
    neck=[0.0, 0.0, 0.0], head=[0.0, 0.0, 0.0],
    handL=[0.31, 0.0, 0.41], handR=[-0.31, 0.0, 0.41],
    hrotL=[0.0, 0.0, 0.0], hrotR=[0.0, 0.0, 0.0],
    footL=[0.10, 0.0, 0.10], footR=[-0.10, 0.0, 0.10],
)

def cp(P):
    return {
        'rloc': list(P['rloc']), 'rx': P['rx'], 'hips': list(P['hips']),
        'spine': [list(v) for v in P['spine']], 'neck': list(P['neck']), 'head': list(P['head']),
        'handL': list(P['handL']), 'handR': list(P['handR']),
        'hrotL': list(P['hrotL']), 'hrotR': list(P['hrotR']),
        'footL': list(P['footL']), 'footR': list(P['footR']),
    }

def lerp3(a, b, t):
    return [a[i] + (b[i] - a[i]) * t for i in range(3)]

def EASE(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)

SPINE = ('spine_fk', 'spine_fk.001', 'spine_fk.002', 'spine_fk.003')

def set_fk(pb, rot, frame):
    rest = pb.bone.matrix_local.to_quaternion()
    ax, ay, az = (math.radians(v) for v in rot)
    q = Quaternion((1, 0, 0), ax) @ Quaternion((0, 1, 0), ay) @ Quaternion((0, 0, 1), az)
    pb.rotation_mode = 'QUATERNION'
    pb.rotation_quaternion = rest.inverted() @ q @ rest
    pb.keyframe_insert('rotation_quaternion', frame=frame, group=pb.name)

def apply_pose(f, P):
    rloc = Vector(P['rloc'])
    rx = math.radians(P['rx'])
    root.location = rloc
    root.rotation_euler = (rx, 0, 0)
    root.keyframe_insert('location', frame=f)
    root.keyframe_insert('rotation_euler', frame=f)
    inv = (Matrix.Translation(rloc) @ Matrix.Rotation(rx, 4, 'X')).inverted()

    # 骨盆与胸腔两个控制骨同步平移：Rigify 上半身归 chest 管，只沉 hips 会把脊柱/手臂硬拉长
    for cname in ('hips', 'chest'):
        pb = rig.pose.bones[cname]
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = (1, 0, 0, 0)
        rest_q = pb.bone.matrix_local.to_quaternion()
        pb.location = rest_q.inverted() @ Vector(P['hips'])
        pb.keyframe_insert('location', frame=f, group=cname)
        pb.keyframe_insert('rotation_quaternion', frame=f, group=cname)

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

# ---------- 6 个 clip ----------
def P_squat(u):
    k = EASE(u)
    P = cp(P0)
    P['hips'] = [0, 0, -0.17 * k]
    # 上半身跟着骨盆一起下沉+前倾（脊柱分摊，不是折断一处）
    P['spine'] = [[10 * k, 0, 0], [6 * k, 0, 0], [4 * k, 0, 0], [2 * k, 0, 0]]
    P['neck'] = [-4 * k, 0, 0]
    P['head'] = [-13 * k, 0, 0]
    # 手的目标随身体一起降（不锁死世界高度），只比默认略前伸，避免把手臂拉长
    P['handL'] = lerp3(P0['handL'], [0.24, -0.18, 0.30], k)
    P['handR'] = lerp3(P0['handR'], [-0.24, -0.18, 0.30], k)
    # 手腕顺着前臂微向前垂，别僵硬垂直
    P['hrotL'] = [-20 * k, 0, 0]
    P['hrotR'] = [-20 * k, 0, 0]
    return P

def P_stand_up(u):
    return P_squat(1 - u)

def P_down_base(k):
    """k: 0 站姿 -> 1 俯卧撑高位（身体水平朝地，手/脚 IK 锁地）"""
    P = cp(P0)
    P['rx'] = 90.0 * k
    P['rloc'] = [0.0, 0.0, 0.36 * k]
    P['spine'] = [[-8 * k, 0, 0], [0, 0, 0], [0, 0, 0], [0, 0, 0]]
    P['head'] = [-45 * k, 0, 0]
    # 手落在肩正下方撑地（身体转 90° 后肩在 y≈-0.71），把躯干撑起来
    P['handL'] = lerp3(P0['handL'], [0.20, -0.74, 0.05], k)
    P['handR'] = lerp3(P0['handR'], [-0.20, -0.74, 0.05], k)
    P['footL'] = lerp3(P0['footL'], [0.11, 0.14, 0.07], k)
    P['footR'] = lerp3(P0['footR'], [-0.11, 0.14, 0.07], k)
    # 撑地：手从自然下垂转到手指朝前（局部 +Z），随身体前俯 90° 后正好指尖向头前
    P['hrotL'] = [180 * k, 0, 0]
    P['hrotR'] = [180 * k, 0, 0]
    return P

def P_get_down(u):
    return P_down_base(EASE(u))

def P_get_up(u):
    return P_down_base(1 - EASE(u))

def P_pushup(u):
    P = P_down_base(1.0)
    dz = -0.09 * (0.5 - 0.5 * math.cos(2 * math.pi * u))
    P['rloc'][2] += dz
    return P

def P_wave(u):
    P = cp(P0)
    E = EASE(min(1.0, u / 0.22))
    P['handR'] = lerp3(P0['handR'], [-0.36, -0.10, 1.02], E)
    sw = math.sin(max(0.0, (u - 0.22) / 0.78) * 2 * math.pi * 3) * 0.07
    P['handR'][0] += sw * E
    P['hrotR'] = [-155 * E, 0, 0]
    P['head'] = [0, 0, -6 * E]
    return P

def P_jump(u):
    P = cp(P0)
    if u < 0.18:
        k = EASE(u / 0.18)
        P['hips'] = [0, 0, -0.13 * k]
        P['spine'] = [[10 * k, 0, 0], [6 * k, 0, 0], [0, 0, 0], [0, 0, 0]]
        P['head'] = [-8 * k, 0, 0]
        P['handL'] = [0.31, 0.0, 0.41 - 0.13 * k]
        P['handR'] = [-0.31, 0.0, 0.41 - 0.13 * k]
    elif u < 0.80:
        a = (u - 0.18) / 0.62
        h = 0.30 * math.sin(math.pi * a)
        P['rloc'] = [0, 0, h]
        P['footL'] = [0.10, 0.0, 0.10 + h]
        P['footR'] = [-0.10, 0.0, 0.10 + h]
        up = 0.50 * math.sin(math.pi * a)
        P['handL'] = [0.26, -0.05, 0.41 + up]
        P['handR'] = [-0.26, -0.05, 0.41 + up]
        P['hrotL'] = [-150 * math.sin(math.pi * a), 0, 0]
        P['hrotR'] = [-150 * math.sin(math.pi * a), 0, 0]
    else:
        b = (u - 0.80) / 0.20
        s = math.sin(math.pi * b)
        P['hips'] = [0, 0, -0.10 * s]
        P['spine'] = [[8 * s, 0, 0], [4 * s, 0, 0], [0, 0, 0], [0, 0, 0]]
        P['head'] = [-6 * s, 0, 0]
        P['handL'] = [0.31, 0.0, 0.41 - 0.10 * s]
        P['handR'] = [-0.31, 0.0, 0.41 - 0.10 * s]
    return P

def P_rest(u):
    return cp(P0)

# ---------- 时间轴编排（30fps） ----------
TIMELINE = [
    ('squat',    36, P_squat),
    ('stand_up', 21, P_stand_up),
    ('get_down', 48, P_get_down),
    ('pushup_1', 24, P_pushup),
    ('pushup_2', 24, P_pushup),
    ('get_up',   48, P_get_up),
    ('wave',     36, P_wave),
    ('jump',     30, P_jump),
    ('rest',     15, P_rest),
]

f = 1
marks = {}
for name, dur, fn in TIMELINE:
    marks[name] = f
    for i in range(dur):
        u = i / (dur - 1) if dur > 1 else 0.0
        apply_pose(f, fn(u))
        f += 1
TOTAL_F = f - 1
print('TIMELINE', marks, 'TOTAL_FRAMES', TOTAL_F)

# 关键帧统一 LINEAR
for ad in (root.animation_data, rig.animation_data):
    if ad and ad.action:
        for fc in ad.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'

# ---------- 相机：正面略侧、能看到站立/俯卧/跳跃 ----------
cam = bpy.data.objects['Cam']
cam.data.lens = 30
cam.location = (1.7, -4.6, 2.1)
tgt = Vector((0.0, -0.38, 0.62))
cam.rotation_euler = (tgt - Vector(cam.location)).to_track_quat('-Z', 'Y').to_euler()

# 场景里可能挡镜头的柱子暂时隐藏
for ob in bpy.data.objects:
    if ob.name.startswith(('Pillar', 'PillarCap', 'PillarBase', 'PillarLight')):
        ob.hide_render = True

scene.render.fps = 30
scene.frame_start = 1
scene.frame_end = TOTAL_F
scene.render.resolution_x = 960
scene.render.resolution_y = 540
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 16

blend_out = OUT + r"\action_demo.blend"
bpy.ops.wm.save_as_mainfile(filepath=blend_out)
print('SAVED', blend_out)

# 快拍几帧（不整段渲染）
snap_dir = OUT + r"\action_snap"
os.makedirs(snap_dir, exist_ok=True)
scene.render.resolution_x = 640
scene.render.resolution_y = 480
scene.eevee.taa_render_samples = 8
for nm, off in (('squat', 35), ('pushup_1', 12), ('wave', 22), ('jump', 14)):
    fr = marks[nm] + off
    scene.frame_set(fr)
    scene.render.filepath = os.path.join(snap_dir, f"snap_{nm}.png")
    bpy.ops.render.render(write_still=True)
print('SNAP_DONE')

if os.environ.get('SKIP_RENDER') != '1':
    scene.render.resolution_x = 960
    scene.render.resolution_y = 540
    scene.eevee.taa_render_samples = 16
    os.makedirs(OUT + r"\action_frames", exist_ok=True)
    scene.render.filepath = OUT + r"\action_frames\f_"
    bpy.ops.render.render(animation=True)
    print('RENDER_DONE')
