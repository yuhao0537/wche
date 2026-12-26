# -*- coding: utf-8 -*-
"""导演台本：《有求必应》· 公园大树下算命摊
读 fortune_script.json + audio/lines_tts.json → timeline.json
A 骨半仙：全程坐姿（fortune_pose.GSEAT）；B 小骨头：站姿（clip_library）。
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOTDIR = os.path.dirname(HERE)
sys.path.insert(0, ROOTDIR)
sys.path.insert(0, HERE)
import clip_library as lib
import fortune_pose as fp

FPS = 24
FIRST_SPEECH_AT = 2.80

CAST = {
    "A": {"base": [0.0, 0.28], "yaw": -14.0},
    "B": {"base": [-0.76, -0.04], "yaw": 92.0},
}

# 台词之间的停顿（L_i 结束后停顿 GAPS[i] 再开始 L_{i+1}）
GAPS = [0.30, 0.26, 0.26, 0.50, 0.28, 0.24, 0.24, 0.62, 0.46, 0.24, 0.26, 0.24, 0.42]

# A 的坐姿动作：(line_id 或 'INTRO'/'OUTRO', 偏移秒, 动作名)
A_PLAN = [
    ("INTRO", 0.35, "push_glasses"),
    ("L02", 0.05, "nod_sit"),
    ("L02", 1.55, "push_glasses"),
    ("L04", 0.15, "look_over"),
    ("L04", 3.00, "shake_head_sit"),
    ("L06", 1.85, "pinch_calc"),
    ("L08", 0.30, "shake_sticks"),
    ("L09", 0.10, "nod_sit"),
    ("L09", 3.30, "shake_head_sit"),
    ("L11", 1.10, "point_way"),
    ("L11", 3.55, "nod_sit"),
    ("L13", 1.05, "wave_off"),
    ("OUTRO", 0.35, "point_sign"),
]

# B 的站姿动作：(line_id, 偏移秒, clip_library 动作名)
B_PLAN = [
    ("INTRO", 0.95, "wave"),
    ("L01", 1.05, "point"),
    ("L03", 0.15, "shrug"),
    ("L05", 0.10, "wave_both"),
    ("L05", 2.35, "point"),
    ("L07", 0.55, "cheer"),
    ("L10", 0.15, "point"),
    ("L10", 1.85, "shrug"),
    ("L12", 0.15, "think"),
    ("L14", 0.10, "wave_both"),
    ("L14", 2.40, "stretch"),
]

# 镜头预设：(cam0, cam1, tgt0, tgt1, lens0, lens1)
PRESETS = {
    "wide_intro": ([-0.30, -5.4, 1.95], [-0.22, -4.4, 1.68], [0.0, 0.40, 1.32], [0.0, 0.38, 1.16], 27, 30),
    "two_main":   ([-0.22, -3.55, 1.36], [-0.18, -3.38, 1.33], [-0.10, 0.22, 1.05], [-0.10, 0.22, 1.05], 36, 38),
    "a_close":    ([-0.46, -2.08, 1.12], [-0.38, -1.98, 1.10], [-0.02, 0.26, 1.05], [-0.02, 0.26, 1.07], 48, 50),
    "a_med":      ([-0.42, -2.60, 1.32], [-0.34, -2.45, 1.28], [-0.05, 0.20, 1.05], [-0.05, 0.20, 1.05], 43, 45),
    "b_close":    ([0.42, -0.82, 1.18], [0.50, -0.78, 1.16], [-0.74, -0.03, 1.03], [-0.74, -0.03, 1.03], 40, 42),
    "b_med":      ([0.95, -1.35, 1.32], [1.05, -1.28, 1.30], [-0.50, 0.06, 0.95], [-0.50, 0.06, 0.95], 40, 42),
    "a_left34":   ([-1.05, -1.85, 1.20], [-0.98, -1.78, 1.18], [-0.02, 0.28, 1.04], [-0.02, 0.28, 1.05], 42, 44),
    "side_stool":  ([2.75, -0.15, 1.18], [2.66, -0.12, 1.16], [0.0, 0.20, 0.90], [0.0, 0.20, 0.90], 38, 40),
    "wide_outro": ([0.10, -3.80, 1.50], [-0.35, -5.70, 2.15], [0.0, 0.28, 1.04], [-0.05, 0.38, 1.30], 36, 27),
}

LINE_SHOT = {
    "L01": "two_main",
    "L02": "a_close",
    "L03": "b_close",
    "L04": "side_stool",
    "L05": "b_med",
    "L06": "a_med",
    "L07": "b_close",
    "L08": "a_med",
    "L09": "two_main",
    "L10": "b_close",
    "L11": "a_med",
    "L12": "b_close",
    "L13": "a_left34",
    "L14": "two_main",
}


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
    script = json.load(open(os.path.join(HERE, "fortune_script.json"), encoding="utf-8"))
    tts = {x["id"]: x for x in json.load(open(os.path.join(HERE, "audio", "lines_tts.json"), encoding="utf-8"))}

    t = FIRST_SPEECH_AT
    lines = []
    anchors = {"INTRO": 0.0}
    for i, ln in enumerate(script["lines"]):
        info = tts[ln["id"]]
        start = round(t, 3)
        end = round(start + info["duration"], 3)
        ch = script["characters"][ln["who"]]
        lines.append({
            "id": ln["id"], "who": ln["who"], "name": ch["name"], "role": ch.get("role", ""),
            "text": ln["text"], "start": start, "end": end, "duration": info["duration"],
            "mp3": info["mp3"], "color": ch["color"],
        })
        anchors[ln["id"]] = start
        gap = GAPS[i] if i < len(GAPS) else 0.35
        if ln["id"] == "L08":
            # 摇签后留足落签/看签停顿
            pass
        t = end + gap
    anchors["OUTRO"] = round(lines[-1]["end"], 3)

    # 组装 A/B 动作表
    cast = {}
    problems = []
    for key, base_info in CAST.items():
        ch2 = dict(base_info)
        ch2["name"] = script["characters"][key]["name"]
        ch2["role"] = script["characters"][key]["role"]
        ch2["color"] = script["characters"][key]["color"]
        ch2["clips"] = []
        cast[key] = ch2

    for lid, off, gname in A_PLAN:
        s = round(anchors[lid] + off, 3)
        dur = fp.GSEAT[gname][1]
        cast["A"]["clips"].append({"clip": gname, "start": s, "end": round(s + dur, 3), "kind": "seat"})
    for lid, off, cname in B_PLAN:
        s = round(anchors[lid] + off, 3)
        dur = lib.CLIP_SPECS[cname][1] / 30.0
        cast["B"]["clips"].append({"clip": cname, "start": s, "end": round(s + dur, 3), "kind": "lib"})

    outro_end = anchors["OUTRO"] + 0.35 + fp.GSEAT["point_sign"][1]
    DURATION = round(outro_end + 1.10, 3)

    for key in ("A", "B"):
        clips = sorted(cast[key]["clips"], key=lambda c: c["start"])
        cast[key]["clips"] = clips
        prev_end, prev_name = -1.0, None
        for c in clips:
            if key == "A":
                fn = fp.GSEAT[c["clip"]][0]
            else:
                fn = lib.CLIP_SPECS[c["clip"]][0]
            if c["start"] < prev_end - 1e-6:
                problems.append(f"{key} 动作重叠: {prev_name} end={prev_end:.3f} vs {c['clip']} start={c['start']:.3f}")
            if abs(c["start"] - prev_end) < 1e-3 and prev_name:
                p_end = fp.GSEAT[prev_name][0](1.0) if key == "A" and prev_name in fp.GSEAT else lib.CLIP_SPECS[prev_name][0](1.0)
                p_beg = fp.GSEAT[c["clip"]][0](0.0) if key == "A" and c["clip"] in fp.GSEAT else lib.CLIP_SPECS[c["clip"]][0](0.0)
                d = max(abs(x - y) for x, y in zip(flat(p_end), flat(p_beg)))
                if d > 0.06:
                    problems.append(f"{key} 衔接不连续: {prev_name} -> {c['clip']} diff={d:.3f}")
            if c["end"] > DURATION + 1e-6:
                problems.append(f"{key} 动作超出时长: {c['clip']}")
            prev_end, prev_name = c["end"], c["clip"]

    # 分镜：开场 → 每句台词一个镜头（若相邻同 preset 且 A 与 B 连续台词之间用 two_main 过渡丰富节奏）→ 拉远谢幕
    shots = []
    sh = {"start": 0.0, "end": lines[0]["start"], "preset": "wide_intro",
          "cam0": PRESETS["wide_intro"][0], "cam1": PRESETS["wide_intro"][1],
          "tgt0": PRESETS["wide_intro"][2], "tgt1": PRESETS["wide_intro"][3],
          "lens0": PRESETS["wide_intro"][4], "lens1": PRESETS["wide_intro"][5], "note": "开场推近推墨镜"}
    shots.append(sh)
    for i, ln in enumerate(lines):
        pkey = LINE_SHOT[ln["id"]]
        s0, s1 = (ln["start"] - 0.06 if i > 0 else ln["start"]), (lines[i + 1]["start"] - 0.06 if i + 1 < len(lines) else ln["end"])
        s0 = max(shots[-1]["end"], s0)
        s1 = max(s0 + 0.5, s1)
        p = PRESETS[pkey]
        shots.append({"start": round(s0, 3), "end": round(s1, 3), "preset": pkey,
                      "cam0": p[0], "cam1": p[1], "tgt0": p[2], "tgt1": p[3],
                      "lens0": p[4], "lens1": p[5], "note": f"{ln['id']} {ln['who']} {pkey}"})
    p = PRESETS["wide_outro"]
    shots.append({"start": round(lines[-1]["end"] + 0.10, 3), "end": DURATION, "preset": "wide_outro",
                  "cam0": p[0], "cam1": p[1], "tgt0": p[2], "tgt1": p[3],
                  "lens0": p[4], "lens1": p[5], "note": "片尾指招牌拉远"})
    # 修正相邻镜头首尾相接，避免缝隙或重叠
    for i in range(len(shots) - 1):
        shots[i]["end"] = shots[i + 1]["start"]
    shots[-1]["end"] = DURATION

    # 音效提示点：摇签哗啦声 + 木鱼/磬点睛
    shake_clip = [c for c in cast["A"]["clips"] if c["clip"] == "shake_sticks"][0]
    rattle_t0 = shake_clip["start"] + fp.GSEAT["shake_sticks"][1] * fp.SHAKE_RATTLE_SPAN[0]
    rattle_t1 = shake_clip["start"] + fp.GSEAT["shake_sticks"][1] * fp.SHAKE_RATTLE_SPAN[1]
    stick_pop = shake_clip["start"] + fp.GSEAT["shake_sticks"][1] * 0.66
    sound_cues = [
        {"type": "rattle", "start": round(rattle_t0, 3), "end": round(rattle_t1, 3)},
        {"type": "pop", "start": round(stick_pop, 3)},
        {"type": "woodfish", "start": lines[3]["end"] - 0.85},   # 没二两肉
        {"type": "woodfish", "start": lines[8]["end"] - 0.55},   # 囊中羞涩
        {"type": "gong", "start": 0.20},                         # 开场一声轻磬
        {"type": "gong", "start": round(lines[-1]["end"] + 0.30, 3)},  # 片尾收束磬
    ]

    cards = [
        {"type": "title", "start": 0.15, "end": 2.65, "text": script["title"], "sub": script["subtitle"]},
        {"type": "end", "start": round(lines[-1]["end"] + 0.45, 3), "end": round(DURATION - 0.25, 3), "text": script["end_text"]},
        {"type": "credit", "start": round(lines[-1]["end"] + 0.55, 3), "end": round(DURATION - 0.20, 3), "text": script["credit"]},
    ]

    return {
        "title": script["title"], "subtitle": script["subtitle"],
        "fps": FPS, "duration": DURATION, "frames": int(round(DURATION * FPS)),
        "lines": lines, "cast": cast, "shots": shots, "cards": cards,
        "sound_cues": sound_cues, "problems": problems,
    }


if __name__ == "__main__":
    tl = build()
    json.dump(tl, open(os.path.join(HERE, "timeline.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("DIRECTOR", tl["title"], "duration", tl["duration"], "frames", tl["frames"])
    for ln in tl["lines"]:
        print(f"  {ln['id']} {ln['who']} {ln['start']:6.2f}-{ln['end']:6.2f}  {ln['text']}")
    for k in ("A", "B"):
        for c in tl["cast"][k]["clips"]:
            print(f"  ACT {k} {c['clip']:16s} {c['start']:6.2f}-{c['end']:6.2f}")
    print("SHOTS", len(tl["shots"]))
    print("PROBLEMS", tl["problems"] if tl["problems"] else "none")
