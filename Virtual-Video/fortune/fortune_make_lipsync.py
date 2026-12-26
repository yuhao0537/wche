# -*- coding: utf-8 -*-
"""⑤ 口型同步 + 眨眼：从每句 mp3 提取逐帧能量 → lipsync.json
- jaw[frame]  0..1  下颌张开量（CTRL_Mouth 沿骨骼 -Y 平移 0~0.062m）
- blink[frame] 0..1 闭眼量（CTRL_Blink.L/R 沿骨骼 Y 压扁 SoulGlow）
"""
import array
import json
import math
import os
import random
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000


def decode(mp3):
    raw = subprocess.check_output(
        ["ffmpeg", "-v", "error", "-i", mp3, "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"])
    a = array.array('h')
    a.frombytes(raw)
    return a


def percentile(vals, q):
    if not vals:
        return 0.0
    s = sorted(vals)
    k = max(0, min(len(s) - 1, int(round((len(s) - 1) * q))))
    return float(s[k])


def main():
    tl = json.load(open(os.path.join(HERE, "timeline.json"), encoding="utf-8"))
    fps = tl["fps"]
    n = int(tl["frames"])
    dur = float(tl["duration"])
    jaw = {"A": [0.0] * n, "B": [0.0] * n}

    # 逐句解码，按帧窗算 RMS
    raw_rms = {"A": [0.0] * n, "B": [0.0] * n}
    for ln in tl["lines"]:
        pcm = decode(ln["mp3"])
        s0 = int(round(ln["start"] * SR))
        f0 = int(math.floor(ln["start"] * fps))
        f1 = int(math.ceil(ln["end"] * fps))
        for fi in range(max(0, f0), min(n, f1)):
            a = int(round(fi / fps * SR)) - s0
            b = int(round((fi + 1) / fps * SR)) - s0
            a = max(0, a)
            b = min(len(pcm), b)
            if b <= a:
                continue
            chunk = pcm[a:b]
            # 只统计非静音样本参与能量（避免段首尾气声拖尾）
            s = 0.0
            for v in chunk:
                s += v * v
            rms = math.sqrt(s / len(chunk))
            who = ln["who"]
            if rms > raw_rms[who][fi]:
                raw_rms[who][fi] = rms

    for who in ("A", "B"):
        vals = [v for v in raw_rms[who] if v > 0]
        peak = percentile(vals, 0.92) if vals else 1.0
        peak = max(peak, 600.0)
        thr = peak * 0.10
        out = [0.0] * n
        hold = 0.0
        for i in range(n):
            v = raw_rms[who][i]
            tgt = 0.0
            if v > thr:
                tgt = (v - thr) / max(1.0, (peak * 0.80 - thr))
                tgt = max(0.0, min(1.0, tgt))
                tgt = 0.22 + 0.78 * (tgt ** 0.72)      # 有声音就至少微张，峰值张到 1
            hold = max(tgt, hold * 0.48)              # 快开慢收
            out[i] = hold
        # 轻微平滑
        sm = [0.0] * n
        for i in range(n):
            sm[i] = (0.72 * out[i] + 0.28 * (out[i - 1] if i > 0 else 0.0))
        mx = max(sm) if sm else 0.0
        if mx > 0:
            sm = [min(1.0, x / max(0.85, mx * 1.05)) for x in sm]
        jaw[who] = [round(x, 3) for x in sm]
        nz = sum(1 for x in sm if x > 0.15)
        print(f"LIPS {who} peak={peak:.0f} frames>{0.15}: {nz}/{n} max={max(sm):.2f} mean_active={sum(x for x in sm if x>0.05)/max(1,nz):.2f}")

    # 眨眼：每 2~4 秒一次，4 帧闭眼（约 0.17s），偶发连眨
    blink = {}
    for idx, who in enumerate(("A", "B")):
        rng = random.Random(20261224 + idx * 17)
        arr = [0.0] * n
        t = 1.15 + idx * 0.4
        while t < dur - 0.6:
            f = int(round(t * fps))
            pat = [0.45, 1.0, 1.0, 0.4]
            for k, v in enumerate(pat):
                if 0 <= f + k < n:
                    arr[f + k] = max(arr[f + k], v)
            if rng.random() < 0.18:
                f2 = f + 6
                for k, v in enumerate([0.5, 0.9, 0.35]):
                    if 0 <= f2 + k < n:
                        arr[f2 + k] = max(arr[f2 + k], v)
            t += rng.uniform(2.2, 4.0)
        blink[who] = [round(x, 3) for x in arr]
        print(f"BLINK {who} count={sum(1 for i,x in enumerate(arr) if x>=0.99 and (i==0 or arr[i-1]<0.99))}")

    out = {"fps": fps, "frames": n, "jaw": jaw, "blink": blink}
    outp = os.path.join(HERE, "lipsync.json")
    json.dump(out, open(outp, "w", encoding="utf-8"), ensure_ascii=False)
    print("LIPSYNC", outp)


if __name__ == "__main__":
    main()
