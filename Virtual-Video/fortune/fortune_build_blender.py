# -*- coding: utf-8 -*-
"""《有求必应》· 公园大树下算命摊 —— 场景 / 配饰 / 双角色表演 / 道具交互 / 相机 / 渲染
运行:
  "D:/虚拟视频/Blender/blender.exe" --background --python fortune_build_blender.py
  SKIP_RENDER=1 只出快拍（fortune/snap/*.png）
  FRAMES=a,b,c 指定只渲染某几帧（用于合成字幕验证）
"""
import bpy
import bmesh
import math
import os
import sys
import json
import random
from mathutils import Vector, Matrix, Quaternion, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
ROOTDIR = os.path.dirname(HERE)
sys.path.insert(0, ROOTDIR)
sys.path.insert(0, HERE)
import clip_library as lib
import fortune_pose as fp

TL = json.load(open(os.path.join(HERE, "timeline.json"), encoding="utf-8"))
LIPS = json.load(open(os.path.join(HERE, "lipsync.json"), encoding="utf-8"))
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

# ============================================================
# 清理赛博场景与根节点路径约束，只留小骨头（RigRoot 子树 + RigifySkeleton）
# ============================================================
keep = {orig_root, orig_arm}
stack = list(orig_root.children_recursive)
for o in stack:
    keep.add(o)
for o in list(bpy.data.objects):
    if o not in keep:
        bpy.data.objects.remove(o, do_unlink=True)

for ob in (orig_root, orig_arm):
    ob.animation_data_clear()
    ob.animation_data_create()
    for c in list(ob.constraints):
        ob.constraints.remove(c)
orig_root.location = (0, 0, 0)
orig_root.rotation_mode = 'XYZ'
orig_root.rotation_euler = (0, 0, 0)
orig_root.scale = (1, 1, 1)
orig_arm.location = (0, 0, 0)
orig_arm.rotation_euler = (0, 0, 0)
orig_arm.scale = (1, 1, 1)
orig_arm.data.pose_position = 'POSE'

# 清理隐藏集合里的 rig 控件网格（WGT-*）
for col in list(bpy.data.collections):
    if col.name.startswith('WGTS') or col.name.startswith('WGT'):
        col.hide_render = True

# ============================================================
# 材质与建模工具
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


def noise_mat(name, c1, c2, scale=10.0, rough=0.85, bump=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    bsdf.inputs['Roughness'].default_value = rough
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = scale
    nz.inputs['Detail'].default_value = 3.0
    nt.links.new(tc.outputs['Generated'], nz.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (*c1, 1.0)
    ramp.color_ramp.elements[1].color = (*c2, 1.0)
    nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    if bump > 0:
        bp = nt.nodes.new('ShaderNodeBump')
        bp.inputs['Strength'].default_value = bump
        bp.inputs['Distance'].default_value = 0.05
        nt.links.new(nz.outputs['Fac'], bp.inputs['Height'])
        nt.links.new(bp.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def assign_mat(ob, mat):
    ob.data.materials.clear()
    ob.data.materials.append(mat)


def bevel(ob, width=0.005, seg=2):
    m = ob.modifiers.new('Bev', 'BEVEL')
    m.width = width
    m.segments = seg
    m.limit_method = 'ANGLE'


def add_box(name, loc, dims, mat, rot=(0, 0, 0), bev=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    assign_mat(ob, mat)
    if bev > 0:
        bevel(ob, bev, 2)
    return ob


def add_cyl(name, loc, r, d, mat, rot=(0, 0, 0), verts=24, r2=None, bev=0.0):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d, vertices=verts, location=loc, rotation=rot)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=d, location=loc, rotation=rot)
    ob = bpy.context.active_object
    ob.name = name
    assign_mat(ob, mat)
    if bev > 0:
        bevel(ob, bev, 2)
    return ob


def add_sphere(name, loc, scale, mat, segs=20, rings=12):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, segments=segs, ring_count=rings, location=loc)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    assign_mat(ob, mat)
    bpy.ops.object.shade_smooth()
    return ob


def add_ico(name, loc, radius, scale, mat):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=radius, location=loc)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    assign_mat(ob, mat)
    bpy.ops.object.shade_smooth()
    return ob


def add_torus(name, loc, major, minor, mat, rot=(0, 0, 0), scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, major_segments=28, minor_segments=8,
                                     location=loc, rotation=rot)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    assign_mat(ob, mat)
    bpy.ops.object.shade_smooth()
    return ob


def add_rod(name, p0, p1, r0, r1, mat, verts=12):
    """从 p0 到 p1 的圆台杆"""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    mid = (p0 + p1) * 0.5
    q = d.to_track_quat('Z', 'Y')
    ob = add_cyl(name, mid, r0, d.length, mat, rot=q.to_euler(), verts=verts, r2=r1)
    return ob


FONT_KAI = bpy.data.fonts.load(r"C:\Windows\Fonts\simkai.ttf", check_existing=True)


def add_text(name, body, loc, size, mat, spacing=1.0, line_spacing=1.1, extrude=0.006, bev_depth=0.0):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    cu.font = FONT_KAI
    cu.size = size
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    cu.extrude = extrude
    cu.bevel_depth = bev_depth
    cu.bevel_resolution = 1
    cu.space_character = spacing
    cu.space_line = line_spacing
    ob = bpy.data.objects.new(name, cu)
    scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (math.radians(90), 0, 0)
    ob.data.materials.append(mat)
    return ob


def join_objects(objs, name, origin_world=None):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    ob = bpy.context.active_object
    ob.name = name
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if origin_world is not None:
        old_w = ob.matrix_world.copy()
        offset = old_w.inverted() @ Vector(origin_world)
        for v in ob.data.vertices:
            v.co -= offset
        ob.location = Vector(origin_world)
    ob.select_set(False)
    return ob


def make_empty(name, loc):
    em = bpy.data.objects.new(name, None)
    scene.collection.objects.link(em)
    em.location = loc
    return em


def parent_keep(child, parent):
    mw = child.matrix_world.copy()
    child.parent = parent
    child.matrix_parent_inverse = parent.matrix_world.inverted()
    child.matrix_world = mw


# ============================================================
# 材质库
# ============================================================
mat_grass = noise_mat('GrassGround', (0.075, 0.185, 0.04), (0.22, 0.34, 0.095), scale=28, rough=0.92)
mat_tuft1 = make_mat('GrassBlade1', (0.14, 0.28, 0.06), rough=0.85)
mat_tuft2 = make_mat('GrassBlade2', (0.23, 0.36, 0.09), rough=0.85)
mat_stone = noise_mat('StonePad', (0.33, 0.32, 0.29), (0.48, 0.46, 0.42), scale=18, rough=0.82)
mat_stone_a = make_mat('PathStoneA', (0.46, 0.45, 0.42), rough=0.8)
mat_stone_b = make_mat('PathStoneB', (0.40, 0.39, 0.36), rough=0.8)
mat_stone_c = make_mat('PathStoneC', (0.52, 0.50, 0.46), rough=0.8)
mat_bark = noise_mat('Bark', (0.095, 0.055, 0.028), (0.22, 0.135, 0.07), scale=9, rough=0.95, bump=0.45)
mat_leaf_a = make_mat('LeafDeep', (0.065, 0.20, 0.055), rough=0.72)
mat_leaf_b = make_mat('LeafMid', (0.11, 0.29, 0.075), rough=0.68)
mat_leaf_c = make_mat('LeafSun', (0.20, 0.38, 0.095), rough=0.65)
mat_bush = make_mat('BushGreen', (0.10, 0.25, 0.07), rough=0.8)
mat_fence = make_mat('FenceWhite', (0.82, 0.80, 0.73), rough=0.65)
mat_wood_bench = make_mat('BenchWood', (0.36, 0.19, 0.08), rough=0.55)
mat_iron = make_mat('IronDark', (0.035, 0.04, 0.045), rough=0.38, metal=0.6)
mat_lamp_glass = make_mat('LampGlass', (0.95, 0.85, 0.62), rough=0.2, emit=(1.0, 0.82, 0.45), emit_strength=0.6)

