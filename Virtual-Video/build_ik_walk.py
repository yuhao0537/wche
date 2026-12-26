# -*- coding: utf-8 -*-
"""
程序化 IK 步态：支撑脚锁地不滑 + 摆动脚抛物线抬离地面 14cm
基于 walk_world.blend 的赛博场景，驱动 RigRoot 沿路径 + Rigify foot_ik.L/R
运行: blender.exe --background --python build_ik_walk.py
"""
import bpy
import math
import os
from mathutils import Vector, Matrix, Quaternion
from mathutils.geometry import interpolate_bezier

OUT_DIR = r"D:\虚拟视频"
bpy.ops.wm.open_mainfile(filepath=OUT_DIR + r"\walk_world.blend")
scene = bpy.context.scene
rig = bpy.data.objects['RigifySkeleton']
root = bpy.data.objects['RigRoot']
path = bpy.data.objects['WalkPath']
curve_data = path.data
spl = curve_data.splines[0]

# 清掉旧 FK 走路驱动
rig.animation_data_clear()
rig.animation_data_create()
root.animation_data_clear()
for c in list(root.constraints):
    root.constraints.remove(c)
curve_data.animation_data_clear()

# ---------- 路径弧长采样 ----------
SEG = 60
pts = []
for i in range(len(spl.bezier_points) - 1):
    a, b = spl.bezier_points[i], spl.bezier_points[i + 1]
    seg_pts = interpolate_bezier(a.co, a.handle_right, b.handle_left, b.co, SEG)
    pts.extend(seg_pts if i == 0 else seg_pts[1:])
cum = [0.0]
for i in range(1, len(pts)):
    cum.append(cum[-1] + (pts[i] - pts[i - 1]).length)
TOTAL = cum[-1]

def sample(s):
    s = max(0.0, min(TOTAL, s))
    lo, hi = 0, len(cum) - 1
    while lo < hi - 1:
        mid = (lo + hi) // 2
        if cum[mid] <= s:
            lo = mid
        else:
            hi = mid
    d = cum[hi] - cum[lo]
    t = (s - cum[lo]) / d if d > 1e-6 else 0.0
    p = pts[lo].lerp(pts[hi], t)
    tan = (pts[hi] - pts[lo]).normalized()
    return p, tan

# ---------- 步态参数 ----------
T = 150.0 / 7.0          # 一个完整左右步周期（帧），150 帧走 7 个周期
CYCLES = 7.0
STRIDE = TOTAL / CYCLES  # 每周期前进距离，与路径速度严格锁定 ≈ 0.60m
LIFT = 0.13              # 抬脚高度 13cm，明显离地
STANCE = 0.60            # 支撑相占比（其余 40% 摆动抬脚）
LEAD = 0.25              # 落地瞬间脚在身体前方 0.25*STRIDE，支撑结束落到身后 0.35*STRIDE
SIDE = 0.11              # 左右脚横向半距
ANKLE_Z = 0.10           # 脚踝静止高度

print('PATH_LEN', round(TOTAL, 3), 'STRIDE', round(STRIDE, 3), 'LIFT', LIFT, 'T', round(T, 2))

rig.animation_data_create()
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.select_all(action='DESELECT')
rig.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='POSE')

foot_l = rig.pose.bones['foot_ik.L']
foot_r = rig.pose.bones['foot_ik.R']
hips = rig.pose.bones['hips']
for b in (foot_l, foot_r, hips):
    b.rotation_mode = 'XYZ'

# 膝盖朝向修正：Rigify 腿 IK 的极向量由 thigh_ik 控制骨决定
# 左右腿极向量方向相反：左 +90°、右 -90° 膝盖朝正前；同号会让一侧变反关节（数值扫描确认）
for side, kdeg in (('L', 90.0), ('R', -90.0)):
    kpb = rig.pose.bones[f'thigh_ik.{side}']
    kpb.rotation_mode = 'XYZ'
    kpb.rotation_euler = (0, math.radians(kdeg), 0)

def foot_target(s_foot, side_sign, lift):
    """返回世界空间的脚踝目标位置：沿路径弧长 + 左右横向偏移 + 抬起高度"""
    p, tan = sample(s_foot)
    nx, ny = tan.y, -tan.x  # 路径右法线
    return Vector((p.x + side_sign * nx * SIDE,
                   p.y + side_sign * ny * SIDE,
                   ANKLE_Z + lift))

