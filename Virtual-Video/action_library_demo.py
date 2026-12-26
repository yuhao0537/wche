# -*- coding: utf-8 -*-
"""全套动作总览渲染（27 个 clip 连续演一遍，纯数学烘焙关键帧 → EEVEE 渲染）
运行: blender.exe --background --python action_library_demo.py
      SKIP_RENDER=1 只生成 blend 不整段渲染
产出: action_library_demo.blend / action_library_frames/ / action_library_demo.mp4（外部 ffmpeg 合成）
"""
import bpy
import math
import os
import sys
from mathutils import Vector, Matrix, Quaternion

OUT = r"D:\虚拟视频"
sys.path.insert(0, OUT)
import clip_library as lib

bpy.ops.wm.open_mainfile(filepath=OUT + r"\walk_world.blend")
scene = bpy.context.scene
rig = bpy.data.objects['RigifySkeleton']
root = bpy.data.objects['RigRoot']

# ---------- 清理旧动画 / 约束（同 action_demo） ----------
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

# 膝盖极向量（左 +90 / 右 -90 才朝前，已数值验证）
for side, deg in (('L', 90.0), ('R', -90.0)):
    pb = rig.pose.bones[f'thigh_ik.{side}']
    pb.rotation_mode = 'XYZ'
    pb.rotation_euler = (0, math.radians(deg), 0)

# 手臂 IK 模式
for side in ('L', 'R'):
    rp = rig.pose.bones.get(f'upper_arm_parent.{side}')
    if rp is not None:
        rp['IK_FK'] = 0.0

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


# ---------- 演出顺序（姿态首尾衔接已核对） ----------
SHOW = [
    ('squat', 1), ('stand_up', 1),
    ('kneel', 1), ('kneel_up', 1),
    ('kneel_both', 1), ('kneel_both_up', 1),
    ('sit', 1), ('rise', 1),
    ('get_down', 1), ('pushup', 2), ('get_up', 1),
    ('lie_down', 1), ('situp', 2), ('get_up_back', 1),
    ('wave', 1), ('wave_both', 1), ('nod', 1), ('shake_head', 1), ('bow', 1),
    ('salute', 1), ('clap', 1), ('point', 1), ('stretch', 1), ('shrug', 1),
    ('think', 1), ('cheer', 1), ('jump', 1), ('rest', 1),
]

marks = {}
f = 1
for name, count in SHOW:
    fn, dur, _, _ = lib.CLIP_SPECS[name]
    for k in range(count):
        marks.setdefault(name, f)
        for i in range(dur):
            u = i / (dur - 1) if dur > 1 else 0.0
            apply_pose(f, fn(u))
            f += 1
TOTAL_F = f - 1
print('LIB_TIMELINE', len(SHOW), 'entries, TOTAL_FRAMES', TOTAL_F, 'seconds', round(TOTAL_F / 30.0, 2))

# 关键帧统一 LINEAR
for ad in (root.animation_data, rig.animation_data):
    if ad and ad.action:
        for fc in ad.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'

# ---------- 相机 ----------
cam = bpy.data.objects['Cam']
cam.data.lens = 40
cam.location = (1.6, -4.4, 2.05)
tgt = Vector((0.0, 0.18, 0.55))
cam.rotation_euler = (tgt - Vector(cam.location)).to_track_quat('-Z', 'Y').to_euler()

for ob in bpy.data.objects:
    if ob.name.startswith(('Pillar', 'PillarCap', 'PillarBase', 'PillarLight')):
        ob.hide_render = True

scene.render.fps = 30
scene.frame_start = 1
scene.frame_end = TOTAL_F
scene.render.resolution_x = 720
scene.render.resolution_y = 405
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 8

blend_out = OUT + r"\action_library_demo.blend"
bpy.ops.wm.save_as_mainfile(filepath=blend_out)
print('SAVED', blend_out)

if os.environ.get('SKIP_RENDER') != '1':
    frame_dir = OUT + r"\action_library_frames"
    os.makedirs(frame_dir, exist_ok=True)
    scene.render.filepath = frame_dir + r"\\f_"
    bpy.ops.render.render(animation=True)
    print('RENDER_DONE')