mat_wood_dark = make_mat('StallWoodDark', (0.13, 0.06, 0.028), rough=0.45)
mat_wood_mid = make_mat('StallWoodMid', (0.28, 0.14, 0.055), rough=0.45)
mat_gold = make_mat('GoldMetal', (0.78, 0.54, 0.16), rough=0.28, metal=0.82)
mat_gold_text = make_mat('GoldSignText', (0.88, 0.62, 0.18), rough=0.26, metal=0.65, emit=(1.0, 0.70, 0.20), emit_strength=0.45)
mat_lacquer = make_mat('BlackLacquer', (0.015, 0.013, 0.014), rough=0.22)
mat_canopy = noise_mat('CanopyCream', (0.72, 0.62, 0.44), (0.84, 0.76, 0.58), scale=35, rough=0.88)
mat_red_cloth = make_mat('ClothCrimson', (0.34, 0.025, 0.035), rough=0.78)
mat_red_valance = make_mat('ValanceRed', (0.45, 0.035, 0.04), rough=0.75)
mat_banner_white = make_mat('BannerCream', (0.90, 0.86, 0.76), rough=0.8)
mat_ink_red = make_mat('InkRed', (0.48, 0.03, 0.025), rough=0.55)
mat_lantern = make_mat('LanternRed', (0.52, 0.04, 0.025), rough=0.4, emit=(1.0, 0.16, 0.05), emit_strength=1.1)
mat_bamboo = make_mat('BambooStick', (0.80, 0.66, 0.38), rough=0.6)
mat_tube = make_mat('TubeWood', (0.25, 0.075, 0.03), rough=0.35)
mat_coin = make_mat('CopperCoin', (0.70, 0.48, 0.16), rough=0.32, metal=0.85)
mat_paper_y = make_mat('TalismanPaper', (0.90, 0.76, 0.32), rough=0.8)
mat_book_page = make_mat('BookPage', (0.88, 0.83, 0.68), rough=0.85)
mat_orb = make_mat('CrystalBall', (0.62, 0.88, 0.95), rough=0.05, metal=0.15, emit=(0.28, 0.70, 0.92), emit_strength=0.45)
mat_bagua_y = make_mat('BaguaYellow', (0.86, 0.66, 0.20), rough=0.65)
mat_compass = make_mat('CompassWood', (0.20, 0.09, 0.03), rough=0.38)
mat_ink = make_mat('InkBlack', (0.02, 0.02, 0.02), rough=0.6)

mat_lens = make_mat('SunglassLens', (0.012, 0.016, 0.022), rough=0.06, metal=0.42)
mat_frame_gold = make_mat('SunglassFrameGold', (0.82, 0.60, 0.20), rough=0.22, metal=0.88)
mat_cap = make_mat('TaoistCapIndigo', (0.035, 0.045, 0.085), rough=0.55)
mat_cap_red = make_mat('CapButtonRed', (0.62, 0.04, 0.04), rough=0.35)
mat_straw = noise_mat('StrawHat', (0.62, 0.48, 0.24), (0.80, 0.66, 0.37), scale=40, rough=0.8)
mat_straw_band = make_mat('StrawBand', (0.30, 0.07, 0.04), rough=0.65)

# ============================================================
# 公园环境
# ============================================================
# 大草地（在石板圆台 z=0 下 2.5cm）
add_box('GrassGround', (0.0, 4.0, -0.045), (60.0, 60.0, 0.04), mat_grass)

# 摊位下石板圆台（顶面 z=0）
pad = add_cyl('StallStonePad', (0.0, 0.05, -0.016), 1.62, 0.032, mat_stone, verts=64, bev=0.006)

# 公园石板路（摊位前方弧形步道）
rng = random.Random(42)
stone_mats = [mat_stone_a, mat_stone_b, mat_stone_c]
for i in range(25):
    x = -7.5 + i * 0.62
    yc = -2.12 + 0.22 * math.sin(x * 0.35)
    for row in (-1, 0, 1):
        ob = add_box(f'PathSlab_{i}_{row}', (x + rng.uniform(-0.02, 0.02), yc + row * 0.36, -0.006),
                     (0.58, 0.335, 0.032), stone_mats[(i + row) % 3],
                     rot=(0, 0, 0.22 * 0.35 * math.cos(x * 0.35) + rng.uniform(-0.03, 0.03)), bev=0.008)
# 从步道到摊位的连接石板
for j in range(2):
    add_box(f'SpurSlab_{j}', (0.95, -1.65 + j * 0.34, -0.004), (0.50, 0.30, 0.03), stone_mats[j], rot=(0, 0, 0.12), bev=0.008)

# 草簇（合并为 2 个网格）
for mi, m in enumerate((mat_tuft1, mat_tuft2)):
    bm = bmesh.new()
    for k in range(110):
        x = rng.uniform(-7.0, 7.0)
        y = rng.uniform(-5.0, 9.0)
        if (x * x + (y - 0.05) ** 2) < 1.80 ** 2:
            continue
        ypath = -2.12 + 0.22 * math.sin(x * 0.35)
        if abs(y - ypath) < 0.62:
            continue
        for b in range(5):
            ang = rng.uniform(0, 2 * math.pi)
            r0 = rng.uniform(0.0, 0.04)
            h = rng.uniform(0.05, 0.11)
            bx, by = x + r0 * math.cos(ang), y + r0 * math.sin(ang)
            tx, ty = bx + 0.03 * math.cos(ang), by + 0.03 * math.sin(ang)
            w = 0.009
            px, py = -math.sin(ang) * w, math.cos(ang) * w
            v1 = bm.verts.new((bx - px, by - py, -0.022))
            v2 = bm.verts.new((bx + px, by + py, -0.022))
            v3 = bm.verts.new((tx, ty, h))
            bm.faces.new((v1, v2, v3))
    me = bpy.data.meshes.new(f'GrassTufts_{mi}')
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(f'GrassTufts_{mi}', me)
    ob.data.materials.append(m)
    scene.collection.objects.link(ob)

# 落叶（合并为 1 个网格，多材质槽）
leaf_mats = [make_mat('DeadLeafA', (0.62, 0.38, 0.09), rough=0.8),
             make_mat('DeadLeafB', (0.42, 0.20, 0.06), rough=0.85),
             make_mat('DeadLeafC', (0.55, 0.48, 0.12), rough=0.8)]
bm = bmesh.new()
for k in range(85):
    cx = rng.gauss(-1.2, 1.4)
    cy = rng.gauss(0.7, 1.3)
    if abs(cx) < 0.45 and -0.4 < cy < 0.5:
        continue  # 别飘到桌面/大腿位置（只在地面）
    z0 = 0.004 if (cx * cx + (cy - 0.05) ** 2) < 1.62 ** 2 else -0.022
    ang = rng.uniform(0, 2 * math.pi)
    ca, sa = math.cos(ang), math.sin(ang)
    lx, ly = 0.045, 0.025
    pts = []
    for dx, dy in ((-lx, 0), (0, -ly), (lx, 0), (0, ly)):
        pts.append(bm.verts.new((cx + dx * ca - dy * sa, cy + dx * sa + dy * ca, z0 + rng.uniform(0, 0.004))))
    f = bm.faces.new(pts)
    f.material_index = k % 3
    f.smooth = True
me = bpy.data.meshes.new('FallenLeaves')
bm.to_mesh(me)
bm.free()
for m in leaf_mats:
    me.materials.append(m)
ob = bpy.data.objects.new('FallenLeaves', me)
scene.collection.objects.link(ob)


