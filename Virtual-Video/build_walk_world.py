# -*- coding: utf-8 -*-
"""
3D 虚拟世界散步：搭赛博网格场景，让 Rigify 骷髅沿曲线用 M_Walk_001 行走，最后停下待机
运行: blender.exe --background --python build_walk_world.py
"""
import bpy
import math
import os
from mathutils import Vector, Quaternion

OUT_DIR = r"D:\虚拟视频"
bpy.ops.wm.open_mainfile(filepath=OUT_DIR + r"\rigify_action_library.blend")
scene = bpy.context.scene
rig = bpy.data.objects['RigifySkeleton']
root = bpy.data.objects['RigRoot']

# 清空场景里旧的背景/灯/相机/路径，重建世界
for ob in list(bpy.data.objects):
    if ob.name in ('Backdrop', 'Floor', 'Key', 'Fill', 'Soul', 'Rim', 'Cam', 'MotionPath'):
        bpy.data.objects.remove(ob, do_unlink=True)

# 清空 NLA
rig.animation_data_clear()
rig.animation_data_create()
if root:
    root.animation_data_clear()
    for c in list(root.constraints):
        root.constraints.remove(c)
    root.location = (0, 0, 0)
    root.rotation_euler = (0, 0, 0)

scene.render.fps = 30
scene.frame_start = 1
scene.frame_end = 180
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 24
scene.render.resolution_x = 960
scene.render.resolution_y = 540
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.world.color = (0.045, 0.055, 0.09)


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


MAT_FLOOR = make_mat('GridFloor', (0.07, 0.09, 0.14), 0.75)
MAT_LINE = make_mat('GridLine', (0.20, 0.85, 0.90), 0.3, emission=1.6)
MAT_PILLAR = make_mat('Pillar', (0.12, 0.15, 0.22), 0.5, metallic=0.25)
MAT_NEON = make_mat('Neon', (0.95, 0.42, 0.68), 0.2, emission=2.0)
MAT_CYAN = make_mat('NeonCyan', (0.25, 0.90, 0.95), 0.2, emission=1.8)
MAT_CITY = make_mat('City', (0.08, 0.10, 0.16), 0.9)
MAT_PATH = make_mat('PathGlow', (0.35, 0.95, 0.85), 0.2, emission=1.2)

# ---------- 1. 地面 + 发光网格 ----------
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, -0.012))
floor = bpy.context.object
floor.name = 'Floor'
floor.data.materials.append(MAT_FLOOR)

# 网格线（用细长条，速度快且干净）
for i in range(-12, 13):
    x = i * 0.5
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 0, -0.006))
    o = bpy.context.object
    o.name = f'GridX_{i}'
    o.scale = (0.008, 12, 0.004)
    o.data.materials.append(MAT_LINE)
for i in range(-12, 13):
    y = i * 0.5
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, y, -0.006))
    o = bpy.context.object
    o.name = f'GridY_{i}'
    o.scale = (12, 0.008, 0.004)
    o.data.materials.append(MAT_LINE)

# ---------- 2. 散步路径（贝塞尔曲线，Z 轴朝上，模型正面 -Y 朝前） ----------
curve_data = bpy.data.curves.new('WalkPath', 'CURVE')
curve_data.dimensions = '3D'
curve_data.use_path = True
curve_data.path_duration = 150
spl = curve_data.splines.new('BEZIER')
spl.bezier_points.add(3)
waypoints = [
    (-1.90, 0.72, 0.0),
    (-0.72, -0.16, 0.0),
    (0.59, 0.26, 0.0),
    (1.63, -0.46, 0.0),
]
for bp, co in zip(spl.bezier_points, waypoints):
    bp.co = co
    bp.handle_left_type = 'AUTO'
    bp.handle_right_type = 'AUTO'
path = bpy.data.objects.new('WalkPath', curve_data)
scene.collection.objects.link(path)
path.hide_render = True

