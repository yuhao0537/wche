# -*- coding: utf-8 -*-
"""
把 Ready Player Me 免费动作库（Mixamo 命名）重定向到 Rigify 骷髅骨架
运行: blender.exe --background --python retarget_rpm.py
"""
import bpy
import os
import glob
import math
from mathutils import Matrix

OUT_DIR = r"D:\虚拟视频"
RPM_DIR = OUT_DIR + r"\anim_lib_rpm\animation-library-master\masculine\glb"
BLEND_OUT = OUT_DIR + r"\rigify_action_library.blend"
LIMIT = int(os.environ.get('RPM_LIMIT', '0'))   # 0 = 全部

# RPM 骨骼名 -> Rigify FK 控制骨
MAP = {
    'Hips': 'hips',
    'Spine': 'spine_fk',
    'Spine1': 'spine_fk.001',
    'Spine2': 'spine_fk.002',
    'Neck': 'neck',
    'Head': 'head',
    'LeftShoulder': 'shoulder.L', 'LeftArm': 'upper_arm_fk.L',
    'LeftForeArm': 'forearm_fk.L', 'LeftHand': 'hand_fk.L',
    'RightShoulder': 'shoulder.R', 'RightArm': 'upper_arm_fk.R',
    'RightForeArm': 'forearm_fk.R', 'RightHand': 'hand_fk.R',
    'LeftUpLeg': 'thigh_fk.L', 'LeftLeg': 'shin_fk.L',
    'LeftFoot': 'foot_fk.L', 'LeftToeBase': 'toe_fk.L',
    'RightUpLeg': 'thigh_fk.R', 'RightLeg': 'shin_fk.R',
    'RightFoot': 'foot_fk.R', 'RightToeBase': 'toe_fk.R',
}

bpy.ops.wm.open_mainfile(filepath=OUT_DIR + r"\rigify_skeleton.blend")
scene = bpy.context.scene
rig = bpy.data.objects['RigifySkeleton']
root = bpy.data.objects.get('RigRoot')

# 清理演示动作，腾出干净的骨架
rig.animation_data_clear()
for a in list(bpy.data.actions):
    if a.name.startswith('Rigify_演示'):
        bpy.data.actions.remove(a)

# 隐藏路径，重定向时让角色在原地方便对照
if root:
    for c in list(root.constraints):
        root.constraints.remove(c)
    root.location = (0, 0, 0)
    root.rotation_euler = (0, 0, 0)

scene.render.fps = 30
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.select_all(action='DESELECT')
rig.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='POSE')
for b in rig.pose.bones:
    b.rotation_mode = 'QUATERNION'
    b.location = (0, 0, 0)
    b.rotation_quaternion = (1, 0, 0, 0)
    b.scale = (1, 1, 1)
bpy.ops.object.mode_set(mode='OBJECT')

files = sorted(glob.glob(RPM_DIR + r"\**\*.glb", recursive=True))
files = [f for f in files if 'TPose' not in os.path.basename(f)]
if LIMIT:
    files = files[:LIMIT]
print('RETARGET_FILES', len(files))

