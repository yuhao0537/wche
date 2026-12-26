# -*- coding: utf-8 -*-
"""纯数学参数化动作库（零 bpy 依赖，可被 Blender 烘焙脚本 / 路由 / 实时引擎共用）
姿态 P 参数约定见 action_demo.py 的 apply_pose：
  rloc[x,y,z] root 世界位移   rx root 绕 X 前俯角(负=后仰)
  hips[x,y,z] hips+chest 同步位移   spine[4], neck, head: 每节 [ax,ay,az] 度
  handL/R, footL/R: IK 目标世界坐标   hrotL/R: hand_ik 旋转 [ax,ay,az] 度
所有 clip 的 u∈[0,1]，u=0 必须是起始姿态、u=1 必须是结束姿态（保证可无缝拼接）。
"""
import math

FPS = 30.0

P0 = dict(
    rloc=[0.0, 0.0, 0.0], rx=0.0,
    hips=[0.0, 0.0, 0.0],
    torso=[0.0, 0.0, 0.0],
    spine=[[0.0, 0.0, 0.0], [0.0, 0.0, 0.0], [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]],
    neck=[0.0, 0.0, 0.0], head=[0.0, 0.0, 0.0],
    handL=[0.31, 0.0, 0.41], handR=[-0.31, 0.0, 0.41],
    hrotL=[0.0, 0.0, 0.0], hrotR=[0.0, 0.0, 0.0],
    footL=[0.10, 0.0, 0.10], footR=[-0.10, 0.0, 0.10],
)

# 骨骼量测（来自 probe_body.py）：髋关节 z=0.45，肩 z=0.71 且相对髋关节局部 (0,0,0.26)
# 腿长(髋→踝) 0.35，臂长(肩→腕) 0.326 —— IK 目标超出就会拉伸变形
HIP_Z = 0.45
SH_Z = 0.26
ARM_MAX = 0.325
LEG_MAX = 0.345
SUP_FEET_L = [0.11, 0.02, 0.07]
SUP_FEET_R = [-0.11, 0.02, 0.07]


