# -*- coding: utf-8 -*-
"""仙侠插画 → 2.5D 贴片蒙皮活图（Blender 正交相机 + 细分平面 + 8 根 2D 骨 + 花瓣）
运行: blender.exe --background --python build_live2d.py        # 全片 192 帧
      SNAP_ONLY=1 blender.exe ...                             # 只出快照
"""
import bpy
import os
import sys
import math
import random
import numpy as np
from mathutils import Vector, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
NX = NZ = 96
FPS = 24
DUR = 8.0
NF = int(FPS * DUR)
SNAP_ONLY = os.environ.get('SNAP_ONLY', '0') == '1'

data = np.load(os.path.join(HERE, 'weights.npz'), allow_pickle=True)
Wmat = data['weights']                      # (NZ+1, NX+1, nb)
names = [str(x) for x in data['names']]
pivots = data['pivots']                     # (nb, 2) pixel coords (px, py)
NB = len(names)
print('BONES', names)

# ---------------- 重置场景 ----------------
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 12
scene.render.resolution_x = 1024
scene.render.resolution_y = 1024
scene.render.resolution_percentage = 100
scene.render.fps = FPS
scene.frame_start = 1
scene.frame_end = NF
scene.render.film_transparent = False
scene.view_settings.view_transform = 'Standard'
try:
    scene.view_settings.look = 'None'
except Exception as e:
    print('look', e)
scene.view_settings.exposure = 0.0
scene.view_settings.gamma = 1.0
scene.render.image_settings.file_format = 'PNG'

world = bpy.data.worlds.new('World')
scene.world = world
world.use_nodes = True
wbg = world.node_tree.nodes.get('Background')
wbg.inputs[0].default_value = (0, 0, 0, 1)
wbg.inputs[1].default_value = 0.0

# ---------------- 相机（正交，1:1 对原图） ----------------
camd = bpy.data.cameras.new('Cam')
camd.type = 'ORTHO'
camd.ortho_scale = 1.0
cam = bpy.data.objects.new('Cam', camd)
scene.collection.objects.link(cam)
scene.camera = cam
cam.location = (0.0, -5.0, 0.5)
cam.rotation_euler = (math.radians(90), 0.0, 0.0)


# ---------------- 材质 ----------------
def make_emit_mat(name, img_path, alpha=False):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(img_path)
    tex.image.colorspace_settings.name = 'sRGB'
    tex.interpolation = 'Linear'
    tex.extension = 'CLIP'
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Emission'])
    bsdf.inputs['Emission Strength'].default_value = 1.0
    bsdf.inputs['Roughness'].default_value = 1.0
    try:
        bsdf.inputs['Specular'].default_value = 0.0
    except Exception:
        pass
    if alpha:
        nt.links.new(tex.outputs['Alpha'], bsdf.inputs['Alpha'])
        mat.blend_method = 'BLEND'
        try:
            mat.shadow_method = 'NONE'
        except Exception:
            pass
        mat.show_transparent_back = False
        mat.use_backface_culling = False
    return mat


mat_bg = make_emit_mat('BgMat', os.path.join(HERE, 'bg_plate.png').replace('\\', '/'), alpha=False)
mat_char = make_emit_mat('CharMat', os.path.join(HERE, 'xianxia_cut_clean.png').replace('\\', '/'), alpha=True)
petal_mats = [make_emit_mat(f'Petal{i}', os.path.join(HERE, 'petals', f'petal_{c}.png').replace('\\', '/'), alpha=True)
              for i, c in enumerate('abc')]


