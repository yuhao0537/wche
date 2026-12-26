# -*- coding: utf-8 -*-
"""骨半仙坐姿动作库（纯 Python 无 bpy）——坐在圆凳上、小桌后。
约定与 clip_library 一致：
  P['handL'/'handR'/'footL'/'footR'] 为 root 局部坐标（世界目标 = base + Rz(yaw) @ Rx(rx) @ (rloc + p)）
  所有 gesture fn(u) 满足 fn(0)=fn(1)=seat_static()，u 由 (t - start) / dur 计算（秒）。
"""
import math

# 凳子座面+坐垫高 0.306m；站立髋中心 z=0.45 → 坐姿髋中心 z≈0.362（hips 下移 -0.088）
SEAT_HIP_DZ = -0.088

SEAT_HAND_L = [0.26, -0.24, 0.46]
SEAT_HAND_R = [-0.17, -0.24, 0.46]


def cp(P):
    return {
        'rloc': list(P['rloc']), 'rx': float(P['rx']),
        'hips': list(P['hips']), 'torso': list(P['torso']),
        'spine': [list(v) for v in P['spine']],
        'neck': list(P['neck']), 'head': list(P['head']),
        'handL': list(P['handL']), 'handR': list(P['handR']),
        'hrotL': list(P['hrotL']), 'hrotR': list(P['hrotR']),
        'footL': list(P['footL']), 'footR': list(P['footR']),
    }


def lerp(a, b, t):
    return a + (b - a) * t


def lerp3(a, b, t):
    return [lerp(a[i], b[i], t) for i in range(3)]


def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def win(u, a, b, c, d):
    if u <= a or u >= d:
        return 0.0
    if u < b:
        return ease((u - a) / (b - a))
    if u <= c:
        return 1.0
    return 1.0 - ease((u - c) / (d - c))


def keytrack(u, keys):
    """分段 smoothstep 插值 keys=[(u0, [x,y,z]), ...]，u 单调递增。"""
    if u <= keys[0][0]:
        return list(keys[0][1])
    for i in range(len(keys) - 1):
        u0, v0 = keys[i]
        u1, v1 = keys[i + 1]
        if u <= u1:
            t = ease((u - u0) / max(1e-9, (u1 - u0)))
            return lerp3(v0, v1, t)
    return list(keys[-1][1])


def seat_static():
    """坐姿基准（不含呼吸，所有动作首尾精确等于它）"""
    return {
        'rloc': [0.0, 0.0, 0.0], 'rx': 0.0,
        'hips': [0.0, 0.0, SEAT_HIP_DZ],
        'torso': [2.0, 0.0, 0.0],
        'spine': [[2.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 0.0], [0.0, 0.0, 0.0]],
        'neck': [-2.0, 0.0, 0.0], 'head': [0.0, 0.0, 0.0],
        'handL': list(SEAT_HAND_L), 'handR': list(SEAT_HAND_R),
        'hrotL': [-20.0, 0.0, 0.0], 'hrotR': [-20.0, 0.0, 0.0],
        'footL': [0.12, -0.19, 0.10], 'footR': [-0.12, -0.19, 0.10],
    }


def add_breath(P, t):
    s = math.sin(2 * math.pi * t / 3.6)
    P['spine'][2][0] += 0.9 * s
    P['spine'][3][0] += 0.6 * s
    P['head'][0] += 1.2 * math.sin(2 * math.pi * t / 5.1)
    P['head'][2] += 1.8 * math.sin(2 * math.pi * t / 6.3 + 0.7)
    return P


# ============================================================
# 各坐姿动作
# ============================================================
def g_push_glasses(u):
    """推墨镜 + 微微扬下巴，半仙得意亮相"""
    P = seat_static()
    w = win(u, 0.0, 0.22, 0.78, 1.0)
    tgt = [-0.245, -0.195, 0.865]
    P['handR'] = lerp3(SEAT_HAND_R, tgt, w)
    # 推两下的小动作
    pulse = win(u, 0.25, 0.33, 0.62, 0.72)
    P['handR'][2] += 0.012 * pulse * math.sin(2 * math.pi * 5.0 * u)
    P['hrotR'] = [lerp(-20, -48, w), lerp(0, -18, w), lerp(0, 22, w)]
    P['head'][0] += -9.0 * w          # 微仰头（ax 负 = 抬头）
    P['head'][2] += 7.0 * w
    P['torso'][0] += -2.0 * w
    return P