# 沿路径铺发光导引条（采样路径点）
for k in range(60):
    t = k / 59.0
    p = spl.interpolate_bezier_t(t) if hasattr(spl, 'interpolate_bezier_t') else None
    if p is None:
        # 用曲线对象求点
        p = Vector(waypoints[min(3, int(t * 4))])
    bpy.ops.mesh.primitive_cube_add(size=1, location=(p.x, p.y, -0.003))
    o = bpy.context.object
    o.name = f'PathDot_{k}'
    o.scale = (0.03, 0.03, 0.004)
    o.data.materials.append(MAT_PATH)

# ---------- 3. 两侧霓虹灯柱 ----------
pillar_pos = [(-2.0, 1.9), (-0.5, -1.4), (1.0, 1.5), (2.4, -1.7), (-3.2, -0.6), (3.1, 0.8)]
for idx, (px, py) in enumerate(pillar_pos):
    h = 1.6 + 0.35 * (idx % 3)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(px, py, h / 2))
    p = bpy.context.object
    p.name = f'Pillar_{idx}'
    p.scale = (0.13, 0.13, h / 2)
    p.data.materials.append(MAT_PILLAR)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(px, py, h - 0.04))
    cap = bpy.context.object
    cap.name = f'PillarCap_{idx}'
    cap.scale = (0.145, 0.145, 0.025)
    cap.data.materials.append(MAT_NEON if idx % 2 else MAT_CYAN)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(px, py, 0.04))
    base = bpy.context.object
    base.name = f'PillarBase_{idx}'
    base.scale = (0.16, 0.16, 0.02)
    base.data.materials.append(MAT_CYAN if idx % 2 else MAT_NEON)

# ---------- 4. 远景城市剪影 ----------
import random
random.seed(42)
for i in range(34):
    ang = i / 34.0 * 2 * math.pi
    rad = 7.5 + random.uniform(0, 3.5)
    x, y = math.cos(ang) * rad, math.sin(ang) * rad
    h = random.uniform(1.2, 4.5)
    w = random.uniform(0.5, 1.3)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, h / 2))
    o = bpy.context.object
    o.name = f'City_{i}'
    o.scale = (w, w, h / 2)
    o.data.materials.append(MAT_CITY)
    if i % 4 == 0:
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, h + 0.02))
        t = bpy.context.object
        t.name = f'CityTop_{i}'
        t.scale = (w * 0.85, w * 0.85, 0.015)
        t.data.materials.append(MAT_CYAN if i % 8 == 0 else MAT_NEON)

# ---------- 5. 灯光 ----------
def area_light(name, loc, rot, energy, size, color):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = energy; ld.size = size; ld.color = color
    lo = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = tuple(math.radians(v) for v in rot)
    return lo

area_light('Key',  (-2.5, -3.0, 4.2), (45, 0, -40), 260, 3.0, (0.85, 0.94, 1.0))
area_light('Fill', (2.8, -2.0, 2.6),  (60, 0, 45),  150, 3.0, (1.0, 0.72, 0.85))
area_light('Rim',  (0.0, 3.0, 3.0),   (-50, 0, 0),  220, 2.5, (0.45, 0.95, 0.95))
area_light('Soul', (0.0, -1.5, 1.4),  (65, 0, 0),    45, 1.0, (0.40, 1.0, 0.92))

for idx, (px, py) in enumerate(pillar_pos[:4]):
    ld = bpy.data.lights.new(f'PillarLight_{idx}', 'POINT')
    ld.energy = 18
    ld.color = (1.0, 0.45, 0.72) if idx % 2 else (0.30, 0.95, 0.95)
    lo = bpy.data.objects.new(f'PillarLight_{idx}', ld)
    scene.collection.objects.link(lo)
    lo.location = (px, py, 1.4)

# ---------- 6. 角色沿路径行走（Follow Path + use_curve_follow 朝向切线） ----------
cons = root.constraints.new('FOLLOW_PATH')
cons.target = path
cons.use_curve_follow = True
cons.use_fixed_location = False
cons.forward_axis = 'TRACK_NEGATIVE_Y'
cons.up_axis = 'UP_Z'
for f, v in ((1, 0.0), (150, 150.0), (180, 150.0)):
    curve_data.eval_time = v
    curve_data.keyframe_insert('eval_time', frame=f)
