# -*- coding: utf-8 -*-
"""导演台本：《报菜名》· 赛博相声园子（双角色对口相声短片）
读 crosstalk_script.json + audio/lines_tts.json → timeline.json
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import clip_library as lib

DURATION = 53.6
FPS = 24
FIRST_SPEECH_AT = 3.40
GAPS = [0.28, 0.26, 0.28, 0.30, 0.34, 0.30, 0.30, 0.28, 0.30]

# 站位：大骨（逗哏）左，二骨（捧哏）右，中间是相声桌；都略朝观众
CAST = {
    "A": {"name": "大骨", "role": "逗哏", "base": [-0.58, 0.10], "yaw": 14.0,
          "clips": [
              {"clip": "wave",       "start": 0.50},   # 开场向观众挥手
              {"clip": "bow",        "start": 3.55},   # 我请您吃饭（客气鞠躬）
              {"clip": "nod",        "start": 8.00},
              {"clip": "cheer",      "start": 9.30},   # 满汉全席南北大菜！
              {"clip": "nod",        "start": 14.10},
              {"clip": "point",      "start": 17.35},  # 贯口一
              {"clip": "nod",        "start": 19.20},
              {"clip": "nod",        "start": 22.20},
              {"clip": "nod",        "start": 25.20},
              {"clip": "nod",        "start": 28.40},
              {"clip": "point",      "start": 31.00},  # 贯口二
              {"clip": "nod",        "start": 33.00},
              {"clip": "nod",        "start": 35.20},
              {"clip": "point",      "start": 37.20},
              {"clip": "shake_head", "start": 40.30},
              {"clip": "shrug",      "start": 41.90},
              {"clip": "point",      "start": 43.75},  # 这叫贯口！
              {"clip": "nod",        "start": 45.40},
              {"clip": "shrug",      "start": 48.00},
              {"clip": "nod",        "start": 49.60},
              {"clip": "bow",        "start": 50.95},  # 谢幕
          ]},
    "B": {"name": "二骨", "role": "捧哏", "base": [0.58, 0.12], "yaw": -14.0,
          "clips": [
              {"clip": "nod",        "start": 1.20},
              {"clip": "nod",        "start": 4.70},
              {"clip": "shrug",      "start": 6.35},   # 哟，您请我吃什么呀？
              {"clip": "clap",       "start": 10.50},
              {"clip": "shrug",      "start": 12.45},
              {"clip": "point",      "start": 15.00},  # 您说上几样儿来
              {"clip": "think",      "start": 18.80},
              {"clip": "nod",        "start": 21.50},
              {"clip": "shake_head", "start": 23.60},  # 被贯口说晕
              {"clip": "nod",        "start": 27.85},
              {"clip": "shrug",      "start": 29.20},
              {"clip": "think",      "start": 31.80},
              {"clip": "nod",        "start": 34.60},
              {"clip": "shake_head", "start": 36.60},
              {"clip": "wave_both",  "start": 39.10},  # 得了得了
              {"clip": "point",      "start": 41.40},
              {"clip": "shake_head", "start": 44.60},
              {"clip": "wave_both",  "start": 47.25},  # 甭报了甭报了
              {"clip": "stretch",    "start": 49.20},  # 我都听饱了（伸懒腰）
              {"clip": "wave",       "start": 51.55},  # 谢幕
          ]},
}

SHOTS = [
    {"start": 0.00,  "end": 3.40,  "cam0": [0.0, -6.0, 2.05], "cam1": [0.0, -4.9, 1.85],
     "tgt0": [0.0, 0.50, 1.15], "tgt1": [0.0, 0.35, 0.98], "lens0": 30, "lens1": 33, "note": "开场全景推近"},
    {"start": 3.40,  "end": 6.15,  "cam0": [0.2, -3.6, 1.5], "cam1": [0.1, -3.4, 1.46],
     "tgt0": [0.0, 0.12, 0.74], "tgt1": [0.0, 0.12, 0.74], "lens0": 42, "lens1": 44, "note": "双人中景 请您吃饭"},
    {"start": 6.15,  "end": 9.05,  "cam0": [0.30, -2.55, 1.42], "cam1": [0.16, -2.45, 1.40],
     "tgt0": [0.58, 0.10, 0.82], "tgt1": [0.58, 0.10, 0.82], "lens0": 52, "lens1": 54, "note": "二骨近景 吃啥呀"},
    {"start": 9.05,  "end": 12.26, "cam0": [-0.15, -3.0, 1.45], "cam1": [-0.1, -2.85, 1.42],
     "tgt0": [-0.2, 0.10, 0.78], "tgt1": [-0.2, 0.10, 0.78], "lens0": 46, "lens1": 48, "note": "双人中景 满汉全席"},
    {"start": 12.26, "end": 17.00, "cam0": [0.28, -2.55, 1.42], "cam1": [0.14, -2.42, 1.40],
     "tgt0": [0.58, 0.10, 0.82], "tgt1": [0.58, 0.10, 0.82], "lens0": 52, "lens1": 55, "note": "二骨近景 您说几样儿"},
    {"start": 17.00, "end": 22.20, "cam0": [-0.14, -2.55, 1.42], "cam1": [-0.24, -2.40, 1.40],
     "tgt0": [-0.58, 0.10, 0.84], "tgt1": [-0.58, 0.10, 0.84], "lens0": 52, "lens1": 55, "note": "大骨近景 贯口前半"},
    {"start": 22.20, "end": 27.34, "cam0": [0.25, -3.5, 1.50], "cam1": [0.05, -3.25, 1.46],
     "tgt0": [0.12, 0.10, 0.78], "tgt1": [0.12, 0.10, 0.78], "lens0": 44, "lens1": 47, "note": "双人中景 贯口后半/二骨听晕"},
    {"start": 27.34, "end": 30.79, "cam0": [0.28, -2.55, 1.42], "cam1": [0.14, -2.42, 1.40],
     "tgt0": [0.58, 0.10, 0.82], "tgt1": [0.58, 0.10, 0.82], "lens0": 52, "lens1": 55, "note": "二骨近景 还有吗"},
    {"start": 30.79, "end": 35.40, "cam0": [-0.20, -2.50, 1.42], "cam1": [-0.28, -2.40, 1.40],
     "tgt0": [-0.58, 0.10, 0.84], "tgt1": [-0.58, 0.10, 0.84], "lens0": 54, "lens1": 56, "note": "大骨近景 贯口二"},
    {"start": 35.40, "end": 38.94, "cam0": [0.08, -3.45, 1.48], "cam1": [0.2, -3.3, 1.46],
     "tgt0": [0.1, 0.10, 0.79], "tgt1": [0.1, 0.10, 0.79], "lens0": 45, "lens1": 47, "note": "双人中景 贯口收尾"},
    {"start": 38.94, "end": 43.54, "cam0": [0.30, -2.55, 1.42], "cam1": [0.14, -2.42, 1.40],
     "tgt0": [0.58, 0.10, 0.82], "tgt1": [0.58, 0.10, 0.82], "lens0": 52, "lens1": 55, "note": "二骨近景 背菜单呢"},
    {"start": 43.54, "end": 47.06, "cam0": [-0.14, -2.55, 1.42], "cam1": [-0.24, -2.42, 1.40],
     "tgt0": [-0.58, 0.10, 0.84], "tgt1": [-0.58, 0.10, 0.84], "lens0": 53, "lens1": 56, "note": "大骨近景 这叫贯口"},
    {"start": 47.06, "end": 51.20, "cam0": [0.0, -3.5, 1.48], "cam1": [0.0, -3.35, 1.45],
     "tgt0": [0.05, 0.10, 0.78], "tgt1": [0.05, 0.10, 0.78], "lens0": 44, "lens1": 46, "note": "双人中景 我听着都饱了"},
    {"start": 51.20, "end": 53.60, "cam0": [0.0, -4.2, 1.68], "cam1": [0.0, -5.8, 2.05],
     "tgt0": [0.0, 0.2, 0.85], "tgt1": [0.0, 0.3, 0.95], "lens0": 40, "lens1": 31, "note": "拉远谢幕"},
]

CARDS = [
    {"type": "title", "start": 0.00, "end": 2.95, "text": "报菜名", "sub": "赛博相声园子 · 第 99 场"},
    {"type": "end", "start": 51.30, "end": 53.25, "text": "谢谢您呐 · 下回见"},
    {"type": "credit", "start": 51.40, "end": 53.35, "text": "据传统相声贯口《报菜名》整理改编"},
]


def flat(P):
    out = []
    for k, v in P.items():
        if isinstance(v, (int, float)):
            out.append(v)
        elif isinstance(v[0], (int, float)):
            out.extend(v)
        else:
            for r in v:
                out.extend(r)
    return out


def build():
    script = json.load(open(os.path.join(HERE, "crosstalk_script.json"), encoding="utf-8"))
    tts = {x["id"]: x for x in json.load(open(os.path.join(HERE, "audio", "lines_tts.json"), encoding="utf-8"))}
    t = FIRST_SPEECH_AT
    lines = []
    for i, ln in enumerate(script["lines"]):
        info = tts[ln["id"]]
        start = round(t, 3)
        end = round(start + info["duration"], 3)
        ch = script["characters"][ln["who"]]
        lines.append({"id": ln["id"], "who": ln["who"], "name": ch["name"], "role": ch.get("role", ""),
                      "text": ln["text"], "start": start, "end": end, "duration": info["duration"],
                      "mp3": info["mp3"], "color": ch["color"]})
        t = end + (GAPS[i] if i < len(GAPS) else 0.3)

    problems = []
    for key, ch in CAST.items():
        clips = sorted(ch["clips"], key=lambda c: c["start"])
        ch["clips"] = clips
        prev_end, prev_name = -1.0, None
        for c in clips:
            fn, dur_f, posture, desc = lib.CLIP_SPECS[c["clip"]]
            dur = dur_f / 30.0
            c["end"] = round(c["start"] + dur, 3)
            if c["start"] < prev_end - 1e-6:
                problems.append(f"{key} 动作重叠: {prev_name} end={prev_end:.2f} vs {c['clip']} start={c['start']}")
            if abs(c["start"] - prev_end) < 1e-3 and prev_name:
                a = flat(lib.CLIP_SPECS[prev_name][0](1.0))
                b = flat(lib.CLIP_SPECS[c["clip"]][0](0.0))
                d = max(abs(x - y) for x, y in zip(a, b))
                if d > 0.06:
                    problems.append(f"{key} 衔接不连续: {prev_name} -> {c['clip']} diff={d:.3f}")
            if c["end"] > DURATION + 1e-6:
                problems.append(f"{key} 动作超出时长: {c['clip']} end={c['end']}")
            prev_end, prev_name = c["end"], c["clip"]
    cast = {}
    for key, ch in CAST.items():
        ch2 = dict(ch)
        ch2["name"] = script["characters"][key]["name"]
        ch2["role"] = script["characters"][key].get("role", "")
        ch2["color"] = script["characters"][key]["color"]
        cast[key] = ch2
    return {
        "title": script["title"], "subtitle": script.get("subtitle", ""), "source": script.get("source", ""),
        "fps": FPS, "duration": DURATION, "frames": int(round(DURATION * FPS)),
        "lines": lines, "cast": cast, "shots": SHOTS, "cards": CARDS, "problems": problems,
    }


if __name__ == "__main__":
    tl = build()
    json.dump(tl, open(os.path.join(HERE, "timeline.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("DIRECTOR", tl["title"], "duration", tl["duration"], "fps", tl["fps"], "frames", tl["frames"])
    for ln in tl["lines"]:
        print(f"  {ln['id']} {ln['who']} {ln['start']:6.2f}-{ln['end']:6.2f} {ln['text']}")
    for k in ("A", "B"):
        for c in tl["cast"][k]["clips"]:
            print(f"  ACT {k} {c['clip']:12s} {c['start']:5.2f}-{c['end']:5.2f}")
    print("PROBLEMS", tl["problems"] if tl["problems"] else "none")
