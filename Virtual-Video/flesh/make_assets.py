# -*- coding: utf-8 -*-
"""仙侠插画 → 2.5D 贴片皮肤素材准备
1) 背景修复（去掉人物）bg_plate.png
2) 花瓣贴图 petals/*.png
3) 平面网格顶点权重 weights.npz（按原图像素区域划分到 8 根 2D 骨）
"""
import os
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
W = H = 1024
NX = NZ = 96          # 网格分段数（顶点 (NX+1)*(NZ+1)）

src = np.array(Image.open(os.path.join(HERE, 'xianxia_src.png')).convert('RGB'))
cut = np.array(Image.open(os.path.join(HERE, 'xianxia_cut.png')).convert('RGBA'))
alpha = cut[:, :, 3]
# 清理低 alpha 雾气残留：smoothstep(8,55)
_af = alpha.astype(np.float32) / 255.0
_t = np.clip((_af * 255.0 - 8.0) / 47.0, 0.0, 1.0)
_af2 = _t * _t * (3 - 2 * _t)
alpha = (_af2 * 255.0).astype(np.uint8)
cut = cut.copy(); cut[:, :, 3] = alpha
Image.fromarray(cut).save(os.path.join(HERE, 'xianxia_cut_clean.png'))

# ---------------- 1) 背景修复 ----------------
mask = (alpha > 10).astype(np.uint8) * 255
kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (35, 35))
mask_d = cv2.dilate(mask, kernel)
bg_bgr = cv2.inpaint(cv2.cvtColor(src, cv2.COLOR_RGB2BGR), mask_d, 15, cv2.INPAINT_TELEA)
bg = cv2.cvtColor(bg_bgr, cv2.COLOR_BGR2RGB)
bg = cv2.GaussianBlur(bg, (0, 0), 7.0)
Image.fromarray(bg).save(os.path.join(HERE, 'bg_plate.png'))
print('BG_PLATE saved')

# ---------------- 2) 花瓣贴图 ----------------
pdir = os.path.join(HERE, 'petals')
os.makedirs(pdir, exist_ok=True)


def make_petal(name, tint):
    S = 128
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pts = [(64, 8), (84, 26), (98, 58), (90, 92), (64, 118), (44, 96), (30, 62), (40, 30)]
    d.polygon(pts, fill=tint + (255,))
    d.ellipse((48, 34, 80, 92), fill=(255, 248, 252, 190))
    d.line([(64, 20), (62, 100)], fill=tint + (120,), width=2)
    im = im.filter(ImageFilter.GaussianBlur(1.3))
    im.save(os.path.join(pdir, name))


make_petal('petal_a.png', (255, 226, 236))
make_petal('petal_b.png', (255, 205, 222))
make_petal('petal_c.png', (255, 240, 247))
print('PETALS saved')

# ---------------- 3) 顶点权重 ----------------
xs = np.linspace(-0.5, 0.5, NX + 1)
zs = np.linspace(0.0, 1.0, NZ + 1)
PX = np.broadcast_to(((xs + 0.5) * W - 0.5)[None, :], (NZ + 1, NX + 1)).astype(np.float64)
PY = np.broadcast_to(((1.0 - zs) * H - 0.5)[:, None], (NZ + 1, NX + 1)).astype(np.float64)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def polyline_dist(pts):
    d = np.full(PX.shape, 1e9)
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        vx, vy = x1 - x0, y1 - y0
        L2 = vx * vx + vy * vy
        t = np.clip(((PX - x0) * vx + (PY - y0) * vy) / L2, 0.0, 1.0)
        d = np.minimum(d, np.hypot(PX - (x0 + t * vx), PY - (y0 + t * vy)))
    return d


# 采样抠图颜色（找头发暗色区域）
ix = np.clip(PX.astype(int), 0, W - 1)
iy = np.clip(PY.astype(int), 0, H - 1)
rgb = cut[iy, ix, :3].astype(np.float64)
lum = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
a_v = alpha[iy, ix].astype(np.float64)

