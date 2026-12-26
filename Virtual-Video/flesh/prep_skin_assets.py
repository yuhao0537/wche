# -*- coding: utf-8 -*-
"""仙侠插画 → 2.5D 贴片皮肤素材准备 v2
- rembg 输出是预乘 alpha → 还原直通 RGB + 向透明区外扩边缘颜色，消除黑边
- 背景修补虚化 bg_plate.png
- 柔边花瓣贴图 petals/petal_*.png（RGB 全程有值，仅 alpha 变化）
- 97x97 平面网格顶点权重 weights.npz（8 根 2D 骨）
"""
import os
import numpy as np
import cv2
from scipy import ndimage
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
W = H = 1024
NX = NZ = 96

src = np.array(Image.open(os.path.join(HERE, 'xianxia_src.png')).convert('RGB')).astype(np.float32)
cut = np.array(Image.open(os.path.join(HERE, 'xianxia_cut.png')).convert('RGBA')).astype(np.float32)

# ---------------- 1) 还原直通 RGB（去预乘）+ 边缘外扩 ----------------
a = cut[:, :, 3] / 255.0
rgb_straight = np.clip(cut[:, :, :3] / np.maximum(a[..., None], 1e-3), 0.0, 255.0)
t = np.clip((cut[:, :, 3] - 4.0) / 30.0, 0.0, 1.0)
alpha_clean = (t * t * (3 - 2 * t) * 255.0).astype(np.uint8)
known = alpha_clean > 8
indices = ndimage.distance_transform_edt(~known, return_distances=False, return_indices=True)
rgb_filled = np.clip(rgb_straight[indices[0], indices[1]], 0, 255).astype(np.uint8)
cut_clean = np.dstack([rgb_filled, alpha_clean])
Image.fromarray(cut_clean, 'RGBA').save(os.path.join(HERE, 'xianxia_cut_clean.png'))
print('CUT_CLEAN saved; known frac', round(float(known.mean()), 3))

# ---------------- 2) 背景修补 ----------------
mask = (alpha_clean > 8).astype(np.uint8) * 255
kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (33, 33))
mask_d = cv2.dilate(mask, kernel)
bg_bgr = cv2.inpaint(cv2.cvtColor(src.astype(np.uint8), cv2.COLOR_RGB2BGR), mask_d, 15, cv2.INPAINT_TELEA)
bg = cv2.cvtColor(bg_bgr, cv2.COLOR_BGR2RGB)
bg = cv2.GaussianBlur(bg, (0, 0), 7.0)
Image.fromarray(bg).save(os.path.join(HERE, 'bg_plate.png'))
print('BG_PLATE saved')

# ---------------- 3) 花瓣贴图（numpy 柔边水滴形） ----------------
pdir = os.path.join(HERE, 'petals')
os.makedirs(pdir, exist_ok=True)


def make_petal(name, base_rgb, edge_rgb, tilt_deg):
    S = 128
    yy, xx = np.mgrid[-1:1:S * 1j, -1:1:S * 1j]
    ang = np.deg2rad(tilt_deg)
    xr = xx * np.cos(ang) + yy * np.sin(ang)
    yr = -xx * np.sin(ang) + yy * np.cos(ang)
    width = 0.46 * (1.0 - 0.30 * yr)
    d = np.sqrt((xr / np.maximum(width, 1e-3)) ** 2 + (yr / 0.74) ** 2)
    al = 1.0 - np.clip((d - 0.78) / 0.26, 0.0, 1.0)
    al = al * al * (3 - 2 * al)
    notch = 1.0 - 0.75 * np.exp(-((xr / 0.06) ** 2 + ((yr + 0.86) / 0.16) ** 2))
    al = np.clip(al * notch, 0.0, 1.0)
    grad = np.clip(1.0 - np.sqrt(xr ** 2 + yr ** 2) * 0.55, 0.0, 1.0)[..., None]
    rgb = np.array(base_rgb, np.float32) * grad + np.array(edge_rgb, np.float32) * (1 - grad)
    vein = np.exp(-(xr / 0.025) ** 2)
    rgb = rgb * (1 - 0.10 * vein[..., None])
    out = np.dstack([np.clip(rgb, 0, 255).astype(np.uint8), (al * 255).astype(np.uint8)])
    Image.fromarray(out, 'RGBA').save(os.path.join(pdir, name))
    print('PETAL', name, 'alpha_frac', round(float((al > 0.2).mean()), 3))


make_petal('petal_a.png', (255, 248, 250), (255, 206, 224), -24)
make_petal('petal_b.png', (255, 238, 244), (252, 178, 205), 18)
make_petal('petal_c.png', (255, 252, 252), (255, 220, 234), 38)

# ---------------- 4) 顶点权重 ----------------
xs = np.linspace(-0.5, 0.5, NX + 1)
zs = np.linspace(0.0, 1.0, NZ + 1)
PX = np.broadcast_to(((xs + 0.5) * W - 0.5)[None, :], (NZ + 1, NX + 1))
PY = np.broadcast_to(((1.0 - zs) * H - 0.5)[:, None], (NZ + 1, NX + 1))


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def polyline_dist(pts):
    d = np.full(PX.shape, 1e9)
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        vx, vy = x1 - x0, y1 - y0
        L2 = vx * vx + vy * vy
        tt = np.clip(((PX - x0) * vx + (PY - y0) * vy) / L2, 0.0, 1.0)
        d = np.minimum(d, np.hypot(PX - (x0 + tt * vx), PY - (y0 + tt * vy)))
    return d


ix = np.clip(PX.astype(int), 0, W - 1)
iy = np.clip(PY.astype(int), 0, H - 1)
rgb_s = cut_clean[iy, ix, :3].astype(np.float64)
lum = 0.299 * rgb_s[:, :, 0] + 0.587 * rgb_s[:, :, 1] + 0.114 * rgb_s[:, :, 2]
a_v = alpha_clean[iy, ix].astype(np.float64)

d_head = np.hypot((PX - 512) / 92.0, (PY - 158) / 98.0)
w_head = smoothstep(1.12, 0.80, d_head) * 0.95
xm = smoothstep(520, 565, PX) * smoothstep(790, 710, PX)
ym = smoothstep(120, 185, PY) * smoothstep(480, 400, PY)
dark = smoothstep(165, 95, lum) * (a_v > 80)
w_hair = xm * ym * dark * 0.90 * (1.0 - w_head * 0.6)
pts_hand = [(354, 384), (330, 350), (306, 318), (282, 296), (262, 288)]
w_hand = smoothstep(60, 26, polyline_dist(pts_hand)) * 0.93
w_hand *= (1.0 - smoothstep(385, 440, PX)) * (1.0 - smoothstep(405, 470, PY))
pts_armR = [(592, 286), (638, 368), (698, 456), (738, 506), (754, 528)]
w_arm = smoothstep(66, 34, polyline_dist(pts_armR)) * 0.82
w_arm *= smoothstep(550, 590, PX)
w_clothL = (1.0 - smoothstep(300, 452, PX)) * smoothstep(300, 410, PY) * 0.80
w_clothR = smoothstep(560, 700, PX) * smoothstep(380, 530, PY) * 0.80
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
    print(f'WEIGHT {n:7s} max={w.max():.2f} mean={w.mean():.3f} verts>0.2={(w > 0.2).sum()}')
print('DONE')
