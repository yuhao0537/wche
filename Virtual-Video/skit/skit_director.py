# -*- coding: utf-8 -*-
"""② 导演：把剧本 + 配音实际时长，排成完整时间轴（台词/动作/分镜/字幕卡）
输出 skit/timeline.json，Blender 渲染脚本与音轨字幕脚本都只读它。
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import clip_library as lib

DURATION = 30.0
FPS = 24

# ---------- 台词排期：首句 3.30s 开始，其余按 [句间停顿] 顺延 ----------
FIRST_SPEECH_AT = 3.30
GAPS = [0.35, 0.30, 0.30, 0.30, 0.76, 0.26]

# ---------- 演员表位置（舞台坐标，正面朝 -Y） ----------
CAST = {
    "A": {"name": "老骨", "base": [-0.62, 0.06], "yaw": 52.0,
          "clips": [
              {"clip": "stretch",    "start": 0.35},
              {"clip": "think",      "start": 3.55},
              {"clip": "shake_head", "start": 8.30},
              {"clip": "stretch",    "start": 10.80},
              {"clip": "shake_head", "start": 14.70},
              {"clip": "get_down",   "start": 16.60},
              {"clip": "pushup",     "start": 18.20},
              {"clip": "pushup",     "start": 19.00},
              {"clip": "get_up",     "start": 19.80},
              {"clip": "nod",        "start": 22.00},
              {"clip": "jump",       "start": 23.70},
              {"clip": "cheer",      "start": 24.85},
              {"clip": "wave",       "start": 26.55},
          ]},
    "B": {"name": "小骨", "base": [0.62, 0.06], "yaw": -52.0,
          "clips": [
              {"clip": "nod",        "start": 1.50},
              {"clip": "nod",        "start": 5.45},
              {"clip": "shrug",      "start": 7.35},
              {"clip": "nod",        "start": 11.70},
              {"clip": "clap",       "start": 13.40},
              {"clip": "cheer",      "start": 17.00},
              {"clip": "clap",       "start": 18.70},
              {"clip": "wave_both",  "start": 20.45},
              {"clip": "cheer",      "start": 23.85},
              {"clip": "jump",       "start": 25.55},
              {"clip": "wave_both",  "start": 26.75},
          ]},
}

# ---------- 分镜表 ----------
SHOTS = [
    {"start": 0.00,  "end": 3.20,  "cam0": [0.0, -6.2, 2.8],   "cam1": [0.0, -5.2, 2.45],
     "tgt0": [0.0, 0.35, 1.18], "tgt1": [0.0, 0.30, 1.05], "lens0": 30, "lens1": 32, "note": "开场全景推近（顶部留标题位）"},
    {"start": 3.20,  "end": 7.00,  "cam0": [0.35, -3.6, 1.65], "cam1": [0.2, -3.3, 1.58],
     "tgt0": [-0.15, 0.06, 0.82], "tgt1": [-0.15, 0.06, 0.82], "lens0": 44, "lens1": 46, "note": "双人中景 老骨提问"},
    {"start": 7.00,  "end": 10.50, "cam0": [0.18, -2.55, 1.52], "cam1": [0.02, -2.45, 1.5],
     "tgt0": [0.58, 0.05, 0.84], "tgt1": [0.58, 0.05, 0.84], "lens0": 55, "lens1": 57, "note": "小骨近景 老板说"},
    {"start": 10.50, "end": 13.10, "cam0": [-0.08, -2.55, 1.5], "cam1": [0.05, -2.45, 1.48],
     "tgt0": [-0.60, 0.05, 0.84], "tgt1": [-0.60, 0.05, 0.84], "lens0": 55, "lens1": 57, "note": "老骨近景 熬散架"},
    {"start": 13.10, "end": 16.25, "cam0": [-0.1, -3.4, 1.6], "cam1": [0.1, -3.25, 1.56],
     "tgt0": [0.05, 0.05, 0.8], "tgt1": [0.05, 0.05, 0.8], "lens0": 46, "lens1": 48, "note": "双人中景 帮你拼回去"},
    {"start": 16.25, "end": 20.15, "cam0": [0.55, -3.8, 1.75], "cam1": [0.35, -3.55, 1.68],
     "tgt0": [-0.42, -0.12, 0.48], "tgt1": [-0.42, -0.12, 0.48], "lens0": 38, "lens1": 40, "note": "低机位广角 俯卧撑"},
    {"start": 20.15, "end": 23.55, "cam0": [0.12, -2.55, 1.52], "cam1": [0.02, -2.45, 1.5],
     "tgt0": [0.58, 0.05, 0.86], "tgt1": [0.58, 0.05, 0.86], "lens0": 55, "lens1": 57, "note": "小骨近景 改完咱就"},
    {"start": 23.55, "end": 25.50, "cam0": [0.0, -3.95, 1.62], "cam1": [0.0, -3.85, 1.6],
     "tgt0": [0.0, 0.08, 0.88], "tgt1": [0.0, 0.08, 0.88], "lens0": 42, "lens1": 43, "note": "双人中景 下班欢呼"},
    {"start": 25.50, "end": 30.00, "cam0": [0.0, -4.0, 1.7], "cam1": [0.0, -5.9, 2.6],
     "tgt0": [0.0, 0.15, 0.82], "tgt1": [0.0, 0.25, 0.95], "lens0": 41, "lens1": 33, "note": "拉远收尾 + 结束卡"},
]

CARDS = [
    {"type": "title", "start": 0.00, "end": 2.90, "text": "深夜加班的两具骷髅", "sub": "凌晨三点 · 版本 v99.0"},
    {"type": "end", "start": 27.20, "end": 29.80, "text": "改完这版，就下班。"},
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
    script = json.load(open(os.path.join(HERE, "skit_script.json"), encoding="utf-8"))
    tts = {x["id"]: x for x in json.load(open(os.path.join(HERE, "audio", "lines_tts.json"), encoding="utf-8"))}
    # 台词时间
    t = FIRST_SPEECH_AT
    lines = []
    for i, ln in enumerate(script["lines"]):
        info = tts[ln["id"]]
        start = round(t, 3)
        end = round(start + info["duration"], 3)
        ch = script["characters"][ln["who"]]
        lines.append({"id": ln["id"], "who": ln["who"], "name": ch["name"], "text": ln["text"],
                      "start": start, "end": end, "duration": info["duration"], "mp3": info["mp3"],
                      "color": ch["color"]})
        t = end + (GAPS[i] if i < len(GAPS) else 0.3)
    # 动作用时 / 重叠 / 衔接检查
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
                # 紧邻链：末帧与首帧必须一致（容差 0.06 度/米）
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
        ch2["color"] = script["characters"][key]["color"]
        cast[key] = ch2
    timeline = {
        "title": script["title"], "fps": FPS, "duration": DURATION, "frames": int(round(DURATION * FPS)),
        "lines": lines, "cast": cast, "shots": SHOTS, "cards": CARDS, "problems": problems,
    }
    return timeline


if __name__ == "__main__":
    tl = build()
    outp = os.path.join(HERE, "timeline.json")
    json.dump(tl, open(outp, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("DIRECTOR duration", tl["duration"], "fps", tl["fps"], "frames", tl["frames"])
    for ln in tl["lines"]:
        print(f"  {ln['id']} {ln['who']} {ln['start']:6.2f}-{ln['end']:6.2f} {ln['text']}")
    for k in ("A", "B"):
        for c in tl["cast"][k]["clips"]:
            print(f"  ACT {k} {c['clip']:12s} {c['start']:5.2f}-{c['end']:5.2f}")
    print("PROBLEMS", tl["problems"] if tl["problems"] else "none")