def cp(P):
    return {
        'rloc': list(P['rloc']), 'rx': P['rx'], 'hips': list(P['hips']), 'torso': list(P['torso']),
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


def win(u, a, b, c, d):
    """0→1 (a..b) → 保持 1 (b..c) → 1→0 (c..d) 的平滑窗"""
    if u <= a or u >= d:
        return 0.0
    if u < b:
        return EASE((u - a) / (b - a))
    if u <= c:
        return 1.0
    return 1.0 - EASE((u - c) / (d - c))


def rot_x(rx_deg, v):
    r = math.radians(rx_deg)
    c, s = math.cos(r), math.sin(r)
    return [v[0], v[1] * c - v[2] * s, v[1] * s + v[2] * c]


def body_pt(rx_deg, rloc, local):
    p = rot_x(rx_deg, local)
    return [rloc[0] + p[0], rloc[1] + p[1], rloc[2] + p[2]]


def root_from_hip(rx_deg, H):
    """给定髋关节世界坐标 H 与 root 俯仰 rx，求 rloc（root 原点在双脚间地面）"""
    r = math.radians(rx_deg)
    s, c = math.sin(r), math.cos(r)
    return [H[0], H[1] + HIP_Z * s, H[2] - HIP_Z * c]


# ============================================================
# 站姿 / 蹲 / 跪 / 坐
# ============================================================
def P_rest(u):
    """站姿待机：轻微呼吸"""
    P = cp(P0)
    s = math.sin(2 * math.pi * u)
    P['spine'][2][0] += 0.8 * s
    P['spine'][3][0] += 0.6 * s
    P['head'][0] += 0.8 * math.sin(2 * math.pi * u)
    P['handL'][2] += 0.004 * s
    P['handR'][2] += 0.004 * s
    return P


def _squat_k(k):
    P = cp(P0)
    P['hips'] = [0, 0, -0.17 * k]
    P['spine'] = [[10 * k, 0, 0], [6 * k, 0, 0], [4 * k, 0, 0], [2 * k, 0, 0]]
    P['neck'] = [-4 * k, 0, 0]
    P['head'] = [-13 * k, 0, 0]
    P['handL'] = lerp3(P0['handL'], [0.24, -0.18, 0.30], k)
    P['handR'] = lerp3(P0['handR'], [-0.24, -0.18, 0.30], k)
    P['hrotL'] = [-20 * k, 0, 0]
    P['hrotR'] = [-20 * k, 0, 0]
    return P


def P_squat(u):
    return _squat_k(EASE(u))


def P_stand_up(u):
    return _squat_k(1 - EASE(u))


def _kneel_k(k):
    """单膝跪地：右膝着地、左脚在前踩地"""
    P = cp(P0)
    P['hips'] = [0, 0.02 * k, -0.21 * k]
    P['spine'] = [[5 * k, 0, 0], [3 * k, 0, 0], [2 * k, 0, 0], [1 * k, 0, 0]]
    P['neck'] = [-2 * k, 0, 0]
    P['head'] = [-7 * k, 0, 0]
    P['footL'] = lerp3(P0['footL'], [0.11, -0.20, 0.10], k)
    P['footR'] = lerp3(P0['footR'], [-0.11, 0.17, 0.07], k)
    P['handL'] = lerp3(P0['handL'], [0.13, -0.17, 0.30], k)
    P['handR'] = lerp3(P0['handR'], [-0.29, -0.02, 0.21], k)
    P['hrotL'] = [-20 * k, 0, 0]
    P['hrotR'] = [-15 * k, 0, 0]
    return P


def P_kneel(u):
    return _kneel_k(EASE(u))


def P_kneel_up(u):
    return _kneel_k(1 - EASE(u))


def _kneel2_k(k):
    """双膝跪地：两膝着地、上身直立"""
    P = cp(P0)
    P['hips'] = [0, 0.01 * k, -0.21 * k]
    P['spine'] = [[3 * k, 0, 0], [2 * k, 0, 0], [1 * k, 0, 0], [0, 0, 0]]
    P['neck'] = [-1 * k, 0, 0]
    P['head'] = [-4 * k, 0, 0]
    P['footL'] = lerp3(P0['footL'], [0.11, 0.17, 0.07], k)
    P['footR'] = lerp3(P0['footR'], [-0.11, 0.17, 0.07], k)
    P['handL'] = lerp3(P0['handL'], [0.29, -0.03, 0.23], k)
    P['handR'] = lerp3(P0['handR'], [-0.29, -0.03, 0.23], k)
    P['hrotL'] = [-10 * k, 0, 0]
    P['hrotR'] = [-10 * k, 0, 0]
    return P


def P_kneel_both(u):
    return _kneel2_k(EASE(u))


def P_kneel_both_up(u):
    return _kneel2_k(1 - EASE(u))


def _sit_k(k):
    """坐地：臀着地、两腿前伸、手撑在体侧"""
    P = cp(P0)
    P['hips'] = [0, 0.02 * k, -0.35 * k]
    P['spine'] = [[-4 * k, 0, 0], [-2 * k, 0, 0], [-1 * k, 0, 0], [0, 0, 0]]
    P['neck'] = [2 * k, 0, 0]
    P['head'] = [3 * k, 0, 0]
    P['footL'] = lerp3(P0['footL'], [0.13, -0.33, 0.075], k)
    P['footR'] = lerp3(P0['footR'], [-0.13, -0.33, 0.075], k)
    P['handL'] = lerp3(P0['handL'], [0.25, 0.03, 0.07], k)
    P['handR'] = lerp3(P0['handR'], [-0.25, 0.03, 0.07], k)
    P['hrotL'] = [-30 * k, 0, 0]
    P['hrotR'] = [-30 * k, 0, 0]
    return P


def P_sit(u):
    return _sit_k(EASE(u))


def P_rise(u):
    """坐地 → 站起"""
    return _sit_k(1 - EASE(u))


# ============================================================
# 趴下 / 俯卧撑 / 起身（沿用已验证参数）
# ============================================================
def _down_k(k):
    """k: 0 站姿 -> 1 俯卧撑高位（身体水平朝地，手/脚 IK 锁地）"""
    P = cp(P0)
    P['rx'] = 90.0 * k
    P['rloc'] = [0.0, 0.0, 0.36 * k]
    P['spine'] = [[-8 * k, 0, 0], [0, 0, 0], [0, 0, 0], [0, 0, 0]]
    P['head'] = [-45 * k, 0, 0]
    P['handL'] = lerp3(P0['handL'], [0.20, -0.74, 0.05], k)
    P['handR'] = lerp3(P0['handR'], [-0.20, -0.74, 0.05], k)
    P['footL'] = lerp3(P0['footL'], [0.11, 0.14, 0.07], k)
    P['footR'] = lerp3(P0['footR'], [-0.11, 0.14, 0.07], k)
    P['hrotL'] = [180 * k, 0, 0]
    P['hrotR'] = [180 * k, 0, 0]
    return P


def P_get_down(u):
    return _down_k(EASE(u))


def P_get_up(u):
    return _down_k(1 - EASE(u))


def P_pushup(u):
    P = _down_k(1.0)
    dz = -0.09 * (0.5 - 0.5 * math.cos(2 * math.pi * u))
    P['rloc'][2] += dz
    return P


# ============================================================
# 躺下 / 仰卧起坐 / 躺→站（root 后仰 rx=-90，髋关节位置驱动 rloc）
# ============================================================
def _supine_state():
    rx = -90.0
    H = [0.0, 0.30, 0.16]
    rloc = root_from_hip(rx, H)
    sh = [0.0, H[1] + SH_Z, H[2]]          # 肩关节近似世界位置（躯干直，局部 z 差 0.26）
    return rx, H, rloc, sh


def _lie_k(k):
    e = EASE(k)
    rx = -90.0 * e
    H = lerp3([0.0, 0.0, HIP_Z], [0.0, 0.30, 0.16], e)
    rloc = root_from_hip(rx, H)
    P = cp(P0)
    P['rx'] = rx
    P['rloc'] = rloc
    P['head'] = [0, 0, 0]          # 与 supine 基准姿态一致（situp/get_up_back 起点）
    # 手臂：肩位置 = 髋 + rx 旋转后的 (0,0,0.26)；腕偏移从「垂手」转到「仰躺贴地」
    sh = body_pt(rx, rloc, (0.0, 0.0, HIP_Z + SH_Z))
    for hkey, sgn in (('handL', 1), ('handR', -1)):
        off_rest = rot_x(rx, [sgn * 0.12, 0.0, -0.30])
        off_sup = [sgn * 0.11, -0.24, -0.08]
        off = lerp3(off_rest, off_sup, e)
        sh_side = [sh[0] + sgn * 0.19, sh[1], sh[2]]
        P[hkey] = [sh_side[0] + off[0], sh_side[1] + off[1], sh_side[2] + off[2]]
    P['footL'] = lerp3(P0['footL'], SUP_FEET_L, e)
    P['footR'] = lerp3(P0['footR'], SUP_FEET_R, e)
    return P


def P_lie_down(u):
    return _lie_k(u)


def P_situp(u):
    """仰卧起坐：从仰躺姿态卷腹起坐再回落（循环，u=0/1 都是仰躺）"""
    rx0, H, _, _ = _supine_state()
    c = 0.5 - 0.5 * math.cos(2 * math.pi * u)
    rx = rx0 + 62.0 * c
    rloc = root_from_hip(rx, H)
    P = cp(P0)
    P['rx'] = rx
    P['rloc'] = rloc
    P['footL'] = list(SUP_FEET_L)
    P['footR'] = list(SUP_FEET_R)
    P['spine'] = [[14 * c, 0, 0], [10 * c, 0, 0], [7 * c, 0, 0], [4 * c, 0, 0]]
    P['neck'] = [-3 * c, 0, 0]
    P['head'] = [-6 * c, 0, 0]
    # 肩位置近似（躯干按 rx 转，忽略脊柱前屈带来的前移）
    base = body_pt(rx, rloc, (0.0, 0.0, HIP_Z + SH_Z))
    lie_off = [0.11, -0.24, -0.08]
    reach_tgt = [0.13, 0.16, 0.31]
    sh_side_r = [base[0] + 0.19, base[1], base[2]]
    reach_off = [reach_tgt[0] - sh_side_r[0], reach_tgt[1] - sh_side_r[1], reach_tgt[2] - sh_side_r[2]]
    for hkey, sgn, roff in (('handL', 1, lie_off), ('handR', -1, [-lie_off[0], lie_off[1], lie_off[2]])):
        sh_side = [base[0] + sgn * 0.19, base[1], base[2]]
        ro = reach_off if sgn == 1 else [-reach_off[0], reach_off[1], reach_off[2]]
        off = lerp3(roff, ro, c)
        P[hkey] = [sh_side[0] + off[0], sh_side[1] + off[1], sh_side[2] + off[2]]
    P['hrotL'] = [30 * c, 0, 0]
    P['hrotR'] = [30 * c, 0, 0]
    return P


def P_get_up_back(u):
    """仰躺 → 卷腹坐起 → 蹲起站立（两段相位，u=0 仰躺，u=1 站姿）"""
    P = cp(P0)
    if u <= 0.5:
        a = u / 0.5
        e = EASE(a)
        rx = -90.0 + 90.0 * e
        H = lerp3([0.0, 0.30, 0.16], [0.0, 0.10, 0.12], e)
        rloc = root_from_hip(rx, H)
        P['rx'] = rx
        P['rloc'] = rloc
        P['footL'] = lerp3(SUP_FEET_L, [0.12, -0.20, 0.075], e)
        P['footR'] = lerp3(SUP_FEET_R, [-0.12, -0.20, 0.075], e)
        hump = math.sin(math.pi * a)
        P['spine'] = [[20 * hump, 0, 0], [14 * hump, 0, 0], [9 * hump, 0, 0], [5 * hump, 0, 0]]
        P['neck'] = [-4 * hump, 0, 0]
        P['head'] = [-7 * hump, 0, 0]
        base = body_pt(rx, rloc, (0.0, 0.0, HIP_Z + SH_Z))
        off_start_L = [0.11, -0.24, -0.08]
        off_end_L = [0.07, -0.03, -0.31]     # 坐起时手撑在身侧地面
        for hkey, sgn in (('handL', 1), ('handR', -1)):
            sh = [base[0] + sgn * 0.19, base[1], base[2]]
            o0 = [sgn * off_start_L[0], off_start_L[1], off_start_L[2]]
            o1 = [sgn * off_end_L[0], off_end_L[1], off_end_L[2]]
            off = lerp3(o0, o1, e)
            P[hkey] = [sh[0] + off[0], sh[1] + off[1], sh[2] + off[2]]
        P['hrotL'] = [180 * e, 0, 0]
        P['hrotR'] = [180 * e, 0, 0]
    else:
        b = (u - 0.5) / 0.5
        eb = EASE(b)
        H = lerp3([0.0, 0.10, 0.12], [0.0, 0.0, HIP_Z], eb)
        rloc = [0.0, H[1], H[2] - HIP_Z]
        P['rloc'] = rloc
        P['footL'] = lerp3([0.12, -0.20, 0.075], P0['footL'], eb)
        P['footR'] = lerp3([-0.12, -0.20, 0.075], P0['footR'], eb)
        lean = math.sin(math.pi * b)
        P['spine'] = [[16 * lean, 0, 0], [11 * lean, 0, 0], [7 * lean, 0, 0], [4 * lean, 0, 0]]
        P['neck'] = [-5 * lean, 0, 0]
        P['head'] = [-9 * lean, 0, 0]
        sh0 = [0.0, H[1], H[2] + SH_Z]
        for hkey, sgn in (('handL', 1), ('handR', -1)):
            sh = [sgn * 0.19, sh0[1], sh0[2]]
            o0 = [sgn * 0.07, -0.03, -0.31]
            o1 = [sgn * 0.12, 0.0, -0.30]
            off = lerp3(o0, o1, eb)
            P[hkey] = [sh[0] + off[0], sh[1] + off[1], sh[2] + off[2]]
        P['hrotL'] = [180 * (1 - eb), 0, 0]
        P['hrotR'] = [180 * (1 - eb), 0, 0]
    return P


# ============================================================
# 站立手势 / 表情动作（全部起止于 P0）
# ============================================================
def P_wave(u):
    P = cp(P0)
    E = win(u, 0.0, 0.22, 0.78, 1.0)
    P['handR'] = lerp3(P0['handR'], [-0.30, -0.08, 0.99], E)
    sw = math.sin(max(0.0, (u - 0.22) / 0.78) * 2 * math.pi * 3) * 0.045 * E
    P['handR'][0] += sw
    P['hrotR'] = [-155 * E, 0, 0]
    P['head'] = [0, -7 * E, 0]
    return P


def P_wave_both(u):
    P = cp(P0)
    E = win(u, 0.0, 0.22, 0.80, 1.0)
    P['handL'] = lerp3(P0['handL'], [0.30, -0.08, 0.99], E)
    P['handR'] = lerp3(P0['handR'], [-0.30, -0.08, 0.99], E)
    ph = max(0.0, (u - 0.22) / 0.78)
    sw = math.sin(ph * 2 * math.pi * 4) * 0.045 * E
    P['handL'][0] += sw
    P['handR'][0] += sw
    P['hrotL'] = [-155 * E, 0, 0]
    P['hrotR'] = [-155 * E, 0, 0]
    P['head'] = [4 * E, 0, 0]
    return P


def P_nod(u):
    P = cp(P0)
    E = win(u, 0.0, 0.12, 0.88, 1.0)
    amt = 0.5 - 0.5 * math.cos(2 * math.pi * 2 * u)
    P['head'] = [17 * amt * E, 0, 0]
    P['neck'] = [5 * amt * E, 0, 0]
    return P


def P_shake_head(u):
    P = cp(P0)
    E = win(u, 0.0, 0.12, 0.88, 1.0)
    s = math.sin(2 * math.pi * 3 * u) * E
    P['head'] = [2 * E, 0, 22 * s]
    P['neck'] = [0, 0, 6 * s]
    return P


def P_bow(u):
    """鞠躬：前屈靠 torso 控制骨（实测 spine_fk 前两节对上半身无效，torso 才真正带动躯干）"""
    P = cp(P0)
    k = win(u, 0.02, 0.34, 0.54, 0.98)
    P['torso'] = [56 * k, 0, 0]
    P['spine'] = [[0, 0, 0], [0, 0, 0], [8 * k, 0, 0], [6 * k, 0, 0]]
    P['rloc'] = [0, 0, -0.03 * k]            # 整身微降让膝盖微屈，直腿不拉伸
    P['footL'] = [0.10, 0.035 * k, 0.10]
    P['footR'] = [-0.10, 0.035 * k, 0.10]
    P['neck'] = [-10 * k, 0, 0]
    P['head'] = [-20 * k, 0, 0]
    P['handL'] = lerp3(P0['handL'], [0.27, -0.21, 0.34], k)
    P['handR'] = lerp3(P0['handR'], [-0.27, -0.21, 0.34], k)
    P['hrotL'] = [-15 * k, 0, 0]
    P['hrotR'] = [-15 * k, 0, 0]
    return P


def P_salute(u):
    P = cp(P0)
    E = win(u, 0.03, 0.28, 0.74, 0.98)
    P['handR'] = lerp3(P0['handR'], [-0.16, -0.20, 0.95], E)
    P['hrotR'] = [-150 * E, 0, 0]
    P['head'] = [4 * E, -5 * E, 0]
    P['spine'] = [[-2 * E, 0, 0], [0, 0, 0], [0, 0, 0], [0, 0, 0]]
    return P


def P_clap(u):
    P = cp(P0)
    E = win(u, 0.02, 0.20, 0.84, 0.98)
    ph = max(0.0, min(1.0, (u - 0.20) / 0.62))
    cp_amt = 0.5 - 0.5 * math.cos(2 * math.pi * 4 * ph)
    xc, xo = 0.035, 0.095
    x = xc + (xo - xc) * cp_amt
    P['handL'] = lerp3(P0['handL'], [x, -0.25, 0.79], E)
    P['handR'] = lerp3(P0['handR'], [-x, -0.25, 0.79], E)
    P['hrotL'] = [-110 * E, 0, 0]
    P['hrotR'] = [-110 * E, 0, 0]
    P['head'] = [5 * E, 0, 0]
    P['spine'] = [[2 * E, 0, 0], [1 * E, 0, 0], [0, 0, 0], [0, 0, 0]]
    return P


def P_point(u):
    P = cp(P0)
    E = win(u, 0.03, 0.24, 0.74, 0.98)
    P['handR'] = lerp3(P0['handR'], [-0.18, -0.30, 0.78], E)
    P['hrotR'] = [-95 * E, 0, 0]
    P['spine'] = [[2 * E, 0, -5 * E], [0, 0, -3 * E], [0, 0, 0], [0, 0, 0]]
    P['head'] = [2 * E, 0, 6 * E]
    return P


def P_stretch(u):
    P = cp(P0)
    E = win(u, 0.04, 0.36, 0.68, 0.96)
    sway = math.sin(math.pi * max(0.0, min(1.0, (u - 0.36) / 0.32))) if 0.36 < u < 0.68 else 0.0
    P['handL'] = lerp3(P0['handL'], [0.15 + 0.015 * sway, -0.02, 1.02], E)
    P['handR'] = lerp3(P0['handR'], [-0.15 + 0.015 * sway, -0.02, 1.02], E)
    P['hrotL'] = [-155 * E, 0, 0]
    P['hrotR'] = [-155 * E, 0, 0]
    P['spine'] = [[-5 * E, 0, 0], [-4 * E, 0, 0], [-3 * E, 0, 0], [-2 * E, 0, 0]]
    P['neck'] = [-3 * E, 0, 0]
    P['head'] = [-8 * E, 0, 0]
    return P


def P_shrug(u):
    P = cp(P0)
    E = win(u, 0.03, 0.26, 0.74, 0.98)
    P['handL'] = lerp3(P0['handL'], [0.47, -0.08, 0.69], E)
    P['handR'] = lerp3(P0['handR'], [-0.47, -0.08, 0.69], E)
    P['hrotL'] = [-80 * E, 0, 0]
    P['hrotR'] = [-80 * E, 0, 0]
    P['head'] = [3 * E, 8 * E, 0]
    P['neck'] = [0, 3 * E, 0]
    P['spine'] = [[1 * E, 0, 0], [0, 0, 0], [0, 0, 0], [0, 0, 0]]
    return P


def P_think(u):
    P = cp(P0)
    E = win(u, 0.03, 0.30, 0.76, 0.98)
    P['handR'] = lerp3(P0['handR'], [-0.10, -0.225, 0.90], E)
    P['hrotR'] = [-150 * E, 0, 0]
    P['handL'] = lerp3(P0['handL'], [0.06, -0.16, 0.60], E)
    P['hrotL'] = [-30 * E, 0, 0]
    P['head'] = [-3 * E, -7 * E, 0]
    P['neck'] = [-1 * E, -2 * E, 0]
    return P


def P_cheer(u):
    P = cp(P0)
    E = win(u, 0.02, 0.24, 0.80, 0.98)
    bob = (0.5 - 0.5 * math.cos(2 * math.pi * 3 * u)) * E
    # 手随身体起伏一起动（否则屈膝下沉会把手臂拉长）
    z = 0.94 - 0.055 * bob
    P['handL'] = lerp3(P0['handL'], [0.35, -0.05, z], E)
    P['handR'] = lerp3(P0['handR'], [-0.35, -0.05, z], E)
    P['hrotL'] = [-155 * E, 0, 0]
    P['hrotR'] = [-155 * E, 0, 0]
    P['hips'] = [0, 0, -0.055 * bob]
    P['head'] = [-8 * E, 0, 0]
    P['spine'] = [[-3 * E, 0, 0], [-2 * E, 0, 0], [-1 * E, 0, 0], [0, 0, 0]]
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


# ============================================================
# 动作注册表：dur = 帧数(30fps)，posture_after = 播完后的姿态状态
# ============================================================
CLIP_SPECS = {
    # name: (fn, dur_frames, posture_after, 中文说明)
    'rest':         (P_rest,         40, 'stand',  '站姿待机呼吸'),
    'squat':        (P_squat,        36, 'squat',  '蹲下'),
    'stand_up':     (P_stand_up,     24, 'stand',  '从蹲姿站起'),
    'kneel':        (P_kneel,        40, 'kneel1', '单膝跪地'),
    'kneel_up':     (P_kneel_up,     40, 'stand',  '从单膝跪地站起'),
    'kneel_both':   (P_kneel_both,   40, 'kneel2', '双膝跪地'),
    'kneel_both_up': (P_kneel_both_up, 40, 'stand', '从双膝跪地站起'),
    'sit':          (P_sit,          44, 'sit',    '坐在地上'),
    'rise':         (P_rise,         44, 'stand',  '从坐地站起'),
    'get_down':     (P_get_down,     48, 'prone',  '趴下撑地（俯卧撑高位）'),
    'get_up':       (P_get_up,       48, 'stand',  '从趴下站起'),
    'pushup':       (P_pushup,       24, 'prone',  '俯卧撑一次'),
    'lie_down':     (P_lie_down,     48, 'supine', '仰躺躺下'),
    'situp':        (P_situp,        34, 'supine', '仰卧起坐一次'),
    'get_up_back':  (P_get_up_back,  80, 'stand',  '从仰躺起身站起'),
    'wave':         (P_wave,         36, 'stand',  '右手挥手'),
    'wave_both':    (P_wave_both,    54, 'stand',  '双手挥手'),
    'nod':          (P_nod,          36, 'stand',  '点头'),
    'shake_head':   (P_shake_head,   40, 'stand',  '摇头'),
    'bow':          (P_bow,          60, 'stand',  '鞠躬'),
    'salute':       (P_salute,       48, 'stand',  '敬礼'),
    'clap':         (P_clap,         48, 'stand',  '鼓掌'),
    'point':        (P_point,        42, 'stand',  '指向/指人'),
    'stretch':      (P_stretch,      66, 'stand',  '伸懒腰'),
    'shrug':        (P_shrug,        42, 'stand',  '摊手/耸肩'),
    'think':        (P_think,        54, 'stand',  '托腮思考'),
    'cheer':        (P_cheer,        45, 'stand',  '双手欢呼'),
    'jump':         (P_jump,         30, 'stand',  '跳一下'),
}

CLIP_NAMES = list(CLIP_SPECS.keys())


def clip_seconds(name, count=1):
    return round(CLIP_SPECS[name][1] / FPS * count, 2)