# ---------------- 平面网格工具 ----------------
def make_plane(name, x0, x1, z0, z1, y, mat):
    me = bpy.data.meshes.new(name)
    verts = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
    faces = [(0, 1, 2, 3)]
    me.from_pydata(verts, [], faces)
    me.update()
    uv = me.uv_layers.new(name='UVMap')
    for li, (u, v) in zip(range(4), [(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[li].uv = (u, v)
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    ob.data.materials.append(mat)
    return ob


# 背景板（稍大 1.02 倍防露边）
bg = make_plane('BgPlate', -0.52, 0.52, -0.01, 1.01, 0.08, mat_bg)

# 角色细分网格（97x97 顶点）
verts = []
uvs = []
for j in range(NZ + 1):
    for i in range(NX + 1):
        verts.append((-0.5 + i / NX, 0.0, j / NZ))
        uvs.append((i / NX, j / NZ))
faces = []
for j in range(NZ):
    for i in range(NX):
        a = j * (NX + 1) + i
        b = a + 1
        c = a + (NX + 1) + 1
        d = a + (NX + 1)
        faces.append((a, b, c, d))
me = bpy.data.meshes.new('XianxiaMesh')
me.from_pydata(verts, [], faces)
me.update()
loops_uv = me.uv_layers.new(name='UVMap')
for poly in me.polygons:
    for li in poly.loop_indices:
        vi = me.loops[li].vertex_index
        loops_uv.data[li].uv = uvs[vi]
char = bpy.data.objects.new('XianxiaChar', me)
scene.collection.objects.link(char)
char.data.materials.append(mat_char)

# ---------------- 2D 骨架 ----------------
arm_data = bpy.data.armatures.new('Live2DArm')
arm = bpy.data.objects.new('Live2DArm', arm_data)
scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
arm.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
ebs = {}
for k, nm in enumerate(names):
    px, py = float(pivots[k][0]), float(pivots[k][1])
    x = px / 1024.0 - 0.5
    z = 1.0 - py / 1024.0
    eb = arm_data.edit_bones.new(nm)
    eb.head = (x, 0.0, z)
    eb.tail = (x, 0.0, z + 0.06)
    eb.roll = 0.0
    ebs[nm] = eb
for nm in names:
    if nm != 'body':
        ebs[nm].parent = ebs['body']
        ebs[nm].use_connect = False
bpy.ops.object.mode_set(mode='OBJECT')

# 顶点组权重
vgs = {nm: char.vertex_groups.new(name=nm) for nm in names}
added = 0
for j in range(NZ + 1):
    for i in range(NX + 1):
        vi = j * (NX + 1) + i
        wv = Wmat[j, i]
        for k in range(NB):
            w = float(wv[k])
            if w > 0.004:
                vgs[names[k]].add([vi], w, 'REPLACE')
                added += 1
print('WEIGHT_ASSIGN', added)

mod = char.modifiers.new('Armature', 'ARMATURE')
mod.object = arm
char.parent = arm

# ---------------- 骨骼动画 ----------------
W = 2.0 * math.pi / DUR
pbs = {nm: arm.pose.bones[nm] for nm in names}


def key_bone(nm, frame, rot_y=0.0, dx=0.0, dz=0.0):
    pb = pbs[nm]
    rest = pb.bone.matrix_local.to_quaternion()
    pb.rotation_mode = 'QUATERNION'
    q = Quaternion((0, 1, 0), rot_y)
    pb.rotation_quaternion = rest.inverted() @ q @ rest
    pb.location = rest.inverted() @ Vector((dx, 0.0, dz))
    pb.keyframe_insert('rotation_quaternion', frame=frame)
    pb.keyframe_insert('location', frame=frame)


def motions(t):
    m = {}
    m['body'] = dict(
        rot=math.radians(0.55) * math.sin(W * t) + math.radians(0.15) * math.sin(2 * W * t + 0.4),
        dx=0.004 * math.sin(W * t + 0.6), dz=0.003 * math.sin(2 * W * t))
    m['head'] = dict(
        rot=math.radians(1.7) * math.sin(2 * W * t + 0.3) + math.radians(0.7) * math.sin(W * t),
        dx=0.0, dz=0.0)
    m['hair'] = dict(
        rot=math.radians(2.6) * math.sin(2 * W * t - 0.7) + math.radians(0.9) * math.sin(3 * W * t + 0.2),
        dx=0.003 * math.sin(3 * W * t + 0.5), dz=0.0)
    m['handL'] = dict(
        rot=math.radians(7.0) * math.sin(3 * W * t) + math.radians(2.4) * math.sin(6 * W * t + 0.7),
        dx=0.0, dz=0.0)
    m['armR'] = dict(
        rot=math.radians(1.9) * math.sin(W * t + 1.2) + math.radians(0.8) * math.sin(2 * W * t + 0.1),
        dx=0.0, dz=0.002 * math.sin(2 * W * t + 0.8))
    m['clothL'] = dict(
        rot=math.radians(1.8) * math.sin(2 * W * t + 0.8) + math.radians(0.6) * math.sin(3 * W * t),
        dx=0.010 * math.sin(3 * W * t + 0.4), dz=0.004 * math.sin(2 * W * t + 1.1))
    m['clothR'] = dict(
        rot=math.radians(1.6) * math.sin(2 * W * t + 0.2) + math.radians(0.6) * math.sin(3 * W * t + 1.0),
        dx=-0.011 * math.sin(3 * W * t + 1.5), dz=0.004 * math.sin(2 * W * t + 0.5))
    m['hem'] = dict(
        rot=math.radians(0.8) * math.sin(2 * W * t + 1.3),
        dx=0.012 * math.sin(3 * W * t + 0.9) + 0.004 * math.sin(5 * W * t),
        dz=0.003 * math.sin(2 * W * t + 1.7))
    return m


# ---------------- 花瓣 ----------------
rng = random.Random(20261225)
petals = []
NPET = 26
for k in range(NPET):
    behind = k < 8
    depth = rng.uniform(0.025, 0.070) if behind else rng.uniform(-0.60, -0.03)
    size = rng.uniform(0.050, 0.105) if behind else rng.uniform(0.022, 0.052)
    mat = petal_mats[k % 3]
    ob = make_plane(f'Petal_{k:02d}', -0.5, 0.5, -0.5, 0.5, 0.0, mat)
    ob.scale = (size, 1.0, size)
    petals.append(dict(
        ob=ob, behind=behind, depth=depth,
        x0=rng.uniform(-0.48, 0.48), phase=rng.uniform(0.0, 1.0),
        speed=rng.uniform(0.050, 0.105), sway_amp=rng.uniform(0.015, 0.05),
        sway_k=rng.choice([1, 2, 3]), sway_ph=rng.uniform(0.0, 6.28),
        spin=rng.uniform(-1.4, 1.4), spin_ph=rng.uniform(0.0, 6.28),
        flip_amp=rng.uniform(0.25, 0.95), flip_k=rng.choice([1, 2]), flip_ph=rng.uniform(0.0, 6.28),
        alpha=rng.uniform(0.55, 0.95) if not behind else rng.uniform(0.35, 0.7),
    ))
    # 花瓣略透明：直接调材质 alpha 不现实（共用材质），用缩放 & 数量控制；跳过逐花瓣 alpha

# ---------------- 逐帧写动画 ----------------
for f in range(1, NF + 1):
    t = (f - 1) / FPS
    mm = motions(t)
    for nm in names:
        key_bone(nm, f, mm[nm]['rot'], mm[nm]['dx'], mm[nm]['dz'])
    for p in petals:
        z = 1.10 - ((t * p['speed'] + p['phase']) % 1.20)
        x = p['x0'] + p['sway_amp'] * math.sin(2 * math.pi * p['sway_k'] * t / DUR + p['sway_ph'])
        ob = p['ob']
        ob.location = (x, p['depth'], z)
        rx = p['flip_amp'] * math.sin(2 * math.pi * p['flip_k'] * t / DUR + p['flip_ph'])
        ry = p['spin'] * t + p['spin_ph']
        ob.rotation_euler = (rx, ry, 0.0)
        ob.keyframe_insert('location', frame=f)
        ob.keyframe_insert('rotation_euler', frame=f)


# 全部线性
def linearize(ob):
    ad = getattr(ob, 'animation_data', None)
    if ad and ad.action:
        for fc in ad.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'


for nm in names:
    pass
linearize(arm)
for p in petals:
    linearize(p['ob'])

blend_out = os.path.join(HERE, 'xianxia_live2d.blend')
bpy.ops.wm.save_as_mainfile(filepath=blend_out)
print('SAVED', blend_out)

if SNAP_ONLY:
    snap_dir = os.path.join(HERE, 'snap')
    os.makedirs(snap_dir, exist_ok=True)
    for f in (1, 25, 49, 73, 97, 121, 169):
        scene.frame_set(f)
        scene.render.filepath = os.path.join(snap_dir, f'snap_{f:03d}.png')
        bpy.ops.render.render(write_still=True)
        print('SNAP', f)
    print('SNAP_DONE')
else:
    frame_dir = os.path.join(HERE, 'frames')
    os.makedirs(frame_dir, exist_ok=True)
    scene.render.filepath = os.path.join(frame_dir, 'f_')
    bpy.ops.render.render(animation=True)
    print('RENDER_DONE')