# --- head：头/脸/发髻（椭圆） ---
d_head = np.hypot((PX - 512) / 92.0, (PY - 158) / 98.0)
w_head = smoothstep(1.12, 0.80, d_head) * 0.95

# --- hair：右侧长发尾（暗色 + 区域 + 沿长度渐强） ---
xm = smoothstep(520, 565, PX) * smoothstep(790, 710, PX)
ym = smoothstep(120, 185, PY) * smoothstep(480, 400, PY)
dark = smoothstep(150, 90, lum) * (a_v > 100)
w_hair = xm * ym * dark * 0.90 * (1.0 - w_head * 0.6)

# --- handL：她抬起的右手（小臂+手掌，绕肘微转） ---
pts_hand = [(354, 384), (330, 350), (306, 318), (282, 296), (262, 288)]
w_hand = smoothstep(60, 26, polyline_dist(pts_hand)) * 0.93
w_hand *= (1.0 - smoothstep(385, 440, PX)) * (1.0 - smoothstep(405, 470, PY))

# --- armR：她另一条手臂（肩→肘→腕） ---
pts_armR = [(592, 286), (638, 368), (698, 456), (738, 506), (754, 528)]
w_arm = smoothstep(66, 34, polyline_dist(pts_armR)) * 0.82
w_arm *= smoothstep(550, 590, PX)

# --- clothL：左侧大袖+左摆（绕腰部左） ---
w_clothL = (1.0 - smoothstep(300, 452, PX)) * smoothstep(300, 410, PY) * 0.80

# --- clothR：右侧大裙摆（绕腰部右） ---
w_clothR = smoothstep(560, 700, PX) * smoothstep(380, 530, PY) * 0.80

# --- hem：下摆风摆（整条裙底） ---
w_hem = smoothstep(670, 860, PY) * 0.70

raw = np.stack([w_head, w_hair, w_hand, w_arm, w_clothL, w_clothR, w_hem], axis=-1)
total = raw.sum(axis=-1, keepdims=True)
scale = np.where(total > 0.96, 0.96 / np.maximum(total, 1e-6), 1.0)
raw = raw * scale
w_body = np.clip(1.0 - raw.sum(axis=-1), 0.0, 1.0)[..., None]
Wmat = np.concatenate([w_body, raw], axis=-1)
names = ['body', 'head', 'hair', 'handL', 'armR', 'clothL', 'clothR', 'hem']
pivots = {
    'body': (505, 450), 'head': (508, 222), 'hair': (568, 165), 'handL': (354, 384),
    'armR': (592, 286), 'clothL': (436, 386), 'clothR': (592, 430), 'hem': (505, 690),
}
np.savez(os.path.join(HERE, 'weights.npz'), weights=Wmat.astype(np.float32),
         names=np.array(names), pivots=np.array([pivots[n] for n in names]))
for i, n in enumerate(names):
    w = Wmat[:, :, i]
    print(f'WEIGHT {n:7s} max={w.max():.2f} mean={w.mean():.3f} verts>0.2={(w>0.2).sum()}')

# 调试：把主导骨区域直接画在 97x97 小图上放大保存（仅看区域分布，不叠 alpha）
colors = {'body': (200,200,200), 'head': (255,120,120), 'hair': (150,90,40), 'handL': (0,220,120),
          'armR': (0,160,255), 'clothL': (255,170,0), 'clothR': (170,90,255), 'hem': (255,60,200)}
dom = Wmat.argmax(axis=-1)
mini = np.zeros((NZ + 1, NX + 1, 3), np.uint8)
for i2, n in enumerate(names):
    mini[dom == i2] = colors[n]
Image.fromarray(mini).resize((W, H), Image.NEAREST).save(os.path.join(HERE, 'weights_debug.png'))
print('WEIGHTS saved + debug')