# 大树生成器
def build_tree(prefix, base, trunk_r=0.42, trunk_h=2.7, canopy_center=(-1.2, 0.95, 3.55), canopy_spread=(1.9, 1.6, 0.85), n_leaf=40, seed=1):
    r = random.Random(seed)
    bx, by, bz = base
    # 主树干（略微倾斜，分两段让曲线自然）
    p_bot = Vector((bx, by, bz - 0.05))
    p_mid = Vector((bx + 0.06, by - 0.03, bz + trunk_h * 0.55))
    p_top = Vector((canopy_center[0] + 0.15, canopy_center[1], bz + trunk_h))
    add_rod(f'{prefix}_Trunk0', p_bot, p_mid, trunk_r * 1.15, trunk_r * 0.86, mat_bark, verts=20)
    add_rod(f'{prefix}_Trunk1', p_mid, p_top, trunk_r * 0.86, trunk_r * 0.58, mat_bark, verts=18)
    # 根部板根
    for k in range(6):
        a = k * math.pi / 3 + r.uniform(-0.2, 0.2)
        p0 = Vector((bx + math.cos(a) * trunk_r * 0.65, by + math.sin(a) * trunk_r * 0.65, bz + 0.38))
        p1 = Vector((bx + math.cos(a) * trunk_r * 1.95, by + math.sin(a) * trunk_r * 1.95, bz - 0.03))
        add_rod(f'{prefix}_Root_{k}', p0, p1, 0.13, 0.045, mat_bark, verts=10)
    # 大枝 + 树冠团簇
    leaf_mats = (mat_leaf_a, mat_leaf_b, mat_leaf_c)
    cx, cy, cz = canopy_center
    sx, sy, sz = canopy_spread
    leaf_objs = []
    for k in range(8):
        ang = 2 * math.pi * k / 8 + r.uniform(-0.25, 0.25)
        reach = r.uniform(0.6, 1.05)
        tip = Vector((cx + math.cos(ang) * sx * reach * 0.78, cy + math.sin(ang) * sy * reach * 0.78,
                      cz - sz * 0.25 + r.uniform(-0.25, 0.35)))
        start = p_mid.lerp(p_top, r.uniform(0.65, 1.0))
        add_rod(f'{prefix}_Branch_{k}', start, tip, trunk_r * 0.34, trunk_r * 0.13, mat_bark, verts=10)
    for k in range(n_leaf):
        u = r.uniform(0, 2 * math.pi)
        v = r.uniform(-0.85, 0.95)
        rr = (r.random() ** 0.5)
        lx = cx + math.cos(u) * math.sqrt(max(0.0, 1 - v * v)) * sx * rr
        ly = cy + math.sin(u) * math.sqrt(max(0.0, 1 - v * v)) * sy * rr
        lz = cz + v * sz * 0.85
        rad = r.uniform(0.52, 0.88)
        mat = leaf_mats[k % 3]
        lo = add_ico(f'{prefix}_Leaf_{k}', (lx, ly, lz), rad, (1.12, 1.0, 0.78), mat)
        leaf_objs.append(lo)
    return leaf_objs


# 主大树：紧挨摊位左侧，树冠罩向摊位上方
build_tree('BigTree', (-1.68, 0.98, 0.0), trunk_r=0.40, trunk_h=2.65,
           canopy_center=(-1.25, 0.95, 3.55), canopy_spread=(1.85, 1.55, 0.85), n_leaf=46, seed=7)
# 树冠左下方补两小簇，让左侧画面树感更浓
add_ico('BigTree_LowLeaf0', (-2.35, 0.55, 2.42), 0.78, (1.15, 1.0, 0.8), mat_leaf_b)
add_ico('BigTree_LowLeaf1', (-2.65, 1.65, 2.65), 0.85, (1.1, 1.0, 0.82), mat_leaf_a)
add_ico('BigTree_LowLeaf2', (-1.85, -0.15, 2.75), 0.70, (1.15, 1.0, 0.78), mat_leaf_c)

# 背景树（中远景，丰富公园层次）
build_tree('ParkTree_R', (3.6, 3.3, -0.02), trunk_r=0.26, trunk_h=2.6,
           canopy_center=(3.7, 3.35, 3.35), canopy_spread=(1.45, 1.35, 0.8), n_leaf=22, seed=11)
for i, (tx, ty, sc) in enumerate(((-5.4, 5.2, 1.05), (-2.6, 7.2, 1.15), (1.6, 7.6, 1.1), (5.8, 6.2, 1.05), (-6.8, 1.8, 0.95), (7.2, 2.2, 1.0))):
    build_tree(f'BGTree_{i}', (tx, ty, -0.02), trunk_r=0.25 * sc, trunk_h=2.5 * sc,
               canopy_center=(tx, ty, 3.2 * sc), canopy_spread=(1.5 * sc, 1.4 * sc, 0.85 * sc), n_leaf=16, seed=100 + i)

# 灌木丛
for i, (bx, by, br) in enumerate(((-3.2, 3.2, 0.55), (-2.2, 3.8, 0.48), (1.6, 3.9, 0.52), (2.6, 4.2, 0.6),
                                   (4.5, 3.0, 0.55), (-4.5, 2.8, 0.62), (3.1, -0.4, 0.42), (-3.4, -0.8, 0.45))):
    add_ico(f'Bush_{i}', (bx, by, br * 0.48 - 0.02), br, (1.2, 1.0, 0.72), mat_bush if i % 2 else mat_leaf_b)

# 远景小山坡（柔化天际线）
for i, (hx, hy, hr) in enumerate(((-12, 24, 12), (6, 27, 14), (20, 22, 11))):
    add_ico(f'DistantHill_{i}', (hx, hy, -1.5), hr, (1.4, 1.0, 0.22), mat_bush)

# 白色公园木栅栏（bmesh 一次成型）
bm = bmesh.new()


