# -*- coding: utf-8 -*-
"""
在已有骷髅网格上接入 Blender Rigify 专业人形骨架（IK/FK 控制器 + 222 骨）
运行: blender.exe --background --python build_rigify_skeleton.py
"""
import bpy
import math
import os
from mathutils import Vector

OUT_DIR = r"D:\虚拟视频"
bpy.ops.wm.open_mainfile(filepath=OUT_DIR + r"\skeleton_rig.blend")
scene = bpy.context.scene

# 收集所有骷髅部件及其旧骨骼名
MESH_PARTS = []
for ob in list(bpy.data.objects):
    if ob.type == 'MESH' and ob.vertex_groups and ob.name not in ('Backdrop', 'Floor'):
        old_bone = ob.vertex_groups[0].name
        MESH_PARTS.append((ob, old_bone))

# 清理旧骨架与旧 NLA
old_arm = bpy.data.objects.get('SkeletonRig')
if old_arm:
    bpy.data.objects.remove(old_arm, do_unlink=True)
for act in list(bpy.data.actions):
    if act.name.startswith(('01_', '02_', '03_', '04_', '05_', '06_', '07_', '08_')):
        bpy.data.actions.remove(act)

# ---------- 1. 启用 Rigify 并添加元骨架 ----------
bpy.ops.preferences.addon_enable(module='rigify')
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.object.armature_basic_human_metarig_add()
meta = bpy.context.object
meta.name = 'SkeletonMetaRig'
meta.data.name = 'SkeletonMetaRig'

# 按骷髅关节坐标重定位元骨架（保留原 roll，保证 IK 轴稳定）
META_POSE = {
    'spine':      ((0, 0, 0.45), (0, 0, 0.54)),
    'spine.001':  ((0, 0, 0.54), (0, 0, 0.60)),
    'spine.002':  ((0, 0, 0.60), (0, 0, 0.66)),
    'spine.003':  ((0, 0, 0.66), (0, 0, 0.72)),
    'spine.004':  ((0, 0, 0.72), (0, 0, 0.75)),
    'spine.005':  ((0, 0, 0.75), (0, 0, 0.83)),
    'spine.006':  ((0, 0, 0.83), (0, 0, 1.18)),
    'breast.L':   ((0.06, 0.02, 0.68), (0.06, -0.06, 0.68)),
    'breast.R':   ((-0.06, 0.02, 0.68), (-0.06, -0.06, 0.68)),
    'pelvis.L':   ((0, 0, 0.45), (0.09, 0, 0.475)),
    'pelvis.R':   ((0, 0, 0.45), (-0.09, 0, 0.475)),
}
for side, sgn in (('L', 1), ('R', -1)):
    META_POSE[f'shoulder.{side}'] = ((sgn * 0.03, 0, 0.73), (sgn * 0.19, 0, 0.71))
    META_POSE[f'upper_arm.{side}'] = ((sgn * 0.19, 0, 0.71), (sgn * 0.27, 0, 0.55))
    META_POSE[f'forearm.{side}'] = ((sgn * 0.27, 0, 0.55), (sgn * 0.31, 0, 0.41))
    META_POSE[f'hand.{side}'] = ((sgn * 0.31, 0, 0.41), (sgn * 0.33, 0, 0.34))
    META_POSE[f'thigh.{side}'] = ((sgn * 0.09, 0, 0.45), (sgn * 0.10, 0, 0.27))
    META_POSE[f'shin.{side}'] = ((sgn * 0.10, 0, 0.27), (sgn * 0.10, 0, 0.10))
    META_POSE[f'foot.{side}'] = ((sgn * 0.10, 0, 0.10), (sgn * 0.10, -0.12, 0.04))
    META_POSE[f'toe.{side}'] = ((sgn * 0.10, -0.12, 0.04), (sgn * 0.10, -0.18, 0.035))
    META_POSE[f'heel.02.{side}'] = ((sgn * 0.07, 0.04, 0.0), (sgn * 0.13, 0.04, 0.0))

bpy.ops.object.mode_set(mode='EDIT')
for name, (head, tail) in META_POSE.items():
    eb = meta.data.edit_bones.get(name)
    if eb:
        eb.head = Vector(head)
        eb.tail = Vector(tail)
bpy.ops.object.mode_set(mode='OBJECT')

# ---------- 2. 生成 Rigify 完整骨架 ----------
bpy.ops.object.mode_set(mode='POSE')
bpy.ops.pose.rigify_generate()
rig = bpy.context.object
rig.name = 'RigifySkeleton'
rig.data.name = 'RigifySkeleton'
rig.show_in_front = True

# 追加 3 根表情骨（眨眼 / 下颌），作为头骨子骨
bpy.ops.object.mode_set(mode='EDIT')
eb = rig.data.edit_bones
for name, head, tail in (
    ('CTRL_Blink.L',  (0.095, -0.245, 1.005), (0.095, -0.245, 1.06)),
    ('CTRL_Blink.R',  (-0.095, -0.245, 1.005), (-0.095, -0.245, 1.06)),
    ('CTRL_Mouth',    (0, -0.20, 0.905), (0, -0.20, 0.95)),
):
    b = eb.new(name)
    b.head = Vector(head)
    b.tail = Vector(tail)
    b.parent = eb['DEF-spine.006']
    b.use_connect = False
bpy.ops.object.mode_set(mode='OBJECT')

# 把 Rigify 骨架挂到路径根节点下，与网格一起沿贝塞尔路径运动
root = bpy.data.objects.get('RigRoot')
if root:
    rig.parent = root