ok, failed = [], []
for idx, path in enumerate(files, 1):
    base = os.path.splitext(os.path.basename(path))[0]
    cat = os.path.basename(os.path.dirname(path))
    act_name = 'RPM_' + cat + '_' + base

    before = set(bpy.data.objects)
    try:
        bpy.ops.import_scene.gltf(filepath=path)
    except Exception as e:
        failed.append((act_name, str(e)))
        continue

    imported = [o for o in bpy.data.objects if o not in before]
    src_objs = {o.name: o for o in imported if o.type == 'EMPTY' or o.type == 'ARMATURE'}
    # 取所有和该动作相关的 fcurve 帧范围
    frames = []
    for a in bpy.data.actions:
        if a.name.startswith(base + '_'):
            frames.append(a.frame_range[1])
    end = int(min(180, max(frames))) if frames else 90
    end = max(end, 10)

    # 记录源 Empty 的静止世界旋转（临时摘掉 action 读取 rest）
    src_rest = {}
    for rpm_bone in MAP:
        src = src_objs.get(rpm_bone)
        if not src:
            continue
        saved = src.animation_data.action if src.animation_data else None
        saved_nla = src.animation_data.use_nla if src.animation_data else True
        if src.animation_data:
            src.animation_data.use_nla = False
            src.animation_data.action = None
        bpy.context.view_layer.update()
        src_rest[rpm_bone] = src.matrix_world.to_quaternion().copy()
        if src.animation_data:
            src.animation_data.action = saved
            src.animation_data.use_nla = saved_nla

    # Rigify 控制骨的静止世界旋转（rest 姿态下 pose_bone.matrix == bone.matrix_local）
    rig_rest = {rb: rig.pose.bones[rb].bone.matrix_local.to_quaternion().copy()
                for rb in MAP.values() if rb in rig.pose.bones}

    # 按父子层级排序，保证先算父骨再算子骨
    pairs = [(rpm_bone, rb) for rpm_bone, rb in MAP.items()
             if rpm_bone in src_rest and rb in rig_rest]
    def depth(bname):
        d, b = 0, rig.data.bones[bname]
        while b.parent:
            d += 1
            b = b.parent
        return d
    pairs.sort(key=lambda p: depth(p[1]))

    # 世界空间增量重定向：target_rot = rig_rest @ (src_rest^-1 @ src_now)
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='DESELECT')
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='POSE')
    rig.animation_data_create()
    act = bpy.data.actions.new(act_name)
    act.use_fake_user = True
    rig.animation_data.action = act
    try:
        for f in range(1, end + 1, 2):
            scene.frame_set(f)
            bpy.context.view_layer.update()
            for rpm_bone, rb in pairs:
                src = src_objs[rpm_bone]
                pb = rig.pose.bones[rb]
                target_rot = (src.matrix_world.to_quaternion()
                              @ src_rest[rpm_bone].inverted()
                              @ rig_rest[rb])
                target = Matrix.Translation(pb.bone.head_local) @ target_rot.to_matrix().to_4x4()
                pb.matrix = target
                pb.keyframe_insert('rotation_quaternion', frame=f, group=rb)
        ok.append((act_name, end))
    except Exception as e:
        failed.append((act_name, str(e)))
    finally:
        bpy.ops.object.mode_set(mode='OBJECT')

    # 清理导入的临时对象与 action
    for o in imported:
        bpy.data.objects.remove(o, do_unlink=True)
    for a in list(bpy.data.actions):
        if a.name.startswith(base + '_') and a.users == 0:
            bpy.data.actions.remove(a)

    if idx % 10 == 0 or idx == len(files):
        print('PROGRESS', idx, '/', len(files), 'ok', len(ok), 'fail', len(failed))

# 清理残留
for o in list(bpy.data.objects):
    if o.name not in ('RigifySkeleton', 'SkeletonMetaRig', 'RigRoot', 'MotionPath',
                      'Backdrop', 'Floor', 'Key', 'Fill', 'Soul', 'Rim', 'Cam') and o.name in src_objs:
        bpy.data.objects.remove(o, do_unlink=True)

print('DONE ok=', len(ok), 'failed=', len(failed))
for f in failed[:10]:
    print('FAIL:', f)

# 建一个演示 NLA：说话 -> 待机 -> 跳舞 -> 走路
def strip(name, start, end):
    a = bpy.data.actions.get(name)
    if not a:
        return None
    tr = rig.animation_data.nla_tracks.new()
    tr.name = name
    s = tr.strips.new(name, start, a)
    s.frame_end = end
    s.blend_type = 'REPLACE'
    return s

rig.animation_data.action = None
candidates = [n for n, _ in ok]
chosen = []
for kw in ('Talking_Variations_001', 'Standing_Idle_001', 'Dances_001', 'Walking'):
    hit = next((n for n in candidates if kw in n), None)
    if hit:
        chosen.append(hit)
print('DEMO_CHOSEN', chosen)
t = 1
for n in chosen:
    s = strip(n, t, t + 100)
    if s:
        s.blend_in = 6
        s.blend_out = 6
        t += 100
scene.frame_start = 1
scene.frame_end = max(t, 100)

bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
print('SAVED', BLEND_OUT)

# 渲染演示视频帧
os.makedirs(OUT_DIR + r"\rpm_demo_frames", exist_ok=True)
scene.render.filepath = OUT_DIR + r"\rpm_demo_frames\f_"
bpy.ops.render.render(animation=True)
print('RENDER_DONE')