def bm_box(bm, center, dims, mat_idx=0):
    x0, y0, z0 = center
    dx, dy, dz = dims[0] * 0.5, dims[1] * 0.5, dims[2] * 0.5
    vs = [bm.verts.new((x0 + sx * dx, y0 + sy * dy, z0 + sz * dz))
          for sx, sy, sz in ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1),
                             (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1))]
    for f in ((0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (4, 0, 3, 7)):
        face = bm.faces.new([vs[i] for i in f])
        face.material_index = mat_idx


FY = 4.65
bm_box(bm, (0, FY, 0.28), (16.0, 0.05, 0.055))
bm_box(bm, (0, FY, 0.68), (16.0, 0.05, 0.055))
n_pickets = 104
for i in range(n_pickets):
    px = -7.95 + i * (15.9 / (n_pickets - 1))
    bm_box(bm, (px, FY, 0.39), (0.065, 0.035, 0.78))
me = bpy.data.meshes.new('ParkFence')
bm.to_mesh(me)
bm.free()
me.materials.append(mat_fence)
ob = bpy.data.objects.new('ParkFence', me)
scene.collection.objects.link(ob)

# 公园长椅（右侧后方，面朝镜头偏摊位）——直接对零件世界矩阵做变换，不用父子挂接
M_bench = Matrix.Translation((2.10, 1.80, 0.0)) @ Matrix.Rotation(math.radians(-18), 4, 'Z')
bench_parts = []
for k in range(4):
    bench_parts.append(add_box(f'BenchSeat_{k}', (0, -0.15 + k * 0.095, 0.43), (1.25, 0.082, 0.028), mat_wood_bench, bev=0.004))
for k in range(3):
    bench_parts.append(add_box(f'BenchBack_{k}', (0, 0.24 + k * 0.012, 0.62 + k * 0.10), (1.25, 0.026, 0.082),
                               mat_wood_bench, rot=(math.radians(-10), 0, 0), bev=0.004))
for sx in (-0.54, 0.54):
    bench_parts.append(add_box(f'BenchLegF_{sx}', (sx, -0.14, 0.21), (0.05, 0.05, 0.42), mat_iron))
    bench_parts.append(add_box(f'BenchLegB_{sx}', (sx, 0.22, 0.32), (0.05, 0.05, 0.64), mat_iron, rot=(math.radians(-10), 0, 0)))
    bench_parts.append(add_box(f'BenchArm_{sx}', (sx, 0.04, 0.61), (0.045, 0.40, 0.03), mat_iron))
    bench_parts.append(add_box(f'BenchArmSup_{sx}', (sx, -0.10, 0.52), (0.04, 0.04, 0.16), mat_iron))
bpy.context.view_layer.update()
for p in bench_parts:
    p.matrix_world = M_bench @ p.matrix_world

# 右侧石板小路（从摊位石板台右边蜿蜒通向长椅/路灯方向）
for i in range(11):
    t = i / 10.0
    px = 1.55 + t * 2.8
    py = -0.95 + 1.55 * (t ** 1.3)
    ang = math.atan2(1.55 * 1.3 * (max(1e-3, t) ** 0.3), 2.8)
    for row in (-1, 0):
        nx, ny = -math.sin(ang) * row * 0.31, math.cos(ang) * row * 0.31
        add_box(f'SidePathSlab_{i}_{row}', (px + nx, py + ny, -0.012), (0.30, 0.29, 0.032),
                stone_mats[(i + row) % 3], rot=(0, 0, ang + 0.05 * ((i % 3) - 1)), bev=0.007)

# 公园复古路灯
LP = (2.85, 2.25)
add_cyl('LampBase', (LP[0], LP[1], 0.14), 0.12, 0.28, mat_iron, verts=16, r2=0.08)
add_cyl('LampPost', (LP[0], LP[1], 1.45), 0.055, 2.50, mat_iron, verts=16, r2=0.038)
add_cyl('LampCollar', (LP[0], LP[1], 2.68), 0.085, 0.06, mat_iron, verts=16)
add_box('LampLanternGlass', (LP[0], LP[1], 2.86), (0.20, 0.20, 0.28), mat_lamp_glass, bev=0.02)
add_cyl('LampLanternRoof', (LP[0], LP[1], 3.04), 0.18, 0.12, mat_iron, verts=4, r2=0.02, rot=(0, 0, math.radians(45)))
add_sphere('LampFinial', (LP[0], LP[1], 3.13), (0.035, 0.035, 0.045), mat_iron)

# 小花点缀
mat_flower_a = make_mat('FlowerRed', (0.85, 0.12, 0.12), rough=0.6)
mat_flower_b = make_mat('FlowerYellow', (0.95, 0.72, 0.08), rough=0.6)
for i in range(22):
    fx = rng.choice([(-2.3 + rng.uniform(-0.5, 0.5)), (3.0 + rng.uniform(-0.4, 0.4))])
    fy = rng.uniform(2.8, 3.6)
    add_sphere(f'Flower_{i}', (fx, fy, 0.04), (0.035, 0.035, 0.028), mat_flower_a if i % 2 else mat_flower_b, segs=10, rings=6)

# ============================================================
# 算命摊位（大树旁）
# ============================================================
# 4 根撑杆 + 横梁
POLE_X = 0.92
FY_POLE, BY_POLE = -0.50, 1.08
for i, (px, py) in enumerate(((-POLE_X, FY_POLE), (POLE_X, FY_POLE), (-POLE_X, BY_POLE), (POLE_X, BY_POLE))):
    add_cyl(f'StallPole_{i}', (px, py, 1.04), 0.028, 2.08, mat_wood_dark, verts=16)
# 顶横杆（x 向）
add_rod('CanopyBarFront', (-POLE_X - 0.06, FY_POLE, 2.06), (POLE_X + 0.06, FY_POLE, 2.06), 0.022, 0.022, mat_wood_dark)
add_rod('CanopyBarBack', (-POLE_X - 0.06, BY_POLE, 2.06), (POLE_X + 0.06, BY_POLE, 2.06), 0.022, 0.022, mat_wood_dark)
for sx in (-POLE_X, POLE_X):
    add_rod(f'CanopySideBar_{sx}', (sx, FY_POLE - 0.04, 2.06), (sx, BY_POLE + 0.04, 2.06), 0.02, 0.02, mat_wood_dark)

# 斜坡布棚顶（带自然微垂曲面）
bm = bmesh.new()
NX = 24
ridge_y, ridge_z = 0.29, 2.30
ey_f, ez_f = -0.62, 2.05
ey_b, ez_b = 1.20, 2.05
grid_pts = []
for j in range(11):
    t = j / 10.0  # 0 后檐 -> 1 脊 -> 2 前檐
    row = []
    for i in range(NX + 1):
        u = i / NX
        x = -1.00 + u * 2.00
        # 中间下垂一点
        sag = -0.035 * math.sin(math.pi * u) ** 2 * math.sin(math.pi * t)
        if t <= 0.5:
            tt = t / 0.5
            y = lerp_v = ey_b + (ridge_y - ey_b) * tt
            z = ez_b + (ridge_z - ez_b) * tt + sag
        else:
            tt = (t - 0.5) / 0.5
            y = ridge_y + (ey_f - ridge_y) * tt
            z = ridge_z + (ez_f - ridge_z) * tt + sag
        row.append(bm.verts.new((x, y, z)))
    grid_pts.append(row)
for j in range(10):
    for i in range(NX):
        bm.faces.new((grid_pts[j][i], grid_pts[j][i + 1], grid_pts[j + 1][i + 1], grid_pts[j + 1][i]))
me = bpy.data.meshes.new('StallCanopyMesh')
bm.to_mesh(me)
bm.free()
ob = bpy.data.objects.new('StallCanopyRoof', me)
ob.data.materials.append(mat_canopy)
sol = ob.modifiers.new('Sol', 'SOLIDIFY')
sol.thickness = 0.014
scene.collection.objects.link(ob)

# 前檐红帷幔 + 金边
add_box('CanopyValance', (0.0, -0.625, 1.985), (2.0, 0.016, 0.13), mat_red_valance, bev=0.003)
add_box('CanopyValanceTrim', (0.0, -0.635, 1.922), (2.02, 0.02, 0.018), mat_gold)
# 后檐帷幔
add_box('CanopyValanceBack', (0.0, 1.205, 1.985), (2.0, 0.016, 0.13), mat_red_valance)

# 「有求必应」招牌（黑漆金字匾，挂在后两杆之间，A 头顶上方）
PLQ_Z = 1.50
add_box('PlaqueBoard', (0.0, BY_POLE - 0.03, PLQ_Z), (1.46, 0.06, 0.37), mat_lacquer, bev=0.006)
add_box('PlaqueFrameT', (0.0, BY_POLE - 0.032, PLQ_Z + 0.177), (1.52, 0.07, 0.028), mat_gold, bev=0.004)
add_box('PlaqueFrameB', (0.0, BY_POLE - 0.032, PLQ_Z - 0.177), (1.52, 0.07, 0.028), mat_gold, bev=0.004)
for sx in (-0.735, 0.735):
    add_box(f'PlaqueFrameS_{sx}', (sx, BY_POLE - 0.032, PLQ_Z), (0.028, 0.07, 0.36), mat_gold, bev=0.004)
add_text('PlaqueText', '有求必应', (0.0, BY_POLE - 0.066, PLQ_Z - 0.006), 0.272, mat_gold_text,
         spacing=1.16, extrude=0.010, bev_depth=0.0015)

# 右侧竖幡「铁口直断」（绕横杆摆动；存静止矩阵，每帧直接写 M_anim @ M_rest）
add_cyl('BannerPoleExt', (POLE_X, FY_POLE, 2.20), 0.018, 0.32, mat_wood_mid, verts=12)
add_rod('BannerCrossbar', (POLE_X - 0.04, FY_POLE, 2.30), (POLE_X + 0.40, FY_POLE, 2.30), 0.013, 0.013, mat_wood_mid)
bx0 = POLE_X + 0.22
bparts = []
bparts.append(add_box('BannerCloth', (bx0, FY_POLE, 1.86), (0.31, 0.012, 0.78), mat_banner_white))
bparts.append(add_box('BannerBordT', (bx0, FY_POLE - 0.008, 2.242), (0.31, 0.005, 0.022), mat_ink_red))
bparts.append(add_box('BannerBordB', (bx0, FY_POLE - 0.008, 1.478), (0.31, 0.005, 0.022), mat_ink_red))
for sxx in (bx0 - 0.144, bx0 + 0.144):
    bparts.append(add_box(f'BannerBordS_{sxx}', (sxx, FY_POLE - 0.008, 1.86), (0.022, 0.005, 0.77), mat_ink_red))
bparts.append(add_text('BannerText', '铁\n口\n直\n断', (bx0, FY_POLE - 0.017, 1.86), 0.145, mat_ink_red, line_spacing=1.18, extrude=0.002))
BANNER_PIVOT = Vector((bx0, FY_POLE, 2.28))
bpy.context.view_layer.update()
BANNER_ITEMS = [(p, p.matrix_world.copy()) for p in bparts]

# 两盏红灯笼（挂前檐左右角，微风轻晃）
LANTERN_ITEMS = []
for i, sx in enumerate((-0.76, 0.76)):
    piv_pos = Vector((sx, -0.56, 2.04))
    lparts = [
        add_cyl(f'LanternStr_{i}', (sx, -0.56, 1.98), 0.004, 0.12, mat_iron, verts=8),
        add_sphere(f'LanternBody_{i}', (sx, -0.56, 1.84), (0.115, 0.115, 0.13), mat_lantern),
        add_cyl(f'LanternCapT_{i}', (sx, -0.56, 1.965), 0.058, 0.028, mat_gold, verts=16),
        add_cyl(f'LanternCapB_{i}', (sx, -0.56, 1.715), 0.055, 0.024, mat_gold, verts=16),
        add_cyl(f'LanternTassel_{i}', (sx, -0.56, 1.63), 0.012, 0.14, mat_ink_red, verts=8),
    ]
    bpy.context.view_layer.update()
    for p in lparts:
        LANTERN_ITEMS.append((p, piv_pos, p.matrix_world.copy()))


def set_world_m(ob, M):
    loc, rotq, sca = M.decompose()
    ob.location = loc
    ob.rotation_mode = 'XYZ'
    ob.rotation_euler = rotq.to_euler('XYZ')
    ob.keyframe_insert('location', frame=frame_key[0])
    ob.keyframe_insert('rotation_euler', frame=frame_key[0])


frame_key = [1]

# 圆凳（A 坐上面，坐垫顶面精确 z=0.310）
STOOL_POS = (CAST_A_BASE := TL['cast']['A']['base'])[0], TL['cast']['A']['base'][1]
SX, SY = STOOL_POS
add_cyl('StoolSeat', (SX, SY, 0.282), 0.152, 0.032, mat_wood_mid, verts=32, bev=0.005)
add_cyl('StoolCushion', (SX, SY, 0.304), 0.138, 0.012, mat_red_cloth, verts=32, bev=0.004)
for k in range(4):
    a = math.radians(45 + 90 * k)
    p0 = (SX + math.cos(a) * 0.105, SY + math.sin(a) * 0.105, 0.27)
    p1 = (SX + math.cos(a) * 0.135, SY + math.sin(a) * 0.135, 0.0)
    add_rod(f'StoolLeg_{k}', p1, p0, 0.016, 0.018, mat_wood_mid, verts=12)
add_torus('StoolRung', (SX, SY, 0.095), 0.118, 0.009, mat_wood_mid)

# 小桌（中心 (0, -0.10)，桌面 z=0.436）
TY = -0.10
T_TOP = 0.436
add_box('TableTop', (0.0, TY, 0.411), (0.72, 0.40, 0.038), mat_wood_mid, bev=0.005)
for lx in (-0.31, 0.31):
    for ly in (TY - 0.155, TY + 0.155):
        add_box(f'TableLeg_{lx}_{ly}', (lx, ly, 0.196), (0.042, 0.042, 0.392), mat_wood_dark, bev=0.003)
add_box('TableClothTop', (0.0, TY, 0.4325), (0.745, 0.425, 0.007), mat_red_cloth)
add_box('TableClothFront', (0.0, TY - 0.215, 0.355), (0.745, 0.014, 0.17), mat_red_cloth, bev=0.003)
add_box('TableClothTrimT', (0.0, TY - 0.223, 0.433), (0.75, 0.012, 0.012), mat_gold)
add_box('TableClothTrimB', (0.0, TY - 0.223, 0.272), (0.75, 0.012, 0.016), mat_gold)
add_text('TableClothText', '未卜先知', (0.0, TY - 0.226, 0.354), 0.066, mat_gold_text, spacing=1.25, extrude=0.003)

# 桌上八卦黄垫 + 罗盘（放在 A 左手落点 x=0.194 与签筒 x=-0.24 之间：x=-0.025）
BX, BY = -0.025, -0.06
add_cyl('BaguaMat', (BX, BY, T_TOP + 0.0025), 0.13, 0.005, mat_bagua_y, verts=40)
add_torus('BaguaRim', (BX, BY, T_TOP + 0.005), 0.124, 0.0035, mat_ink, scale=(1, 1, 0.5))
for k in range(8):
    ang = k * math.pi / 4
    for bar_i in range(3):
        rr = 0.106 + (bar_i - 1) * 0.0075
        cx = BX + math.cos(ang) * rr
        cy = BY + math.sin(ang) * rr
        # 三条爻（其中隔条断开）
        if bar_i == 1 and k % 2 == 1:
            for sgn in (-1, 1):
                off = 0.0065 * sgn
                add_box(f'Trigram_{k}_{bar_i}_{sgn}', (cx - math.sin(ang) * off, cy + math.cos(ang) * off, T_TOP + 0.0055),
                        (0.016, 0.004, 0.0018), mat_ink, rot=(0, 0, ang))
        else:
            add_box(f'Trigram_{k}_{bar_i}', (cx, cy, T_TOP + 0.0055), (0.018, 0.004, 0.0018), mat_ink, rot=(0, 0, ang))
# 罗盘（方外盘 + 圆内盘 + 同心环 + 磁针）
add_box('CompassOuter', (BX, BY, T_TOP + 0.009), (0.105, 0.105, 0.010), mat_compass, rot=(0, 0, 0.12), bev=0.003)
add_cyl('CompassInner', (BX, BY, T_TOP + 0.016), 0.044, 0.006, mat_bagua_y, verts=32)
for rr in (0.020, 0.032, 0.040):
    add_torus(f'CompassRing_{rr}', (BX, BY, T_TOP + 0.0195), rr, 0.0015, mat_ink, scale=(1, 1, 0.5))
add_box('CompassNeedle', (BX, BY, T_TOP + 0.021), (0.062, 0.005, 0.003), mat_ink_red, rot=(0, 0, 0.4))

# 水晶球（金托 + 微光球）
CXB, CYB = 0.26, -0.17
add_cyl('OrbStandBase', (CXB, CYB, T_TOP + 0.006), 0.034, 0.012, mat_gold, verts=24)
add_torus('OrbStandRing', (CXB, CYB, T_TOP + 0.018), 0.030, 0.006, mat_gold)
add_sphere('CrystalBall', (CXB, CYB, T_TOP + 0.056), (0.048, 0.048, 0.048), mat_orb, segs=28, rings=18)

# 铜钱三枚（平放，带方孔）
for i, (qx, qy, qa) in enumerate(((0.18, -0.24, 0.3), (0.225, -0.21, -0.5), (0.205, -0.27, 1.1))):
    add_cyl(f'Coin_{i}', (qx, qy, T_TOP + 0.002), 0.017, 0.0035, mat_coin, verts=20)
    add_box(f'CoinHole_{i}', (qx, qy, T_TOP + 0.004), (0.007, 0.007, 0.001), mat_ink, rot=(0, 0, qa))

# 黄纸符 + 朱文（平放）与毛笔
for i, (px, py, pa) in enumerate(((0.13, -0.11, 0.25), (0.155, -0.085, 0.05))):
    add_box(f'Talisman_{i}', (px, py, T_TOP + 0.0015 + i * 0.0008), (0.055, 0.105, 0.0012), mat_paper_y, rot=(0, 0, pa))
    add_box(f'TalismanInk_{i}', (px, py, T_TOP + 0.0024 + i * 0.0008), (0.008, 0.075, 0.001), mat_ink_red, rot=(0, 0, pa))
add_rod('BrushPen', (-0.04, -0.255, T_TOP + 0.006), (0.08, -0.245, T_TOP + 0.006), 0.004, 0.004, mat_wood_dark, verts=8)
add_rod('BrushTip', (0.08, -0.245, T_TOP + 0.006), (0.10, -0.243, T_TOP + 0.004), 0.005, 0.0015, mat_ink, verts=8)

# ============================================================
# 签筒 + 17 根普通签 + 1 根「上上签」（独立对象便于摇动跳出）
# ============================================================
# 根据 A 的抓握位 GRASP_H 计算签筒在桌面上的静止中心
A_BASE = Vector((TL['cast']['A']['base'][0], TL['cast']['A']['base'][1], 0.0))
A_YAW = math.radians(TL['cast']['A']['yaw'])
RzA = Matrix.Rotation(A_YAW, 4, 'Z')
gh_local_xy = Vector((fp.GRASP_H[0], fp.GRASP_H[1] - 0.025, 0.0))
tube_xy = A_BASE + RzA @ gh_local_xy
TX, TY_TUBE = tube_xy.x, tube_xy.y
print("TUBE REST XY", round(TX, 4), round(TY_TUBE, 4), "inside table?", -0.32 < TX < 0.32 and -0.26 < TY_TUBE < 0.08)

tube_parts = []
tube_parts.append(add_cyl('TubeBody', (TX, TY_TUBE, T_TOP + 0.0675), 0.042, 0.135, mat_tube, verts=24))
tube_parts.append(add_torus('TubeRimT', (TX, TY_TUBE, T_TOP + 0.131), 0.040, 0.004, mat_gold))
tube_parts.append(add_torus('TubeRimB', (TX, TY_TUBE, T_TOP + 0.008), 0.040, 0.004, mat_gold))
stick_r = random.Random(99)
for k in range(17):
    ang = 2 * math.pi * k / 17
    rad = 0.022 if k % 2 == 0 else 0.014
    sx = TX + math.cos(ang) * rad
    sy = TY_TUBE + math.sin(ang) * rad
    tilt_x = math.cos(ang) * stick_r.uniform(4, 12)
    tilt_y = math.sin(ang) * stick_r.uniform(4, 12)
    # 从筒底斜向上伸出
    h = stick_r.uniform(0.215, 0.245)
    base_p = Vector((TX + math.cos(ang) * rad * 0.5, TY_TUBE + math.sin(ang) * rad * 0.5, T_TOP + 0.02))
    dirv = Vector((math.sin(math.radians(tilt_x)), math.sin(math.radians(tilt_y)), 1.0)).normalized()
    top_p = base_p + dirv * h
    tube_parts.append(add_rod(f'TubeStick_{k}', base_p, top_p, 0.0036, 0.0036, mat_bamboo, verts=6))

FortuneTube = join_objects(tube_parts, 'FortuneTube', origin_world=(TX, TY_TUBE, T_TOP))
M_TUBE_REST = FortuneTube.matrix_world.copy()

# 幸运签（独立）：红头竹签，初始在筒内偏一侧
LuckyStick = join_objects([
    add_rod('LuckyBody', (0, 0, 0), (0, 0, 0.24), 0.0042, 0.0042, mat_bamboo, verts=8),
    add_cyl('LuckyRedTip', (0, 0, 0.218), 0.0045, 0.038, mat_ink_red, verts=8),
], 'LuckyStick', origin_world=(0, 0, 0.12))
LUCKY_LOCAL_REST = Matrix.Translation((0.010, -0.008, 0.165))  # 签中心相对筒底的位置（竹签总长 0.24，中心在筒底上方 0.165）

# ============================================================
# 配饰：墨镜（蛤蟆镜金边黑片）、瓜皮帽、顾客草帽（均建在 rest 世界空间，挂 DEF-spine.006）
# ============================================================
def build_sunglasses():
    parts = []
    eye_z = 1.005
    ly = -0.270
    for sx in (0.095, -0.095):
        # 镜片：扁球贴合眼球前表面（前面朝 -Y）
        parts.append(add_sphere(f'SGLens_{sx}', (sx, ly, eye_z), (0.080, 0.018, 0.066), mat_lens, segs=28, rings=18))
        # 金色镜框圈（torus 法向朝 Y：默认 torus 法向 +Z，绕 X 转 90°）
        parts.append(add_torus(f'SGRim_{sx}', (sx, ly - 0.003, eye_z), 0.075, 0.0048, mat_frame_gold,
                               rot=(math.radians(90), 0, 0), scale=(1.05, 0.88, 1.0)))
    # 双梁蛤蟆镜鼻梁：下弯梁 + 上横眉杆
    parts.append(add_rod('SGBrowBar', (-0.172, ly - 0.002, eye_z + 0.056), (0.172, ly - 0.002, eye_z + 0.056), 0.0038, 0.0038, mat_frame_gold, verts=8))
    parts.append(add_rod('SGBGbridge', (-0.022, ly - 0.012, eye_z + 0.028), (0.022, ly - 0.012, eye_z + 0.028), 0.0042, 0.0042, mat_frame_gold, verts=8))
    # 鼻托垫
    for sx in (0.022, -0.022):
        parts.append(add_sphere(f'SGNosePad_{sx}', (sx, ly + 0.014, eye_z - 0.012), (0.012, 0.008, 0.018), mat_gold, segs=10, rings=8))
    # 镜腿：铰链 -> 向外后方绕过颅侧 -> 耳后下钩
    for sgn in (1, -1):
        h0 = Vector((sgn * 0.172, ly - 0.004, eye_z + 0.032))
        h1 = Vector((sgn * 0.228, -0.185, eye_z + 0.035))
        h2 = Vector((sgn * 0.230, 0.055, eye_z + 0.028))
        h3 = Vector((sgn * 0.224, 0.085, eye_z - 0.028))
        parts.append(add_sphere(f'SGHinge_{sgn}', h0, (0.009, 0.009, 0.009), mat_frame_gold, segs=10, rings=8))
        parts.append(add_rod(f'SGTempleA_{sgn}', h0, h1, 0.0055, 0.0048, mat_frame_gold, verts=8))
        parts.append(add_rod(f'SGTempleB_{sgn}', h1, h2, 0.0048, 0.0045, mat_frame_gold, verts=8))
        parts.append(add_rod(f'SGTempleC_{sgn}', h2, h3, 0.0048, 0.0040, mat_cap, verts=8))
    return join_objects(parts, 'Sunglasses_A')


def build_cap():
    # 瓜皮帽：戴在颅顶偏后，六瓣瓜皮用球冠（UV 球裁下半只留上半并用 lathe）
    # 用旋转体（纬线）直接生成贴合颅顶的帽壳，帽檐圈一圈红金滚边 + 顶珠
    bm = bmesh.new()
    rings = 10
    segs = 28
    R = 0.232
    cz = 1.055
    cy = 0.025
    ring_verts = []
    for j in range(rings + 1):
        phi = (j / rings) * math.radians(52.0)  # 0 顶点到 52° 纬圈
        rr = R * math.sin(phi)
        zz = cz + R * math.cos(phi) * 0.88
        row = []
        for i in range(segs):
            th = 2 * math.pi * i / segs
            row.append(bm.verts.new((rr * math.cos(th), cy + rr * math.sin(th), zz)))
        ring_verts.append(row)
    for j in range(rings):
        for i in range(segs):
            i2 = (i + 1) % segs
            bm.faces.new((ring_verts[j][i], ring_verts[j][i2], ring_verts[j + 1][i2], ring_verts[j + 1][i]))
    me = bpy.data.meshes.new('CapMesh')
    bm.to_mesh(me)
    bm.free()
    cap_shell = bpy.data.objects.new('CapShell', me)
    scene.collection.objects.link(cap_shell)
    cap_shell.data.materials.append(mat_cap)
    for poly in cap_shell.data.polygons:
        poly.use_smooth = True
    sol = cap_shell.modifiers.new('Sol', 'SOLIDIFY')
    sol.thickness = 0.008
    parts = [cap_shell]
    # 帽口滚边圈
    phi = math.radians(52.0)
    rr = R * math.sin(phi)
    zz = cz + R * math.cos(phi) * 0.88
    parts.append(add_torus('CapBand', (0, cy, zz), rr, 0.008, mat_gold, scale=(1, 1, 1)))
    # 顶珠（红珊瑚小珠）
    parts.append(add_sphere('CapButton', (0, cy, cz + R * 0.88 + 0.012), (0.026, 0.026, 0.024), mat_cap_red, segs=16, rings=10))
    return join_objects(parts, 'Cap_A')


def build_straw_hat():
    # 草帽：宽檐圆盘 + 浅圆顶 + 红帽带，戴在小骨头 B 颅顶（略后倾）
    parts = []
    z0 = 1.145
    cy = 0.025
    brim = add_cyl('StrawBrim', (0, cy, z0), 0.355, 0.012, mat_straw, verts=40)
    bevel(brim, 0.005, 2)
    parts.append(brim)
    # 帽顶圆锥台/浅球冠
    dome = add_cyl('StrawDome', (0, cy, z0 + 0.075), 0.225, 0.15, mat_straw, verts=32, r2=0.115)
    parts.append(dome)
    cap_top = add_sphere('StrawDomeTop', (0, cy, z0 + 0.148), (0.118, 0.118, 0.032), mat_straw, segs=20, rings=10)
    parts.append(cap_top)
    parts.append(add_torus('StrawBand', (0, cy, z0 + 0.025), 0.222, 0.012, mat_straw_band, scale=(1, 1, 1.4)))
    hat = join_objects(parts, 'StrawHat_B')
    # 让草帽略歪一点：以帽底中心为原点旋转 -6° X
    hat.rotation_euler = (math.radians(-7), math.radians(5), 0)
    # 把旋转烘到顶点，保证 matrix_world 为 Identity（后面统一 attach_bone_identity）
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return hat


def attach_at_rest(ob, arm, bone_name):
    """在骨架 rest、root 位于原点时调用：保持 ob 当前的建模世界变换，刚性挂到 bone 上"""
    M_want = ob.matrix_world.copy()
    ob.parent = arm
    ob.parent_type = 'BONE'
    ob.parent_bone = bone_name
    ob.matrix_parent_inverse = Matrix.Identity(4)
    bpy.context.view_layer.update()
    ob.matrix_world = M_want
    bpy.context.view_layer.update()


# ============================================================
# 角色：重置骨架 + 复制 B + 挂配饰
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
        pb.keyframe_insert('rotation_euler', frame=1, group=pb.name)
        pb.keyframe_insert('rotation_euler', frame=NFRAMES + 1, group=pb.name)
    for side in ('L', 'R'):
        rp = rig.pose.bones.get(f'upper_arm_parent.{side}')
        if rp is not None:
            rp['IK_FK'] = 0.0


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
    for ob in [o for o in list(bpy.data.objects) if o.parent == root and o.type == 'MESH']:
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


reset_rig_pose(orig_arm)
rootA, armA = orig_root, orig_arm
rootB, armB = clone_character(rootA, armA, 'B')
reset_rig_pose(armB)
armA.location = (0, 0, 0)
armB.location = (0, 0, 0)
bpy.context.view_layer.update()

# 挂配饰（此时 rootA/rootB 均在 (0,0,0)、骨架 rest）
sunglasses = build_sunglasses()
capA = build_cap()
hatB = build_straw_hat()
attach_at_rest(sunglasses, armA, 'DEF-spine.006')
attach_at_rest(capA, armA, 'DEF-spine.006')
attach_at_rest(hatB, armB, 'DEF-spine.006')
print("SUNGLASSES world rest bbox check", tuple(round(v, 3) for v in sunglasses.location))
bpy.context.view_layer.update()
# 验证配饰世界位置是否仍在原点坐标系（rest 未移动时 Sunglasses 顶点中心应≈(0,-0.27,1.005)）
dg = bpy.context.evaluated_depsgraph_get()
se = sunglasses.evaluated_get(dg)
zs = [(se.matrix_world @ v.co).z for v in se.data.vertices]
ys = [(se.matrix_world @ v.co).y for v in se.data.vertices]
print("SUNGLASSES REST WORLD Z range", round(min(zs), 3), round(max(zs), 3), "Y range", round(min(ys), 3), round(max(ys), 3))

# 眼窝灵魂火：增强发光（墨镜后 A 看不到，B 露出亮青色幽光）
sgm = bpy.data.materials.get('SoulGlow')
if sgm and sgm.use_nodes:
    b = sgm.node_tree.nodes.get('Principled BSDF')
    if b:
        b.inputs['Base Color'].default_value = (0.25, 0.85, 1.0, 1.0)
        b.inputs['Emission'].default_value = (0.22, 0.82, 1.0, 1.0)
        b.inputs['Emission Strength'].default_value = 3.2

# 骨材质微调：骨半仙略暖白，小骨头保持原色（都保留骨骼材质）

# ============================================================
# 逐帧姿态 / 表情 / 相机烘焙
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
    root.rotation_mode = 'XYZ'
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


def char_pose_A(t):
    for c in TL['cast']['A']['clips']:
        fn, dur, _ = fp.GSEAT[c['clip']]
        if c['start'] <= t < c['end'] - 1e-9:
            u = (t - c['start']) / dur
            return fp.add_breath(fn(u), t)
    return fp.add_breath(fp.seat_static(), t)


def char_pose_B(t):
    clips = TL['cast']['B']['clips']
    for c in clips:
        d = lib.CLIP_SPECS[c['clip']][1] / 30.0
        if c['start'] <= t < c['start'] + d - 1e-9:
            u = (t - c['start']) / d
            return lib.CLIP_SPECS[c['clip']][0](u)
    a, b = 0.0, DUR
    for c in clips:
        e = c['start'] + lib.CLIP_SPECS[c['clip']][1] / 30.0
        if e <= t:
            a = max(a, e)
        if c['start'] >= t:
            b = min(b, c['start'])
    if b - a < 1e-4:
        return lib.cp(lib.P0)
    p = (t - a) / (b - a)
    cycles = max(1, int(round((b - a) / 1.3333)))
    return lib.P_rest((p * cycles) % 1.0)


# 相机（不在 TL 里的镜头对象现在新建）
cam_data = bpy.data.cameras.new('ParkCam')
cam = bpy.data.objects.new('Cam', cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.clip_start = 0.08
cam.data.clip_end = 150.0
cam.data.dof.use_dof = True
cam.data.dof.aperture_fstop = 5.6


def cam_state(t):
    shots = TL['shots']
    sh = shots[-1]
    for s in shots:
        if s['start'] <= t < s['end']:
            sh = s
            break
    p = (t - sh['start']) / max(1e-6, (sh['end'] - sh['start']))
    loc = Vector(sh['cam0']).lerp(Vector(sh['cam1']), p)
    tgt = Vector(sh['tgt0']).lerp(Vector(sh['tgt1']), p)
    lens = sh['lens0'] + (sh['lens1'] - sh['lens0']) * p
    return loc, tgt, lens


# 道具状态计算（基于手位置在循环后二次烘焙，保证零滑移）
shake_clip = [c for c in TL['cast']['A']['clips'] if c['clip'] == 'shake_sticks'][0]

for f in range(1, NFRAMES + 1):
    t = (f - 1) / FPS
    PA = char_pose_A(t)
    PB = char_pose_B(t)
    apply_pose(f, armA, rootA, TL['cast']['A']['base'], math.radians(TL['cast']['A']['yaw']), PA)
    apply_pose(f, armB, rootB, TL['cast']['B']['base'], math.radians(TL['cast']['B']['yaw']), PB)
    apply_face(f, armA, LIPS['jaw']['A'][f - 1], LIPS['blink']['A'][f - 1])
    apply_face(f, armB, LIPS['jaw']['B'][f - 1], LIPS['blink']['B'][f - 1])

    loc, tgt, lens = cam_state(t)
    cam.location = loc
    cam.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens
    cam.data.dof.focus_distance = (tgt - loc).length
    cam.keyframe_insert('location', frame=f)
    cam.keyframe_insert('rotation_euler', frame=f)
    cam.data.keyframe_insert('lens', frame=f)
    cam.data.dof.keyframe_insert('focus_distance', frame=f)

    # 幡与灯笼微风摆动（直接绕各自支点变换世界矩阵，无父子挂接误差）
    frame_key[0] = f
    sw_b = Matrix.Rotation(math.radians(3.2 * math.sin(2 * math.pi * t / 3.7)), 4, 'Y') @ Matrix.Rotation(math.radians(1.2 * math.sin(2 * math.pi * t / 3.1)), 4, 'X')
    Mb = Matrix.Translation(BANNER_PIVOT) @ sw_b @ Matrix.Translation(-BANNER_PIVOT)
    for ob, Mrest in BANNER_ITEMS:
        set_world_m(ob, Mb @ Mrest)
    for i in range(len(LANTERN_ITEMS)):
        ob, piv_pos, Mrest = LANTERN_ITEMS[i]
        idx = i // 5
        sw = Matrix.Rotation(math.radians(3.0 * math.sin(2 * math.pi * t / 3.4 + idx * 0.8)), 4, 'Y')
        Ml = Matrix.Translation(piv_pos) @ sw @ Matrix.Translation(-piv_pos)
        set_world_m(ob, Ml @ Mrest)


# 二次 pass：签筒与幸运签跟手烘焙
sc = scene
sc.render.fps = FPS
sc.frame_start = 1
sc.frame_end = NFRAMES
bpy.context.view_layer.update()

ref_grasp_u = 0.25
f_ref = int(round((shake_clip['start'] + fp.GSEAT['shake_sticks'][1] * ref_grasp_u) * FPS)) + 1
sc.frame_set(f_ref)
pb_r = armA.pose.bones['hand_ik.R']
M_HAND_REF = (armA.matrix_world @ pb_r.matrix).copy()
# 签筒原点在筒底 (TX, TY_TUBE, T_TOP)，抓握时保持水平，所以只记录相对手的平移偏置
hand_to_tube_local = M_HAND_REF.inverted() @ M_TUBE_REST
pop_state = [0.0]

for f in range(1, NFRAMES + 1):
    sc.frame_set(f)
    u = (f - 1 - shake_clip['start'] * FPS) / (fp.GSEAT['shake_sticks'][1] * FPS)
    pop = 0.0
    if 0.0 <= u <= 1.0:
        w = fp.tube_weight(u)
        pop = 0.0
        if u >= fp.LUCKY_POP_SPAN[0]:
            pop = 0.115 * fp.ease((u - fp.LUCKY_POP_SPAN[0]) / (fp.LUCKY_POP_SPAN[1] - fp.LUCKY_POP_SPAN[0]))
        if w <= 0.0:
            M_tube = M_TUBE_REST.copy()
        else:
            M_hand_now = armA.matrix_world @ armA.pose.bones['hand_ik.R'].matrix
            M_follow = M_hand_now @ hand_to_tube_local
            # 位置插值 + 四元数 slerp
            loc = M_TUBE_REST.to_translation().lerp(M_follow.to_translation(), w)
            q0 = M_TUBE_REST.to_quaternion()
            q1 = M_follow.to_quaternion()
            q = q0.slerp(q1, w)
            # 保持签筒基本竖直（只随摇动轻倾），限制倾角防止翻过桌面
            eul = q.to_euler('XYZ')
            eul.x = max(-0.35, min(0.35, eul.x))
            eul.y = max(-0.35, min(0.35, eul.y))
            M_tube = Matrix.Translation(loc) @ eul.to_matrix().to_4x4()
    else:
        # 抽完之后幸运签一直露出一截在筒里（按帧持久化：超过 shake 区间后 pop 保持 0.115）
        M_tube = M_TUBE_REST.copy()

    # 持久化 pop 高度（签跳出后保持露出一截）
    pop_state[0] = max(pop_state[0], pop)
    M_tube_decomp = M_tube
    FortuneTube.location = M_tube_decomp.to_translation()
    FortuneTube.rotation_mode = 'XYZ'
    FortuneTube.rotation_euler = M_tube_decomp.to_euler('XYZ')
    FortuneTube.keyframe_insert('location', frame=f)
    FortuneTube.keyframe_insert('rotation_euler', frame=f)

    M_st = M_tube @ LUCKY_LOCAL_REST @ Matrix.Translation((0, 0, pop_state[0]))
    LuckyStick.location = M_st.to_translation()
    LuckyStick.rotation_mode = 'XYZ'
    LuckyStick.rotation_euler = M_st.to_euler('XYZ')
    LuckyStick.keyframe_insert('location', frame=f)
    LuckyStick.keyframe_insert('rotation_euler', frame=f)


def linearize(ob_or_data):
    ad = getattr(ob_or_data, 'animation_data', None)
    if ad and ad.action:
        for fc in ad.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'


for ob in (rootA, armA, rootB, armB, cam, cam.data, FortuneTube, LuckyStick):
    linearize(ob)
for ob, _ in BANNER_ITEMS:
    linearize(ob)
for ob, _, _ in LANTERN_ITEMS:
    linearize(ob)
sc.frame_set(1)

# ============================================================
# 灯光与世界：暖阳午后公园
# ============================================================
world = bpy.data.worlds.new('ParkWorld') if scene.world is None else scene.world
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
wout = wn.new('ShaderNodeOutputWorld')
bg = wn.new('ShaderNodeBackground')
tc = wn.new('ShaderNodeTexCoord')
sep = wn.new('ShaderNodeSeparateXYZ')
ramp = wn.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].position = 0.0
ramp.color_ramp.elements[0].color = (0.62, 0.80, 0.95, 1.0)
ramp.color_ramp.elements[1].position = 0.65
ramp.color_ramp.elements[1].color = (0.24, 0.52, 0.88, 1.0)
bg.inputs['Strength'].default_value = 0.85
wl.new(tc.outputs['Generated'], sep.inputs[0])
wl.new(sep.outputs['Z'], ramp.inputs['Fac'])
wl.new(ramp.outputs['Color'], bg.inputs['Color'])
wl.new(bg.outputs[0], wout.inputs[0])


def add_sun(name, dir_from, energy, color, angle_deg):
    ld = bpy.data.lights.new(name, 'SUN')
    ld.energy = energy
    ld.color = color
    ld.angle = math.radians(angle_deg)
    ob = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(ob)
    d = -Vector(dir_from)
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return ob


def add_area(name, loc, target, energy, size, color):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = energy
    ld.size = size
    ld.color = color
    ob = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return ob


add_sun('SunWarm', (-3.8, -4.8, 7.2), 3.1, (1.0, 0.93, 0.80), 6.0)
add_area('SkyFill', (1.5, -4.2, 4.8), (0.0, 0.2, 0.8), 320.0, 5.0, (0.82, 0.90, 1.0))
add_area('SideBounce', (4.5, -1.0, 3.0), (0.0, 0.2, 0.8), 170.0, 4.0, (1.0, 0.94, 0.85))
add_area('FaceSoft', (-1.2, -2.4, 1.5), (0.0, 0.28, 0.95), 26.0, 1.6, (1.0, 0.96, 0.90))

scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 8
try:
    scene.eevee.use_gtao = True
    scene.eevee.gtao_distance = 3.0
    scene.eevee.gtao_factor = 1.25
    scene.eevee.use_bloom = True
    scene.eevee.bloom_threshold = 1.2
    scene.eevee.bloom_intensity = 0.04
    scene.eevee.bloom_radius = 4.0
except Exception as e:
    print('EEVEE setting warn:', e)

scene.render.resolution_x = 720
scene.render.resolution_y = 406
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
try:
    scene.view_settings.view_transform = 'Filmic'
    scene.view_settings.look = 'Medium High Contrast'
except Exception:
    pass
scene.view_settings.exposure = 0.15

blend_out = os.path.join(HERE, "fortune_park.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend_out)
print('SAVED', blend_out)

if SNAP_ONLY:
    snap_dir = os.path.join(HERE, "snap")
    os.makedirs(snap_dir, exist_ok=True)
    # 覆盖全部镜头预设 + 关键道具时刻
    snaps = [1.35, 4.8, 10.8, 15.0, 18.8, 26.0, 32.2, 35.6, 40.4, 41.2, 47.6, 51.2, 55.8, 60.5, 63.8, 68.5, 73.2]
    for s in snaps:
        fr = int(round(s * FPS)) + 1
        sc.frame_set(fr)
        sc.render.filepath = os.path.join(snap_dir, f"snap_{s:05.2f}.png")
        bpy.ops.render.render(write_still=True)
        print('SNAP_DONE', s)
elif os.environ.get("FRAMES"):
    frame_dir = os.path.join(HERE, "test_frames")
    os.makedirs(frame_dir, exist_ok=True)
    for s in os.environ["FRAMES"].split(','):
        fr = int(float(s))
        sc.frame_set(fr)
        sc.render.filepath = os.path.join(frame_dir, f"f_{fr:04d}.png")
        bpy.ops.render.render(write_still=True)
    print('FRAMES_DONE')
else:
    frame_dir = os.path.join(HERE, "frames")
    os.makedirs(frame_dir, exist_ok=True)
    scene.render.filepath = os.path.join(frame_dir, "f_")
    bpy.ops.render.render(animation=True)
    print('RENDER_DONE')