# ---------- 3. 把骷髅网格重绑到 Rigify 变形骨 ----------
OLD_TO_DEF = {
    'Hips': 'DEF-spine',
    'Spine': 'DEF-spine.001',
    'Chest': 'DEF-spine.003',
    'Neck': 'DEF-spine.005',
    'Head': 'DEF-spine.006',
    'Twin.L': 'DEF-spine.006',
    'Twin.R': 'DEF-spine.006',
    'Blink.L': 'CTRL_Blink.L',
    'Blink.R': 'CTRL_Blink.R',
    'Mouth': 'CTRL_Mouth',
    'Shoulder.L': 'DEF-shoulder.L', 'UpperArm.L': 'DEF-upper_arm.L',
    'LowerArm.L': 'DEF-forearm.L', 'Hand.L': 'DEF-hand.L',
    'Shoulder.R': 'DEF-shoulder.R', 'UpperArm.R': 'DEF-upper_arm.R',
    'LowerArm.R': 'DEF-forearm.R', 'Hand.R': 'DEF-hand.R',
    'UpperLeg.L': 'DEF-thigh.L', 'LowerLeg.L': 'DEF-shin.L', 'Foot.L': 'DEF-foot.L',
    'UpperLeg.R': 'DEF-thigh.R', 'LowerLeg.R': 'DEF-shin.R', 'Foot.R': 'DEF-foot.R',
}

for ob, old_bone in MESH_PARTS:
    def_name = OLD_TO_DEF.get(old_bone, 'DEF-spine.006')
    vg = ob.vertex_groups.get(old_bone)
    if vg:
        vg.name = def_name
    for mod in ob.modifiers:
        if mod.type == 'ARMATURE':
            mod.object = rig
    if root:
        ob.parent = root

# ---------- 4. 用 Rigify 控制骨做示范动作（IK 手 / 头 / 躯干 / 脚） ----------
def smooth_all(action):
    if not action:
        return
    for fc in action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'
            kp.handle_left_type = 'AUTO_CLAMPED'
            kp.handle_right_type = 'AUTO_CLAMPED'

def key_ctrl(name, frame, loc=None, rot=None):
    b = rig.pose.bones.get(name)
    if not b:
        print('MISSING CTRL:', name)
        return
    b.rotation_mode = 'XYZ'
    if loc is not None:
        b.location = loc
        b.keyframe_insert('location', frame=frame, group=name)
    if rot is not None:
        b.rotation_euler = tuple(math.radians(v) for v in rot)
        b.keyframe_insert('rotation_euler', frame=frame, group=name)

act = bpy.data.actions.new('Rigify_演示_IK控制')
act.use_fake_user = True
rig.animation_data_create()
rig.animation_data.action = act

# 读取 hand_ik.R 静止位置作为基准
hand_ik_r = rig.pose.bones['hand_ik.R']
base_hand = hand_ik_r.location.copy()
foot_ik_l = rig.pose.bones['foot_ik.L']
base_foot = foot_ik_l.location.copy()

# 1~40 帧：右手 IK 抬起挥手（展示 IK 链）
for f, dx, dz, rot in (
    (1, 0, 0, 0), (14, 0.02, 0.30, -25), (22, -0.05, 0.34, 25),
    (30, 0.05, 0.34, -25), (38, 0.02, 0.30, 20), (48, 0, 0, 0),
):
    key_ctrl('hand_ik.R', f, loc=(base_hand.x + dx, base_hand.y, base_hand.z + dz), rot=(rot, 0, 0))
    key_ctrl('head', f, rot=(0, 0, -6 if dz else 0))

# 48~86 帧：头转 + 躯干前倾 + 眨眼下颌开合
for f, hy, tx in ((48, 0, 0), (60, 18, 6), (72, -14, 3), (86, 0, 0)):
    key_ctrl('head', f, rot=(0, hy, 0))
    key_ctrl('torso', f, rot=(tx, 0, 0))
for f, z in ((56, 1), (60, 0.08), (64, 1), (78, 1), (82, 0.08), (86, 1)):
    key_ctrl('CTRL_Blink.L', f, rot=(0, 0, 0)) if False else None
    b = rig.pose.bones['CTRL_Blink.L']
    b.scale = (1, 1, z); b.keyframe_insert('scale', frame=f, group='CTRL_Blink.L')
    b = rig.pose.bones['CTRL_Blink.R']
    b.scale = (1, 1, z); b.keyframe_insert('scale', frame=f, group='CTRL_Blink.R')
for f, deg in ((48, 0), (58, 22), (64, 4), (70, 18), (78, 2), (86, 0)):
    key_ctrl('CTRL_Mouth', f, rot=(deg, 0, 0))

# 86~120 帧：左脚 IK 抬起 + 躯干微旋（展示腿部 IK）
for f, dz, rot in ((86, 0, 0), (98, 0.14, -8), (108, 0.10, 8), (120, 0, 0)):
    key_ctrl('foot_ik.L', f, loc=(base_foot.x, base_foot.y, base_foot.z + dz), rot=(rot, 0, 0))
    key_ctrl('torso', f, rot=(0, 0, rot * 0.5))

smooth_all(act)
scene.frame_start = 1
scene.frame_end = 120
scene.render.filepath = OUT_DIR + r"\rigify_frames\f_"

# 保存工程
blend_path = OUT_DIR + r"\rigify_skeleton.blend"
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
print('SAVED:', blend_path)
print('MESH_PARTS:', len(MESH_PARTS), 'RIG_BONES:', len(rig.data.bones),
      'DEF:', len([b for b in rig.data.bones if b.name.startswith('DEF-')]),
      'CTRL:', len([b for b in rig.data.bones if b.name.startswith('CTRL_')]))

os.makedirs(OUT_DIR + r"\rigify_frames", exist_ok=True)
bpy.ops.render.render(animation=True)
print('RENDER_DONE')
