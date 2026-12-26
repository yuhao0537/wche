# -*- coding: utf-8 -*-
"""给「仙侠 · 贴片皮肤」配一段 8s 气声氛围 + 五声拨弦（纯 numpy 合成，零素材）"""
import os
import wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000
DUR = 8.0
N = int(SR * DUR)
t = np.arange(N) / SR
rng = np.random.default_rng(20261225)

# 1) 空气感风声（低通噪声 + 慢呼吸）
noise = rng.normal(0, 1, N)
for _ in range(3):
    noise = 0.5 * (noise + np.roll(noise, 1))     # 简易低通
wind_env = 0.55 + 0.45 * np.sin(2 * np.pi * t / 4.0 - 0.6)
wind = noise * wind_env * 0.06

# 2) 暖色铺底和弦（D 宫五声：D A D F# + 高一点 A）
pad = np.zeros(N)
for f, amp in [(146.83, 0.05), (220.0, 0.045), (293.66, 0.035), (369.99, 0.03), (440.0, 0.018)]:
    for det in (-0.002, 0.002):
        pad += amp * np.sin(2 * np.pi * f * (1 + det) * t + rng.uniform(0, 6.28))
pad *= (0.65 + 0.35 * np.sin(2 * np.pi * t / 4.0 + 0.8))
pad *= np.clip(t / 1.6, 0, 1) * np.clip((DUR - t) / 1.8, 0, 1)
pad *= 0.55

# 3) 五声拨弦（Karplus 风格衰减泛音）
def pluck(freq, start, amp=0.16, decay=2.2, pan=0.0):
    i0 = int(start * SR)
    n = N - i0
    if n <= 0:
        return
    tt = np.arange(n) / SR
    w = np.zeros(n)
    for k in range(1, 8):
        w += (1.0 / (k ** 1.55)) * np.sin(2 * np.pi * freq * k * tt + rng.uniform(0, 6.28)) * np.exp(-decay * (0.6 + 0.22 * k) * tt)
    att = np.clip(tt / 0.004, 0, 1)
    w *= att * amp
    gl = np.cos((pan + 1) * np.pi / 4)
    gr = np.sin((pan + 1) * np.pi / 4)
    mixL[i0:i0 + n] += w * gl
    mixR[i0:i0 + n] += w * gr


mixL = wind.copy()
mixR = wind * 0.92 + np.roll(wind, 37) * 0.08
mixL += pad * 0.5
mixR += pad * 0.5

# 简单的多抽头回声（空气混响感）
def echo(sig):
    out = sig.copy()
    for d, g in ((0.19, 0.30), (0.37, 0.18), (0.59, 0.10), (0.83, 0.06)):
        k = int(d * SR)
        out[k:] += sig[:-k] * g
    return out


notes = [
    (293.66, 0.45, 0.17, -0.35),   # D4
    (440.00, 1.85, 0.15, 0.30),    # A4
    (369.99, 2.75, 0.14, -0.20),   # F#4
    (493.88, 3.95, 0.17, 0.35),    # B4
    (587.33, 4.70, 0.13, -0.30),   # D5
    (329.63, 5.75, 0.15, 0.25),    # E4
    (440.00, 6.55, 0.12, -0.15),   # A4
]
for f, st, am, pan in notes:
    pluck(f, st, am, 2.3, pan)

mixL = echo(mixL)
mixR = echo(mixR)

# 归一 + 淡入淡出
peak = max(np.abs(mixL).max(), np.abs(mixR).max())
g = 0.62 / peak
mixL *= g
mixR *= g
fade_in = np.clip(t / 0.5, 0, 1)
fade_out = np.clip((DUR - t) / 1.6, 0, 1)
mixL *= fade_in * fade_out
mixR *= fade_in * fade_out

stereo = np.empty(N * 2, dtype=np.int16)
stereo[0::2] = (np.clip(mixL, -1, 1) * 32767).astype(np.int16)
stereo[1::2] = (np.clip(mixR, -1, 1) * 32767).astype(np.int16)
out = os.path.join(HERE, 'xianxia_audio.wav')
with wave.open(out, 'wb') as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(stereo.tobytes())
print('WAV', out, 'peak', round(float(peak), 3))
