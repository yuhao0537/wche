# -*- coding: utf-8 -*-
"""混音 + 字幕：人声按台词时间精确落轨，叠加公园风声/鸟叫/摇签哗啦/木鱼/铜磬，生成 subs.ass"""
import json
import math
import os
import subprocess

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000


def decode(path):
    raw = subprocess.check_output(
        ["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"])
    return np.frombuffer(raw, dtype=np.float32).copy()


def one_pole_lp(x, cutoff):
    a = math.exp(-2.0 * math.pi * cutoff / SR)
    b = 1.0 - a
    # 分块简单循环较慢，用 FFT 低通替代
    n = len(x)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    spec = np.fft.rfft(x)
    spec *= 1.0 / np.sqrt(1.0 + (freqs / cutoff) ** 4)
    return np.fft.irfft(spec, n=n)


def add_at(buf, sig, t0, gain=1.0):
    off = int(round(t0 * SR))
    if off >= len(buf) or off + len(sig) <= 0:
        return
    s0 = max(0, -off)
    d0 = max(0, off)
    n = min(len(sig) - s0, len(buf) - d0)
    if n > 0:
        buf[d0:d0 + n] += sig[s0:s0 + n] * gain


def synth_bird(rng):
    """2~4 声清脆鸟鸣"""
    out = np.zeros(int(SR * 0.65), dtype=np.float64)
    pos = 0.0
    for k in range(int(rng.integers(2, 5))):
        d = float(rng.uniform(0.06, 0.12))
        n = int(d * SR)
        t = np.arange(n) / SR
        f0 = float(rng.uniform(2600, 3800))
        f1 = f0 + float(rng.uniform(-900, 1500))
        phase = 2 * np.pi * (f0 * t + 0.5 * (f1 - f0) / d * t * t)
        env = np.sin(np.pi * t / d) ** 1.5
        s = np.sin(phase) * env
        i0 = int(pos * SR)
        end = min(len(out), i0 + n)
        out[i0:end] += s[:end - i0]
        pos += d + float(rng.uniform(0.04, 0.09))
    return out


def synth_woodfish():
    dur = 0.22
    t = np.arange(int(dur * SR)) / SR
    s = (np.sin(2 * np.pi * 840 * t) * np.exp(-t / 0.045)
         + 0.45 * np.sin(2 * np.pi * 1720 * t) * np.exp(-t / 0.022)
         + 0.25 * np.sin(2 * np.pi * 2950 * t) * np.exp(-t / 0.012))
    env = np.minimum(1.0, t / 0.0015)
    return s * env


def synth_gong():
    dur = 3.0
    t = np.arange(int(dur * SR)) / SR
    base = 528.0
    s = np.zeros_like(t)
    for ratio, amp, dec in ((1.0, 1.0, 1.6), (1.52, 0.45, 1.1), (2.26, 0.35, 0.8), (3.42, 0.2, 0.5), (4.71, 0.12, 0.3)):
        s += amp * np.sin(2 * np.pi * base * ratio * t) * np.exp(-t / dec)
    s *= np.minimum(1.0, t / 0.006)
    return s * 0.8


