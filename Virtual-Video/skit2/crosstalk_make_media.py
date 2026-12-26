# -*- coding: utf-8 -*-
"""④ 配音混音 + 字幕：读 timeline.json → 合成整轨 mix.wav（48k mono）+ 生成 subs.ass"""
import array
import json
import os
import random
import subprocess
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000


def main():
    tl = json.load(open(os.path.join(HERE, "timeline.json"), encoding="utf-8"))
    dur = float(tl["duration"])
    total = int(round(dur * SR))
    mix = array.array('h', [0]) * total

    # 底噪：很轻的办公室"深夜嗡嗡声"，避免死寂
    random.seed(7)
    amp = 70
    phase = 0.0
    for i in range(total):
        # 60Hz 轻微电源哼声 + 细白噪
        v = int(amp * 0.6 * ((i * 60 / SR) % 1.0 - 0.5) * 2 + random.gauss(0, amp * 0.35))
        mix[i] = v

    for ln in tl["lines"]:
        raw = subprocess.check_output(
            ["ffmpeg", "-v", "error", "-i", ln["mp3"], "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"])
        pcm = array.array('h')
        pcm.frombytes(raw)
        off = int(round(ln["start"] * SR))
        n = min(len(pcm), total - off)
        for i in range(n):
            v = mix[off + i] + int(pcm[i] * 0.96)
            mix[off + i] = max(-32768, min(32767, v))
        print(f"MIX {ln['id']} at {ln['start']:.2f}s len={len(pcm)/SR:.2f}s")

    wave_out = os.path.join(HERE, "audio", "mix.wav")
    with wave.open(wave_out, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(mix.tobytes())
    print("WAV", wave_out)

    # ---------------- ASS 字幕 ----------------
    def ts(t):
        t = max(0.0, t)
        h = int(t // 3600)
        m = int((t % 3600) // 60)
        s = t % 60
        return f"{h}:{m:02d}:{s:05.2f}"

    header = """[Script Info]
Title: 深夜加班的两具骷髅
ScriptType: v4.00+
PlayResX: 720
PlayResY: 406
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: SubA,Microsoft YaHei,21,&H0000E5FF,&H00FFFFFF,&H00101010,&H90000000,0,0,0,0,100,100,0.4,0,1,2.0,1.2,2,36,36,16,1
Style: SubB,Microsoft YaHei,21,&H004BC2FF,&H00FFFFFF,&H00101010,&H90000000,0,0,0,0,100,100,0.4,0,1,2.0,1.2,2,36,36,16,1
Style: Title,Microsoft YaHei,38,&H00FFFFFF,&H00FFFFFF,&H00101010,&H90000000,-1,0,0,0,100,100,2.0,0,1,2.6,1.8,8,24,24,10,1
Style: TitleSub,Microsoft YaHei,15,&H00FFC24B,&H00FFFFFF,&H00101010,&H90000000,0,0,0,0,100,100,1.4,0,1,1.6,1.0,8,24,24,54,1
Style: EndCard,Microsoft YaHei,28,&H00FFFFFF,&H00FFFFFF,&H00101010,&H90000000,-1,0,0,0,100,100,1.8,0,1,2.4,1.8,2,20,20,92,1
Style: Credit,Microsoft YaHei,12,&H00D8D8D8,&H00FFFFFF,&H00101010,&H90000000,0,0,0,0,100,100,1.0,0,1,1.4,0.8,2,20,20,36,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    for card in tl["cards"]:
        if card["type"] == "title":
            events.append(f"Dialogue: 1,{ts(card['start'])},{ts(card['end'])},Title,,0,0,0,,{{\\fad(500,350)}}{card['text']}")
            events.append(f"Dialogue: 1,{ts(card['start'] + 0.25)},{ts(card['end'])},TitleSub,,0,0,0,,{{\\fad(500,300)}}{card['sub']}")
        elif card["type"] == "end":
            events.append(f"Dialogue: 2,{ts(card['start'])},{ts(card['end'])},EndCard,,0,0,0,,{{\\fad(350,300)}}{card['text']}")
        elif card["type"] == "credit":
            events.append(f"Dialogue: 2,{ts(card['start'])},{ts(card['end'])},Credit,,0,0,0,,{{\\fad(350,300)}}{card['text']}")
    def split_text(text, max_len=25):
        import re as _re
        parts = [x for x in _re.split(r'(?<=[，、！？；：…—])', text) if x]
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
        # 单块过长再对半
        out = []
        for ck in chunks:
            if len(ck) > max_len + 2:
                mid = (len(ck) + 1) // 2
                out += [ck[:mid], ck[mid:]]
            else:
                out.append(ck)
        return out

    for ln in tl["lines"]:
        style = "SubA" if ln["who"] == "A" else "SubB"
        name_col = "&H00FFE500&" if ln["who"] == "A" else "&H004BC2FF&"
        chunks = split_text(ln["text"], 24)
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
                body = f"{{\\c&HFFFFFF&}}{ck}"
            events.append(f"Dialogue: 3,{ts(t0)},{ts(min(ln['end'], t1) + 0.06)},{style},,0,0,0,,{{\\fad(50,40)}}{body}")
    ass_out = os.path.join(HERE, "subs.ass")
    open(ass_out, "w", encoding="utf-8-sig").write(header + "\n".join(events) + "\n")
    print("ASS", ass_out)


if __name__ == "__main__":
    main()
