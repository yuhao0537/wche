# -*- coding: utf-8 -*-
"""单帧姿态数值探针: CLIP=bow U=0.45 blender --background --python probe_pose.py"""
import bpy
import os
import sys
import math
from mathutils import Vector, Matrix, Quaternion

OUT = r"D:\虚拟视频"
sys.path.insert(0, OUT)
import clip_library as lib

CLIP = os.environ.get('CLIP', 'bow')
U = float(os.environ.get('U', '0.45'))

bpy.ops.wm.open_mainfile(filepath=OUT + r"\walk_world.blend")
bpy.context.scene.frame_set(1)
rig = bpy.data.objects['RigifySkeleton']
root = bpy.data.objects['RigRoot']
for pb in rig.pose.bones:
    pb.rotation_mode = 'QUATERNION'
    pb.rotation_quaternion = (1, 0, 0, 0)
    pb.location = (0, 0, 0)
for side, deg in (('L', 90.0), ('R', -90.0)):
    pb = rig.pose.bones[f'thigh_ik.{side}']
    pb.rotation_mode = 'XYZ'
    pb.rotation_euler = (0, math.radians(deg), 0)
for side in ('L', 'R'):
    rig.pose.bones[f'upper_arm_parent.{side}']['IK_FK'] = 0.0

SPINE = ('spine_fk', 'spine_fk.001', 'spine_fk.002', 'spine_fk.003')


def set_fk(pb, rot):
    rest = pb.bone.matrix_local.to_quaternion()
    ax, ay, az = (math.radians(v) for v in rot)
    q = Quaternion((1, 0, 0), ax) @ Quaternion((0, 1, 0), ay) @ Quaternion((0, 0, 1), az)
    pb.rotation_mode = 'QUATERNION'
    pb.rotation_quaternion = rest.inverted() @ q @ rest


P = lib.CLIP_SPECS[CLIP][0](U)
rloc = Vector(P['rloc'])
rx = math.radians(P['rx'])
root.location = rloc
root.rotation_euler = (rx, 0, 0)
inv = (Matrix.Translation(rloc) @ Matrix.Rotation(rx, 4, 'X')).inverted()
for cname in ('hips', 'chest'):
    pb = rig.pose.bones[cname]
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
    pb.location = (inv @ Vector(P[key])) - pb.bone.head_local
    if rkey:
        set_fk(pb, P[rkey])

bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
for bn in ('DEF-spine.002', 'DEF-spine.003', 'DEF-spine.004', 'DEF-upper_arm.L', 'DEF-forearm.L', 'DEF-hand.L',
           'DEF-upper_arm.R', 'DEF-hand.R', 'DEF-thigh.L', 'DEF-shin.L', 'DEF-foot.L', 'DEF-thigh.R'):
    pb = rig.pose.bones.get(bn)
    if pb is None:
        continue
    b = pb.bone
    h = pb.head
    sc = pb.matrix.to_scale()
    print(f"{bn:16s} head=({h.x:+.3f},{h.y:+.3f},{h.z:+.3f}) rest=({b.head_local.x:+.3f},{b.head_local.y:+.3f},{b.head_local.z:+.3f}) scale={max(abs(sc.x),abs(sc.y),abs(sc.z)):.2f}")
for key in ('handL', 'handR', 'footL', 'footR'):
    print('TARGET', key, [round(v, 3) for v in P[key]])