def set_fk(pb, ax=0.0, ay=0.0, az=0.0):
    """按角色局部空间 X(前倾) / Y(侧倾) / Z(扭转) 角度(度) 设置 FK 骨的四元数 basis"""
    rest = pb.bone.matrix_local.to_quaternion()
    q_arm = (Quaternion((1, 0, 0), math.radians(ax))
             @ Quaternion((0, 1, 0), math.radians(ay))
             @ Quaternion((0, 0, 1), math.radians(az)))
    pb.rotation_mode = 'QUATERNION'
    pb.rotation_quaternion = rest.inverted() @ q_arm @ rest
    pb.keyframe_insert('rotation_quaternion', frame=CUR_FRAME, group=pb.name)

# 上半身参与律动的骨骼
UPPER = ['spine_fk', 'spine_fk.001', 'spine_fk.002', 'spine_fk.003', 'neck', 'head',
         'shoulder.L', 'shoulder.R', 'upper_arm_fk.L', 'upper_arm_fk.R',
         'forearm_fk.L', 'forearm_fk.R', 'hand_fk.L', 'hand_fk.R']

# 手臂切到 FK 模式，让 upper_arm_fk 等 FK 控制骨真正生效
for side in ('L', 'R'):
    parent_pb = rig.pose.bones.get(f'upper_arm_parent.{side}')
    if parent_pb is not None:
        parent_pb['IK_FK'] = 1.0
        print('ARM_FK_MODE', side, parent_pb['IK_FK'])
    # ORG-upper_arm 上 FK 与 IK 两个 Copy Transforms 同时 influence=1，IK 会盖掉 FK → 手动关 IK 开 FK
    for orgn in (f'ORG-upper_arm.{side}', f'ORG-forearm.{side}', f'ORG-hand.{side}'):
        opb = rig.pose.bones.get(orgn)
        if not opb:
            continue
        for c in opb.constraints:
            if c.type == 'COPY_TRANSFORMS':
                if '_fk' in c.subtarget:
                    c.influence = 1.0
                    print('ARM_CONS', orgn, 'FK_ON', c.subtarget)
                elif '_ik' in c.subtarget:
                    c.influence = 0.0
                    print('ARM_CONS', orgn, 'IK_OFF', c.subtarget)

