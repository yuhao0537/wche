# -*- coding: utf-8 -*-
"""动作库快拍验证：逐个 clip 取关键相位渲染小图 + 检查 DEF 骨拉伸
运行: blender.exe --background --python snap_library.py
"""
import bpy
import os
import sys
import math
from mathutils import Vector, Matrix, Quaternion

OUT = r"D:\虚拟视频"
sys.path.insert(0, OUT)
import clip_library as lib

bpy.ops.wm.open_mainfile(filepath=OUT + r"\walk_world.blend")
scene = bpy.context.scene
rig = bpy.data.objects['RigifySkeleton']
root = bpy.data.objects['RigRoot']

rig.animation_data_clear()
rig.animation_data_create()
root.animation_data_clear()
root.animation_data_create()
for c in list(root.constraints):
    root.constraints.remove(c)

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

SPINE = ('spine_fk', 'spine_fk.001', 'spine_fk.002', 'spine_fk.003')


def set_fk(pb, rot):
    rest = pb.bone.matrix_local.to_quaternion()
    ax, ay, az = (math.radians(v) for v in rot)
    q = Quaternion((1, 0, 0), ax) @ Quaternion((0, 1, 0), ay) @ Quaternion((0, 0, 1), az)
    pb.rotation_mode = 'QUATERNION'
    pb.rotation_quaternion = rest.inverted() @ q @ rest


def apply_pose(P):
    rloc = Vector(P['rloc'])
    rx = math.radians(P['rx'])
    root.location = rloc
    root.rotation_euler = (rx, 0, 0)
    inv = (Matrix.Translation(rloc) @ Matrix.Rotation(rx, 4, 'X')).inverted()

    for cname in ('hips', 'chest'):
        pb = rig.pose.bones[cname]
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = (1, 0, 0, 0)
        rest_q = pb.bone.matrix_local.to_quaternion()
        pb.location = rest_q.inverted() @ Vector(P['hips'])

    set_fk(rig.pose.bones['torso'], P.get('torso', [0, 0, 0]))
    for i, name in enumerate(SPINE):
        set_fk(rig.pose.bones[name], P['spine'][i])
    set_fk(rig.pose.bones['neck'], P['neck'])
    set_fk(rig.pose.bones['head'], P['head'])

    for name, key, rkey in (('hand_ik.L', 'handL', 'hrotL'), ('hand_ik.R', 'handR', 'hrotR'),
                            ('foot_ik.L', 'footL', None), ('foot_ik.R', 'footR', None)):
        pb = rig.pose.bones[name]
        tgt = inv @ Vector(P[key])
        pb.location = tgt - pb.bone.head_local
        if rkey:
            set_fk(pb, P[rkey])


cam = bpy.data.objects['Cam']
cam.data.lens = 42
cam.location = (1.6, -4.2, 2.0)
tgt = Vector((0.0, 0.22, 0.55))
cam.rotation_euler = (tgt - Vector(cam.location)).to_track_quat('-Z', 'Y').to_euler()

for ob in bpy.data.objects:
    if ob.name.startswith(('Pillar', 'PillarCap', 'PillarBase', 'PillarLight')):
        ob.hide_render = True

scene.render.fps = 30
scene.render.resolution_x = 640
scene.render.resolution_y = 480
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 8

snap_dir = OUT + r"\lib_snap"
os.makedirs(snap_dir, exist_ok=True)

SHOTS = [
    ('rest', 0.25), ('squat', 1.0), ('kneel', 1.0), ('kneel_both', 1.0), ('sit', 1.0),
    ('lie_down', 0.5), ('lie_down', 1.0), ('situp', 0.5),
    ('get_up_back', 0.25), ('get_up_back', 0.5), ('get_up_back', 0.75),
    ('wave', 0.45), ('wave_both', 0.45), ('nod', 0.25), ('shake_head', 0.25),
    ('bow', 0.45), ('salute', 0.5), ('clap', 0.5), ('point', 0.5),
    ('stretch', 0.5), ('shrug', 0.5), ('think', 0.5), ('cheer', 0.5), ('jump', 0.5),
]

CHECK = ['DEF-upper_arm.L', 'DEF-forearm.L', 'DEF-upper_arm.R', 'DEF-forearm.R',
         'DEF-thigh.L', 'DEF-shin.L', 'DEF-thigh.R', 'DEF-shin.R']

for name, u in SHOTS:
    fn = lib.CLIP_SPECS[name][0]
    P = fn(u)
    apply_pose(P)
    bpy.context.view_layer.update()
    worst = []
    for bn in CHECK:
        pb = rig.pose.bones.get(bn)
        if pb is None:
            continue
        sc = pb.matrix.to_scale()
        m = max(abs(sc.x), abs(sc.y), abs(sc.z))
        if m > 1.03:
            worst.append(f"{bn.split('-')[-1]}={m:.2f}")
    tag = f"{name}_{int(round(u*100)):03d}"
    scene.render.filepath = os.path.join(snap_dir, tag + ".png")
    scene.frame_set(1)
    bpy.ops.render.render(write_still=True)
    print(f"SNAP {tag} stretch={' '.join(worst) if worst else 'ok'}")

print("SNAP_LIB_DONE")
