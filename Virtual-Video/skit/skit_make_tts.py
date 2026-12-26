# -*- coding: utf-8 -*-
"""① 编剧/配音：读 skit_script.json → edge-tts 逐句合成 → 量实际时长 → lines_tts.json"""
import asyncio
import json
import os
import subprocess
import sys

import edge_tts

HERE = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.join(HERE, "audio")
os.makedirs(AUDIO, exist_ok=True)


def probe_dur(path):
    try:
        out = subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
            stderr=subprocess.DEVNULL, timeout=30)
        return float(out.decode().strip())
    except Exception:
        out = subprocess.run(["ffmpeg", "-i", path], capture_output=True, text=True)
        import re
        m = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", out.stderr)
        return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


async def synth(script):
    jobs = []
    for ln in script["lines"]:
        ch = script["characters"][ln["who"]]
        mp3 = os.path.join(AUDIO, ln["id"] + ".mp3")
        comm = edge_tts.Communicate(ln["text"], ch["voice"], rate=ch.get("rate", "+0%"), pitch=ch.get("pitch", "+0Hz"))
        jobs.append((ln, mp3, comm))
    async def one(ln, mp3, comm):
        await comm.save(mp3)
        return ln["id"], mp3
    return await asyncio.gather(*[one(ln, mp3, comm) for ln, mp3, comm in jobs])


def main():
    script = json.load(open(os.path.join(HERE, "skit_script.json"), encoding="utf-8"))
    asyncio.run(synth(script))
    out = []
    for ln in script["lines"]:
        mp3 = os.path.join(AUDIO, ln["id"] + ".mp3")
        d = probe_dur(mp3)
        out.append({"id": ln["id"], "who": ln["who"], "text": ln["text"], "mp3": mp3, "duration": round(d, 3)})
        print(f"TTS {ln['id']} {ln['who']} dur={d:.2f}s size={os.path.getsize(mp3)//1024}KB")
    json.dump(out, open(os.path.join(AUDIO, "lines_tts.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("TOTAL_SPEECH", round(sum(x["duration"] for x in out), 2))


if __name__ == "__main__":
    main()