# ---------- 逐帧驱动 ----------
CUR_FRAME = 1
for f in range(1, 181):
    CUR_FRAME = f
    if f <= 150:
        s_body = TOTAL * (f - 1) / 149.0
        walking = True
    else:
        s_body = TOTAL
        walking = False

    body_p, body_tan = sample(s_body)
    yaw = math.atan2(body_tan.x, -body_tan.y)   # 模型正面 -Y 对齐切线
    root.location = body_p
    root.rotation_euler = (0, 0, yaw)
    root.keyframe_insert('location', frame=f)
    root.keyframe_insert('rotation_euler', frame=f)

    root_mat = Matrix.Translation(body_p) @ Matrix.Rotation(yaw, 4, 'Z')
    inv_root = root_mat.inverted()

    if walking:
        cycle = (f - 1) / T
        # 骨盆：步态律动的源头 —— 上下起伏(落地时下沉 5.5cm) + 左右重心转移(±2cm)
        hips.location = (0.020 * math.sin(cycle * 2.0 * math.pi),
                         0,
                         -0.055 * (1.0 - abs(math.sin(cycle * 2.0 * math.pi))))
    else:
        cycle = 0.0
        hips.location = (0, 0, 0)
    hips.keyframe_insert('location', frame=f, group='hips_bob')

    for pb, phase, side_sign in ((foot_l, 0.0, -1.0), (foot_r, 0.5, +1.0)):
        if walking:
            cyc = cycle + phase
            k = math.floor(cyc)
            u = cyc - k
            # 第 k 周期落地弧长：落地时脚在身前 LEAD*STRIDE，支撑结束移到身后 (STANCE-LEAD)*STRIDE
            # 身体始终处在两脚之间，构成三角形支撑
            s_land = (k - phase + LEAD) * STRIDE
            if u < STANCE:
                s_foot = s_land
                lift = 0.0
            else:
                w = (u - STANCE) / (1.0 - STANCE)
                smooth = 3 * w * w - 2 * w * w * w
                s_foot = s_land + STRIDE * smooth
                lift = LIFT * math.sin(math.pi * w)
            fw = foot_target(s_foot, side_sign, lift)
        else:
            # 停步：双脚并拢站定在路径终点
            fw = foot_target(TOTAL + 0.05, side_sign, 0.0)
        local = inv_root @ fw
        pb.location = local - pb.bone.head_local
        pb.keyframe_insert('location', frame=f, group=pb.name)

    # ---------- 上半身辐射律动：骨盆 → 脊柱反向补偿 → 头稳住 → 手臂对侧微摆 ----------
    pp = (f - 1) / T if walking else 0.0
    fade = 1.0 if walking else max(0.0, 1.0 - (f - 150) / 10.0)
    sw = math.sin(2.0 * math.pi * pp)             # 每周期一次：重心左右转移
    cw = math.cos(2.0 * math.pi * pp)             # 手臂前后摆相位
    sw2 = math.sin(4.0 * math.pi * pp)            # 每周期两次：上下起伏
    lag = math.sin(2.0 * math.pi * (pp - 0.06))   # 略微滞后的跟随
    nod = math.sin(4.0 * math.pi * (pp - 0.10))   # 每步一次的小点头（带延迟）

    set_fk(hips, ay=1.8 * sw * fade, az=5.0 * sw * fade)
    set_fk(rig.pose.bones['spine_fk'],     ax=1.5 + 1.2 * sw2 * fade, ay=-3.5 * sw * fade, az=-3.0 * sw * fade)
    set_fk(rig.pose.bones['spine_fk.001'], ax=1.0 + 1.0 * sw2 * fade, ay=-2.0 * sw * fade, az=-2.0 * sw * fade)
    set_fk(rig.pose.bones['spine_fk.002'], ax=0.6 * sw2 * fade, ay=-1.5 * sw * fade, az=3.0 * sw * fade)
    set_fk(rig.pose.bones['spine_fk.003'], ax=0.5 * sw2 * fade, ay=0.8 * sw * fade, az=2.0 * sw * fade)
    set_fk(rig.pose.bones['neck'],         ax=-1.2 * sw2 * fade, ay=1.2 * sw * fade, az=-2.5 * sw * fade)
    set_fk(rig.pose.bones['head'],         ax=-1.8 * sw2 * fade - 1.2 * nod * fade, ay=2.2 * sw * fade, az=-2.5 * lag * fade)
    # 手臂与对侧腿同相：左臂最前在 pp=0.5（右腿落地时），右臂相反；肘部前摆时多屈一点
    set_fk(rig.pose.bones['shoulder.L'],     ax=3.0 * cw * fade, ay=1.5 * sw2 * fade)
    set_fk(rig.pose.bones['shoulder.R'],     ax=-3.0 * cw * fade, ay=1.5 * sw2 * fade)
    # 手臂：rest 是斜外下的 A-pose，加 ay 常量内收让手臂贴身，再前后摆
    set_fk(rig.pose.bones['upper_arm_fk.L'], ax=14.0 * cw * fade, ay=12.0 * fade, az=1.5 * sw * fade)
    set_fk(rig.pose.bones['upper_arm_fk.R'], ax=-14.0 * cw * fade, ay=-12.0 * fade, az=-1.5 * sw * fade)
    set_fk(rig.pose.bones['forearm_fk.L'],   ax=-(10.0 + 8.0 * (0.5 - 0.5 * cw)) * fade)
    set_fk(rig.pose.bones['forearm_fk.R'],   ax=-(10.0 + 8.0 * (0.5 + 0.5 * cw)) * fade)
    set_fk(rig.pose.bones['hand_fk.L'],      ax=3.0 * cw * fade)
    set_fk(rig.pose.bones['hand_fk.R'],      ax=-3.0 * cw * fade)

# 平滑处理：脚的支撑段必须保持恒定（用 LINEAR 避免缓动造成微小滑动）
for ad in (root.animation_data, rig.animation_data):
    if ad and ad.action:
        for fc in ad.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'

# 相机固定机位，完整覆盖路径
cam = bpy.data.objects['Cam']
cam.location = (0.0, -5.6, 2.35)
target = Vector((0.0, 0.1, 0.60))
cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam.data.lens = 36

scene.frame_start = 1
scene.frame_end = 180
scene.render.fps = 30
scene.render.resolution_x = 960
scene.render.resolution_y = 540
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 24

blend_out = OUT_DIR + r"\ik_walk_world.blend"
bpy.ops.wm.save_as_mainfile(filepath=blend_out)
print('SAVED', blend_out)

frame_dir = OUT_DIR + r"\ik_walk_frames"
if os.environ.get('SKIP_RENDER') == '1':
    print('RENDER_SKIPPED')
else:
    os.makedirs(frame_dir, exist_ok=True)
    scene.render.filepath = frame_dir + r"\f_"
    bpy.ops.render.render(animation=True)
    print('RENDER_DONE')