for fc in curve_data.animation_data.action.fcurves:
    for kp in fc.keyframe_points:
        kp.interpolation = 'LINEAR'

# NLA：走路循环覆盖 1~150，之后停下待机
nla = rig.animation_data.nla_tracks
walk = bpy.data.actions.get('RPM_locomotion_M_Walk_001')
idle = bpy.data.actions.get('RPM_idle_M_Standing_Idle_001')
# 放大腿部摆幅 1.8 倍（相对第 1 帧姿态做四元数外推），让迈步明显
if walk:
    for bk in ('thigh_fk.L', 'thigh_fk.R', 'shin_fk.L', 'shin_fk.R', 'foot_fk.L', 'foot_fk.R'):
        fs = sorted([fc for fc in walk.fcurves if f'pose.bones["{bk}"]' in fc.data_path],
                    key=lambda x: x.array_index)
        if len(fs) != 4:
            continue
        q0 = Quaternion(tuple(fc.evaluate(1) for fc in fs))
        times = sorted({kp.co.x for fc in fs for kp in fc.keyframe_points})
        amp = {}
        for t in times:
            q = Quaternion(tuple(fc.evaluate(t) for fc in fs))
            d = q0.rotation_difference(q)
            axis, angle = d.to_axis_angle()
            amp[t] = q0 @ Quaternion(axis, angle * 1.8)
        for idx, fc in enumerate(fs):
            for kp in fc.keyframe_points:
                kp.co.y = amp[kp.co.x][idx]
            fc.update()

# 步频匹配路径长度：动作 47 帧/循环，压缩到 25 帧/循环，6 个循环覆盖 150 帧 ≈ 4.2m
if walk:
    tr = nla.new(); tr.name = 'WalkLoop'
    step = 25
    for k in range(6):
        st = 1 + k * step
        s = tr.strips.new(f'Walk_{k}', st, walk)
        s.scale = step / 47.0
        s.frame_end = st + step
        s.blend_type = 'REPLACE'
        if k > 0:
            s.blend_in = 3
if idle:
    tr = nla.new(); tr.name = 'StopIdle'
    s = tr.strips.new('Idle', 150, idle)
    s.frame_end = 180
    s.blend_type = 'REPLACE'
    s.blend_in = 6

# 骨盆随步频上下起伏，增加踩地感（NLA 之上用驱动骨位置关键帧）
hips_pb = rig.pose.bones['hips']
hips_pb.rotation_mode = 'QUATERNION'
for f in range(1, 151, 3):
    v = 0.018 * abs(math.sin((f - 1) / 25.0 * math.pi))
    hips_pb.location = (0, 0, v)
    hips_pb.keyframe_insert('location', frame=f, group='hips_bob')
hips_pb.location = (0, 0, 0)
hips_pb.keyframe_insert('location', frame=180, group='hips_bob')

# ---------- 7. 相机：斜俯视缓慢跟拍，展示 3D 空间 ----------
cam_data = bpy.data.cameras.new('Cam')
cam = bpy.data.objects.new('Cam', cam_data)
scene.collection.objects.link(cam)
cam_data.lens = 38
scene.camera = cam

cam.location = (-0.1, -5.2, 2.25)
target = Vector((0.0, 0.1, 0.65))
cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()

# ---------- 8. 保存 + 渲染 ----------
blend_path = OUT_DIR + r"\walk_world.blend"
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
print('SAVED', blend_path)
print('ACTIONS', len([a for a in bpy.data.actions if a.name.startswith('RPM_')]))

frame_dir = OUT_DIR + r"\walk_world_frames"
os.makedirs(frame_dir, exist_ok=True)
scene.render.filepath = frame_dir + r"\f_"
bpy.ops.render.render(animation=True)
print('RENDER_DONE')