def g_look_over(u):
    """手托下巴摩挲，上下打量顾客"""
    P = seat_static()
    w = win(u, 0.0, 0.20, 0.80, 1.0)
    chin = [-0.02, -0.17, 0.775]
    P['handR'] = lerp3(SEAT_HAND_R, chin, w)
    P['handR'][1] += 0.012 * w * math.sin(2 * math.pi * 4 * u)
    P['hrotR'] = [lerp(-20, -40, w), 0.0, lerp(0, 25, w)]
    scan = math.sin(2 * math.pi * 1.8 * u)
    P['head'][0] += (4.0 + 11.0 * scan) * w
    P['head'][1] += 10.0 * math.sin(2 * math.pi * 0.9 * u) * w
    P['head'][2] += -10.0 * w
    P['torso'][0] += 5.0 * w
    return P


def g_pinch_calc(u):
    """掐指一算：双手抬到胸前，手指捻动，念念有词"""
    P = seat_static()
    w = win(u, 0.0, 0.20, 0.80, 1.0)
    bob = math.sin(2 * math.pi * 3.2 * u)
    P['handL'] = lerp3(SEAT_HAND_L, [0.065, -0.235, 0.695], w)
    P['handR'] = lerp3(SEAT_HAND_R, [-0.075, -0.225, 0.685], w)
    P['handL'][2] += 0.012 * bob * w
    P['handR'][2] -= 0.012 * bob * w
    P['hrotL'] = [lerp(-20, -35, w), lerp(0, -38, w) + 18 * w * bob, lerp(0, 28, w)]
    P['hrotR'] = [lerp(-20, -35, w), lerp(0, 38, w) - 18 * w * bob, lerp(0, -28, w)]
    P['head'][0] += (4.0 + 3.0 * math.sin(2 * math.pi * 2.4 * u)) * w
    P['head'][1] += 9.0 * w
    P['neck'][0] += 4.0 * w
    return P


# 摇签筒关键参数：右手从桌面 SEAT_HAND_R 去抓签筒
# GRASP_H（root 局部）= (-0.175, -0.27, 0.55)
GRASP_H = [-0.175, -0.27, 0.55]
GRASP_OFF = [GRASP_H[i] - SEAT_HAND_R[i] for i in range(3)]
LIFT_OFF = [-0.015, 0.045, 0.225]


def g_shake_sticks(u):
    """摇签筒：伸右手握住签筒 → 提起 → 哗啦摇签 → 放回桌上"""
    P = seat_static()
    off = keytrack(u, [
        (0.00, [0.0, 0.0, 0.0]),
        (0.20, GRASP_OFF),
        (0.30, GRASP_OFF),
        (0.40, LIFT_OFF),
        (0.64, LIFT_OFF),
        (0.76, GRASP_OFF),
        (0.88, GRASP_OFF),
        (1.00, [0.0, 0.0, 0.0]),
    ])
    jit = win(u, 0.36, 0.43, 0.60, 0.68)
    shake_t = u * 3.2  # 秒（dur=3.2）
    off[0] += jit * 0.016 * math.sin(2 * math.pi * 9.0 * shake_t)
    off[1] += jit * 0.008 * math.cos(2 * math.pi * 7.0 * shake_t)
    off[2] += jit * 0.020 * math.sin(2 * math.pi * 11.0 * shake_t)
    P['handR'] = [SEAT_HAND_R[i] + off[i] for i in range(3)]
    P['hrotR'] = [lerp(-20, -32, win(u, 0, 0.2, 0.88, 1.0)), 0.0, 12 * win(u, 0.3, 0.4, 0.65, 0.8) * math.sin(2 * math.pi * 8 * shake_t)]
    w = win(u, 0.15, 0.30, 0.78, 0.92)
    P['head'][0] += (6.0 * w + jit * 2.0 * math.sin(2 * math.pi * 8 * shake_t))
    P['head'][1] += 8.0 * w * math.sin(2 * math.pi * 6 * shake_t)
    P['torso'][0] += 5.0 * w
    return P