def main():
    tl = json.load(open(os.path.join(HERE, "timeline.json"), encoding="utf-8"))
    dur = float(tl["duration"])
    total = int(round(dur * SR))
    rng = np.random.default_rng(20261225)

    mix = np.zeros(total, dtype=np.float64)

    # 1) 公园底噪：轻柔微风（低频滤波噪声 + 慢 LFO）+ 零星鸟鸣
    noise = rng.standard_normal(total)
    wind = one_pole_lp(noise, 420.0)
    wind /= (np.max(np.abs(wind)) + 1e-9)
    t_all = np.arange(total) / SR
    lfo = 0.65 + 0.35 * np.sin(2 * np.pi * 0.11 * t_all) * np.sin(2 * np.pi * 0.037 * t_all + 1.0)
    mix += wind * lfo * 0.016
    # 树叶沙沙高频层（极轻）
    rustle = rng.standard_normal(total)
    rustle = rustle - one_pole_lp(rustle, 1800.0)
    mix += rustle * lfo * 0.0022

    for _ in range(int(dur / 1.9)):
        bt = float(rng.uniform(0.2, dur - 1.0))
        add_at(mix, synth_bird(rng), bt, gain=float(rng.uniform(0.018, 0.034)))

    # 2) 人声
    for ln in tl["lines"]:
        pcm = decode(ln["mp3"]).astype(np.float64)
        pk = np.max(np.abs(pcm)) + 1e-9
        pcm = pcm / pk * 0.78
        add_at(mix, pcm, ln["start"], gain=1.0)
        print(f"MIX {ln['id']} {ln['start']:.2f}s len={len(pcm)/SR:.2f}s")

    # 3) 音效提示
    wf = synth_woodfish()
    gong = synth_gong()
    for cue in tl.get("sound_cues", []):
        if cue["type"] == "rattle":
            t = cue["start"]
            while t < cue["end"]:
                nd = int(0.045 * SR)
                tt = np.arange(nd) / SR
                f1 = rng.uniform(1500, 2300)
                f2 = rng.uniform(2900, 4100)
                clack = (np.sin(2 * np.pi * f1 * tt) * np.exp(-tt / 0.009)
                         + 0.6 * np.sin(2 * np.pi * f2 * tt) * np.exp(-tt / 0.005))
                add_at(mix, clack, t, gain=float(rng.uniform(0.12, 0.20)))
                t += float(rng.uniform(0.045, 0.095))
        elif cue["type"] == "pop":
            nd = int(0.08 * SR)
            tt = np.arange(nd) / SR
            pop = np.sin(2 * np.pi * 1250 * tt) * np.exp(-tt / 0.016)
            add_at(mix, pop, cue["start"], gain=0.18)
        elif cue["type"] == "woodfish":
            add_at(mix, wf, cue["start"], gain=0.16)
            add_at(mix, wf, cue["start"] + 0.18, gain=0.11)
        elif cue["type"] == "gong":
            add_at(mix, gong, cue["start"], gain=0.11)

    # 软限幅
    mix = np.tanh(mix * 1.05) * 0.94
    pcm16 = np.clip(mix * 32767.0, -32768, 32767).astype(np.int16)

    import wave
    wav_path = os.path.join(HERE, "audio", "mix.wav")
    with wave.open(wav_path, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm16.tobytes())
    print("WAV", wav_path)

    # ---------------- ASS 字幕 ----------------
    def ts(t):
        t = max(0.0, t)
        h = int(t // 3600)
        m = int((t % 3600) // 60)
        s = t % 60
        return f"{h}:{m:02d}:{s:05.2f}"

    header = """[Script Info]
Title: 有求必应
ScriptType: v4.00+
PlayResX: 720
PlayResY: 406
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,Microsoft YaHei,21,&H00FFFFFF,&H00FFFFFF,&H00101010,&H90000000,0,0,0,0,100,100,0.4,0,1,2.2,1.2,2,36,36,15,1
Style: Title,KaiTi,42,&H0056D8FF,&H00FFFFFF,&H00101010,&H80000000,-1,0,0,0,100,100,3.0,0,1,2.8,2.0,8,24,24,14,1
Style: TitleSub,Microsoft YaHei,15,&H00FFFFFF,&H00FFFFFF,&H00101010,&H80000000,0,0,0,0,100,100,1.6,0,1,1.8,1.2,8,24,24,66,1
Style: EndCard,KaiTi,30,&H0056D8FF,&H00FFFFFF,&H00101010,&H90000000,-1,0,0,0,100,100,2.0,0,1,2.6,1.6,2,20,20,50,1
Style: Credit,Microsoft YaHei,12,&H00E8E8E8,&H00FFFFFF,&H00101010,&H90000000,0,0,0,0,100,100,1.0,0,1,1.4,0.8,2,20,20,18,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    # 注：Title/EndCard 金色用 &H004BC2FF（BGR：FF C2 4B），上面 &H0056D8FF 是浅金，统一改成 4BC2FF
    header = header.replace("&H0056D8FF", "&H004BC2FF")
    events = []
    for card in tl["cards"]:
        if card["type"] == "title":
            events.append(f"Dialogue: 1,{ts(card['start'])},{ts(card['end'])},Title,,0,0,0,,{{\\fad(450,350)}}{card['text']}")
            events.append(f"Dialogue: 1,{ts(card['start'] + 0.2)},{ts(card['end'])},TitleSub,,0,0,0,,{{\\fad(450,300)}}{card['sub']}")
        elif card["type"] == "end":
            events.append(f"Dialogue: 2,{ts(card['start'])},{ts(card['end'])},EndCard,,0,0,0,,{{\\fad(350,300)}}{card['text']}")
        elif card["type"] == "credit":
            events.append(f"Dialogue: 2,{ts(card['start'])},{ts(card['end'])},Credit,,0,0,0,,{{\\fad(350,300)}}{card['text']}")

    def split_text(text, max_len=24):
        import re as _re
        clean = text.replace("「", "").replace("」", "")
        parts = [x for x in _re.split(r'(?<=[，、！？；：…—])', clean) if x]
        chunks, cur = [], ""
        for part in parts:
            if len(cur) + len(part) <= max_len:
                cur += part
            else:
                if cur:
                    chunks.append(cur)
                cur = part
                while len(cur) > max_len:
                    chunks.append(cur[:max_len])
                    cur = cur[max_len:]
        if cur:
            chunks.append(cur)
        return chunks

    for ln in tl["lines"]:
        name_col = "&H004BC2FF&" if ln["who"] == "A" else "&H00FFE500&"
        chunks = split_text(ln["text"], 23)
        wsum = sum(len(c) for c in chunks)
        acc = 0
        lstart, ldur = ln["start"], ln["end"] - ln["start"]
        for ci, ck in enumerate(chunks):
            t0 = lstart + ldur * (acc / wsum)
            acc += len(ck)
            t1 = lstart + ldur * (acc / wsum)
            if ci == 0:
                body = f"{{\\c{name_col}}}{ln['name']}：{{\\c&HFFFFFF&}}{ck}"
            else:
                body = ck
            events.append(f"Dialogue: 3,{ts(t0)},{ts(min(ln['end'], t1) + 0.05)},Sub,,0,0,0,,{{\\fad(40,30)}}{body}")
    ass_path = os.path.join(HERE, "subs.ass")
    open(ass_path, "w", encoding="utf-8-sig").write(header + "\n".join(events) + "\n")
    print("ASS", ass_path)


if __name__ == "__main__":
    main()