def tube_weight(u):
    """签筒跟随右手的权重：0.20~0.28 手已在签筒上时才抬起权重；0.78~0.86 手放回桌面后再松手"""
    return win(u, 0.20, 0.28, 0.78, 0.86)


def g_wave_off(u):
    """摆手甩锅：手一挥，头一摇"""
    P = seat_static()
    w = win(u, 0.0, 0.20, 0.80, 1.0)
    swing = math.sin(2 * math.pi * 2.5 * u)
    P['handR'] = lerp3(SEAT_HAND_R, [-0.25, -0.22, 0.68], w)
    P['handR'][0] += 0.055 * swing * w
    P['hrotR'] = [lerp(-20, -30, w), 20 * swing * w, lerp(0, 35, w)]
    P['head'][2] += 11.0 * swing * w
    P['head'][0] += -4.0 * w
    return P


def g_point_way(u):
    """抬手往远处指路"""
    P = seat_static()
    w = win(u, 0.0, 0.22, 0.78, 1.0)
    P['handR'] = lerp3(SEAT_HAND_R, [-0.33, -0.23, 0.65], w)
    P['handR'][0] -= 0.015 * math.sin(2 * math.pi * 3 * u) * w
    P['hrotR'] = [lerp(-20, -55, w), lerp(0, 20, w), lerp(0, -35, w)]
    P['head'][2] += -16.0 * w
    P['torso'][2] += -8.0 * w
    P['torso'][0] += 6.0 * w
    return P


def g_shrug_sit(u):
    """坐姿摊手"""
    P = seat_static()
    w = win(u, 0.0, 0.22, 0.78, 1.0)
    P['handL'] = lerp3(SEAT_HAND_L, [0.29, -0.21, 0.57], w)
    P['handR'] = lerp3(SEAT_HAND_R, [-0.29, -0.21, 0.57], w)
    P['hrotL'] = [lerp(-20, -30, w), lerp(0, 45, w), 0.0]
    P['hrotR'] = [lerp(-20, -30, w), lerp(0, -45, w), 0.0]
    P['head'][1] += 8.0 * w
    P['head'][0] += -5.0 * w
    return P


def g_nod_sit(u):
    P = seat_static()
    w = win(u, 0.0, 0.2, 0.8, 1.0)
    P['head'][0] += w * (8.0 + 6.0 * math.sin(2 * math.pi * 2 * u))
    return P


def g_shake_head_sit(u):
    P = seat_static()
    w = win(u, 0.0, 0.2, 0.8, 1.0)
    P['head'][2] += w * 12.0 * math.sin(2 * math.pi * 2.2 * u)
    P['head'][0] += w * 5.0
    P['torso'][0] += w * 3.0
    return P


def g_point_sign(u):
    """抬手在头侧上方指招牌「有求必应」（不藏进大头轮廓里）"""
    P = seat_static()
    w = win(u, 0.0, 0.24, 0.78, 1.0)
    P['handR'] = lerp3(SEAT_HAND_R, [-0.28, -0.14, 0.87], w)
    P['hrotR'] = [lerp(-20, -78, w), 0.0, lerp(0, -25, w)]
    P['head'][0] += -15.0 * w
    P['head'][2] += -10.0 * w
    P['torso'][0] += -5.0 * w
    return P


GSEAT = {
    'push_glasses': (g_push_glasses, 2.00, '推墨镜亮相'),
    'look_over': (g_look_over, 2.60, '托下巴打量骨相'),
    'pinch_calc': (g_pinch_calc, 2.60, '掐指一算'),
    'shake_sticks': (g_shake_sticks, 3.20, '摇签筒抽签'),
    'wave_off': (g_wave_off, 2.00, '摆手甩锅'),
    'point_way': (g_point_way, 2.20, '抬手指路'),
    'shrug_sit': (g_shrug_sit, 1.80, '坐姿摊手'),
    'nod_sit': (g_nod_sit, 1.30, '坐姿点头'),
    'shake_head_sit': (g_shake_head_sit, 1.60, '坐姿摇头'),
    'point_sign': (g_point_sign, 2.60, '指上方招牌'),
}

# 摇签事件在摇签动作里的归一化时段（用于摇签哗啦音效 + 签支跳出）
SHAKE_RATTLE_SPAN = (0.36, 0.68)
LUCKY_POP_SPAN = (0.60, 0.76)
